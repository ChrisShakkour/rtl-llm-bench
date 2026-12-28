"""Ollama backend (/api/chat, no streaming), e.g. devstral-small-2.

Server: $OLLAMA_URL (default http://127.0.0.1:11434). If nothing answers there and `ollama` is on PATH, a
server is started for this worker (OLLAMA_CONTEXT_LENGTH = num_ctx, model kept loaded) and stopped on close.
Settings map to Ollama options: max_new_tokens -> num_predict, temperature, top_p, plus the seed. Ollama's own
sampling defaults (top_k 40, repeat_penalty 1.1) are turned off so only temperature and top_p act, as in the
HF backends. num_ctx is fixed per model in configs/models.yaml: a different value makes Ollama reload.
"""

import json
import os
import shutil
import subprocess
import time
import urllib.request

from rtlbench.backends import ROOT, Backend, Generation


def _url() -> str:
    return os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")


def _get(path: str, timeout: float = 5):
    with urllib.request.urlopen(_url() + path, timeout=timeout) as r:
        return json.loads(r.read())


def _alive() -> bool:
    try:
        _get("/api/version", 2)
        return True
    except OSError:
        return False


class Ollama(Backend):
    kind = "ollama"
    params = {"max_new_tokens", "temperature", "top_p"}

    def __init__(self, model: str, num_ctx: int):
        self.model, self.num_ctx = model, num_ctx
        self.proc = None
        if not _alive():
            self._start()
        self.version = _get("/api/version").get("version")
        # Load the model once so the first sample's time doesn't include loading.
        self._post({"model": model, "messages": [], "keep_alive": -1, "options": {"num_ctx": num_ctx}})

    def _start(self):
        binary = shutil.which("ollama")
        if binary is None:
            raise RuntimeError(f"no Ollama server at {_url()} and 'ollama' is not on PATH")
        host = _url().split("://", 1)[1]
        env = os.environ | {"OLLAMA_HOST": host, "OLLAMA_CONTEXT_LENGTH": str(self.num_ctx),
                            "OLLAMA_KEEP_ALIVE": "-1", "OLLAMA_NUM_PARALLEL": "1"}
        log = ROOT / "logs" / f"ollama-{host.replace(':', '_')}.log"
        log.parent.mkdir(exist_ok=True)
        self.proc = subprocess.Popen([binary, "serve"], env=env, stdout=open(log, "a"), stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 180  # cold start from NFS plus GPU discovery can take minutes
        while not _alive():
            if self.proc.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError(f"ollama serve did not start; see {log}")
            time.sleep(0.5)

    def _post(self, body: dict, timeout: float = 3600) -> dict:
        req = urllib.request.Request(_url() + "/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())

    def generate(self, messages, params, seed):
        opts = {"num_ctx": self.num_ctx, "num_predict": params["max_new_tokens"], "seed": seed,
                "temperature": params.get("temperature", 0.0), "top_k": 0, "repeat_penalty": 1.0, "min_p": 0.0}
        if params.get("top_p") is not None:
            opts["top_p"] = params["top_p"]
        t0 = time.monotonic()
        r = self._post({"model": self.model, "messages": messages, "stream": False, "keep_alive": -1,
                        "options": opts})
        dt = time.monotonic() - t0
        return Generation(r["message"]["content"], r.get("prompt_eval_count"), r.get("eval_count"),
                          r.get("done_reason") == "length", round(dt, 1),
                          {"done_reason": r.get("done_reason"), "eval_s": round(r.get("eval_duration", 0) / 1e9, 1)})

    def info(self) -> dict:
        ps = {}
        try:
            ps = next((m for m in _get("/api/ps").get("models", []) if m["name"].startswith(self.model)), {})
        except OSError:
            pass
        return {"ollama_model": self.model, "num_ctx": self.num_ctx, "ollama_version": self.version,
                "digest": ps.get("digest"), "size_vram": ps.get("size_vram"), "size": ps.get("size")}

    def close(self):
        if self.proc is not None:
            self.proc.terminate()
            self.proc.wait(30)
