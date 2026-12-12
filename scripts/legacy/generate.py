"""Generate one-shot replies with a Dream-family diffusion LLM (default: Dream-Coder 7B Instruct).

Run in the `dchat` conda env (transformers 4.46.2):
    python scripts/generate.py --prompts prompts/verilog_eval.jsonl --run-dir runs/<name>
                               [--limit N] [--problems 'Prob00*' ...]

Writes <run-dir>/<problem>/response.txt and gen.json (tokens, time, settings), and <run-dir>/run_info.json.
Problems that already have response.txt are skipped, so re-running the same command resumes a run.

With --claim, any number of workers (local tmux, Slurm jobs) can share one run dir: a worker takes a problem by
atomically creating <problem>/claim (O_CREAT|O_EXCL, safe on the shared NFS home). Claims older than
--stale-min minutes (a preempted or crashed worker) are taken over, as are the worker's own claims after a
Slurm requeue (same job id). Seeds depend only on the problem index, so how problems are split doesn't matter.
Code extraction and scoring happen later in scripts/score.py.
"""

import argparse
import fnmatch
import json
import os
import platform
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

MODELS = {
    "dreamcoder": ("Dream-org/Dream-Coder-v0-Instruct-7B", "5d9e88c723af9045f362748b5284bdf43d9c501e"),
    "diffucoder": ("apple/DiffuCoder-7B-cpGRPO", "98bc42bfd871eeec92fd0a8439ab34f75b405204"),
    "dream": ("Dream-org/Dream-v0-Instruct-7B", "05334cb9faaf763692dcf9d8737c642be2b2a6ae"),
    # Autoregressive baseline: the model family Dream-Coder was adapted from. Standard transformers code.
    "qwen-coder": ("Qwen/Qwen2.5-Coder-7B-Instruct", "c03e6d358207e414f1eca0bb1891e29f1db0e242"),
}
AUTOREGRESSIVE = {"qwen-coder"}
STOPS = ("<|endoftext|>", "<|im_end|>", "<|dlm_pad|>")


def chunked_top_p_hook(mask_id: int, temperature: float, top_p: float, chunk: int = 64):
    """Nucleus filtering applied through Dream's generation_logits_hook_func, a few rows at a time.

    Dream's sampler sorts the fp32 logits of every masked position at once (768 x 152k), which OOMs next to
    the 15 GB of weights on a 20 GB card. Doing the same filter here in chunks, on the temperature-scaled
    logits like sample_tokens does, and then sampling with top_p=None gives the same distribution.
    The hook sees logits already shifted to align with x (see _sample), so positions where x is the mask are
    exactly the rows the sampler reads.
    """
    def hook(step, x, logits):
        rows = (x == mask_id).nonzero(as_tuple=True)
        for s in range(0, rows[0].numel(), chunk):
            r = (rows[0][s:s + chunk], rows[1][s:s + chunk])
            lg = logits[r].float() / max(temperature, 1e-8)
            sorted_lg, idx = torch.sort(lg, dim=-1, descending=True)
            remove = torch.cumsum(torch.softmax(sorted_lg, dim=-1), dim=-1) > top_p
            remove[..., 1:] = remove[..., :-1].clone()
            remove[..., 0] = False
            drop = torch.zeros_like(remove).scatter_(-1, idx, remove)
            logits[r] = logits[r].masked_fill(drop, torch.finfo(logits.dtype).min)
        return logits
    return hook


def try_claim(path: Path, worker: str, stale_min: float) -> bool:
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w") as f:
            f.write(worker)
        return True
    except FileExistsError:
        pass
    try:
        owner = path.read_text().strip()
        age_min = (time.time() - path.stat().st_mtime) / 60
    except FileNotFoundError:  # released just now: the problem is done
        return False
    if owner == worker or age_min > stale_min:
        print(f"taking over claim on {path.parent.name} from {owner} ({age_min:.0f} min old)", flush=True)
        path.write_text(worker)
        return True
    return False


