"""Score a generate.py run on verilog-eval with AtomRTL's oneshot extraction and simulation.

Run in the `atomrtl` conda env:
    python scripts/score.py runs/<name> [--dataset ../verilog-eval/dataset_spec-to-rtl] [--jobs 8]

Per problem: extract_code(response, allow_bare=True) -> TopModule.sv, then atomrtl.eda.simulate against the
read-only verilog-eval testbench + reference (iverilog -g2012), exactly like AtomRTL's --mode oneshot scoring.
Writes <problem>/validation.json and <run>/summary.json + summary.md.
"""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from atomrtl.eda import simulate
from atomrtl.graph import extract_code

ROOT = Path(__file__).resolve().parents[1]


def score_one(d: Path, dataset: Path) -> dict:
    problem = d.name
    code = extract_code((d / "response.txt").read_text(), allow_bare=True)
    for f in d.glob("*.sv"):
        f.unlink()
    if code is None:
        res = {"status": "no_code"}
    else:
        (d / "TopModule.sv").write_text(code)
        sim = simulate(dataset / f"{problem}_test.sv", dataset / f"{problem}_ref.sv", [Path("TopModule.sv")], d, 60)
        res = {"status": sim.status}
        if sim.status in ("pass", "fail"):
            res |= {"mismatches": sim.mismatches, "samples": sim.samples}
        (d / "validation.log").write_text("\n\n".join(sim.log))
        (d / "wave.vcd").unlink(missing_ok=True)
    gen = json.loads((d / "gen.json").read_text()) if (d / "gen.json").exists() else {}
    res = {"problem": problem, **res, "truncated": gen.get("truncated"), "output_tokens": gen.get("output_tokens"),
           "gen_s": gen.get("gen_s")}
    (d / "validation.json").write_text(json.dumps(res, indent=2))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--dataset", type=Path, default=ROOT.parent / "verilog-eval" / "dataset_spec-to-rtl")
    ap.add_argument("--jobs", type=int, default=8)
    args = ap.parse_args()

    dirs = sorted(d for d in args.run_dir.iterdir() if (d / "response.txt").exists())
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda d: score_one(d, args.dataset), dirs))

    counts = Counter(r["status"] for r in results)
    n = len(results)
    gen_s = [r["gen_s"] for r in results if r["gen_s"] is not None]
    toks = [r["output_tokens"] for r in results if r["output_tokens"] is not None]
    summary = {"problems": n, "pass": counts["pass"], "pass_rate": round(counts["pass"] / n, 4) if n else 0,
               "status_counts": dict(counts), "truncated": sum(bool(r["truncated"]) for r in results),
               "avg_output_tokens": round(sum(toks) / len(toks), 1) if toks else None,
               "avg_gen_s": round(sum(gen_s) / len(gen_s), 1) if gen_s else None,
               "passed": [r["problem"] for r in results if r["status"] == "pass"]}
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    other = n - counts["pass"] - counts["fail"] - counts["compile_error"] - counts["no_code"]
    md = (f"# {args.run_dir.name}\n\n| | |\n|---|---|\n"
          f"| Pass rate | {counts['pass']}/{n} ({100 * summary['pass_rate']:.1f}%) |\n"
          f"| Build failures (compile error) | {counts['compile_error']} |\n"
          f"| No code in reply | {counts['no_code']} |\n"
          f"| Functional failures | {counts['fail']} |\n"
          f"| Other (sim timeout, unknown) | {other} |\n"
          f"| Replies cut off at max-new-tokens | {summary['truncated']} |\n"
          f"| Avg output tokens | {summary['avg_output_tokens']} |\n"
          f"| Avg generation time/problem | {summary['avg_gen_s']}s |\n")
    (args.run_dir / "summary.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
