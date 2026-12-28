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
    if name == "rtllm":
        from rtlbench.datasets.rtllm import load
        return load(**kwargs)
    raise ValueError(f"unknown dataset {name!r}")


def dataset_commit(name: str, path: str | None = None) -> str | None:
    """Git commit of the dataset checkout (None if it is not a git repository)."""
    import subprocess
    if name == "verilog_eval":
        from rtlbench.datasets.verilog_eval import default_dir
    elif name == "rtllm":
        from rtlbench.datasets.rtllm import default_dir
    else:
        return None
    d = Path(path) if path else default_dir()
    try:
        return subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip() or None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
