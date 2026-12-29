"""Min-K% / Min-K%++ contamination probe on benchmark references (see rtlbench/contamination.py).

    python scripts/contamination.py probe qwen-coder-base --out runs/contamination     # GPU, ~10 min
    python scripts/contamination.py probe diffucoder-base --out runs/contamination     # GPU, ~30 min
    python scripts/contamination.py report runs/contamination --runs results/rtllm_baseline/* ...

probe writes <out>/<model>.jsonl (one row per reference: set, id, scores, per-token log p and z; results/contamination
keeps the scores without the per-token arrays, so run report on the runs/ copy).
report writes <out>/report.md and flags.json: per model and benchmark the flagged references (Min-K%++ k=20 above
the CVDP control's 95th percentile), AUROC vs the control (all pairs and length-matched pairs) and, for each run
given, pass@1 with and without the references that model family flags.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from rtlbench import contamination as C

FAMILY = {"qwen-coder-base": "qwen-coder", "diffucoder-base": "diffucoder"}  # run model name prefix -> probe


def probe(args):
    import torch
    from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

    from rtlbench.backends import model_registry
    spec = model_registry()[args.model]
    diffusion = spec["backend"] == "hf_diffusion"
    tok = AutoTokenizer.from_pretrained(spec["repo"], revision=spec["revision"], trust_remote_code=diffusion)
    cls = AutoModel if diffusion else AutoModelForCausalLM
    model = cls.from_pretrained(spec["repo"], revision=spec["revision"], torch_dtype=torch.bfloat16,
                                trust_remote_code=diffusion).to("cuda").eval()
    texts = C.load_texts()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with (out / f"{args.model}.jsonl").open("w") as f:
        for i, r in enumerate(texts):
            if diffusion:
                lp, z = C.score_diffusion(model, tok, r["text"], tok.mask_token_id)
            else:
                lp, z = C.score_ar(model, tok, r["text"])
            row = {"set": r["set"], "id": r["id"], **C.summarize(lp, z),
                   "logp": np.round(lp, 4).tolist(), "z": np.round(z, 4).tolist()}
            f.write(json.dumps(row) + "\n")
            if i % 25 == 0:
                print(f"{i}/{len(texts)} {r['set']} {r['id']} minkpp20={row['minkpp20']:.3f} "
                      f"({time.time() - t0:.0f}s)", flush=True)
    meta = {"model": args.model, "repo": spec["repo"], "revision": spec["revision"], "rounds": C.ROUNDS,
            "groups": C.GROUPS, "max_tokens": C.MAX_TOKENS, "n": len(texts), "seconds": round(time.time() - t0)}
    (out / f"{args.model}.meta.json").write_text(json.dumps(meta, indent=1))
    print("done", meta)


def matched_auroc(rows, metric, ratio=1.5):
    """AUROC over benchmark/control pairs whose token counts are within `ratio` of each other."""
    ctrl = [(r["n_tokens"], r[metric]) for r in rows if r["set"] == "cvdp"]
    num = den = 0
    for r in rows:
        if r["set"] == "cvdp":
            continue
        for n, s in ctrl:
            if 1 / ratio <= r["n_tokens"] / n <= ratio:
                num += (r[metric] > s) + 0.5 * (r[metric] == s)
                den += 1
    return num / den if den else float("nan"), den


def load_run(d: Path):
    run = json.loads((d / "run.json").read_text())
    st = {}
    for line in (d / "samples.jsonl").open():
        s = json.loads(line)
        st.setdefault(s["problem"], []).append(s["status"] == "pass")
    return run, {p: float(np.mean(v)) for p, v in st.items()}


WINDOW = 128  # tokens; the windowed score compares every text over the same length


def add_window(rows):
    for r in rows:
        r["minkpp20_w"] = C.mink(r["z"][:WINDOW], 0.2)
        r["mink20_w"] = C.mink(r["logp"][:WINDOW], 0.2)
    return rows


def report(args):
    out = Path(args.dir)
    probes = {p.stem: add_window([json.loads(l) for l in p.open()]) for p in sorted(out.glob("*.jsonl"))}
    if not probes:
        sys.exit(f"no probe results in {out}")
    flags, md = {}, ["# Contamination probe (Min-K% Prob / Min-K%++)", "",
                     "Flag: Min-K%++ (k=20) above the 95th percentile of the CVDP control (unseen by both models). "
                     "AUROC: probability a benchmark reference scores above a control design (0.5 = "
                     "indistinguishable); length-matched uses only pairs within 1.5x in token count.", ""]
    md += ["| Probe model | Set | n | Median tokens | Median Min-K%++ | AUROC | AUROC len-matched | Flagged |",
           "|---|---|---|---|---|---|---|---|"]
    for m, rows in probes.items():
        f = C.flag(rows)
        flags[m] = f
        for s, v in f["by_set"].items():
            sub = rows if s == "cvdp" else [r for r in rows if r["set"] in (s, "cvdp")]
            ma = "-" if s == "cvdp" else f"{matched_auroc(sub, 'minkpp20')[0]:.2f}"
            ntok = int(np.median([r["n_tokens"] for r in rows if r["set"] == s]))
            md.append(f"| {m} | {s} | {v['n']} | {ntok} | {v['median']:.2f} | {v['auroc']:.2f} | {ma} | "
                      f"{v['flagged']} ({100 * v['flagged'] / v['n']:.0f}%) |")
        md.append("")
    md += [f"Same over each text's first {WINDOW} tokens only (removes the length effect), and raw Min-K% (k=20):", "",
           "| Probe model | Set | AUROC Min-K%++ window | Flagged window | AUROC Min-K% | AUROC Min-K% window |",
           "|---|---|---|---|---|---|"]
    for m, rows in probes.items():
        fw, fr, frw = (C.flag(rows, k) for k in ("minkpp20_w", "mink20", "mink20_w"))
        flags[m]["window"] = fw
        for s in ("verilog_eval", "rtllm"):
            v = fw["by_set"][s]
            md.append(f"| {m} | {s} | {v['auroc']:.2f} | {v['flagged']} ({100 * v['flagged'] / v['n']:.0f}%) | "
                      f"{fr['by_set'][s]['auroc']:.2f} | {frw['by_set'][s]['auroc']:.2f} |")
    md.append("")
    if args.runs:
        md += ["## Pass@1 with and without flagged references", "",
               "Each run uses the flags of its own model family's base model.", "",
               "| Run | Probe | All | Flagged | Not flagged |", "|---|---|---|---|---|"]
        for d in map(Path, args.runs):
            run, st = load_run(d)
            probe_m = next((p for p, fam in FAMILY.items() if run["model"].startswith(fam) and p in flags), None)
            if not probe_m:
                continue
            dset = run.get("dataset", {}).get("name") if isinstance(run.get("dataset"), dict) else run.get("dataset")
            ids = set(flags[probe_m]["by_set"].get(dset, {}).get("ids", []))
            a = [v for p, v in st.items()]
            fl = [v for p, v in st.items() if p in ids]
            nf = [v for p, v in st.items() if p not in ids]
            pct = lambda xs: f"{100 * np.mean(xs):.1f}% ({len(xs)})" if xs else "-"
            md.append(f"| {d.parent.name}/{d.name} | {probe_m} | {pct(a)} | {pct(fl)} | {pct(nf)} |")
        md.append("")
    (out / "flags.json").write_text(json.dumps(flags, indent=1))
    (out / "report.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe")
    p.add_argument("model")
    p.add_argument("--out", default="runs/contamination")
    r = sub.add_parser("report")
    r.add_argument("dir")
    r.add_argument("--runs", nargs="*")
    args = ap.parse_args()
    probe(args) if args.cmd == "probe" else report(args)


if __name__ == "__main__":
    main()
