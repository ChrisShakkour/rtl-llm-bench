"""Score runs: validate every sample, then write per-run summaries.

    python -m rtlbench score runs/<experiment> [runs/<experiment>/<run> ...] [--force] [--jobs 8]

Per sample: extract the design, simulate it against the dataset's testbench + reference, classify the
failure (rtlbench.validate). Samples already validated are skipped unless --force (or the reply is newer).
Per run: results.jsonl (one line per sample) and summary.json / summary.md with pass@k, failure categories,
tokens and time.
"""

import json
import statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

from rtlbench.datasets import load_dataset
from rtlbench.validate import CATEGORIES, validate_sample


def find_runs(paths: list[Path]) -> list[Path]:
    runs = []
    for p in paths:
        if (p / "run.json").exists():
            runs.append(p)
        else:
            runs += sorted(d for d in p.iterdir() if (d / "run.json").exists())
    return runs


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased estimator (Chen et al. 2021): 1 - C(n-c, k) / C(n, k)."""
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def score_run(run: Path, force: bool = False, jobs: int = 8, timeout: float = 60) -> dict:
    m = json.loads((run / "run.json").read_text())
    ds = m["dataset"]
    problems = {p.id: p for p in load_dataset(ds["name"], **{k: v for k, v in ds.items()
                                                             if k not in ("name", "problems", "limit")})}
    samples = sorted(run.glob("*/s*/response.txt"))

    def one(resp: Path) -> dict:
        d = resp.parent
        v = d / "validation.json"
        if force or not v.exists() or v.stat().st_mtime < resp.stat().st_mtime:
            validate_sample(d, problems[d.parent.name], timeout)
        res = json.loads(v.read_text())
        gen = json.loads((d / "gen.json").read_text()) if (d / "gen.json").exists() else {}
        return {"problem": d.parent.name, "sample": int(d.name[1:]), **res,
                **{k: gen.get(k) for k in ("output_tokens", "prompt_tokens", "truncated", "gen_s")}}

    with ThreadPoolExecutor(jobs) as pool:
        rows = list(pool.map(one, samples))
    with open(run / "results.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    per_problem: dict[str, list[bool]] = {}
    for r in rows:
        per_problem.setdefault(r["problem"], []).append(r["status"] == "pass")
    n_min = min((len(v) for v in per_problem.values()), default=0)
    ks = [k for k in (1, 5, 10) if k <= n_min]
    pak = {f"pass@{k}": round(statistics.mean(pass_at_k(len(v), sum(v), k) for v in per_problem.values()), 4)
           for k in ks} if per_problem else {}
    cats = Counter(r["category"] for r in rows)
    syntax_kinds = Counter(r["detail"].split("]")[0].strip("[") for r in rows if r["category"] == "syntax")
    toks = [r["output_tokens"] for r in rows if r["output_tokens"] is not None]
    secs = [r["gen_s"] for r in rows if r["gen_s"] is not None]
    summary = {
        "run": run.name, "model": m["model"], "prompt": m["prompt"], "params": m["params"],
        "problems": len(per_problem), "samples": len(rows),
        **pak, "passed_any": sorted(p for p, v in per_problem.items() if any(v)),
        "pass_samples": cats["pass"], "categories": {c: cats[c] for c in CATEGORIES},
        "syntax_kinds": dict(syntax_kinds.most_common()),
        "truncated": sum(bool(r["truncated"]) for r in rows),
        "avg_output_tokens": round(statistics.mean(toks), 1) if toks else None,
        "median_gen_s": round(statistics.median(secs), 1) if secs else None,
        "total_gen_h": round(sum(secs) / 3600, 2) if secs else None,
    }
    checked = [r for r in rows if r.get("synth")]
    if checked:  # Yosys checks (rtlbench.validate.synth) ran
        st = Counter(r["synth"]["status"] for r in checked)
        passed = [r for r in checked if r["status"] == "pass"]
        summary["synth"] = {
            "checked": len(checked), **{k: st[k] for k in ("ok", "latch", "check", "yosys_error", "timeout")},
            "port_gate_ok": sum(bool(r["port_gate"] and r["port_gate"]["ok"]) for r in checked),
            "undriven_outputs": sum(bool(r["port_gate"] and r["port_gate"]["undriven"]) for r in checked),
            "pass_with_latch": sum(r["synth"]["status"] == "latch" for r in passed),
            "pass_gate_fail": sum(not (r["port_gate"] and r["port_gate"]["ok"]) for r in passed),
        }
        summary["mean_reward"] = round(statistics.mean(r["reward"]["R"] for r in rows if r.get("reward")), 4)
    (run / "summary.json").write_text(json.dumps(summary, indent=2))
    (run / "summary.md").write_text(summary_md(summary))
    return summary


def summary_md(s: dict) -> str:
    lines = [f"# {s['run']}", "", f"model `{s['model']}`, prompt `{s['prompt']}`, settings `{s['params']}`", "",
             "| | |", "|---|---|", f"| Problems / samples | {s['problems']} / {s['samples']} |"]
    for k in (k for k in s if k.startswith("pass@")):
        lines.append(f"| {k} | {100 * s[k]:.1f}% |")
    lines.append(f"| Problems passed (any sample) | {len(s['passed_any'])} |")
    for c, n in s["categories"].items():
        lines.append(f"| {c} | {n} |")
    if s["syntax_kinds"]:
        lines.append(f"| syntax kinds | {', '.join(f'{k} {v}' for k, v in s['syntax_kinds'].items())} |")
    lines += [f"| Hit the token limit | {s['truncated']} |", f"| Avg output tokens | {s['avg_output_tokens']} |",
              f"| Median generation time | {s['median_gen_s']} s |"]
    if y := s.get("synth"):
        lines += [f"| Yosys checked | {y['checked']} (ok {y['ok']}, latch {y['latch']}, check problems {y['check']}, "
                  f"Yosys error {y['yosys_error']}, timeout {y['timeout']}) |",
                  f"| Port gate ok | {y['port_gate_ok']} (undriven outputs {y['undriven_outputs']}) |",
                  f"| Passing designs with a latch / failing the gate | {y['pass_with_latch']} / {y['pass_gate_fail']} |",
                  f"| Mean reward (0.15 syntax + 0.15 synth + 0.70 func, gated) | {s['mean_reward']} |"]
    return "\n".join(lines) + "\n"


def score(paths: list[Path], force=False, jobs=8):
    for run in find_runs(paths):
        s = score_run(run, force, jobs)
        p1 = s.get("pass@1")
        print(f"{run}: {s['problems']} problems, {s['samples']} samples, "
              f"pass@1 {100 * p1:.1f}% ({len(s['passed_any'])} problems passed)" if p1 is not None else f"{run}: empty",
              flush=True)
