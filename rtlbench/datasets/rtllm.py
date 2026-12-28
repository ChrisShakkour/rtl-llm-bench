"""RTLLM (v2.0 / v2.1, 50 designs; github.com/hkust-zhiyao/RTLLM), used read only in place.

Path: `path` in the experiment config, else $RTLLM_DIR, else ../RTLLM next to this repo. The checked-out commit
decides the version (v2.1 = main since 2026-08 fixes several v2.0 descriptions and testbenches; v2.0 = 9d5f61a);
runs record the commit as `dataset_commit`.

Each design folder has design_description.txt (the prompt: task, module name, ports), testbench.v, the reference
verified_<name>.v and sometimes data files the testbench reads (copied next to the simulation). The module the
testbench instantiates is the one named in the description ("Module name:"), not always the folder or file name.

Simulation follows RTLLM's makefiles (VCS with -timescale=1ns/1ns) on Icarus 12: a `timescale 1ns/1ns header file
comes first, and a design passes when the testbench prints "Your Design Passed". The official script counts any
"pass" in the output; this is stricter and agrees on all 46 included references.

Excluded by default (include_unsupported: true keeps them): designs whose description names a module the
testbench does not instantiate (v2.0: freq_divbyeven; v2.1: none), and, because Icarus 12 cannot run them faithfully:
"""

import os
import re
from pathlib import Path

from rtlbench.datasets import Problem

ROOT = Path(__file__).resolve().parents[2]

# Order of RTLLM's own auto_run.py (the index seeds sampling).
DESIGNS = ["adder_8bit", "adder_16bit", "adder_32bit", "adder_pipe_64bit", "adder_bcd", "sub_64bit", "multi_8bit",
           "multi_16bit", "multi_booth_8bit", "multi_pipe_4bit", "multi_pipe_8bit", "div_16bit", "radix2_div",
           "comparator_3bit", "comparator_4bit", "accu", "fixed_point_adder", "fixed_point_substractor", "float_multi",
           "asyn_fifo", "LIFObuffer", "right_shifter", "LFSR", "barrel_shifter", "fsm", "sequence_detector",
           "counter_12", "JC_counter", "ring_counter", "up_down_counter", "signal_generator", "square_wave",
           "clkgenerator", "instr_reg", "ROM", "RAM", "alu", "pe", "freq_div", "freq_divbyeven", "freq_divbyodd",
           "freq_divbyfrac", "calendar", "traffic_light", "width_8to16", "synchronizer", "edge_detect",
           "pulse_detect", "parallel2serial", "serial2parallel"]

UNSUPPORTED = {
    "radix2_div": "the reference fails its own testbench under Icarus 12 (3/8 checks)",
    "clkgenerator": "testbench samples clk at the same time step the design toggles it (a race); the reference "
                    "fails all 20 checks under Icarus 12",
    "ring_counter": "testbench assigns a whole array, which Icarus 12 does not support",
    "asyn_fifo": "testbench uses `break`, which Icarus 12 does not support",
}
# Per-design Icarus language flag (default -g2012).
IVERILOG_FLAGS = {"freq_divbyeven": ["-g2005-sv"]}  # its testbench names an instance `checker`, a 1800-2009 keyword

__doc__ += "".join(f"  {k}: {v}\n" for k, v in UNSUPPORTED.items())

PASS_RE = re.compile(r"your\s+design\s+passed", re.IGNORECASE)
FAILURES_RE = re.compile(r"with\s+(\d+)\s*(?:/\s*(\d+))?\s*failures", re.IGNORECASE)


def _top_mismatch(top: str, testbench: str) -> str | None:
    """A version's description can name a module its testbench never instantiates (v2.0 freq_divbyeven asks for
    freq_diveven); a design that follows the prompt then cannot compile, so such a design is unsupported."""
    if re.search(rf"^\s*{re.escape(top)}\s+(#|\w)", testbench, re.MULTILINE):
        return None
    inst = re.search(r"^\s*(\w+)\s+(?:#\s*\(.*?\)\s*)?\w+\s*\(", testbench, re.MULTILINE | re.DOTALL)
    return f"the description names module {top} but the testbench instantiates {inst[1] if inst else 'another'}"


def default_dir() -> Path:
    return Path(os.environ.get("RTLLM_DIR", ROOT.parent / "RTLLM"))


def load(path: str | None = None, include_unsupported: bool = False) -> list[Problem]:
    base = Path(path) if path else default_dir()
    dirs = {d.parent.name: d.parent for d in base.glob("*/**/design_description.txt")
            if not d.relative_to(base).parts[0].startswith("_")}
    missing = [n for n in DESIGNS if n not in dirs]
    if not dirs or missing:
        raise FileNotFoundError(f"RTLLM designs missing in {base}: {missing[:5] or 'all'}")
    probs = []
    for name in DESIGNS:
        d = dirs[name]
        spec = (d / "design_description.txt").read_text()
        top = re.search(r"Module name:\s*\n?\s*(\w+)", spec)[1]
        unsupported = UNSUPPORTED.get(name) or _top_mismatch(top, (d / "testbench.v").read_text())
        if unsupported and not include_unsupported:
            continue
        ref = next(d.glob("verified_*.v"))
        ref_top = re.search(r"^\s*module\s+(\w+)", ref.read_text(), re.MULTILINE)[1]
        files = sorted(f for f in d.iterdir() if f.name not in ("design_description.txt", "makefile", "testbench.v")
                       and not f.name.startswith("verified_"))
        probs.append(Problem(name, spec, top, d / "testbench.v", ref, extra={
            "harness": "rtllm", "category": d.relative_to(base).parts[0], "ref_top": ref_top,
            "files": [str(f) for f in files], "iverilog_flags": IVERILOG_FLAGS.get(name, ["-g2012"]),
            "unsupported": unsupported}))
    return probs
