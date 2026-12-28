"""Download pinned model weights from configs/models.yaml into the Hugging Face cache.

    python scripts/download_models.py diffucoder qwen-coder     # names from configs/models.yaml
    python scripts/download_models.py --all

Each 7B model is ~15 GB. The cache is $HF_HOME (default ~/.cache/huggingface). Ollama models are pulled with
`ollama pull <model>` instead.
"""

import argparse
import sys

from huggingface_hub import snapshot_download

from rtlbench.backends import model_registry


def main():
    reg = model_registry()
    hf = {k: v for k, v in reg.items() if v["backend"].startswith("hf_")}
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="*", help=f"any of: {', '.join(hf)}")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    names = list(hf) if args.all else args.models
    if not names:
        ap.error("name models or pass --all")
    for n in names:
        if n not in hf:
            sys.exit(f"{n!r} is not a Hugging Face model in configs/models.yaml (choices: {', '.join(hf)})")
        m = hf[n]
        print(f"{n}: {m['repo']} @ {m['revision'][:10]}", flush=True)
        print("  ->", snapshot_download(m["repo"], revision=m["revision"]), flush=True)


if __name__ == "__main__":
    main()
