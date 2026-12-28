"""rtl-llm-bench command line.

    python -m rtlbench run    configs/experiments/<x>.yaml [--model M ...] [--runs GLOB] [--dry-run]
    python -m rtlbench score  runs/<experiment> [...] [--force] [--jobs 8]
    python -m rtlbench report runs/<experiment> [...] [--overlap] [--grid] [--out FILE]
    python -m rtlbench prompt <prompt> [--problem Prob001_zero]     # show a rendered prompt
    python -m rtlbench diagnose design.sv [--top TopModule] [--json]  # EDA diagnostics + compact repair message
"""

import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(prog="rtlbench")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="generate samples for an experiment (resumable, shareable work queue)")
    r.add_argument("config", type=Path)
    r.add_argument("--model", nargs="*", help="only these models (default: all in the config)")
    r.add_argument("--runs", help="only run ids matching this glob")
    r.add_argument("--stale-min", type=float, default=30, help="take over claims older than this")
    r.add_argument("--dry-run", action="store_true", help="list runs and settings, generate nothing")

    s = sub.add_parser("score", help="validate samples and write summaries")
    s.add_argument("paths", nargs="+", type=Path)
    s.add_argument("--force", action="store_true", help="re-validate samples already scored")
    s.add_argument("--jobs", type=int, default=8)

    rp = sub.add_parser("report", help="compare scored runs")
    rp.add_argument("paths", nargs="+", type=Path)
    rp.add_argument("--overlap", action="store_true")
    rp.add_argument("--grid", action="store_true")
    rp.add_argument("--out", type=Path)

    p = sub.add_parser("prompt", help="print the messages a prompt gives for one problem")
    p.add_argument("prompt")
    p.add_argument("--problem", default="Prob001_zero")
    p.add_argument("--dataset", default="verilog_eval")

    d = sub.add_parser("diagnose", help="EDA diagnostics (Icarus, Verilator, Yosys) of a design, no testbench")
    d.add_argument("design", type=Path)
    d.add_argument("--top", default="TopModule")
    d.add_argument("--json", action="store_true", help="print every diagnostic as JSON")

    a = ap.parse_args()
    if a.cmd == "run":
        from rtlbench.experiment import load_experiment
        from rtlbench.runner import run_worker
        run_worker(load_experiment(a.config), a.model, a.runs, a.stale_min, a.dry_run)
    elif a.cmd == "score":
        from rtlbench.score import score
        score(a.paths, a.force, a.jobs)
    elif a.cmd == "report":
        from rtlbench.report import report
        print(report(a.paths, a.overlap, a.grid, a.out))
    elif a.cmd == "prompt":
        from rtlbench.datasets import load_dataset
        from rtlbench.prompts import Prompt
        prob = next(x for x in load_dataset(a.dataset) if x.id == a.problem)
        for m in Prompt(a.prompt).messages(prob):
            print(f"--- {m['role']} ---\n{m['content']}")
    elif a.cmd == "diagnose":
        import json
        import tempfile
        from rtlbench.validate import diagnostics as dg
        code = a.design.read_text()
        with tempfile.TemporaryDirectory(prefix="rtlbench-diag-") as tmp:
            diags = dg.diagnose_design(code, Path(tmp), a.top)
        if a.json:
            print(json.dumps([x.to_dict() for x in diags], indent=2))
        else:
            print(dg.compact(diags, code) or "no diagnostics")
            print(f"seed signals: {dg.seed_signals(diags)}")


if __name__ == "__main__":
    main()
