"""TC-04 diagnostic parser: 50 designs with injected errors of known line and signal (made from verilog-eval
reference designs that are clean under Icarus, Verilator and Yosys). The first diagnostic must name the injected
line and one of its signals for >= 95% of them, and every compact message must be <= 128 tokens."""

import os
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from conftest import needs_icarus, needs_yosys
from rtlbench.validate import diagnostics as dg

N_CASES = 50
VE = Path(os.environ.get("VERILOG_EVAL_DIR", Path(__file__).resolve().parents[2] / "verilog-eval"))
ASSIGN_RE = re.compile(r"^(\s*assign\s+(\w+)\b[^=]*=\s*)(.*);\s*$")


def _blocks(lines, head_re):
    """(start, end) line numbers (1-based, inclusive) of always blocks whose header matches head_re."""
    out = []
    for i, l in enumerate(lines):
        if re.search(head_re, l):
            depth, j = 0, i
            while j < len(lines):
                depth += len(re.findall(r"\bbegin\b|\bcase[xz]?\b", lines[j])) - \
                    len(re.findall(r"\bend\b|\bendcase\b", lines[j]))
                if depth <= 0 and (j > i or ";" in lines[j]):
                    break
                j += 1
            out.append((i + 1, j + 1))
    return out


def missing_semicolon(lines):
    for i, l in enumerate(lines):
        if m := ASSIGN_RE.match(l):
            yield i, lines[:i] + [l.rstrip().rstrip(";")] + lines[i + 1:], {i + 1}, {m[2]}


def undeclared(lines, decl):
    for i, l in enumerate(lines):
        if m := ASSIGN_RE.match(l):
            for s in dg.IDENT_RE.findall(m[3]):
                if s in decl:
                    new = m[1] + re.sub(rf"\b{s}\b", s + "_q", m[3], count=1) + ";"
                    yield i, lines[:i] + [new] + lines[i + 1:], {i + 1}, {s, s + "_q"}
                    break


def lvalue(lines):
    for i, l in enumerate(lines):
        m = re.match(r"^(\s*(?:output\s+)?)reg(\s+(?:\[[^\]]*\]\s*)?)(\w+)\s*([;,)]?.*)$", l)
        if not m or "," in m[4].split("//")[0].rstrip(",) ;"):
            continue
        sig = m[3]
        targets = {j + 1 for j, x in enumerate(lines) if re.match(rf"^\s*(?:if\s*\(.*\)\s*)?{sig}\s*(\[[^\]]*\])?\s*<?=", x)
                   or re.search(rf"(begin|else|:)\s+{sig}\s*(\[[^\]]*\])?\s*<?=", x)}
        if not targets:
            continue
        kw = "" if m[1].strip() == "output" else "wire"
        new = f"{m[1]}{kw}{m[2]}{sig} {m[4]}".replace("  ", " ")
        yield i, lines[:i] + [new] + lines[i + 1:], targets, {sig}


def redeclare(lines):
    for i, l in enumerate(lines):
        m = re.match(r"^\s*(?:wire|reg|logic)\b(?:\s*\[[^\]]*\])?\s+(\w+)\s*;\s*$", l)
        if m:
            yield i, lines[:i + 1] + [l] + lines[i + 1:], {i + 1, i + 2}, {m[1]}


def blkseq(lines):
    for s, e in _blocks(lines, r"always\s*@\s*\(\s*(posedge|negedge)|always_ff"):
        for j in range(s - 1, e):
            if m := re.match(r"^(\s*(?:.*\b(?:begin|else)\s+)?)(\w+)(\s*(?:\[[^\]]*\])?\s*)<=(.*)$", lines[j]):
                if "if" in m[1]:
                    continue
                yield j, lines[:j] + [f"{m[1]}{m[2]}{m[3]}={m[4]}"] + lines[j + 1:], {j + 1}, {m[2]}
                break


