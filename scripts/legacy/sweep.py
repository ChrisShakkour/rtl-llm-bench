"""One-factor-at-a-time sweep of Dream-Coder generation settings on a few verilog-eval problems.

Run in the `dchat` env (any number of workers at once: local tmux and Slurm jobs share work through claims):
    python scripts/sweep.py [--sweep-dir runs/sweep_code_only] [--configs alg_maskgit steps_384 ...]

Loads the model once, then works through every (config, problem) pair. Each config changes one setting from
the baseline of the full run (code_only prompt, 768 tokens, 768 steps, entropy, T=0.1, top-p 0.95, seed 0),
whose results for these problems are linked in as config `base` instead of being regenerated.
Per-problem seeds are the same as in the full run (seed + problem index in the prompt file).
Output: <sweep-dir>/<config>/<problem>/{response.txt,gen.json}; score each config dir with scripts/score.py.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate import generate_one, load_model, make_hook, try_claim, worker_id  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# 12 problems: 3 passed, 3 syntax errors (block structure, bad literal, enum), 2 wire-in-always,
# 2 unfinished (repetition loops), 2 logic errors in the full code_only run; shortest prompts of each kind.
PROBLEMS = ["Prob001_zero", "Prob002_m2014_q4i", "Prob005_notgate",
            "Prob003_step_one", "Prob046_dff8p", "Prob096_review2015_fsmseq",
            "Prob031_dff", "Prob009_popcount3",
            "Prob016_m2014_q4j", "Prob037_review2015_count1k",
            "Prob013_m2014_q4e", "Prob006_vectorr"]

BASE = dict(max_new_tokens=768, steps=768, temperature=0.1, top_p=0.95, alg="entropy", alg_temp=0.0)
CONFIGS = {  # name -> changes from BASE (steps follow max_new_tokens unless set)
    "alg_maskgit": dict(alg="maskgit_plus"),
    "alg_topk_margin": dict(alg="topk_margin"),
    "steps_384": dict(steps=384),
    "steps_192": dict(steps=192),
    "len_512": dict(max_new_tokens=512, steps=512),
    "len_1024": dict(max_new_tokens=1024, steps=1024),
    "temp_0": dict(temperature=0.0),
    "temp_0.5": dict(temperature=0.5),
}


def link_base(sweep_dir: Path, full_run: Path):
    base = sweep_dir / "base"
    base.mkdir(parents=True, exist_ok=True)
    for p in PROBLEMS:
        d = base / p
        d.mkdir(exist_ok=True)
        for f in ("response.txt", "gen.json"):
            if not (d / f).exists():
                (d / f).write_text((full_run / p / f).read_text())
    (base / "config.json").write_text(json.dumps({"name": "base", **BASE, "copied_from": str(full_run)}, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweep-dir", type=Path, default=ROOT / "runs" / "sweep_code_only")
    ap.add_argument("--prompts", type=Path, default=ROOT / "prompts" / "code_only.jsonl")
    ap.add_argument("--full-run", type=Path, default=ROOT / "runs" / "dreamcoder_768_code_only")
    ap.add_argument("--configs", nargs="*", default=list(CONFIGS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--stale-min", type=float, default=30)
    args = ap.parse_args()

    items = {}
    for i, line in enumerate(args.prompts.read_text().splitlines()):
        it = json.loads(line)
        it["index"] = i
        items[it["problem"]] = it
    link_base(args.sweep_dir, args.full_run)

    worker = worker_id()
    print(f"worker {worker}: {len(args.configs)} configs x {len(PROBLEMS)} problems", flush=True)
    tok, model = load_model("dreamcoder")
    for name in args.configs:
        cfg = SimpleNamespace(**{**BASE, **CONFIGS[name]})
        cdir = args.sweep_dir / name
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "config.json").write_text(json.dumps({"name": name, **vars(cfg)}, indent=2))
        hook = make_hook(model, cfg.temperature, cfg.top_p)
        for p in PROBLEMS:
            out = cdir / p
            out.mkdir(exist_ok=True)
            if (out / "response.txt").exists() or not try_claim(out / "claim", worker, args.stale_min):
                continue
            text, meta = generate_one(model, tok, items[p], cfg, hook, args.seed)
            meta["worker"] = worker
            (out / "response.txt").write_text(text)
            (out / "gen.json").write_text(json.dumps(meta, indent=2))
            (out / "claim").unlink(missing_ok=True)
            print(f"{time.strftime('%H:%M:%S')} [{name}] {p}: {meta['output_tokens']} tok"
                  f"{' TRUNCATED' if meta['truncated'] else ''}, {meta['gen_s']}s", flush=True)
    print(f"{time.strftime('%H:%M:%S')} worker done", flush=True)


if __name__ == "__main__":
    main()
