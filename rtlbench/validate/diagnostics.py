"""EDA diagnostics for repair: one list of (tool, kind, line, signals, message) from Icarus, Verilator and Yosys,
the seed signal set S, and a compact message of at most 128 tokens (DiffuRTL v2, TC-04).

Sources, in priority order (the first diagnostic is the one a repair round starts from):
  1. Icarus compile/elaboration errors (`file:line: error: ...`). A bare `syntax error` is reported on the line
     where the parser noticed; when Icarus also names a statement (`Syntax error in ...`) that line wins, and a bare
     one is moved up to the previous line when that line lacks a terminator (a missing `;` is noticed one line late).
  2. Verilator lint errors (`verilator --lint-only -Wall -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL`).
  3. Yosys: latches (signal and the line of its always block) and `check` problems (logic loops, drivers).
  4. Verilator lint warnings (WIDTH*, BLKSEQ, CASEINCOMPLETE, ...).

Seed signals of a diagnostic: names the message quotes, else the identifiers on the flagged line that are declared
in the design (ports, nets, variables).
"""

import os
import re
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path

from rtlbench.validate.proc import run

VERILATOR_FLAGS = ["--lint-only", "-Wall", "-Wno-DECLFILENAME", "-Wno-UNUSEDSIGNAL"]

KEYWORDS = set("""always always_comb always_ff always_latch and assign automatic begin bit buf byte case casex casez
cmos default defparam disable do else end endcase endfunction endgenerate endmodule endtask enum for force forever
fork function generate genvar if initial inout input int integer join localparam logic longint module nand negedge
nmos nor not or output parameter posedge reg repeat return shortint signed supply0 supply1 task tri unique unsigned
void wait wand while wire wor xnor xor typedef struct packed""".split())

IDENT_RE = re.compile(r"(?<![\w$'`])[A-Za-z_]\w*")
DECL_RE = re.compile(r"\b(?:input|output|inout|wire|reg|logic|bit|integer|int|genvar|parameter|localparam)\b"
                     r"([^;()]*?)(?=[;)]|\b(?:input|output|inout)\b|$)", re.MULTILINE)
QUOTED_RE = re.compile(r"`([A-Za-z_][\w.\\]*)'|'([A-Za-z_]\w*)'|\b([A-Za-z_]\w*) is not a valid l-value|"
                       r"''([A-Za-z_]\w*)''")
IVL_RE = re.compile(r"^(\S+?):(\d+): (.*)$", re.MULTILINE)
VL_RE = re.compile(r"^%(Error|Warning)(?:-(\w+))?: (\S+?):(\d+):(\d+): (.*)$", re.MULTILINE)
TERMINATED_RE = re.compile(r"(;|\bbegin|\bend\w*|\)|:|,|\*/)\s*(//.*)?$")


@dataclass
class Diagnostic:
    tool: str       # iverilog | verilator | yosys
    severity: str   # error | warning
    kind: str       # syntax, unbound, lvalue, redeclared, latch, loop, widthtrunc, blkseq, ...
    line: int | None
    message: str
    signals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def declared(code: str) -> set[str]:
    """Names declared in the design: ports, nets, variables, parameters."""
    names = set()
    for m in DECL_RE.finditer(re.sub(r"//.*|/\*.*?\*/", "", code, flags=re.DOTALL)):
        body = re.sub(r"\[[^\]]*\]|=[^,]*", " ", m[1])  # drop ranges and initializers
        names.update(n for n in IDENT_RE.findall(body) if n not in KEYWORDS)
    return names


def _line_signals(code: str, line: int | None, decl: set[str]) -> list[str]:
    lines = code.splitlines()
    if not line or not 0 < line <= len(lines):
        return []
    text = re.sub(r"//.*", "", lines[line - 1])
    out = []
    for n in IDENT_RE.findall(text):
        if n in decl and n not in out:
            out.append(n)
    return out


def _quoted(msg: str) -> list[str]:
    out = []
    for groups in QUOTED_RE.findall(msg):
        for g in groups:
            if g:
                n = g.split(".")[-1].lstrip("\\")
                if n and n not in KEYWORDS and n not in out:
                    out.append(n)
    return out


