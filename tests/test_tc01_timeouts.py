"""TC-01 EDA timeout safety: 20 pathological designs (zero-delay loops, no $finish) are killed within the timeout,
leave no processes behind, and leave no temporary files except the logs."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from conftest import needs_icarus
from rtlbench.validate.sim import simulate

TIMEOUT = 5.0
MARGIN = 3.0

# A testbench that never calls $finish when the design misbehaves, plus a trivial "reference".
TB = """module tb;
  reg clk = 0; reg [7:0] a = 0; wire [7:0] y;
  TopModule dut(.clk(clk), .a(a), .y(y));
  always #1 clk = ~clk;
  initial begin #20; $display("Mismatches: 0 in 10 samples"); %s end
endmodule
"""
REF = "module RefModule(input clk, input [7:0] a, output [7:0] y); assign y = a; endmodule\n"

BODIES = [
    "reg [7:0] r; always r = ~r; assign y = r;",                                  # zero-delay always, no event
    "reg [7:0] r = 0; always @(*) r = r + 1; assign y = r;",                      # combinational self-trigger
    "reg x = 0; always x = ~x; assign y = {8{x}};",
    "reg [7:0] r = 0; initial forever r = r + 1; assign y = r;",                  # forever without delay
    "reg [7:0] r = 0; initial while (1) r = r ^ a; assign y = r;",
    "reg [7:0] r = 0; always begin r = r + 1; end assign y = r;",
    "reg [7:0] r = 0; initial begin : l forever begin r = ~r; end end assign y = r;",
    "reg [7:0] r = 0; integer i; initial for (i = 0; i >= 0; i = i + 0) r = r + 1; assign y = r;",
    "reg x = 0; reg z = 1; always @(x) z = ~z; always @(z) x = ~x; assign y = {8{x}};",  # ping-pong
    "reg [7:0] r = 0; always @(r) r = r + 1; assign y = r;",
    "reg [7:0] r = 0; initial repeat (1 << 30) repeat (1 << 30) r = r + 1; assign y = r;",
    "reg x = 0; always #0 x = ~x; assign y = {8{x}};",                            # #0 loop
    "reg [7:0] r = 0; always @(posedge clk or negedge clk) begin r = r + 1; #0; end assign y = r;"
    " initial forever #0 ;",
    "reg [7:0] r = 0; initial begin wait (0); end initial forever r = r + 1; assign y = r;",
    "wire w; assign #0 w = ~w; assign y = {8{w}}; reg q = 0; always q = ~q;",
    "reg [7:0] m [0:3]; integer k = 0; always begin m[k % 4] = k; k = k + 1; end assign y = m[0];",
    "reg [63:0] c = 0; initial while (c != 64'hFFFF_FFFF_FFFF_FFFF + 1) c = c + 1; assign y = c[7:0];",
    "reg x = 0; always @(posedge clk) x <= ~x; always @(*) begin : spin while (1) ; end assign y = {8{x}};",
    "reg [7:0] r = 0; task t; forever r = r + 1; endtask initial t; assign y = r;",
    "reg x = 0; always @(x or a) begin x = ~x; end assign y = {8{x}};",
]
FINISH = ["", "$finish;"]  # half the testbenches never finish even if the design is fine


def _procs_in(d: Path) -> list[int]:
    out = []
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if os.readlink(p / "cwd") == str(d):
                    out.append(int(p.name))
            except OSError:
                pass
    return out


def _one(i_body, tmp: Path):
    i, body = i_body
    d = tmp / f"d{i:02d}"
    d.mkdir()
    (d / "tb.sv").write_text(TB % FINISH[i % 2])
    (d / "ref.sv").write_text(REF)
    (d / "TopModule.sv").write_text(f"module TopModule(input clk, input [7:0] a, output [7:0] y);\n{body}\nendmodule\n")
    t0 = time.monotonic()
    res = simulate(Path("tb.sv"), Path("ref.sv"), [Path("TopModule.sv")], d, timeout=TIMEOUT)
    return i, d, res, time.monotonic() - t0


@needs_icarus
def test_pathological_designs_are_killed(tmp_path):
    assert len(BODIES) == 20
    with ThreadPoolExecutor(10) as pool:
        results = list(pool.map(lambda b: _one(b, tmp_path), enumerate(BODIES)))
    time.sleep(0.5)
    for i, d, res, dt in results:
        # compile + run each get TIMEOUT, so the worst case is 2 x TIMEOUT
        assert dt <= 2 * TIMEOUT + MARGIN, f"design {i} took {dt:.1f}s"
        assert res.status in ("sim_timeout", "compile_error", "pass", "fail", "unknown")
        assert not _procs_in(d), f"design {i} left processes behind"
        left = {f.name for f in d.iterdir()} - {"tb.sv", "ref.sv", "TopModule.sv"}
        assert not left, f"design {i} left files {left}"
    hung = [i for i, _, res, _ in results if res.status == "sim_timeout"]
    assert len(hung) >= 10, f"expected most designs to hang, got {hung}"
