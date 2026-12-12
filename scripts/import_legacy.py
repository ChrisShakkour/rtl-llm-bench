"""Copy runs made before the rtlbench package (flat dllm-rtl layout) into the current layout.

    python scripts/import_legacy.py <old run dir> ... --experiment legacy

old: <run>/<problem>/{response.txt, gen.json}, <run>/run_info.<worker>.json (CLI args of scripts/generate.py)
new: runs/<experiment>/<run>/<problem>/s0/{response.txt, gen.json} + run.json
The old files stay where they are. Old runs used seed + problem index, the same as sample 0 now.
"""

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = {"Dream-org/Dream-Coder-v0-Instruct-7B": "dreamcoder", "apple/DiffuCoder-7B-cpGRPO": "diffucoder",
       "Dream-org/Dream-v0-Instruct-7B": "dream", "Qwen/Qwen2.5-Coder-7B-Instruct": "qwen-coder"}
DIFFUSION_KEYS = ("steps", "alg", "alg_temp", "eos_penalty")


def convert(old: Path, dest: Path):
    infos = sorted(old.glob("run_info*.json"))
    if infos:
        info = json.loads(infos[0].read_text())
    else:  # a scripts/sweep.py config: Dream-Coder, code_only prompt
        infos = [old / "config.json"]
        info = json.loads(infos[0].read_text()) | {"model": "Dream-org/Dream-Coder-v0-Instruct-7B",
                                                   "prompts": "prompts/code_only.jsonl"}
    model = REG.get(info["model"], info["model"])  # repo id (early runs) or registry name
    params = {"max_new_tokens": info["max_new_tokens"], "temperature": info["temperature"], "top_p": info["top_p"]}
    if model != "qwen-coder":
        params |= {k: info.get(k, 0.0) for k in DIFFUSION_KEYS}
    prompt = Path(info["prompts"]).stem
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for resp in sorted(old.glob("*/response.txt")):
        s0 = dest / resp.parent.name / "s0"
        s0.mkdir(parents=True, exist_ok=True)
        shutil.copy2(resp, s0 / "response.txt")
        if (resp.parent / "gen.json").exists():
            gen = json.loads((resp.parent / "gen.json").read_text())
            (s0 / "gen.json").write_text(json.dumps(gen | {"sample": 0}, indent=2))
        n += 1
    (dest / "run.json").write_text(json.dumps({
        "experiment": dest.parent.name, "run": dest.name, "model": model, "backend":
            "hf_ar" if model == "qwen-coder" else "hf_diffusion", "flow": "oneshot", "prompt": prompt,
        "dataset": {"name": "verilog_eval"}, "params": params, "samples": 1, "seed": info.get("seed", 0),
        "imported_from": old.name, "legacy_run_info": [json.loads(f.read_text()) for f in infos]}, indent=2))
    print(f"{old} -> {dest}: {n} samples, {model}, {prompt}, {params}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old", nargs="+", type=Path)
    ap.add_argument("--experiment", default="legacy")
    args = ap.parse_args()
    for old in args.old:
        convert(old, ROOT / "runs" / args.experiment / old.name)


if __name__ == "__main__":
    main()
