"""Compare the configs of a sweep (run after scoring every config dir; stdlib only).

    for c in runs/sweep_code_only/*/; do conda run -n atomrtl python scripts/score.py $c >/dev/null; \
        python scripts/failure_report.py $c >/dev/null; done
    python scripts/sweep_report.py [runs/sweep_code_only]

Prints (and writes <sweep>/report.md): per config the outcome counts, length and time; then a per-problem grid
of outcomes, so changes against `base` are visible problem by problem.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATS = ["pass", "logic", "syntax", "wire_in_always", "redeclared", "other_semantic", "unfinished", "sim_timeout"]
SHORT = {"pass": "PASS", "logic": "logic", "syntax": "syn", "wire_in_always": "wire", "redeclared": "redecl",
         "other_semantic": "sem", "unfinished": "UNFIN", "sim_timeout": "tout", None: "-"}


def main():
    sweep = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "runs" / "sweep_code_only"
    order = ["base", "alg_maskgit", "alg_topk_margin", "steps_384", "steps_192", "len_512", "len_1024",
             "temp_0", "temp_0.5"]
    configs = [c for c in order if (sweep / c / "failures.json").exists()]
    configs += sorted(c.name for c in sweep.iterdir() if (c / "failures.json").exists() and c.name not in order)
    fails = {c: json.loads((sweep / c / "failures.json").read_text()) for c in configs}
    problems = sorted(set().union(*fails.values()))

    lines = [f"# Sweep {sweep.name}: {len(problems)} problems\n",
             "| Config | Pass | Compiles | " + " | ".join(c for c in CATS[1:] if c != "sim_timeout")
             + " | Hit token limit | Avg tokens | Avg s (GPU) |",
             "|---" * (5 + len(CATS) - 2) + "|---|"]
    for c in configs:
        f = fails[c]
        cnt = Counter(r["category"] for r in f.values())
        compiles = cnt["pass"] + cnt["logic"] + cnt["sim_timeout"]
        gens = [json.loads((sweep / c / p / "gen.json").read_text()) for p in f]
        trunc = sum(bool(g["truncated"]) for g in gens)
        tok = sum(g["output_tokens"] for g in gens) / len(gens)
        secs = sum(g["gen_s"] for g in gens) / len(gens)
        gpus = "/".join(sorted({g.get("gpu", "?").replace("NVIDIA ", "")[:16] for g in gens}))
        lines.append(f"| {c} | {cnt['pass']} | {compiles} | "
                     + " | ".join(str(cnt[k]) for k in CATS[1:] if k != "sim_timeout")
                     + f" | {trunc} | {tok:.0f} | {secs:.0f} ({gpus}) |")
    lines += ["", "Per problem (" + ", ".join(f"{v}={k}" for k, v in SHORT.items() if k) + "):", "",
              "| Problem | " + " | ".join(configs) + " |", "|---" * (len(configs) + 1) + "|"]
    for p in problems:
        cells = []
        for c in configs:
            cat = fails[c].get(p, {}).get("category")
            s = SHORT[cat]
            if c != "base" and cat != fails["base"].get(p, {}).get("category"):
                s = f"**{s}**"  # changed vs base
            cells.append(s)
        lines.append(f"| {p} | " + " | ".join(cells) + " |")
    lines.append("\nBold = outcome differs from base. Times are per GPU type; compare within the same GPU.")
    text = "\n".join(lines)
    (sweep / "report.md").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
