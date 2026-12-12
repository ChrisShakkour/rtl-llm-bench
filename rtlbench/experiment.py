"""Experiment configs: one YAML file expands into runs (model x prompt x settings grid).

    name: head_to_head            # output: runs/<name>/<run id>/
    dataset: {name: verilog_eval, problems: ["Prob0*"], limit: 10}   # problems/limit optional
    flow: oneshot
    prompts: [code_only]          # names in prompts/ (or paths)
    models: [diffucoder, qwen-coder]   # names in configs/models.yaml
    samples: 1                    # samples per problem (pass@k needs > 1)
    seed: 0                       # sample seed = seed + problem index + 100003 * sample
    params:                       # settings for every model; a list is a sweep axis
      max_new_tokens: 768
      temperature: [0.1, 0.5]
      top_p: 0.95
    backend_params:               # extra settings per backend kind
      hf_diffusion: {alg: entropy, alg_temp: 0.0}
    model_params:                 # extra settings per model (override the above)
      dreamcoder: {eos_penalty: [0, 3.0]}

Run ids are <model>__<prompt>, plus the swept settings, e.g. qwen-coder__code_only__temperature=0.5.
"""

import fnmatch
import itertools
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from rtlbench.backends import model_registry
from rtlbench.datasets import Problem, load_dataset

ROOT = Path(__file__).resolve().parents[1]
SEED_STRIDE = 100003


@dataclass
class Run:
    id: str
    model: str
    backend: str
    prompt: str
    params: dict
    swept: dict = field(default_factory=dict)


@dataclass
class Experiment:
    name: str
    path: Path
    dataset: dict
    flow: str
    samples: int
    seed: int
    runs: list[Run]
    raw: dict

    @property
    def dir(self) -> Path:
        return ROOT / "runs" / self.name

    def problems(self) -> list[tuple[int, Problem]]:
        """(index in the full dataset, problem); the index keeps seeds independent of filtering."""
        opts = {k: v for k, v in self.dataset.items() if k not in ("name", "problems", "limit")}
        probs = list(enumerate(load_dataset(self.dataset["name"], **opts)))
        if pats := self.dataset.get("problems"):
            probs = [(i, p) for i, p in probs if any(fnmatch.fnmatch(p.id, pat) for pat in pats)]
        if lim := self.dataset.get("limit"):
            probs = probs[:lim]
        return probs


def _fmt(v) -> str:
    return str(v)


def load_experiment(path: str | Path) -> Experiment:
    path = Path(path)
    cfg = yaml.safe_load(path.read_text())
    registry = model_registry()
    prompts = cfg.get("prompts") or [cfg["prompt"]]
    models = cfg.get("models") or [cfg["model"]]
    runs = []
    for model in models:
        if model not in registry:
            raise ValueError(f"model {model!r} is not in configs/models.yaml")
        kind = registry[model]["backend"]
        merged = {**cfg.get("params", {}), **cfg.get("backend_params", {}).get(kind, {}),
                  **cfg.get("model_params", {}).get(model, {})}
        axes = {k: v for k, v in merged.items() if isinstance(v, list)}
        for prompt in prompts:
            pname = Path(prompt).stem
            for combo in itertools.product(*axes.values()) if axes else [()]:
                swept = dict(zip(axes, combo))
                params = {**merged, **swept}
                rid = f"{model}__{pname}" + "".join(f"__{k}={_fmt(v)}" for k, v in swept.items())
                runs.append(Run(rid, model, kind, prompt, params, swept))
    return Experiment(cfg.get("name", path.stem), path, cfg.get("dataset", {"name": "verilog_eval"}),
                      cfg.get("flow", "oneshot"), int(cfg.get("samples", 1)), int(cfg.get("seed", 0)), runs, cfg)
