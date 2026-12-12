"""Prompts: chat messages for one problem.

A prompt is a file in prompts/ (or any path):
  <name>.yaml   a template with `system` (optional) and `user`; placeholders {spec}, {spec_rstrip}, {top}.
                Only these names are replaced, so braces in Verilog specs are safe.
  <name>.jsonl  pre-rendered messages, one {"problem", "messages"} per line (e.g. prompts built by another
                tool, such as AtomRTL's agent prompt in prompts/agent.jsonl).
"""

import hashlib
import json
from pathlib import Path

import yaml

from rtlbench.datasets import Problem

ROOT = Path(__file__).resolve().parents[1]


class Prompt:
    def __init__(self, name_or_path: str):
        p = Path(name_or_path)
        if not p.exists():
            matches = [ROOT / "prompts" / f"{name_or_path}{ext}" for ext in (".yaml", ".jsonl")]
            p = next((m for m in matches if m.exists()), None)
            if p is None:
                raise FileNotFoundError(f"no prompt {name_or_path!r} in prompts/")
        self.path = p
        self.name = p.stem
        raw = p.read_bytes()
        self.sha256 = hashlib.sha256(raw).hexdigest()[:16]
        if p.suffix == ".jsonl":
            self.fixed = {d["problem"]: d["messages"] for d in map(json.loads, raw.decode().splitlines()) if d}
            self.template = None
        else:
            self.fixed = None
            self.template = yaml.safe_load(raw)

    def messages(self, problem: Problem) -> list[dict]:
        if self.fixed is not None:
            return self.fixed[problem.id]
        values = {"spec": problem.spec, "spec_rstrip": problem.spec.rstrip(), "top": problem.top}

        def render(text: str) -> str:
            for k, v in values.items():
                text = text.replace("{" + k + "}", v)
            return text

        msgs = []
        if self.template.get("system"):
            msgs.append({"role": "system", "content": render(self.template["system"])})
        msgs.append({"role": "user", "content": render(self.template["user"])})
        return msgs
