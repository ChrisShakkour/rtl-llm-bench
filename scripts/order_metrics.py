"""Verify commit logs (TC-16) and compute decoding-order metrics for runs generated with log_commits: true.

    python scripts/order_metrics.py runs/<experiment>[/<run>] [...]

Writes <run>/order.json (per sample + means, split by passing/failing samples when the run is scored) and prints a
table. Needs the model's tokenizer in the HF cache (decision tokens are found in the decoded reply).
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

from transformers import AutoTokenizer

from rtlbench import order
from rtlbench.score import find_runs


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 4) if xs else None


def run_metrics(run: Path) -> dict | None:
    m = json.loads((run / "run.json").read_text())
    logs = sorted(run.glob("*/s*/commits.json"))
    if not logs:
        return None
    spec = m["model_spec"]
    tok = AutoTokenizer.from_pretrained(spec["repo"], revision=spec["revision"], trust_remote_code=True)
    end_ids = {tok.convert_tokens_to_ids(t) for t in order.END_TOKENS} - {None, tok.unk_token_id}
    status = {}
    if (run / "results.jsonl").exists():
        for line in (run / "results.jsonl").read_text().splitlines():
            r = json.loads(line)
            status[(r["problem"], r["sample"])] = r["status"] == "pass"
    rows, bad = [], []
    for f in logs:
        c = json.loads(f.read_text())
        resp = (f.parent / "response.txt").read_text()
        errs = order.verify(c, resp, tok)
        if errs:
            bad.append(f"{f.parent}: {errs}")
        n = order.reply_len(c["tokens"], end_ids)
        key = (f.parent.parent.name, int(f.parent.name[1:]))
        d = order.ddi(c["tau"], c["tokens"], n, tok)
        idx = d.pop("decision_index", None) or []
        rows.append({"problem": key[0], "sample": key[1], "pass": status.get(key), "reply_tokens": n,
                     **order.ar_ness(c["tau"], n), **d, "mean_entropy_reply": mean(c["entropy"][:n]),
                     "mean_entropy_decision": mean([c["entropy"][i] for i in idx])})
    keys = ["local_ar", "global_ar", "local_ar_reply", "global_ar_reply", "ddi", "ddi_ltr", "mean_entropy_reply",
            "mean_entropy_decision"]
    groups = {"all": rows, "pass": [r for r in rows if r["pass"]], "fail": [r for r in rows if r["pass"] is False]}
    summary = {g: {"n": len(rs), **{k: mean([r[k] for r in rs]) for k in keys}} for g, rs in groups.items()}
    kinds = sorted({k for r in rows for k in r["by_kind"]})
    summary["ddi_by_kind"] = {k: {"ddi": mean([r["by_kind"].get(k) for r in rows]),
                                  "ltr": mean([r["by_kind_ltr"].get(k) for r in rows])} for k in kinds}
    out = {"run": run.name, "verified": len(rows) - len(bad), "failed_verification": bad, "summary": summary,
           "samples": rows}
    (run / "order.json").write_text(json.dumps(out, indent=2))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    args = ap.parse_args()
    print("| Run | samples | TC-16 ok | local AR | global AR | local AR (reply) | global AR (reply) | DDI | DDI left-to-right"
          " | entropy reply | entropy decision |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    failed = False
    for run in find_runs(args.paths):
        o = run_metrics(run)
        if o is None:
            continue
        s = o["summary"]["all"]
        failed |= bool(o["failed_verification"])
        print(f"| {run.name} | {s['n']} | {o['verified']} | {s['local_ar']} | {s['global_ar']} | "
              f"{s['local_ar_reply']} | {s['global_ar_reply']} | {s['ddi']} | {s['ddi_ltr']} | "
              f"{s['mean_entropy_reply']} | {s['mean_entropy_decision']} |")
        for b in o["failed_verification"][:5]:
            print("  FAILED:", b, file=sys.stderr)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