def latch(lines):
    for s, e in _blocks(lines, r"always\s*@\s*\(\s*\*\s*\)|always\s*@\*|always_comb"):
        for j in range(s - 1, e):
            if re.match(r"^\s*default\s*:", lines[j]) and lines[j].rstrip().endswith(";"):
                body = "\n".join(lines[s - 1:e])
                sigs = set(re.findall(r"(\w+)\s*(?:\[[^\]]*\])?\s*=(?!=)", body)) - {"default"}
                yield j, lines[:j] + lines[j + 1:], set(range(s, e)), sigs
                break


OPERATORS = ["missing_semicolon", "undeclared", "lvalue", "redeclare", "blkseq", "latch"]


def _diagnose(code):
    with tempfile.TemporaryDirectory(prefix="tc04-") as d:
        return dg.diagnose_design(code, Path(d))


def _cases():
    refs = sorted(VE.glob("dataset_spec-to-rtl/*_ref.sv"))
    pool = {op: [] for op in OPERATORS}
    for ref in refs:
        code = ref.read_text().replace("RefModule", "TopModule")
        lines = code.splitlines()
        decl = dg.declared(code)
        gens = {"missing_semicolon": missing_semicolon(lines), "undeclared": undeclared(lines, decl),
                "lvalue": lvalue(lines), "redeclare": redeclare(lines), "blkseq": blkseq(lines),
                "latch": latch(lines)}
        for op, g in gens.items():
            for _, new, truth_lines, truth_sigs in g:
                pool[op].append((ref.name, op, "\n".join(new) + "\n", truth_lines, truth_sigs, code))
                break
    return pool


@pytest.fixture(scope="module")
def results():
    pool = _cases()
    # clean originals only, then interleave operators so every kind is represented
    originals = {c[5] for cases in pool.values() for c in cases}
    with ThreadPoolExecutor(8) as ex:
        clean = {code for code, ds in zip(originals, ex.map(_diagnose, originals)) if not ds}
    cand = [[c for c in pool[op] if c[5] in clean] for op in OPERATORS]
    picked, k = [], 0
    while len(picked) < 3 * N_CASES and any(cand):
        for lst in cand:
            if k < len(lst):
                picked.append(lst[k])
        k += 1
    with ThreadPoolExecutor(8) as ex:
        diags = list(ex.map(lambda c: _diagnose(c[2]), picked))
    # keep mutants that really fail a check (a removed `default` on a full case is not a bug), 50 in all
    valid = [(c, d) for c, d in zip(picked, diags) if d]
    by_op = {op: [v for v in valid if v[0][1] == op] for op in OPERATORS}
    out, k = [], 0
    while len(out) < N_CASES and any(len(v) > k for v in by_op.values()):
        for op in OPERATORS:
            if k < len(by_op[op]) and len(out) < N_CASES:
                out.append(by_op[op][k])
        k += 1
    return out


def _token_counter():
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained("apple/DiffuCoder-7B-cpGRPO", trust_remote_code=True,
                                            revision="98bc42bfd871eeec92fd0a8439ab34f75b405204")
        return lambda s: len(tok.encode(s, add_special_tokens=False))
    except Exception:
        return None


@needs_icarus
@needs_yosys
def test_line_and_signal(results):
    assert len(results) == N_CASES, f"only {len(results)} valid injected designs"
    ok, misses = 0, []
    for (name, op, code, tl, ts, _), diags in results:
        d = diags[0]
        hit = d.line in tl and bool(set(d.signals) & ts)
        ok += hit
        if not hit:
            misses.append(f"{name} {op}: want lines {sorted(tl)} signals {sorted(ts)}; got {d.tool}/{d.kind} "
                          f"line {d.line} {d.signals} '{d.message[:80]}'")
    rate = ok / len(results)
    print(f"\nTC-04: {ok}/{len(results)} = {rate:.0%}; ops: " +
          ", ".join(f"{op} {sum(r[0][1] == op for r in results)}" for op in OPERATORS))
    print("\n".join(misses))
    assert rate >= 0.95, "\n".join(misses)


@needs_icarus
@needs_yosys
def test_compact_length(results):
    count = _token_counter() or dg._approx_tokens
    for (name, op, code, *_), diags in results:
        msg = dg.compact(diags, code)
        assert msg and count(msg) <= 128, (name, op, count(msg), msg)
