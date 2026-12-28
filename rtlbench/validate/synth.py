"""Synthesizability, latch and port-signature checks with Yosys (DiffuRTL v2 `check.ys` + port gate).

check():  read_verilog -sv; hierarchy -check -top <top>; proc; (count latch cells); opt; check; stat; write_json.
  Same verdict as the plan's check.ys, which asserts `select -assert-none t:$dlatch t:$adlatch t:$dlatchsr` and
  `check -assert`, but nothing aborts early, so a sample reports all of its latches and problems at once. The top
  module is named explicitly instead of `-auto-top`. The always_comb attribute is removed before `proc`: Yosys
  otherwise aborts on a latch in an always_comb block, which would hide the netlist (and the port gate) instead of
  reporting the latch like any other.

  synth_ok  = Yosys parses and elaborates the design, no latch cells, and `check` reports 0 problems.

port_gate(): the design's top module must have exactly the reference's ports (names, directions, widths), and
  every output bit must be driven (by a cell, an input, or a constant). An empty stub with the right header fails.
  For a design Yosys cannot synthesize, the ports come from an interface-only read (-lib) and undriven outputs are
  not judged (the design still has synth_ok = False).

Yosys is looked up in $RTLBENCH_YOSYS (path to the binary), then on PATH; available() says whether it exists.
"""

import json
import os
import re
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

from rtlbench.validate.proc import run

LATCH_RE = re.compile(r"Latch inferred for signal `\\?[^.']*\.\\?([^']+)'")
LATCH_LINE_RE = re.compile(r"Latch inferred for signal `\\?[^.']*\.\\?([^']+)' from (?:\w+ )?process `[^$']*\$[^:']*:(\d+)")
CHECK_SECTION_RE = re.compile(r"Executing CHECK pass.*?\n(.*?)Found and reported", re.DOTALL)
CHECK_RE = re.compile(r"Found and reported (\d+) problems")
CELLS_RE = re.compile(r"^\s+(\d+)\s+cells\s*$|Number of cells:\s+(\d+)", re.MULTILINE)
ERROR_RE = re.compile(r"^(?:ERROR|.*?: ERROR): (.*)$", re.MULTILINE)
LATCH_CELLS = "t:$dlatch t:$adlatch t:$dlatchsr"


def yosys() -> str | None:
    return os.environ.get("RTLBENCH_YOSYS") or shutil.which("yosys")


def available() -> bool:
    return yosys() is not None


def _script(files: list[str], top: str) -> str:
    reads = "\n".join(f'read_verilog -sv "{f}"' for f in files)  # quoted: paths may contain spaces
    return f"""{reads}
hierarchy -check -top {top}
attrmap -remove always_comb
proc
tee -o latch_count.txt select -count {LATCH_CELLS}
opt
check
stat
write_json net.json
"""


