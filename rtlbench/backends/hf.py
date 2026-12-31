"""Hugging Face backends (transformers 4.46, bf16 on one GPU): autoregressive and Dream-family diffusion.

Both apply the model's chat template, seed torch per sample, and cut the reply at the first end token.
"""

import hashlib
import os
import time

import torch
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

from rtlbench.backends import Backend, Generation

STOPS = ("<|endoftext|>", "<|im_end|>", "<|dlm_pad|>")


def _cut(text: str) -> str:
    for s in STOPS:
        text = text.split(s)[0]
    return text


class _HF(Backend):
    def __init__(self, repo: str, revision: str, adapter: str | None = None):
        self.repo, self.revision, self.adapter = repo, revision, adapter

    def _merge_adapter(self, model):
        """Merge a PEFT LoRA adapter (path as written in the registry; env vars expanded) into the base weights."""
        if not self.adapter:
            return model
        from peft import PeftModel
        path = os.path.expandvars(self.adapter)
        self.adapter_sha256 = hashlib.sha256(open(os.path.join(path, "adapter_model.safetensors"), "rb").read()).hexdigest()
        return PeftModel.from_pretrained(model, path).merge_and_unload().eval()

    def _encode(self, messages):
        enc = self.tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt",
                                           return_dict=True)
        return enc.input_ids.cuda(), enc.attention_mask.cuda()

    def _count(self, text: str) -> int:
        return len(self.tok.encode(text, add_special_tokens=False))

    def info(self) -> dict:
        import transformers
        d = {"repo": self.repo, "revision": self.revision, "gpu": torch.cuda.get_device_name(0),
             "torch": torch.__version__, "transformers": transformers.__version__}
        if self.adapter:  # the registry path, unexpanded, so no local path ends up in results
            d.update(adapter=self.adapter, adapter_sha256=self.adapter_sha256)
        return d

    def close(self):
        del self.model
        torch.cuda.empty_cache()


class HFAutoregressive(_HF):
    """Left-to-right sampling. Every sampling default in the model's generation_config (Qwen: T=0.7,
    top_p=0.8, top_k=20, repetition_penalty=1.05) is overridden, so only temperature and top_p act, as in
    the diffusion sampler. temperature 0 means greedy."""

    kind = "hf_ar"
    params = {"max_new_tokens", "temperature", "top_p"}

    def __init__(self, repo, revision, adapter=None):
        super().__init__(repo, revision, adapter)
        self.tok = AutoTokenizer.from_pretrained(repo, revision=revision)
        self.model = self._merge_adapter(AutoModelForCausalLM.from_pretrained(
            repo, revision=revision, torch_dtype=torch.bfloat16, low_cpu_mem_usage=True, device_map="cuda").eval())
        eos = self.model.generation_config.eos_token_id
        self.eos = set(eos if isinstance(eos, list) else [eos])

    def generate(self, messages, params, seed):
        torch.manual_seed(seed)
        ids, mask = self._encode(messages)
        t = params.get("temperature", 0.0)
        top_p = params.get("top_p")
        sample = t > 0
        t0 = time.monotonic()
        with torch.no_grad():
            seq = self.model.generate(ids, attention_mask=mask, max_new_tokens=params["max_new_tokens"],
                                      do_sample=sample, temperature=t if sample else None,
                                      top_p=top_p if sample and top_p is not None else None,
                                      top_k=0 if sample else None, repetition_penalty=1.0)
        torch.cuda.synchronize()
        dt = time.monotonic() - t0
        gen = seq[0, ids.shape[1]:].tolist()
        text = _cut(self.tok.decode(gen, skip_special_tokens=False))
        return Generation(text, ids.shape[1], self._count(text), not (gen and gen[-1] in self.eos), round(dt, 1),
                          {"gpu": torch.cuda.get_device_name(0)})