def make_hook(model, temperature: float, top_p):
    mask_id = model.config.mask_token_id
    assert mask_id is not None, "mask_token_id missing from config"
    if top_p is not None and top_p < 1:
        return chunked_top_p_hook(mask_id, temperature, top_p)
    return lambda step, x, logits: logits


def generate_one(model, tok, it: dict, cfg, hook, seed: int):
    """One generation for prompt item `it` with settings `cfg` (max_new_tokens, temperature, top_p; diffusion
    models also steps, alg, alg_temp). Returns (reply text cut at the first end token, metadata dict)."""
    torch.manual_seed(seed + it["index"])
    enc = tok.apply_chat_template(it["messages"], add_generation_prompt=True, return_tensors="pt", return_dict=True)
    ids, mask = enc.input_ids.cuda(), enc.attention_mask.cuda()
    if not hasattr(model, "diffusion_generate"):
        return _generate_autoregressive(model, tok, it, cfg, ids, mask)
    t0 = time.monotonic()
    with torch.no_grad():
        res = model.diffusion_generate(ids, attention_mask=mask, max_new_tokens=cfg.max_new_tokens,
                                       steps=cfg.steps, temperature=cfg.temperature, top_p=None,
                                       alg=cfg.alg, alg_temp=cfg.alg_temp, output_history=False,
                                       **({"eos_penalty": cfg.eos_penalty} if getattr(cfg, "eos_penalty", 0.0) else {}),
                                       return_dict_in_generate=True, generation_logits_hook_func=hook)
    torch.cuda.synchronize()
    dt = time.monotonic() - t0
    text = tok.decode(res.sequences[0, ids.shape[1]:].tolist(), skip_special_tokens=False)
    truncated = not any(s in text for s in STOPS)  # canvas filled without an end token
    for s in STOPS:
        text = text.split(s)[0]
    n_out = len(tok.encode(text, add_special_tokens=False))
    meta = {"problem": it["problem"], "prompt_tokens": ids.shape[1], "output_tokens": n_out,
            "truncated": truncated, "gen_s": round(dt, 1), "gpu": torch.cuda.get_device_name(0)}
    return text, meta


def _generate_autoregressive(model, tok, it, cfg, ids, mask):
    """Left-to-right sampling with the same knobs as the diffusion runs. Every sampling default in the model's
    generation_config (Qwen: T=0.7, top_p=0.8, top_k=20, repetition_penalty=1.05) is overridden, so only
    temperature and top_p act, as in Dream's sampler."""
    sample = cfg.temperature > 0
    t0 = time.monotonic()
    with torch.no_grad():
        seq = model.generate(ids, attention_mask=mask, max_new_tokens=cfg.max_new_tokens, do_sample=sample,
                             temperature=cfg.temperature if sample else None,
                             top_p=cfg.top_p if sample and cfg.top_p is not None else None,
                             top_k=0 if sample else None, repetition_penalty=1.0)
    torch.cuda.synchronize()
    dt = time.monotonic() - t0
    gen = seq[0, ids.shape[1]:].tolist()
    eos = model.generation_config.eos_token_id
    eos = set(eos if isinstance(eos, list) else [eos])
    truncated = not (gen and gen[-1] in eos)  # stopped by max_new_tokens, not by an end token
    text = tok.decode(gen, skip_special_tokens=False)
    for s in STOPS:
        text = text.split(s)[0]
    meta = {"problem": it["problem"], "prompt_tokens": ids.shape[1],
            "output_tokens": len(tok.encode(text, add_special_tokens=False)),
            "truncated": truncated, "gen_s": round(dt, 1), "gpu": torch.cuda.get_device_name(0)}
    return text, meta


