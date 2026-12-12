"""Validation: extract the design from a reply, simulate it against the testbench, classify failures."""

import json
from pathlib import Path

from rtlbench.datasets import Problem
from rtlbench.validate.classify import CATEGORIES, classify
from rtlbench.validate.extract import extract_code
from rtlbench.validate.sim import simulate

__all__ = ["CATEGORIES", "classify", "extract_code", "simulate", "validate_sample"]


def validate_sample(sample_dir: Path, problem: Problem, timeout: float = 60) -> dict:
    """Score <sample_dir>/response.txt; writes the design file, validation.log and validation.json."""
    design = f"{problem.top}.sv"
    for f in sample_dir.glob("*.sv"):
        f.unlink()
    code = extract_code((sample_dir / "response.txt").read_text())
    log = ""
    if code is None:
        res = {"status": "no_code"}
    else:
        (sample_dir / design).write_text(code)
        sim = simulate(problem.test, problem.ref, [Path(design)], sample_dir, timeout)
        log = "\n\n".join(sim.log)
        (sample_dir / "validation.log").write_text(log)
        res = {"status": sim.status, "mismatches": sim.mismatches, "samples": sim.samples}
    category, detail = classify(res["status"], log, code or "", design, res.get("mismatches"), res.get("samples"))
    res |= {"category": category, "detail": detail}
    (sample_dir / "validation.json").write_text(json.dumps(res, indent=2))
    return res
