"""Decoding-order metrics from diffusion commit logs (commits.json, written with log_commits: true).

verify()    TC-16: every canvas position committed exactly once, nothing rewritten, and the committed tokens
            decode to the saved reply.
ar_ness()   DiffuCoder's AR-ness@1, replaying commits in order (tau, position):
              local   share of commits that land right after the previous commit (position + 1)
              global  share of commits that take the leftmost still-masked position
            over the whole canvas and over the reply only (positions before the first end/pad token).
ddi()       Decision Deferral Index: mean commit percentile (0 = first, 1 = last among reply tokens) of decision
            tokens: posedge/negedge, nonblocking `<=`, `default`, sensitivity lists, case selectors, reset conditions.
            `ddi_ltr` is the same mean for left-to-right order (position percentile), the reference to compare with.

DOA (dataflow order agreement) needs each signal's driver spans from the dataflow graph and is not here yet.
"""

import re

END_TOKENS = {"<|endoftext|>", "<|im_end|>", "<|dlm_pad|>"}

DECISION_RES = [
    ("edge", re.compile(r"\b(?:posedge|negedge)\b")),
    ("nonblocking", re.compile(r"(?:^|[;:)]|\bbegin\b|\belse\b)\s*[\w.]+(?:\s*\[[^\]\n]*\])?\s*(<=)", re.MULTILINE)),
    ("default", re.compile(r"\bdefault\b")),
    ("sensitivity", re.compile(r"@\s*(\([^)]*\)|\*)")),
    ("case_selector", re.compile(r"\bcase[xz]?\s*(\([^)]*\))")),
    ("reset", re.compile(r"\bif\s*\(\s*(!?\s*~?\s*\w*(?:rst|reset)\w*(?:\s*==\s*1'b[01])?)", re.IGNORECASE)),
]


def reply_len(tokens: list[int], end_ids: set[int]) -> int:
    for i, t in enumerate(tokens):
        if t in end_ids:
            return i
    return len(tokens)


def verify(commits: dict, response: str | None = None, tok=None) -> list[str]:
    """Problems with a commit log (empty list = OK)."""
    tau, toks = commits["tau"], commits["tokens"]
    errs = []
    if len(tau) != len(toks):
        errs.append("tau and tokens differ in length")
    if any(t < 0 for t in tau):
        errs.append(f"{sum(t < 0 for t in tau)} positions never committed")
    if any(t >= commits["steps"] for t in tau):
        errs.append("commit step beyond the last step")
    if commits.get("rewrites"):
        errs.append(f"{commits['rewrites']} committed tokens changed later")
    if response is not None and tok is not None:
        text = tok.decode(toks, skip_special_tokens=False)
        for s in END_TOKENS:
            text = text.split(s)[0]
        if text != response:
            errs.append("committed tokens do not decode to the saved reply")
    return errs


def _replay(tau: list[int], positions: list[int]):
    return sorted(positions, key=lambda i: (tau[i], i))


def ar_ness(tau: list[int], n_reply: int | None = None) -> dict:
    def one(positions):
        order = _replay(tau, positions)
        if len(order) < 2:
            return None, None
        remaining = sorted(positions)
        local = glob = 0
        left = 0  # index into remaining of the leftmost still-masked position
        masked = set(positions)
        for k, i in enumerate(order):
            while remaining[left] not in masked:
                left += 1
            glob += i == remaining[left]
            if k:
                local += i == order[k - 1] + 1
            masked.discard(i)
        return round(local / (len(order) - 1), 4), round(glob / len(order), 4)

    full = one(list(range(len(tau))))
    rep = one(list(range(n_reply))) if n_reply else (None, None)
    return {"local_ar": full[0], "global_ar": full[1], "local_ar_reply": rep[0], "global_ar_reply": rep[1]}


def token_spans(tok, tokens: list[int]) -> tuple[str, list[tuple[int, int]]]:
    """Decoded text and each token's (start, end) character span, by incremental decoding."""
    spans, prev = [], 0
    for i in range(len(tokens)):
        n = len(tok.decode(tokens[: i + 1], skip_special_tokens=False))
        spans.append((prev, n))
        prev = n
    return tok.decode(tokens, skip_special_tokens=False), spans


def decision_spans(text: str) -> list[tuple[str, int, int]]:
    out = []
    for kind, rx in DECISION_RES:
        for m in rx.finditer(text):
            g = 1 if m.groups() else 0
            out.append((kind, m.start(g), m.end(g)))
    return out


def ddi(tau: list[int], tokens: list[int], n_reply: int, tok) -> dict:
    if n_reply < 2:
        return {"ddi": None, "ddi_ltr": None, "decision_tokens": 0, "by_kind": {}, "by_kind_ltr": {}}
    text, spans = token_spans(tok, tokens[:n_reply])
    order = _replay(tau, list(range(n_reply)))
    pct = {i: r / (n_reply - 1) for r, i in enumerate(order)}
    by_kind: dict[str, list[int]] = {}
    for kind, s, e in decision_spans(text):
        for i, (a, b) in enumerate(spans):
            if a < e and b > s:
                by_kind.setdefault(kind, []).append(i)
    idx = sorted({i for v in by_kind.values() for i in v})
    if not idx:
        return {"ddi": None, "ddi_ltr": None, "decision_tokens": 0, "by_kind": {}, "by_kind_ltr": {}}
    mean = lambda xs: round(sum(xs) / len(xs), 4)
    return {"ddi": mean([pct[i] for i in idx]), "ddi_ltr": mean([i / (n_reply - 1) for i in idx]),
            "decision_tokens": len(idx), "decision_index": idx,
            "by_kind": {k: mean([pct[i] for i in sorted(set(v))]) for k, v in sorted(by_kind.items())},
            "by_kind_ltr": {k: mean([i / (n_reply - 1) for i in sorted(set(v))]) for k, v in sorted(by_kind.items())}}
