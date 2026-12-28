"""Generation workers.

    python -m rtlbench run configs/experiments/<x>.yaml [--model M ...] [--runs 'glob'] [--dry-run]

A worker loads each of its models once and works through that model's runs. Any number of workers (local
tmux, Slurm jobs) can share an experiment: a worker takes one sample by atomically creating
<sample>/claim (O_CREAT|O_EXCL, safe on NFS). Claims older than --stale-min minutes (a preempted or crashed
worker) are taken over, as are the worker's own claims after a Slurm requeue (same job id). Samples with a
response.txt are done, so re-running the same command resumes. Seeds depend only on the problem's index in
the dataset and the sample number, so how the work is split doesn't change the results.

Layout: runs/<experiment>/<run id>/run.json            resolved settings (fixed on first start)
                                   workers/<worker>.json  host, GPU, backend versions
                                   <problem>/s<k>/        response.txt, gen.json (+ scoring outputs)
"""

import fnmatch
import json
import os
import platform
import subprocess
import time
from pathlib import Path

from rtlbench.backends import load_backend, model_registry
from rtlbench.datasets import dataset_commit
from rtlbench.experiment import ROOT, SEED_STRIDE, Experiment, Run
from rtlbench.flows import get_flow
from rtlbench.prompts import Prompt


def worker_id() -> str:
    return f"{platform.node()}:{os.environ.get('SLURM_JOB_ID', 'pid' + str(os.getpid()))}"


def git_state() -> dict:
    def git(*a):
        p = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else None
    return {"commit": git("rev-parse", "--verify", "-q", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "rtlbench", "configs", "prompts"))}


def gpu_name() -> str | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True,
                             text=True, timeout=30).stdout.split("\n")[0].strip()
        return out or None
    except (OSError, subprocess.TimeoutExpired):
        return None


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
    except FileNotFoundError:  # released just now: the sample is done
        return False
    if owner == worker or age_min > stale_min:
        print(f"taking over claim on {path.parent} from {owner} ({age_min:.0f} min old)", flush=True)
        path.write_text(worker)
        return True
    return False


def manifest(exp: Experiment, run: Run, prompt: Prompt) -> dict:
    return {"experiment": exp.name, "run": run.id, "model": run.model, "model_spec": model_registry()[run.model],
            "backend": run.backend, "flow": exp.flow, "prompt": prompt.name, "prompt_sha256": prompt.sha256,
            "dataset": exp.dataset, "params": run.params, "swept": run.swept, "samples": exp.samples,
            "seed": exp.seed, "dataset_commit": dataset_commit(exp.dataset["name"], exp.dataset.get("path"))}


def write_manifest(exp: Experiment, run: Run, prompt: Prompt):
    """run.json is fixed at the first start; a later worker with different settings stops instead of mixing."""
    d = exp.dir / run.id
    d.mkdir(parents=True, exist_ok=True)
    m = manifest(exp, run, prompt)
    f = d / "run.json"
    if f.exists():
        old = json.loads(f.read_text())
        keys = [k for k in m if k in old and old[k] != m[k]]  # keys newer than the run.json are not compared
        if keys:
            raise SystemExit(f"{f} has different {keys} than this config: use a new experiment name "
                             f"(or delete the run) instead of mixing settings in one run")
        return
    tmp = d / f".run.json.{os.getpid()}"
    tmp.write_text(json.dumps(m | {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "git": git_state()}, indent=2))
    tmp.replace(f)


def run_worker(exp: Experiment, models: list[str] | None = None, run_glob: str | None = None,
               stale_min: float = 30, dry_run: bool = False):
    flow = get_flow(exp.flow)
    problems = exp.problems()
    runs = [r for r in exp.runs if (not models or r.model in models) and (not run_glob or fnmatch.fnmatch(r.id, run_glob))]
    worker = worker_id()
    by_model: dict[str, list[Run]] = {}
    for r in runs:
        by_model.setdefault(r.model, []).append(r)
    prompts = {r.prompt: Prompt(r.prompt) for r in runs}

    for model, mruns in by_model.items():
        todo = [(r, i, p, k) for r in mruns for i, p in problems for k in range(exp.samples)
                if not (exp.dir / r.id / p.id / f"s{k}" / "response.txt").exists()]
        print(f"== {model}: {len(mruns)} run(s), {len(problems)} problems x {exp.samples} sample(s), "
              f"{len(todo)} samples to do", flush=True)
        for r in mruns:
            print(f"   {r.id}: {r.params}", flush=True)
            if not dry_run:
                write_manifest(exp, r, prompts[r.prompt])
        if dry_run or not todo:
            continue

        backend = load_backend(model)
        for r in mruns:
            backend.check(r.params)
        info = {"worker": worker, "host": platform.node(), "slurm_job": os.environ.get("SLURM_JOB_ID"),
                "started": time.strftime("%Y-%m-%d %H:%M:%S"), "git": git_state(), "gpu": gpu_name(),
                **backend.info()}
        for r in mruns:
            (exp.dir / r.id / "workers").mkdir(exist_ok=True)
            (exp.dir / r.id / "workers" / f"{worker.replace(':', '_')}.json").write_text(json.dumps(info, indent=2))

        t_all, n = time.monotonic(), 0
        try:
            for r, i, p, k in todo:
                out = exp.dir / r.id / p.id / f"s{k}"
                out.mkdir(parents=True, exist_ok=True)
                if (out / "response.txt").exists():  # finished by another worker meanwhile
                    continue
                if not try_claim(out / "claim", worker, stale_min):
                    continue
                seed = exp.seed + i + SEED_STRIDE * k
                text, meta = flow(p, prompts[r.prompt].messages(p), backend, r.params, seed)
                meta |= {"problem": p.id, "sample": k, "seed": seed, "worker": worker}
                if commits := meta.get("extra", {}).pop("commits", None):  # log_commits: kept out of gen.json
                    (out / "commits.json").write_text(json.dumps(commits))
                (out / "gen.json").write_text(json.dumps(meta, indent=2))
                (out / "response.txt").write_text(text)
                (out / "claim").unlink(missing_ok=True)
                n += 1
                print(f"[{n}/{len(todo)}] {r.id} {p.id} s{k}: {meta.get('output_tokens')} tok"
                      f"{' TRUNCATED' if meta.get('truncated') else ''}, {meta.get('gen_s')}s", flush=True)
        finally:
            backend.close()
        print(f"== {model} done: {n} samples in {time.monotonic() - t_all:.0f}s", flush=True)
