"""Model backends: one interface for autoregressive HF models, diffusion HF models and Ollama.

A backend is created once per worker (it loads the model) and then called per sample:
    backend.generate(messages, params, seed) -> Generation
`params` are the run's sampling settings. Every backend lists the settings it understands and rejects
others, so a setting can't be silently ignored (e.g. `steps` sent to an autoregressive model).
Models are named in configs/models.yaml.
"""

from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Generation:
    text: str  # reply, cut at the first end token
    prompt_tokens: int | None
    output_tokens: int | None
    truncated: bool  # stopped by the token limit, not by an end token
    gen_s: float
    extra: dict = field(default_factory=dict)  # backend details (gpu, done_reason, ...)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("text")
        return d


class Backend:
    kind = "base"
    params: set[str] = set()  # settings this backend accepts

    def check(self, params: dict):
        unknown = set(params) - self.params
        if unknown:
            raise ValueError(f"{self.kind} backend does not support settings {sorted(unknown)}; "
                             f"supported: {sorted(self.params)}")

    def generate(self, messages: list[dict], params: dict, seed: int) -> Generation:
        raise NotImplementedError

    def info(self) -> dict:
        return {}

    def close(self):
        pass


def model_registry() -> dict:
    return yaml.safe_load((ROOT / "configs" / "models.yaml").read_text())


def load_backend(model: str) -> Backend:
    spec = model_registry()[model]
    kind = spec["backend"]
    if kind == "hf_ar":
        from rtlbench.backends.hf import HFAutoregressive
        return HFAutoregressive(spec["repo"], spec["revision"])
    if kind == "hf_diffusion":
        from rtlbench.backends.hf import HFDiffusion
        return HFDiffusion(spec["repo"], spec["revision"])
    if kind == "ollama":
        from rtlbench.backends.ollama import Ollama
        return Ollama(spec["model"], spec.get("num_ctx", 16384))
    raise ValueError(f"unknown backend {kind!r} for model {model!r}")
