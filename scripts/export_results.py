"""Export scored runs to results/ for publishing: settings, summaries and every reply with its score.

    python scripts/export_results.py runs/<experiment> [...] [--report-groups ...]

Writes results/<experiment>/<run>/{run.json, summary.json, summary.md, samples.jsonl} and
results/<experiment>/report.md. Machine details (host names, Slurm job ids, worker ids, local paths) are left
out; the GPU model is kept since timings depend on it. samples.jsonl has one line per sample: the full reply,
the extracted design, validation status, failure category, tokens and time.
"""

import argparse
import json
import shutil
from pathlib import Path

from rtlbench.report import report
from rtlbench.score import find_runs

ROOT = Path(__file__).resolve().parents[1]
RUN_KEYS = ("experiment", "run", "model", "model_spec", "backend", "flow", "prompt", "prompt_sha256", "dataset",
            "params", "swept", "samples", "seed", "dataset_commit", "batch_size", "batching", "created", "imported_from")
GEN_KEYS = ("seed", "prompt_tokens", "output_tokens", "truncated", "gen_s")


def export_run(run: Path, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    m = json.loads((run / "run.json").read_text())
    clean = {k: m[k] for k in RUN_KEYS if k in m}
    if "git" in m:
        clean["git_commit"] = m["git"].get("commit")
    (dest / "run.json").write_text(json.dumps(clean, indent=2) + "\n")
    for f in ("summary.json", "summary.md"):
        shutil.copy2(run / f, dest / f)
    with open(dest / "samples.jsonl", "w") as out:
        for line in (run / "results.jsonl").read_text().splitlines():
            r = json.loads(line)
            d = run / r["problem"] / f"s{r['sample']}"
            gen = json.loads((d / "gen.json").read_text()) if (d / "gen.json").exists() else {}
            design = next(iter(sorted(d.glob("*.sv"))), None)
            out.write(json.dumps({
                "problem": r["problem"], "sample": r["sample"],
                **{k: gen.get(k) for k in GEN_KEYS}, "gpu": gen.get("gpu") or gen.get("extra", {}).get("gpu"),
                "status": r["status"], "category": r["category"], "detail": r.get("detail"),
                "mismatches": r.get("mismatches"), "response": (d / "response.txt").read_text(),
                "design": design.read_text() if design else None}) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    args = ap.parse_args()
    for p in args.paths:
        runs = find_runs([p])
        exp = runs[0].parent.name
        for run in runs:
            export_run(run, ROOT / "results" / exp / run.name)
        report([p], with_overlap=True, out=ROOT / "results" / exp / "report.md")
        print(f"{p} -> results/{exp}/ ({len(runs)} runs)")


if __name__ == "__main__":
    main()