def load_model(name: str):
    repo, rev = MODELS[name]
    if name in AUTOREGRESSIVE:
        tok = AutoTokenizer.from_pretrained(repo, revision=rev)
        model = AutoModelForCausalLM.from_pretrained(repo, revision=rev, torch_dtype=torch.bfloat16,
                                                     low_cpu_mem_usage=True, device_map="cuda").eval()
        return tok, model
    tok = AutoTokenizer.from_pretrained(repo, revision=rev, trust_remote_code=True)
    if tok.chat_template is None:  # DiffuCoder ships its template as chat_template.jinja, which transformers 4.46 ignores
        from huggingface_hub import hf_hub_download
        tok.chat_template = open(hf_hub_download(repo, "chat_template.jinja", revision=rev)).read()
    model = AutoModel.from_pretrained(repo, revision=rev, torch_dtype=torch.bfloat16, trust_remote_code=True,
                                      low_cpu_mem_usage=True, device_map="cuda").eval()
    return tok, model


def worker_id() -> str:
    return f"{platform.node()}:{os.environ.get('SLURM_JOB_ID', 'pid' + str(os.getpid()))}"


def main():
    ap = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("--prompts", type=Path, required=True)
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--model", choices=MODELS, default="dreamcoder")
    # Defaults: Dream-Coder's README example (768 tokens, 1 token per step).
    ap.add_argument("--max-new-tokens", type=int, default=768)
    ap.add_argument("--steps", type=int, help="denoising steps (default = max-new-tokens)")
    ap.add_argument("--temperature", type=float, default=0.1)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--alg", default="entropy")
    ap.add_argument("--alg-temp", type=float, default=0.0)
    ap.add_argument("--eos-penalty", type=float, default=0.0,
                    help="Dream-Coder only: lowers the end/pad token's logit by eos_penalty*log(1-t) in early steps, "
                         "against replies that stop too early (the authors' demos use 3.0)")
    ap.add_argument("--seed", type=int, default=0, help="per-problem seed = seed + problem index")
    ap.add_argument("--problems", nargs="*", help="fnmatch patterns")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--claim", action="store_true", help="work-queue mode: claim problems via lock files")
    ap.add_argument("--stale-min", type=float, default=30, help="--claim: take over claims older than this")
    args = ap.parse_args()
    args.steps = args.steps or args.max_new_tokens

    items = [json.loads(l) for l in args.prompts.read_text().splitlines() if l.strip()]
    for i, it in enumerate(items):
        it["index"] = i
    if args.problems:
        items = [it for it in items if any(fnmatch.fnmatch(it["problem"], p) for p in args.problems)]
    if args.limit:
        items = items[: args.limit]

    repo, rev = MODELS[args.model]
    args.run_dir.mkdir(parents=True, exist_ok=True)
    info = {"model": repo, "revision": rev, "prompts": str(args.prompts), "gpu": torch.cuda.get_device_name(0),
            "torch": torch.__version__, "host": platform.node(), "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            **{k: v for k, v in vars(args).items() if k not in ("prompts", "run_dir")}}
    worker = worker_id()
    info["worker"] = worker
    (args.run_dir / f"run_info.{worker.replace(':', '_')}.json").write_text(json.dumps(info, indent=2))

    tok, model = load_model(args.model)
    hook = make_hook(model, args.temperature, args.top_p) if hasattr(model, "diffusion_generate") else None

    todo = [it for it in items if not (args.run_dir / it["problem"] / "response.txt").exists()]
    print(f"{len(items)} problems, {len(items) - len(todo)} already done, {len(todo)} to go", flush=True)
    t_all = time.monotonic()
    n = 0
    for it in todo:
        out = args.run_dir / it["problem"]
        out.mkdir(exist_ok=True)
        if (out / "response.txt").exists():  # finished by another worker meanwhile
            continue
        if args.claim and not try_claim(out / "claim", worker, args.stale_min):
            continue
        n += 1
        text, meta = generate_one(model, tok, it, args, hook, args.seed)
        meta["worker"] = worker
        (out / "response.txt").write_text(text)
        (out / "gen.json").write_text(json.dumps(meta, indent=2))
        (out / "claim").unlink(missing_ok=True)
        print(f"[{n}, {len(todo)} open at start] {it['problem']}: {meta['output_tokens']} tok"
              f"{' TRUNCATED' if meta['truncated'] else ''}, {meta['gen_s']}s (prompt {meta['prompt_tokens']})",
              flush=True)
    print(f"done in {time.monotonic() - t_all:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