def _signals(msg: str, code: str, line: int | None, decl: set[str], prefer_quoted: bool = True) -> list[str]:
    q = [n for n in _quoted(msg) if n not in ("TopModule", "RefModule")]
    on_line = _line_signals(code, line, decl)
    if prefer_quoted and q:
        return q
    return on_line or q


def parse_iverilog(log: str, code: str, design_file: str) -> list[Diagnostic]:
    decl = declared(code)
    lines = code.splitlines()
    raw = [(int(n), msg.strip()) for f, n, msg in IVL_RE.findall(log) if f.endswith(design_file)]
    raw = [(n, m) for n, m in raw if not m.startswith(":") and m != "I give up."]  # drop "declared here" notes
    specific = {n for n, m in raw if m.lower().startswith("error:") and "syntax error" in m.lower()}
    out = []
    for n, msg in raw:
        low = msg.lower()
        if low == "syntax error":
            if any(abs(n - s) <= 1 for s in specific):
                continue  # the specific message names the statement
            p = n - 1  # previous line with code (a missing ';' is noticed on the next line that has code)
            while p >= 1 and p <= len(lines) and not re.sub(r"//.*", "", lines[p - 1]).strip():
                p -= 1
            if p >= 1 and p <= len(lines) and not TERMINATED_RE.search(re.sub(r"//.*", "", lines[p - 1]).rstrip()):
                n = p
            kind = "syntax"
        elif "unable to bind" in low:
            kind = "unbound"
        elif "not a valid l-value" in low:
            kind = "lvalue"
        elif "already been declared" in low:
            kind = "redeclared"
        elif "syntax error" in low or "malformed" in low or "invalid module item" in low:
            kind = "syntax"
        elif "error" in low or low.startswith("sorry"):
            kind = "elaboration"
        else:
            continue  # warnings from Icarus are left to Verilator
        msg = re.sub(r"^error:\s*", "", msg, flags=re.IGNORECASE)
        out.append(Diagnostic("iverilog", "error", kind, n, msg, _signals(msg, code, n, decl)))
    return out


def lint(design: Path, cwd: Path, timeout: float = 30) -> str:
    """Verilator lint output (empty if Verilator is not installed)."""
    verilator = os.environ.get("RTLBENCH_VERILATOR") or shutil.which("verilator")
    if verilator is None:
        return ""
    rc, out = run([verilator, *VERILATOR_FLAGS, str(design)], cwd, timeout)
    return out


def parse_verilator(out: str, code: str, design_file: str) -> list[Diagnostic]:
    decl = declared(code)
    res = []
    for sev, code_, f, n, col, msg in VL_RE.findall(out):
        if not f.endswith(design_file):
            continue
        n = int(n)
        kind = (code_ or "error").lower()
        sigs = _case_targets(code, n, decl) if kind in ("caseincomplete", "casex", "caseoverlap") else []
        res.append(Diagnostic("verilator", sev.lower(), kind, n, msg.strip(), sigs or _signals(msg, code, n, decl)))
    return res


def _case_targets(code: str, line: int, decl: set[str]) -> list[str]:
    """Signals assigned inside the case statement that starts on `line` (the outputs it fails to cover)."""
    lines = code.splitlines()
    out, depth = [], 0
    for j in range(line - 1, len(lines)):
        text = re.sub(r"//.*", "", lines[j])
        depth += len(re.findall(r"\bcase[xz]?\b", text)) - len(re.findall(r"\bendcase\b", text))
        for n in re.findall(r"(\w+)\s*(?:\[[^\]]*\])?\s*<?=(?!=)", text):
            if n in decl and n not in out:
                out.append(n)
        if depth <= 0 and j > line - 1 or depth <= 0 and "endcase" in text:
            break
    return out


