"""Datasets: each loader returns a list of Problem, in a fixed order (the index seeds sampling)."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Problem:
    id: str
    spec: str  # the natural-language task, as given to the model
    top: str  # top module name the testbench instantiates
    test: Path  # testbench (read only)
    ref: Path  # reference design (read only)
    extra: dict = field(default_factory=dict, hash=False, compare=False)


def load_dataset(name: str, **kwargs) -> list[Problem]:
    if name == "verilog_eval":
        from rtlbench.datasets.verilog_eval import load
        return load(**kwargs)
    raise ValueError(f"unknown dataset {name!r}")
