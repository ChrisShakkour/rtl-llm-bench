"""RTLLM loader and harness: every included reference, given as a model reply (module renamed to the name the
testbench instantiates), passes the normal scoring path (simulation, Yosys check, port gate); an empty stub with
the right ports fails."""

import json
import re
from concurrent.futures import ThreadPoolExecutor

import pytest

from conftest import needs_icarus, needs_yosys
from rtlbench.datasets import load_dataset
from rtlbench.datasets.rtllm import default_dir
from rtlbench.validate import validate_sample

pytestmark = pytest.mark.skipif(not default_dir().exists(), reason="RTLLM checkout not found (../RTLLM or $RTLLM_DIR)")


def _as_reply(p):
    code = p.ref.read_text()
    code = re.sub(rf"(^\s*module\s+){re.escape(p.extra['ref_top'])}\b", rf"\g<1>{p.top}", code, count=1,
                  flags=re.MULTILINE)
    return f"```verilog\n{code}\n```\n"


def _score(p, reply, tmp_path):
    d = tmp_path / p.id / "s0"
    d.mkdir(parents=True)
    (d / "response.txt").write_text(reply)
    return validate_sample(d, p, timeout=60)


@needs_icarus
@needs_yosys
def test_references_pass(tmp_path):
    probs = load_dataset("rtllm")
    assert len(probs) == sum(not p.extra["unsupported"] for p in load_dataset("rtllm", include_unsupported=True)) >= 45
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda p: (p.id, _score(p, _as_reply(p), tmp_path)), probs))
    bad = [(i, r["status"], r.get("detail")) for i, r in res if r["status"] != "pass"]
    assert not bad, bad
    gate = [(i, r["port_gate"]) for i, r in res if not r["port_gate"]["ok"]]
    assert not gate, gate
    for p in probs:  # copied data files and simulator outputs are cleaned up
        left = {f.name for f in (tmp_path / p.id / "s0").iterdir()}
        assert not left & {"timescale.v", "sim.vvp", *(f.split("/")[-1] for f in p.extra["files"])}, (p.id, left)


@needs_icarus
@needs_yosys
def test_stub_fails(tmp_path):
    p = next(x for x in load_dataset("rtllm") if x.id == "adder_8bit")
    stub = "```verilog\nmodule adder_8bit(input [7:0] a, input [7:0] b, input cin, output [7:0] sum, output cout);\nendmodule\n```"
    r = _score(p, stub, tmp_path)
    assert r["status"] == "fail" and not r["port_gate"]["ok"] and r["reward"]["R"] == 0.0
