"""Flows: how a model is used to produce a design for one problem.

A flow gets the problem, its prompt messages, the backend, the run's settings and a seed, and returns the
final reply plus metadata. `oneshot` is a single call. A multi-turn flow (e.g. feeding compile or simulation
errors back for k rounds) would call rtlbench.validate between calls and return its last reply, with the
turns in `meta["turns"]`.
"""

from rtlbench.backends import Backend
from rtlbench.datasets import Problem


def oneshot(problem: Problem, messages: list[dict], backend: Backend, params: dict, seed: int) -> tuple[str, dict]:
    g = backend.generate(messages, params, seed)
    return g.text, g.to_dict()


FLOWS = {"oneshot": oneshot}


def get_flow(name: str):
    if name not in FLOWS:
        raise ValueError(f"unknown flow {name!r}; available: {sorted(FLOWS)}")
    return FLOWS[name]
