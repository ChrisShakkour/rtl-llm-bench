"""Compile and simulate a design against a verilog-eval style testbench + reference with Icarus Verilog.

Same flow as AtomRTL's `eda.simulate` (iverilog -g2012, then vvp -n): pass means the testbench prints
`Mismatches: 0 in N samples`. Icarus is looked up in $RTLBENCH_EDA_BIN, then on PATH.
"""

import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from rtlbench.validate.proc import run as _run

MISMATCH_RE = re.compile(r"Mismatches:\s*(\d+)\s+in\s+(\d+)\s+samples")


def tool(name: str) -> str:
    if d := os.environ.get("RTLBENCH_EDA_BIN"):
        return str(Path(d) / name)
    if path := shutil.which(name):
        return path
    raise RuntimeError(f"'{name}' not found: put Icarus Verilog on PATH or set RTLBENCH_EDA_BIN")


@dataclass
class SimResult:
    status: str  # pass | fail | compile_error | sim_timeout | unknown
    mismatches: int | None = None
    samples: int | None = None
    log: list[str] = field(default_factory=list)  # "$ cmd -> exit N" + output, per command


def simulate(test: Path, ref: Path, sources: list[Path], cwd: Path, timeout: float = 60) -> SimResult:
    """Run in `cwd`; sources are passed as given (relative to `cwd` or absolute)."""
    cmd = [tool("iverilog"), "-g2012", "-o", "sim.vvp", str(test), str(ref), *map(str, sources)]
    rc, out = _run(cmd, cwd, timeout)
    res = SimResult("compile_error", log=[f"$ {' '.join(cmd)}  -> exit {rc}\n{out}"])
    if rc == 0:
        cmd = [tool("vvp"), "-n", "sim.vvp"]
        rc, out = _run(cmd, cwd, timeout)
        res.log.append(f"$ {' '.join(cmd)}  -> exit {rc}\n{out}")
        m = MISMATCH_RE.search(out)
        if rc is None or "TIMEOUT" in out:
            res.status = "sim_timeout"
        elif m:
            res.mismatches, res.samples = int(m[1]), int(m[2])
            res.status = "pass" if res.mismatches == 0 else "fail"
        else:
            res.status = "unknown"
    (cwd / "sim.vvp").unlink(missing_ok=True)
    (cwd / "wave.vcd").unlink(missing_ok=True)
    return res



def simulate_rtllm(test: Path, sources: list[Path], cwd: Path, files: list[str], flags: list[str],
                   timeout: float = 60) -> SimResult:
    """RTLLM: compile `timescale 1ns/1ns + testbench + design (as RTLLM's VCS makefiles do), run, pass when the
    testbench prints "Your Design Passed". Data files the testbench reads are copied into `cwd` and removed after."""
    from rtlbench.datasets.rtllm import FAILURES_RE, PASS_RE
    copied = []
    for f in files:
        dst = cwd / Path(f).name
        if not dst.exists():
            shutil.copy(f, dst)
            copied.append(dst)
    (cwd / "timescale.v").write_text("`timescale 1ns/1ns\n")
    cmd = [tool("iverilog"), *flags, "-o", "sim.vvp", "timescale.v", str(test), *map(str, sources)]
    rc, out = _run(cmd, cwd, timeout)
    res = SimResult("compile_error", log=[f"$ {' '.join(cmd)}  -> exit {rc}\n{out}"])
    if rc == 0:
        cmd = [tool("vvp"), "-n", "sim.vvp"]
        rc, out = _run(cmd, cwd, timeout)
        res.log.append(f"$ {' '.join(cmd)}  -> exit {rc}\n{out}")
        m = FAILURES_RE.search(out)
        if m:
            res.mismatches, res.samples = int(m[1]), (int(m[2]) if m[2] else None)
        if PASS_RE.search(out):
            res.status = "pass"
        elif rc is None:
            res.status = "sim_timeout"
        else:
            res.status = "fail"
    for f in [*copied, cwd / "timescale.v", cwd / "sim.vvp"]:
        f.unlink(missing_ok=True)
    return res
