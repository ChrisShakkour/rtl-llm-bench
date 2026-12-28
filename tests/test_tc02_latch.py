"""TC-02 latch detection: 10 designs with incomplete if/case in combinational blocks fail the Yosys check,
10 clean designs pass."""

import pytest

from conftest import needs_yosys
from rtlbench.validate import synth

HDR = "module TopModule(input clk, input en, input [1:0] s, input [3:0] a, input [3:0] b, output reg [3:0] q);\n"

LATCH = {
    "if_no_else": "always @(*) if (en) q = a;",
    "always_comb_if": "always_comb if (en) q = a;",
    "case_no_default": "always @(*) case (s) 2'd0: q = a; 2'd1: q = b; 2'd2: q = a & b; endcase",
    "always_comb_case": "always_comb case (s) 2'd0: q = a; 2'd1: q = b; endcase",
    "nested_if": "always @(*) if (en) begin if (s[0]) q = a; else q = b; end",
    "partial_bits": "always @(*) begin q[1:0] = a[1:0]; if (en) q[3:2] = b[3:2]; end",
    "else_if_chain": "always @(*) if (s == 2'd0) q = a; else if (s == 2'd1) q = b;",
    "case_branch_misses": "always @(*) case (s) 2'd0: q = a; 2'd1: ; default: q = b; endcase",
    "star_list_if": "always @(en or a) if (en) q = a;",
    "fsm_style": "reg [2:0] st, nx; always @(posedge clk) st <= nx;\n"
                 "always_comb case (st) 3'd0: nx = 3'd1; 3'd1: nx = 3'd2; 3'd2: nx = 3'd0; endcase\n"
                 "always @(*) q = {1'b0, nx};",
}
CLEAN = {
    "if_else": "always @(*) if (en) q = a; else q = b;",
    "default_first": "always @(*) begin q = 4'd0; if (en) q = a; end",
    "case_default": "always @(*) case (s) 2'd0: q = a; 2'd1: q = b; default: q = a ^ b; endcase",
    "full_case": "always_comb case (s) 2'd0: q = a; 2'd1: q = b; 2'd2: q = a & b; 2'd3: q = a | b; endcase",
    "flop_enable": "always @(posedge clk) if (en) q <= a;",            # enable flop, not a latch
    "flop_case": "always @(posedge clk) case (s) 2'd0: q <= a; 2'd1: q <= b; endcase",
    "ternary": "always @(*) q = en ? a : b;",
    "assign_style": "wire [3:0] w = en ? a : b; always @(*) q = w;",
    "fsm_default": "reg [2:0] st, nx; always @(posedge clk) st <= nx;\n"
                   "always_comb begin nx = st; case (st) 3'd0: nx = 3'd1; 3'd1: nx = 3'd2; default: nx = 3'd0;"
                   " endcase end\nalways @(*) q = {1'b0, nx};",
    "for_loop": "integer i; always @(*) for (i = 0; i < 4; i = i + 1) q[i] = a[i] ^ b[i];",
}


def _check(tmp_path, body):
    (tmp_path / "TopModule.sv").write_text(HDR + body + "\nendmodule\n")
    return synth.check([tmp_path / "TopModule.sv"], "TopModule", tmp_path)


@needs_yosys
@pytest.mark.parametrize("name", sorted(LATCH))
def test_latch_designs_fail(tmp_path, name):
    r = _check(tmp_path, LATCH[name])
    assert r["status"] == "latch" and not r["synth_ok"], r


@needs_yosys
@pytest.mark.parametrize("name", sorted(CLEAN))
def test_clean_designs_pass(tmp_path, name):
    r = _check(tmp_path, CLEAN[name])
    assert r["synth_ok"] and r["status"] == "ok", r


def test_counts():
    assert len(LATCH) == 10 and len(CLEAN) == 10
