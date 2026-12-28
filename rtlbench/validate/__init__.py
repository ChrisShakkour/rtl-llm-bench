"""Validation: extract the design from a reply, simulate it against the testbench, classify failures, and
(when Yosys is available) check synthesizability, latches and the port signature, and compute the reward."""

import json
from pathlib import Path

from rtlbench.datasets import Problem
from rtlbench.validate.classify import CATEGORIES, classify
from rtlbench.validate.extract import extract_code
from rtlbench.validate import synth
from rtlbench.validate.reward import reward_terms
from rtlbench.validate.sim import simulate, simulate_rtllm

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
        if problem.extra.get("harness") == "rtllm":
            sim = simulate_rtllm(problem.test, [Path(design)], sample_dir, problem.extra["files"],
                                 problem.extra["iverilog_flags"], timeout)
        else:
            sim = simulate(problem.test, problem.ref, [Path(design)], sample_dir, timeout)
        log = "\n\n".join(sim.log)
        (sample_dir / "validation.log").write_text(log)
        res = {"status": sim.status, "mismatches": sim.mismatches, "samples": sim.samples}
    category, detail = classify(res["status"], log, code or "", design, res.get("mismatches"), res.get("samples"))
    res |= {"category": category, "detail": detail}
    if synth.available():
        s = gate = None
        if code is not None:
            s = synth.check([Path(design)], problem.top, sample_dir)
            gate = synth.port_gate(s, synth.ref_ports(problem.ref, problem.extra.get("ref_top", "RefModule")))
        res |= {"synth": s, "port_gate": gate,
                "reward": reward_terms(res["status"], s and s["synth_ok"], gate and gate["ok"])}
    (sample_dir / "validation.json").write_text(json.dumps(res, indent=2))
    return res