def chunked_top_p_hook(mask_id: int, temperature: float, top_p: float, chunk: int = 64):
    """Nucleus filtering applied through Dream's generation_logits_hook_func, a few rows at a time.

    Dream's sampler sorts the fp32 logits of every masked position at once (768 x 152k), which OOMs next to
    the 15 GB of weights on a 20 GB card. Doing the same filter here in chunks, on the temperature-scaled
    logits like sample_tokens does, and then sampling with top_p=None gives the same distribution.
    The hook sees logits already shifted to align with x, so positions where x is the mask are exactly the
    rows the sampler reads.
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


class CommitLogger:
    """generation_tokens_hook_func for Dream's sampler that records, for every canvas position, the step its token
    was committed (unmasked), the token, and the model's entropy for that position at that step: the raw
    distribution (temperature 1, before top-p), read by wrap_logits_hook. (After temperature 0.1 and top-p 0.95 the
    sampling distribution usually keeps one token, so its entropy is 0 and says nothing.) Only reads, so generation
    is unchanged.

    result(row) -> {"tau": [...], "entropy": [...], "tokens": [...], "steps": n, "rewrites": k}; tau is -1 for a
    position never committed and `rewrites` counts committed tokens that changed later (both 0 for Dream).
    """

    def __init__(self, mask_id: int, prompt_len: int, temperature: float):
        self.mask_id, self.p0, self.temp = mask_id, prompt_len, temperature if temperature > 0 else 1.0
        self.prev = self.tau = self.ent = self.step_ent = None
        self.steps = self.rewrites = 0

    def wrap_logits_hook(self, inner, chunk: int = 64):
        """Logits hook that stores the raw entropy of every canvas position, then calls the real hook."""
        def hook(step, x, logits):
            lg = logits[:, self.p0:]
            ent = torch.empty(lg.shape[:2], dtype=torch.float32, device=lg.device)
            flat, out = lg.reshape(-1, lg.shape[-1]), ent.view(-1)
            for s in range(0, flat.shape[0], chunk):
                lp = torch.log_softmax(flat[s:s + chunk].float(), dim=-1)
                out[s:s + chunk] = -(lp.exp() * lp).sum(-1)
            self.step_ent = ent
            return inner(step, x, logits)
        return hook

    def __call__(self, step, x, logits):
        canvas = x[:, self.p0:]
        if step is None:
            self.prev = canvas.clone()
            self.tau = torch.full(canvas.shape, -1, dtype=torch.long, device=x.device)
            self.ent = torch.zeros(canvas.shape, dtype=torch.float32, device=x.device)
            return x
        new = (self.prev == self.mask_id) & (canvas != self.mask_id)
        self.rewrites += int(((self.prev != self.mask_id) & (canvas != self.prev)).sum())
        if new.any():
            if self.step_ent is not None:
                self.ent[new] = self.step_ent[new]
            self.tau[new] = step
        self.prev = canvas.clone()
        self.steps = step + 1
        return x

    def result(self, row: int = 0) -> dict:
        return {"tau": self.tau[row].tolist(), "entropy": [round(v, 4) for v in self.ent[row].tolist()],
                "tokens": self.prev[row].tolist(), "steps": self.steps, "rewrites": self.rewrites}


class HFDiffusion(_HF):
    """Dream-family masked diffusion (Dream, Dream-Coder, DiffuCoder) via the model's diffusion_generate.

    Settings: max_new_tokens (the fixed canvas), steps (denoising passes, default = max_new_tokens, i.e. one
    token per step), temperature, top_p, alg (origin | maskgit_plus | topk_margin | entropy), alg_temp,
    eos_penalty (Dream-Coder only: lowers the end/pad logit in early steps; 0 = off), log_commits (record the commit
    step and entropy of every canvas token in Generation.extra["commits"]; the runner saves it as commits.json).
    """

    kind = "hf_diffusion"
    params = {"max_new_tokens", "steps", "temperature", "top_p", "alg", "alg_temp", "eos_penalty", "log_commits"}

    def __init__(self, repo, revision, adapter=None):
        super().__init__(repo, revision, adapter)
        self.tok = AutoTokenizer.from_pretrained(repo, revision=revision, trust_remote_code=True)
        if self.tok.chat_template is None:
            # DiffuCoder ships its template as chat_template.jinja, which transformers 4.46 ignores.
            from huggingface_hub import hf_hub_download
            self.tok.chat_template = open(hf_hub_download(repo, "chat_template.jinja", revision=revision)).read()
        self.model = AutoModel.from_pretrained(repo, revision=revision, torch_dtype=torch.bfloat16,
                                               trust_remote_code=True, low_cpu_mem_usage=True,
                                               device_map="cuda").eval()
        self.model = self._merge_adapter(self.model)
        self.mask_id = self.model.config.mask_token_id
        assert self.mask_id is not None, "mask_token_id missing from config"

    def generate_batch(self, conversations, params, seed, num_return_sequences=1, top_p_chunk=64):
        """One diffusion_generate call for several prompts (left-padded) and/or several samples per prompt.

        Returns one Generation per output row (prompt-major); gen_s is the whole call's time. Outputs differ
        from generate() for the same seed: the random draws are shared across the batch.
        """
        torch.manual_seed(seed)
        self.tok.padding_side = "left"
        enc = self.tok.apply_chat_template(conversations, add_generation_prompt=True, return_tensors="pt",
                                           return_dict=True, padding=True)
        ids, mask = enc.input_ids.cuda(), enc.attention_mask.cuda()
        n = params["max_new_tokens"]
        t = params.get("temperature", 0.0)
        top_p = params.get("top_p")
        hook = (chunked_top_p_hook(self.mask_id, t, top_p, chunk=top_p_chunk) if top_p is not None and top_p < 1
                else lambda step, x, logits: logits)
        logger = CommitLogger(self.mask_id, ids.shape[1], t) if params.get("log_commits") else None
        extra_hooks = {"generation_tokens_hook_func": logger} if logger else {}
        if logger:
            hook = logger.wrap_logits_hook(hook)
        t0 = time.monotonic()
        with torch.no_grad():
            res = self.model.diffusion_generate(ids, attention_mask=mask, max_new_tokens=n,
                                                steps=params.get("steps") or n, temperature=t, top_p=None,
                                                alg=params.get("alg", "entropy"), alg_temp=params.get("alg_temp", 0.0),
                                                num_return_sequences=num_return_sequences,
                                                output_history=False, return_dict_in_generate=True,
                                                generation_logits_hook_func=hook, **extra_hooks)
        torch.cuda.synchronize()
        dt = time.monotonic() - t0
        out = []
        for row in range(res.sequences.shape[0]):
            raw = self.tok.decode(res.sequences[row, ids.shape[1]:].tolist(), skip_special_tokens=False)
            text = _cut(raw)
            plen = int(mask[row // num_return_sequences].sum())
            ex = {"gpu": torch.cuda.get_device_name(0), "batch_rows": res.sequences.shape[0]}
            if logger:
                ex["commits"] = logger.result(row)
            out.append(Generation(text, plen, self._count(text), not any(s in raw for s in STOPS), round(dt, 1), ex))
        return out

    def generate(self, messages, params, seed):
        torch.manual_seed(seed)
        ids, mask = self._encode(messages)
        n = params["max_new_tokens"]
        t = params.get("temperature", 0.0)
        top_p = params.get("top_p")
        hook = (chunked_top_p_hook(self.mask_id, t, top_p) if top_p is not None and top_p < 1
                else lambda step, x, logits: logits)
        extra = {"eos_penalty": params["eos_penalty"]} if params.get("eos_penalty") else {}
        logger = CommitLogger(self.mask_id, ids.shape[1], t) if params.get("log_commits") else None
        if logger:
            extra["generation_tokens_hook_func"] = logger
            hook = logger.wrap_logits_hook(hook)
        t0 = time.monotonic()
        with torch.no_grad():
            res = self.model.diffusion_generate(ids, attention_mask=mask, max_new_tokens=n,
                                                steps=params.get("steps") or n, temperature=t, top_p=None,
                                                alg=params.get("alg", "entropy"), alg_temp=params.get("alg_temp", 0.0),
                                                output_history=False, return_dict_in_generate=True,
                                                generation_logits_hook_func=hook, **extra)
        torch.cuda.synchronize()
        dt = time.monotonic() - t0
        raw = self.tok.decode(res.sequences[0, ids.shape[1]:].tolist(), skip_special_tokens=False)
        truncated = not any(s in raw for s in STOPS)  # canvas filled without an end token
        text = _cut(raw)
        ex = {"gpu": torch.cuda.get_device_name(0)}
        if logger:
            ex["commits"] = logger.result(0)
        return Generation(text, ids.shape[1], self._count(text), truncated, round(dt, 1), ex)
