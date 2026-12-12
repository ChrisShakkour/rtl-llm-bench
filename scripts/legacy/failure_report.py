"""Classify why each problem of a scored run failed (run after scripts/score.py; any env, stdlib only).

    python scripts/failure_report.py runs/<run> [--examples 2]

Categories (one per problem, from validation.json and the first Icarus error in validation.log):
  pass
  unfinished       no usable code: the reply hit max-new-tokens before `endmodule` (or had no module at all)
  syntax           parse errors (iverilog "syntax error", "Invalid module item", "Malformed statement", ...),
                   split by the offending line into
                     block structure: `end` without `begin`, several statements without begin/end, or a bare
                                      `x = y;` at module level (missing `assign` / always)
                     bad literal:     `8b'0011`, `3b000`, `24'd {..}`
                     non-Verilog:     enum, C-style `for (int i...; i++) {`, `always (a, b)`, `always @posedge x`,
                                      `case (x, y)`, ...
                     other syntax
  wire_in_always   an output/net declared as a wire but assigned inside an always block ("not a valid l-value")
  redeclared       a name declared twice ("has already been declared")
  other_semantic   any other elaboration error (missing instance name, array/part-select misuse, widths, ...)
  sim_timeout      compiled but the simulation did not finish
  logic            compiled and simulated, but outputs mismatch the reference
Writes <run>/failures.json and prints a table.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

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


ORDER = ["pass", "unfinished", "syntax", "wire_in_always", "redeclared", "other_semantic", "sim_timeout", "logic"]


def first_error(d: Path):
    """(message, offending source line) of the first error reported in the design file."""
    log = (d / "validation.log").read_text() if (d / "validation.log").exists() else ""
    for f, line, msg in ERR_RE.findall(log):
        if f.endswith("TopModule.sv") and ("error" in msg.lower() or msg.startswith("sorry")):
            src = (d / "TopModule.sv").read_text().splitlines()
            n = int(line)
            return msg.strip(), src[n - 1].strip() if 0 < n <= len(src) else ""
    return (log.strip().splitlines() or [""])[-1], ""


def classify(d: Path):
    v = json.loads((d / "validation.json").read_text())
    st = v["status"]
    if st == "pass":
        return "pass", None
    if st == "no_code":
        return "unfinished", None
    if st == "fail":
        return "logic", f"{v.get('mismatches')} mismatches in {v.get('samples')} samples"
    if st == "sim_timeout":
        return "sim_timeout", None
    if st == "compile_error":
        msg, line = first_error(d)
        detail = f"{msg}  |  {line}" if line else msg
        if any(s in msg for s in SYNTAX):
            return "syntax", f"[{syntax_kind(line)}] {detail}"
        if "not a valid l-value" in msg:
            return "wire_in_always", detail
        if "already been declared" in msg:
            return "redeclared", detail
        return "other_semantic", detail
    return "other_semantic", st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--examples", type=int, default=2)
    args = ap.parse_args()

    rows = {}
    for d in sorted(p for p in args.run_dir.iterdir() if (p / "validation.json").exists()):
        cat, detail = classify(d)
        trunc = json.loads((d / "validation.json").read_text()).get("truncated")
        rows[d.name] = {"category": cat, "truncated": trunc, "detail": detail}
    (args.run_dir / "failures.json").write_text(json.dumps(rows, indent=2))

    n = len(rows)
    counts = Counter(r["category"] for r in rows.values())
    trunc = Counter(r["category"] for r in rows.values() if r["truncated"])
    examples = defaultdict(list)
    for name, r in rows.items():
        if r["detail"] and len(examples[r["category"]]) < args.examples:
            examples[r["category"]].append(f"{name}: {r['detail']}")
    print(f"{args.run_dir.name}: {n} problems\n")
    print(f"| Category | Problems | % | of which hit the token limit |\n|---|---|---|---|")
    for c in ORDER:
        if counts[c]:
            print(f"| {c} | {counts[c]} | {100 * counts[c] / n:.1f}% | {trunc[c]} |")
    kinds = Counter(r["detail"].split("]")[0].strip("[") for r in rows.values() if r["category"] == "syntax")
    if kinds:
        print("\nsyntax breakdown: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()))
    print()
    for c in ORDER:
        for e in examples[c]:
            print(f"  [{c}] {e}")


if __name__ == "__main__":
    main()