def check(sources: list[Path], top: str, cwd: Path, timeout: float = 30) -> dict:
    """Run the check script in `cwd` on `sources` (relative to cwd or absolute). Returns
    {synth_ok, status, latches, latch_cells, check_problems, cells, error, ports, undriven}; status is one of
    ok | latch | check | yosys_error | timeout. Writes synth.log in cwd and removes its other files."""
    (cwd / "check.ys").write_text(_script([str(s) for s in sources], top))
    rc, out = run([yosys(), "-q", "-l", "synth.log", "-s", "check.ys"], cwd, timeout)
    log = (cwd / "synth.log").read_text(errors="replace") if (cwd / "synth.log").exists() else out
    res = {"synth_ok": False, "status": "yosys_error", "latches": sorted(set(LATCH_RE.findall(log))),
           "latch_cells": None, "check_problems": None, "cells": None, "error": None, "ports": None,
           "undriven": None, "latch_lines": {sig: int(n) for sig, n in LATCH_LINE_RE.findall(log)},
           "check_messages": []}
    if rc is None:
        res["status"] = "timeout"
    elif rc != 0 or not (cwd / "net.json").exists():
        m = ERROR_RE.search(log) or ERROR_RE.search(out)
        res["error"] = (m[1] if m else (out.strip().splitlines() or ["yosys failed"])[-1])[:300]
        # Not synthesizable: read just the module interfaces (-lib) for the port gate (undriven
        # outputs cannot be judged without proc, so they stay unknown).
        reads = "; ".join(f'read_verilog -sv -lib "{f}"' for f in sources)  # interfaces only
        rc2, _ = run([yosys(), "-q", "-p", f"{reads}; hierarchy -top {top}; write_json net.json"], cwd, timeout)
        if rc2 == 0 and (cwd / "net.json").exists():
            mod = json.loads((cwd / "net.json").read_text())["modules"].get(top)
            if mod is not None:
                res["ports"] = _ports(mod)
    else:
        lc = (cwd / "latch_count.txt").read_text() if (cwd / "latch_count.txt").exists() else ""
        res["latch_cells"] = int(m[1]) if (m := re.search(r"(\d+) objects", lc)) else 0
        res["check_problems"] = int(m[1]) if (m := CHECK_RE.search(log)) else None
        if m := CHECK_SECTION_RE.search(log):  # one entry per "Warning: ..." block of the check pass
            res["check_messages"] = [b.strip()[:500] for b in re.split(r"\n(?=Warning: )", m[1])
                                     if b.strip().startswith("Warning:")]
        cells = [int(a or b) for a, b in CELLS_RE.findall(log)]
        res["cells"] = cells[-1] if cells else None
        mod = json.loads((cwd / "net.json").read_text())["modules"].get(top)
        if mod is not None:
            res["ports"], res["undriven"] = _ports(mod), _undriven(mod)
        res["status"] = ("latch" if res["latch_cells"] or res["latches"] else
                         "check" if res["check_problems"] else "ok")
        res["synth_ok"] = res["status"] == "ok"
    for f in ("check.ys", "latch_count.txt", "net.json"):
        (cwd / f).unlink(missing_ok=True)
    return res


def _ports(mod: dict) -> dict:
    return {name: [p["direction"], len(p["bits"])] for name, p in mod["ports"].items()}


def _undriven(mod: dict) -> list[str]:
    """Output ports with at least one bit that nothing drives."""
    driven = {b for p in mod["ports"].values() if p["direction"] == "input" for b in p["bits"]}
    for cell in mod["cells"].values():
        for port, bits in cell["connections"].items():
            if cell.get("port_directions", {}).get(port) == "output":
                driven.update(bits)
    return sorted(name for name, p in mod["ports"].items() if p["direction"] in ("output", "inout")
                  and any(not isinstance(b, str) and b not in driven for b in p["bits"]))


@lru_cache(maxsize=None)
def _ref_cached(path: str, mtime: float, top: str) -> tuple:
    with tempfile.TemporaryDirectory(prefix="rtlbench-ys-") as d:
        r = check([Path(path)], top, Path(d))
    if r["ports"] is None:
        raise RuntimeError(f"Yosys could not read the reference {path}: {r['error']}")
    return tuple(sorted((k, tuple(v)) for k, v in r["ports"].items())), tuple(r["undriven"] or ())


def ref_ports(ref: Path, top: str = "RefModule") -> dict:
    """Port signature of the reference module (cached per file), with the outputs the reference itself leaves
    undriven under the key "__undriven__" (e.g. RTLLM alu's carry/negative/overflow, which no test checks)."""
    ports, undriven = _ref_cached(str(ref), ref.stat().st_mtime, top)
    return {k: list(v) for k, v in ports} | {"__undriven__": list(undriven)}


def port_gate(design: dict, ref: dict) -> dict:
    """Compare a check() result's ports with the reference ports. {ok, missing, extra, mismatched, undriven}.
    An output must be driven unless the reference leaves it undriven too."""
    ref = dict(ref)
    allowed = set(ref.pop("__undriven__", []))
    ports = design.get("ports")
    if ports is None:  # the design did not elaborate: nothing to compare
        return {"ok": False, "missing": None, "extra": None, "mismatched": None, "undriven": None}
    missing = sorted(set(ref) - set(ports))
    extra = sorted(set(ports) - set(ref))
    mismatched = {k: {"design": ports[k], "ref": ref[k]} for k in sorted(set(ref) & set(ports)) if ports[k] != ref[k]}
    undriven = [u for u in design.get("undriven") or [] if u not in allowed]  # None (not synthesizable): not judged
    return {"ok": not (missing or extra or mismatched or undriven), "missing": missing, "extra": extra,
            "mismatched": mismatched, "undriven": undriven}