def parse_yosys(synth: dict | None, code: str) -> list[Diagnostic]:
    if not synth:
        return []
    decl = declared(code)
    res = []
    for sig in synth.get("latches") or []:
        n = (synth.get("latch_lines") or {}).get(sig)
        res.append(Diagnostic("yosys", "error", "latch", n, f"latch inferred for signal '{sig}'", [sig]))
    for msg in synth.get("check_messages") or []:
        first = msg.splitlines()[0]
        wires = re.findall(r"wire \\(\w+) source: \S+?:(\d+)", msg)
        if "logic loop" in first:
            sigs, n = [w for w, _ in wires], (int(wires[0][1]) if wires else None)
            res.append(Diagnostic("yosys", "error", "loop", n, "combinational loop through " + ", ".join(sigs), sigs))
        else:
            sigs = _quoted(first) or [w for w, _ in wires]
            n = int(wires[0][1]) if wires else None
            res.append(Diagnostic("yosys", "error", "check", n, first.removeprefix("Warning: ")[:200], sigs))
    if synth.get("status") == "yosys_error" and synth.get("error"):
        res.append(Diagnostic("yosys", "error", "yosys_error", None, synth["error"][:200],
                              [n for n in _quoted(synth["error"]) if n in decl]))
    return res


def diagnose(code: str, design_file: str, sim_log: str = "", lint_out: str = "",
             synth: dict | None = None) -> list[Diagnostic]:
    """All diagnostics for a design, in repair priority order."""
    vl = parse_verilator(lint_out, code, design_file)
    return (parse_iverilog(sim_log, code, design_file) + [d for d in vl if d.severity == "error"]
            + parse_yosys(synth, code) + [d for d in vl if d.severity == "warning"])


def seed_signals(diags: list[Diagnostic], first_only: bool = True) -> list[str]:
    out = []
    for d in diags[:1] if first_only else diags:
        out += [s for s in d.signals if s not in out]
    return out


def _approx_tokens(s: str) -> int:
    """Upper-bound-ish token count without a tokenizer: every symbol, digit and 4-letter chunk counts as one."""
    return sum(max(1, -(-len(w) // 4)) if w[0].isalpha() or w[0] == "_" else len(w)
               for w in re.findall(r"[A-Za-z_]+|\d+|[^\sA-Za-z_\d]", s))


def compact(diags: list[Diagnostic], code: str, max_tokens: int = 128, count=None, max_items: int = 3) -> str:
    """The first few diagnostics as `[tool kind] line N: message | signals: ...` plus the flagged source line,
    cut to fit `max_tokens` (count = a token counting function, default an approximation)."""
    count = count or _approx_tokens
    lines = code.splitlines()
    parts = []
    for d in diags[:max_items]:
        head = f"[{d.tool} {d.kind}] " + (f"line {d.line}: " if d.line else "") + d.message.splitlines()[0]
        if d.signals:
            head += " | signals: " + ", ".join(d.signals[:4])
        if d.line and 0 < d.line <= len(lines):
            head += f"\n  {d.line}| {lines[d.line - 1].strip()[:120]}"
        cand = "\n".join(parts + [head])
        if count(cand) <= max_tokens:
            parts.append(head)
            continue
        if not parts:  # even the first one is too long: cut it word by word
            words = head.split(" ")
            while words and count(" ".join(words)) > max_tokens:
                words.pop()
            parts.append(" ".join(words))
        break
    return "\n".join(parts)


def diagnose_design(code: str, cwd: Path, top: str = "TopModule", timeout: float = 30) -> list[Diagnostic]:
    """Run Icarus (design only, no testbench), Verilator lint and the Yosys check on `code` in `cwd` and return
    its diagnostics. Benchmark testbenches are never used, as in the repair setting with EDA-only feedback."""
    from rtlbench.validate import synth
    from rtlbench.validate.sim import tool
    design = f"{top}.sv"
    (cwd / design).write_text(code)
    rc, sim_log = run([tool("iverilog"), "-g2012", "-s", top, "-o", "design.vvp", design], cwd, timeout)
    (cwd / "design.vvp").unlink(missing_ok=True)
    s = synth.check([Path(design)], top, cwd, timeout) if synth.available() else None
    return diagnose(code, design, sim_log, lint(Path(design), cwd, timeout), s)
