"""Compare scored runs.

    python -m rtlbench report runs/<experiment> [runs/...] [--overlap] [--grid] [--out report.md]

Prints one table row per run (pass@k, failure categories, tokens, time), and optionally
  --overlap  for each pair of runs: problems both pass, only the first, only the second
  --grid     per problem, which runs pass it (o = passes at least once)
"""

import json
from itertools import combinations
from pathlib import Path

from rtlbench.score import find_runs
from rtlbench.validate import CATEGORIES

SHORT = {"max_new_tokens": "tok", "temperature": "T", "top_p": "top_p", "steps": "steps", "alg": "alg",
         "alg_temp": "alg_T", "eos_penalty": "eos"}


def settings(p: dict) -> str:
    return " ".join(f"{SHORT.get(k, k)}={v}" for k, v in p.items())


def load(paths: list[Path]) -> list[dict]:
    out = []
    for run in find_runs(paths):
        f = run / "summary.json"
        if not f.exists():
            print(f"(not scored yet: {run})")
            continue
        s = json.loads(f.read_text())
        s["path"] = run
        out.append(s)
    return out


def table(runs: list[dict]) -> str:
    ks = sorted({k for s in runs for k in s if k.startswith("pass@")}, key=lambda k: int(k[5:]))
    head = ["Run", "Model", "Prompt", "Settings", *ks, "Passed", *CATEGORIES, "Truncated", "Avg tok", "Median s"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for s in runs:
        row = [s["path"].name, s["model"], s["prompt"], settings(s["params"]),
               *(f"{100 * s[k]:.1f}%" if k in s else "" for k in ks),
               f"{len(s['passed_any'])}/{s['problems']}", *(str(s["categories"][c]) for c in CATEGORIES),
               str(s["truncated"]), str(s["avg_output_tokens"]), str(s["median_gen_s"])]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def overlap(runs: list[dict]) -> str:
    lines = ["| A | B | Both | Only A | Only B | Union |", "|---|---|---|---|---|---|"]
    for a, b in combinations(runs, 2):
        pa, pb = set(a["passed_any"]), set(b["passed_any"])
        lines.append(f"| {a['path'].name} | {b['path'].name} | {len(pa & pb)} | {len(pa - pb)} | {len(pb - pa)} "
                     f"| {len(pa | pb)} |")
    return "\n".join(lines)


def grid(runs: list[dict]) -> str:
    probs = sorted({p for s in runs for p in s["passed_any"]})
    head = ["Problem", *(f"R{i + 1}" for i in range(len(runs)))]
    lines = [", ".join(f"R{i + 1} = {s['path'].name}" for i, s in enumerate(runs)), "",
             "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for p in probs:
        lines.append(f"| {p} | " + " | ".join("o" if p in s["passed_any"] else "" for s in runs) + " |")
    return "\n".join(lines)


def report(paths: list[Path], with_overlap=False, with_grid=False, out: Path | None = None) -> str:
    runs = load(paths)
    parts = [table(runs)]
    if with_overlap and len(runs) > 1:
        parts.append("Passed problems, pairwise:\n\n" + overlap(runs))
    if with_grid:
        parts.append(grid(runs))
    text = "\n\n".join(parts) + "\n"
    if out:
        out.write_text(text)
    return text
