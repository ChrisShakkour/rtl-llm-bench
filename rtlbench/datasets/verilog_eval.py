"""verilog-eval v2 spec-to-rtl (156 problems), used read only in place.

Path: `path` in the experiment config, else $VERILOG_EVAL_DIR, else ../verilog-eval next to this repo;
the problems are in its dataset_spec-to-rtl/ folder.
"""

import os
from pathlib import Path

from rtlbench.datasets import Problem

ROOT = Path(__file__).resolve().parents[2]


def default_dir() -> Path:
    return Path(os.environ.get("VERILOG_EVAL_DIR", ROOT.parent / "verilog-eval"))


def load(path: str | None = None) -> list[Problem]:
    base = Path(path) if path else default_dir()
    d = base / "dataset_spec-to-rtl" if (base / "dataset_spec-to-rtl").is_dir() else base
    probs = []
    for p in sorted(d.glob("*_prompt.txt")):
        name = p.name.removesuffix("_prompt.txt")
        probs.append(Problem(name, p.read_text(), "TopModule", d / f"{name}_test.sv", d / f"{name}_ref.sv"))
    if not probs:
        raise FileNotFoundError(f"no verilog-eval problems in {d}")
    return probs
