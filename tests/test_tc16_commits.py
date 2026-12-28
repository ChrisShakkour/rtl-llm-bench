"""TC-16 commit logging: the logger records exactly one commit step per canvas token, replaying the log gives the
final tokens, rewrites are caught, and AR-ness is 1 for left-to-right and 0 (local) for right-to-left order.
CPU only: a fake sampler drives CommitLogger the way Dream's diffusion_generate calls its tokens hook. The GPU
check on real generations is scripts/order_metrics.py (it exits non-zero if any log fails verification)."""

import random

import torch

from rtlbench import order
from rtlbench.backends.hf import CommitLogger

MASK, P0, L, V = 99, 5, 24, 50


def fake_generate(order_fn, per_step=1, rewrite_at=None, seed=0):
    g = torch.Generator().manual_seed(seed)
    x = torch.cat([torch.randint(0, V, (1, P0), generator=g), torch.full((1, L), MASK)], dim=1)
    log = CommitLogger(MASK, P0, temperature=0.5)
    logits_hook = log.wrap_logits_hook(lambda step, x, logits: logits)
    x = log(None, x, None)
    positions = order_fn(list(range(L)))
    step = 0
    while positions:
        take, positions = positions[:per_step], positions[per_step:]
        logits = logits_hook(step, x, torch.randn(1, P0 + L, V, generator=g))
        for i in take:
            x[0, P0 + i] = int(torch.randint(0, V, (1,), generator=g))
        if rewrite_at is not None and step == rewrite_at:
            committed = [i for i in range(L) if x[0, P0 + i] != MASK and i not in take]
            if committed:
                x[0, P0 + committed[0]] = (int(x[0, P0 + committed[0]]) + 1) % V
        x = log(step, x, logits)
        step += 1
    return x[0, P0:].tolist(), log.result(0)


def test_each_position_once_and_replay():
    for seed in range(20):
        rnd = random.Random(seed)
        final, c = fake_generate(lambda p: rnd.sample(p, len(p)), per_step=rnd.choice([1, 2, 3]), seed=seed)
        assert order.verify(c) == []
        assert c["tokens"] == final
        assert sorted(set(c["tau"])) == list(range(c["steps"]))
        # replay: applying the commits in step order rebuilds the final canvas
        canvas = [MASK] * L
        for i in sorted(range(L), key=lambda i: c["tau"][i]):
            assert canvas[i] == MASK
            canvas[i] = c["tokens"][i]
        assert canvas == final
        assert all(0 < e <= torch.log(torch.tensor(float(V))).item() + 1e-4 for e in c["entropy"])


def test_rewrite_detected():
    _, c = fake_generate(lambda p: p, rewrite_at=3)
    assert c["rewrites"] == 1 and order.verify(c)


def test_ar_ness_extremes():
    _, ltr = fake_generate(lambda p: p)
    _, rtl = fake_generate(lambda p: p[::-1])
    a, b = order.ar_ness(ltr["tau"], 10), order.ar_ness(rtl["tau"], 10)
    assert a["local_ar"] == a["global_ar"] == a["local_ar_reply"] == 1.0
    assert b["local_ar"] == 0.0 and b["global_ar"] == round(1 / L, 4)


def test_decision_spans():
    text = ("module TopModule(input clk, input reset, output reg q);\n"
            "  always @(posedge clk) begin\n    if (reset) q <= 0;\n    else case (q) 1'b0: q <= 1; default: q <= 0; endcase\n"
            "  end\nendmodule\n")
    kinds = {k for k, *_ in order.decision_spans(text)}
    assert kinds == {"edge", "nonblocking", "default", "sensitivity", "case_selector", "reset"}
