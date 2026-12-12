"""Write the one-shot prompts for verilog-eval spec-to-rtl, built with AtomRTL's own prompt code.

Run in the `atomrtl` conda env:
    python scripts/build_prompts.py [--dataset ../verilog-eval/dataset_spec-to-rtl] [--out prompts]

Writes prompts/<kind>.jsonl, one {"problem", "messages": [{"role", "content"}]} per line, for
  verilog_eval: verilog-eval's spec-to-rtl prompt (AtomRTL --oneshot-prompt verilog_eval)
  agent:        AtomRTL's generate prompt without a plan (AtomRTL --oneshot-prompt agent)
  code_only:    verilog_eval plus one closing instruction to reply with only the code (CODE_ONLY below);
                against verilog_eval it isolates the effect of the reply format (no explanations)
so the Dream-Coder baseline sees exactly the prompts behind the Devstral one-shot numbers.
verilog-eval is only read.
"""

import argparse
import json
from pathlib import Path

from atomrtl import prompts
from atomrtl.spec import parse_spec

ROOT = Path(__file__).resolve().parents[1]
CODE_ONLY = ("Reply with only the complete Verilog code for TopModule in a single ```verilog code block. "
             "Do not include any explanation, testbench or example usage.")
ROLES = {"system": "system", "human": "user", "ai": "assistant"}


def to_dicts(messages):
    return [{"role": ROLES[m.type], "content": m.content} for m in messages]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", type=Path, default=ROOT.parent / "verilog-eval" / "dataset_spec-to-rtl")
    ap.add_argument("--out", type=Path, default=ROOT / "prompts")
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    files = {k: open(args.out / f"{k}.jsonl", "w") for k in ("verilog_eval", "agent", "code_only")}
    problems = sorted(p.name.removesuffix("_prompt.txt") for p in args.dataset.glob("*_prompt.txt"))
    for name in problems:
        text = (args.dataset / f"{name}_prompt.txt").read_text()
        spec = parse_spec(text, top="TopModule")
        # Same state as AtomRTL's oneshot graph after parse_spec.
        state = {"spec": text, "top": "TopModule", "module_name": spec.module_name,
                 "ports": spec.ports, "header": spec.header, "attempts": 1}
        for kind, build in (("verilog_eval", prompts.build_oneshot_messages),
                            ("agent", prompts.build_generate_messages)):
            files[kind].write(json.dumps({"problem": name, "messages": to_dicts(build(state))}) + "\n")
        msgs = to_dicts(prompts.build_oneshot_messages(state))
        msgs[-1]["content"] = msgs[-1]["content"].rstrip() + "\n\n" + CODE_ONLY
        files["code_only"].write(json.dumps({"problem": name, "messages": msgs}) + "\n")
    for f in files.values():
        f.close()
    print(f"{len(problems)} problems -> {args.out}/{{verilog_eval,agent,code_only}}.jsonl")


if __name__ == "__main__":
    main()
