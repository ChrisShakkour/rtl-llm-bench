"""One failure category per sample, from its validation status and the first Icarus error on the design.

  pass
  unfinished       no usable code: no `endmodule` in the reply (cut off at the token limit, or no module at all)
  syntax           parse errors, split by the offending line into
                     block structure: `end` without `begin`, statements without begin/end, a bare `x = y;`
                     bad literal:     `8b'0011`, `3b000`, `24'd {..}`
                     non-Verilog:     enum, C-style `for (int i...; i++) {`, `always (a, b)`, `case (x, y)`, ...
                     other syntax
  wire_in_always   a net assigned inside an always block ("not a valid l-value")
  redeclared       a name declared twice
  other_semantic   any other elaboration error
  sim_timeout      compiled but the simulation did not finish
  logic            compiled and simulated, but outputs mismatch the reference
"""

import re

CATEGORIES = ["pass", "logic", "syntax", "wire_in_always", "redeclared", "other_semantic", "unfinished",
              "sim_timeout"]

SYNTAX = ("syntax error", "Invalid module item", "Malformed statement", "Incomprehensible case expression",
          "Syntax error in", "Malformed conditional expression", "Invalid module instantiation", "Malformed event")
ERR_RE = re.compile(r"^(\S+?):(\d+): (.*)$", re.MULTILINE)
LITERAL_RE = re.compile(r"\d+[bdh]'|\b\d+[bh][01xzXZ_]+\b|\d+'[bdh]\s*\{")
NONVERILOG_RE = re.compile(r"\benum\b|\bfor\s*\(\s*int\b|\+\+|\)\s*\{\s*$|^always\s*\(|^always\s*@\s*pos|"
                           r"^always\s*@\s*neg|\bcase\s*\([^)]*,|^state\s+\w+;")
ASSIGN_RE = re.compile(r"^(?:[\w'.]+\s*:\s*)?[\w\[\]:{}, ]+\s*<?=\s*[^=]")


def syntax_kind(line: str) -> str:
    if LITERAL_RE.search(line):
        return "bad literal"
    if NONVERILOG_RE.search(line):
        return "non-Verilog construct"
    if line.startswith("end") or ASSIGN_RE.match(line):
        return "block structure"
    return "other syntax"


def first_error(log: str, code: str, design_file: str) -> tuple[str, str]:
    """(message, offending source line) of the first error reported in the design file."""
    for f, line, msg in ERR_RE.findall(log):
        if f.endswith(design_file) and ("error" in msg.lower() or msg.startswith("sorry")):
            src = code.splitlines()
            n = int(line)
            return msg.strip(), src[n - 1].strip() if 0 < n <= len(src) else ""
    return (log.strip().splitlines() or [""])[-1], ""


def classify(status: str, log: str = "", code: str = "", design_file: str = "TopModule.sv",
             mismatches=None, samples=None) -> tuple[str, str | None]:
    """(category, detail)."""
    if status == "pass":
        return "pass", None
    if status == "no_code":
        return "unfinished", None
    if status == "fail":
        return "logic", f"{mismatches} mismatches in {samples} samples"
    if status == "sim_timeout":
        return "sim_timeout", None
    if status == "compile_error":
        msg, line = first_error(log, code, design_file)
        detail = f"{msg}  |  {line}" if line else msg
        if any(s in msg for s in SYNTAX):
            return "syntax", f"[{syntax_kind(line)}] {detail}"
        if "not a valid l-value" in msg:
            return "wire_in_always", detail
        if "already been declared" in msg:
            return "redeclared", detail
        return "other_semantic", detail
    return "other_semantic", status
