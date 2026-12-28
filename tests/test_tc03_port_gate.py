"""TC-03 port signature gate: an empty stub, wrong widths, wrong/missing/extra ports and partially driven outputs
fail the gate; only the correct module earns syntax or synth reward."""

import pytest

from conftest import needs_yosys
from rtlbench.validate import synth
from rtlbench.validate.reward import reward, reward_terms

REF = """module RefModule(input clk, input reset, input [7:0] d, output [7:0] q, output zero);
  reg [7:0] r; always @(posedge clk) r <= reset ? 8'd0 : d;
  assign q = r; assign zero = 1'b0;
endmodule
"""
CANDIDATES = {
    "correct": ("module TopModule(input clk, input reset, input [7:0] d, output [7:0] q, output zero);\n"
                "  reg [7:0] r; always @(posedge clk) r <= reset ? 8'd0 : d;\n  assign q = r; assign zero = 0;\n"
                "endmodule", True),
    "empty_stub": ("module TopModule(input clk, input reset, input [7:0] d, output [7:0] q, output zero);\n"
                   "endmodule", False),
    "half_driven": ("module TopModule(input clk, input reset, input [7:0] d, output [7:0] q, output zero);\n"
                    "  assign q[3:0] = d[3:0]; assign zero = 0;\nendmodule", False),
    "wrong_width": ("module TopModule(input clk, input reset, input [3:0] d, output [3:0] q, output zero);\n"
                    "  reg [3:0] r; always @(posedge clk) r <= d; assign q = r; assign zero = 0;\nendmodule", False),
    "missing_port": ("module TopModule(input clk, input [7:0] d, output [7:0] q, output zero);\n"
                     "  reg [7:0] r; always @(posedge clk) r <= d; assign q = r; assign zero = 0;\nendmodule", False),
    "extra_port": ("module TopModule(input clk, input reset, input en, input [7:0] d, output [7:0] q,"
                   " output zero);\n  reg [7:0] r; always @(posedge clk) r <= d; assign q = r; assign zero = 0;\n"
                   "endmodule", False),
    "wrong_direction": ("module TopModule(input clk, input reset, input [7:0] d, input [7:0] q, output zero);\n"
                        "  assign zero = 0;\nendmodule", False),
    "renamed_port": ("module TopModule(input clk, input rst, input [7:0] d, output [7:0] q, output zero);\n"
                     "  reg [7:0] r; always @(posedge clk) r <= rst ? 8'd0 : d; assign q = r; assign zero = 0;\n"
                     "endmodule", False),
}


@pytest.fixture
def ref_ports(tmp_path):
    (tmp_path / "ref.sv").write_text(REF)
    return synth.ref_ports(tmp_path / "ref.sv")


@needs_yosys
@pytest.mark.parametrize("name", sorted(CANDIDATES))
def test_gate(tmp_path, ref_ports, name):
    src, expect = CANDIDATES[name]
    (tmp_path / "TopModule.sv").write_text(src + "\n")
    r = synth.check([tmp_path / "TopModule.sv"], "TopModule", tmp_path)
    g = synth.port_gate(r, ref_ports)
    assert g["ok"] is expect, g
    # Every candidate compiles; give it syntax and synth credit and a failing simulation: only the gate decides.
    t = reward_terms("fail", r["synth_ok"], g["ok"])
    if expect:
        assert t["R"] == pytest.approx(0.30)
    else:
        assert t["R"] == 0.0


def test_reward_formula():
    assert reward(True, True, True, True) == 1.0
    assert reward(True, True, False, True) == pytest.approx(0.85)
    assert reward(True, True, True, False) == pytest.approx(0.30)
    assert reward(True, False, True, True) == 0.0   # synth and func are gated on syntax
    assert reward(False, True, True, True) == 0.0   # everything is gated on the port signature
    assert reward_terms("no_code", None, None)["R"] == 0.0
