"""Batched diffusion sampling: is it still correct, how much faster is it, and does accuracy hold?

    PYTHONPATH=. python scripts/bench_batch.py [configs/experiments/batch_bench.yaml] [--batch 8]

Phases (each skipped when its output exists, so a requeued job resumes):
  sanity  greedy, 256 tokens: the shortest prompt alone vs. in a left-padded batch with the longest one.
  timing  the run's settings on prompts of median length: batch 1/2/4/8/16 of different prompts,
          8 samples of one prompt (num_return_sequences, no padding), and batch 8 without top_p / with a
          larger top_p chunk to see what the per-row nucleus hook costs.
  full    every problem, batches of --batch prompts sorted by prompt length, written as a normal run
          (<problem>/s0/response.txt + gen.json) so `rtlbench score` works on it.
Outputs go to runs/<experiment>/: sanity.json, timing.json, and run <run id>__batch=<n>/.
"""

import argparse
import difflib
import json
import time
from pathlib import Path

import torch

from rtlbench.backends import load_backend
from rtlbench.experiment import load_experiment
from rtlbench.prompts import Prompt
from rtlbench.runner import gpu_name, git_state, manifest, worker_id


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?", default="configs/experiments/batch_bench.yaml")
    ap.add_argument("--batch", type=int, default=8)
    args = ap.parse_args()

    exp = load_experiment(args.config)
    run = exp.runs[0]
    prompt = Prompt(run.prompt)
    probs = exp.problems()
    convs = {p.id: prompt.messages(p) for _, p in probs}
    out = exp.dir
    out.mkdir(parents=True, exist_ok=True)

    be = load_backend(run.model)
    be.check(run.params)
    plen = {pid: len(be.tok.apply_chat_template(c, add_generation_prompt=True)) for pid, c in convs.items()}
    by_len = sorted(probs, key=lambda ip: plen[ip[1].id])
    env = {"gpu": gpu_name(), "worker": worker_id(), "git": git_state(), **be.info()}
    log("loaded", run.model, env["gpu"], "prompt tokens", min(plen.values()), "-", max(plen.values()))

    # --- sanity: left padding must not change a prompt's output -------------------------------------------
    f = out / "sanity.json"
    if not f.exists():
        greedy = {"max_new_tokens": 256, "steps": 256, "temperature": 0.0, "top_p": None,
                  "alg": "entropy", "alg_temp": 0.0}
        short, long_ = by_len[0][1].id, by_len[-1][1].id
        alone = be.generate_batch([convs[short]], greedy, 0)[0].text
        padded = be.generate_batch([convs[short], convs[long_]], greedy, 0)
        res = {"short": short, "long": long_, "short_tokens": plen[short], "long_tokens": plen[long_],
               "identical": alone == padded[0].text,
               "similarity": round(difflib.SequenceMatcher(None, alone, padded[0].text).ratio(), 3),
               "alone": alone, "in_batch": padded[0].text, "long_in_batch": padded[1].text}
        f.write_text(json.dumps(res, indent=2))
        log("sanity: identical", res["identical"], "similarity", res["similarity"])

    # --- timing -------------------------------------------------------------------------------------------
    f = out / "timing.json"
    if not f.exists():
        mid = len(by_len) // 2
        group = [p.id for _, p in by_len[mid - 8: mid + 8]]  # 16 prompts of median length
        P = run.params
        cases = [("bs1", group[:1], 1, P, 64), ("bs1", group[1:2], 1, P, 64),
                 ("bs2", group[:2], 1, P, 64), ("bs4", group[:4], 1, P, 64), ("bs8", group[:8], 1, P, 64),
                 ("bs16", group[:16], 1, P, 64),
                 ("nrs8", group[:1], 8, P, 64),
                 ("bs8_chunk1024", group[:8], 1, P, 1024),
                 ("bs8_no_top_p", group[:8], 1, {**P, "top_p": None}, 64)]
        rows = []
        for name, ids, nrs, params, chunk in cases:
            torch.cuda.reset_peak_memory_stats()
            try:
                gens = be.generate_batch([convs[i] for i in ids], params, 0, num_return_sequences=nrs,
                                         top_p_chunk=chunk)
            except torch.cuda.OutOfMemoryError:
                log(name, "OOM")
                rows.append({"case": name, "oom": True})
                torch.cuda.empty_cache()
                continue
            n = len(gens)
            dt = gens[0].gen_s
            row = {"case": name, "rows": n, "prompt_tokens_max": max(plen[i] for i in ids),
                   "padded": len({plen[i] for i in ids}) > 1, "top_p_chunk": chunk, "top_p": params.get("top_p"),
                   "call_s": dt, "s_per_sample": round(dt / n, 2), "s_per_step": round(dt / params["steps"], 4),
                   "peak_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1),
                   "truncated": sum(g.truncated for g in gens),
                   "short_replies": sum((g.output_tokens or 0) < 40 for g in gens)}
            rows.append(row)
            log(json.dumps(row))
        f.write_text(json.dumps({"env": env, "params": run.params, "cases": rows}, indent=2))

    # --- full run at --batch ------------------------------------------------------------------------------
    rid = f"{run.id}__batch={args.batch}"
    rdir = out / rid
    rdir.mkdir(exist_ok=True)
    if not (rdir / "run.json").exists():
        m = manifest(exp, run, prompt) | {"run": rid, "batch_size": args.batch,
                                          "batching": "prompts sorted by length, left-padded"}
        (rdir / "run.json").write_text(json.dumps(m | {"created": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                       "git": git_state()}, indent=2))
    todo = [(i, p) for i, p in by_len if not (rdir / p.id / "s0" / "response.txt").exists()]
    log(f"full: {len(todo)} of {len(probs)} problems to do, batch {args.batch}")
    t_all = time.monotonic()
    for b in range(0, len(todo), args.batch):
        chunk = todo[b: b + args.batch]
        seed = exp.seed + chunk[0][0]
        gens = be.generate_batch([convs[p.id] for _, p in chunk], run.params, seed)
        for (i, p), g in zip(chunk, gens):
            d = rdir / p.id / "s0"
            d.mkdir(parents=True, exist_ok=True)
            meta = g.to_dict() | {"problem": p.id, "sample": 0, "seed": seed, "worker": env["worker"],
                                  "batch": [q.id for _, q in chunk]}
            (d / "gen.json").write_text(json.dumps(meta, indent=2))
            (d / "response.txt").write_text(g.text)
        log(f"batch {b // args.batch + 1}/{-(-len(todo) // args.batch)}: {len(chunk)} prompts, "
            f"{gens[0].gen_s}s, prompt tokens {plen[chunk[0][1].id]}-{plen[chunk[-1][1].id]}")
    log(f"full done in {time.monotonic() - t_all:.0f}s")
    be.close()


if __name__ == "__main__":
    main()
