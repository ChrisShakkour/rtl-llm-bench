"""Contamination probe (Min-K% Prob and Min-K%++) on benchmark reference designs, for AR and diffusion models.

Per token t of a reference x the model gives log p(x_t | context) and the full distribution p(.| context):
  Min-K%    = mean of the lowest k% token log-probs                      (Shi et al., ICLR 2024)
  Min-K%++  = mean of the lowest k% of z_t = (log p(x_t) - mu_t) / sigma_t (Zhang et al., ICLR 2025),
              mu_t = E_p[log p], sigma_t^2 = Var_p[log p] over the vocabulary at position t.
Higher = more familiar text. Seen (member) text scores higher than unseen text of the same kind.

Context per model:
  AR (Qwen2.5-Coder):   the usual left-to-right likelihood of the reference alone (the first token is skipped).
  Diffusion (DiffuCoder): masked diffusion has no exact token likelihood, so each token is scored by masking it
    together with 1/8 of the reference (a random partition into 8 groups, 4 rounds: every token is masked 4 times,
    each time with ~12.5% of its context masked) and averaging log p and z over the 4 rounds. This is a
    pseudo-log-likelihood in the style of masked LMs; it reads the reference with bidirectional context, as the
    model saw its training data.

Non-member control: the complete RTL modules given as task inputs in CVDP's code-modification (cid004) and
lint-improvement (cid007) problems (101 distinct modules, non-commercial set). CVDP was written for the benchmark
and first published in 2025-05/06, after the training data of both base models (Qwen2.5-Coder-7B, 2024-09;
DiffuCoder-7B-Base, adapted from it on existing code corpora [verify its data cutoff]). Its reference solutions are withheld, so these
input modules are the unseen RTL available. A reference is flagged when its Min-K%++ score exceeds the 95th
percentile of the control's scores (5% false-positive rate on unseen code by construction). Caveat: CVDP modules
are longer and more SystemVerilog-heavy than verilog-eval's, so a gap also reflects style, not only membership;
AUROC on length-matched pairs in the report helps judge this.
"""

import json
import math
import os
import re
from pathlib import Path

import numpy as np

K = (0.1, 0.2, 0.3)
MAX_TOKENS = 2048
ROUNDS, GROUPS = 4, 8
CVDP_CATEGORIES = {"cid004", "cid007"}  # code modification, lint improvement: complete working modules


def cvdp_dir() -> Path:
    from rtlbench.datasets.rtllm import ROOT
    return Path(os.environ.get("CVDP_DIR", ROOT.parent / "cvdp_benchmark"))


def load_texts(sets=("verilog_eval", "rtllm", "cvdp")) -> list[dict]:
    """[{set, id, text}] of reference designs. RTLLM: the designs scored by default (version = checkout)."""
    from rtlbench.datasets import load_dataset
    out = []
    if "verilog_eval" in sets:
        out += [{"set": "verilog_eval", "id": p.id, "text": p.ref.read_text()} for p in load_dataset("verilog_eval")]
    if "rtllm" in sets:
        out += [{"set": "rtllm", "id": p.id, "text": p.ref.read_text()} for p in load_dataset("rtllm")]
    if "cvdp" in sets:
        f = cvdp_dir() / "dataset" / "cvdp_v1.0.4_nonagentic_code_generation_no_commercial.jsonl"
        seen = set()
        for line in f.open():
            r = json.loads(line)
            if not CVDP_CATEGORIES & set(r["categories"]):
                continue
            for name, code in sorted((r["input"].get("context") or {}).items()):
                if (name.endswith((".v", ".sv")) and code and code not in seen
                        and re.search(r"^\s*module\b", code, re.MULTILINE) and "endmodule" in code):
                    seen.add(code)
                    out.append({"set": "cvdp", "id": f"{r['id']}:{name}", "text": code})
    return out


def _stats(logits, targets):
    """log p(target), and z = (log p - mu) / sigma, per position. logits [n, V] float32, targets [n]."""
    import torch
    lp = torch.log_softmax(logits.float(), -1)
    p = lp.exp()
    tok = lp.gather(-1, targets[:, None])[:, 0]
    mu = (p * lp).sum(-1)
    var = (p * lp.square()).sum(-1) - mu.square()
    return tok, (tok - mu) / var.clamp_min(1e-12).sqrt()


def score_ar(model, tok, text):
    import torch
    ids = tok(text, return_tensors="pt", add_special_tokens=False).input_ids[:, :MAX_TOKENS].to(model.device)
    with torch.no_grad():
        logits = model(ids).logits[0, :-1]
    return [t.cpu().numpy() for t in _stats(logits, ids[0, 1:])]


def score_diffusion(model, tok, text, mask_id, seed=0):
    """Masked pseudo-log-likelihood: ROUNDS random partitions into GROUPS, each group masked in one pass."""
    import torch
    ids = tok(text, return_tensors="pt", add_special_tokens=False).input_ids[0, :MAX_TOKENS].to(model.device)
    n = len(ids)
    g = torch.Generator().manual_seed(seed)
    lp_sum = torch.zeros(n, device=ids.device)
    z_sum = torch.zeros(n, device=ids.device)
    for _ in range(ROUNDS):
        group = (torch.randperm(n, generator=g) % GROUPS).to(ids.device)
        x = ids.repeat(GROUPS, 1)
        masked = group[None, :] == torch.arange(GROUPS, device=ids.device)[:, None]  # [G, n]
        x[masked] = mask_id
        with torch.no_grad():
            logits = model(x).logits
        logits = torch.cat([logits[:, :1], logits[:, :-1]], 1)  # Dream: position i is predicted at i-1
        rows, cols = masked.nonzero(as_tuple=True)
        tok_lp, z = _stats(logits[rows, cols], ids[cols])
        lp_sum.index_add_(0, cols, tok_lp)
        z_sum.index_add_(0, cols, z)
    # position 0 has no left neighbour to predict it from; drop it as in the AR case
    return [(s[1:] / ROUNDS).cpu().numpy() for s in (lp_sum, z_sum)]


def mink(values, k):
    v = np.sort(np.asarray(values, dtype=np.float64))
    return float(v[: max(1, math.ceil(k * len(v)))].mean())


def summarize(lp, z) -> dict:
    d = {"n_tokens": int(len(lp)), "mean_logp": float(np.mean(lp))}
    for k in K:
        d[f"mink{int(k * 100)}"] = mink(lp, k)
        d[f"minkpp{int(k * 100)}"] = mink(z, k)
    return d


def auroc(pos, neg) -> float:
    """P(score of a random benchmark reference > score of a random control design)."""
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum())
                 / (len(pos) * len(neg)))


def flag(rows: list[dict], metric="minkpp20", q=0.95) -> dict:
    """Threshold at the control's q-quantile; returns {threshold, by_set: {set: {n, flagged, auroc, ids}}}."""
    ctrl = [r[metric] for r in rows if r["set"] == "cvdp"]
    thr = float(np.quantile(ctrl, q))
    out = {"metric": metric, "quantile": q, "threshold": thr, "by_set": {}}
    for s in sorted({r["set"] for r in rows}):
        xs = [r for r in rows if r["set"] == s]
        ids = sorted(r["id"] for r in xs if r[metric] > thr)
        out["by_set"][s] = {"n": len(xs), "flagged": len(ids), "auroc": auroc([r[metric] for r in xs], ctrl),
                            "median": float(np.median([r[metric] for r in xs])), "ids": ids}
    return out

