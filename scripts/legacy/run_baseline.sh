#!/usr/bin/env bash
# Dream-Coder 7B one-shot baseline on verilog-eval spec-to-rtl (156 problems), both prompt variants.
# Re-running resumes (generate.py skips problems that already have a response).
# Usage (in tmux): scripts/run_baseline.sh [run-name-prefix]
set -uo pipefail
cd "$(dirname "$0")/.."
prefix=${1:-dreamcoder_768}
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for kind in verilog_eval agent; do
  run=runs/${prefix}_${kind}
  echo "=== $(date '+%F %T') generate $run"
  conda run --no-capture-output -n dchat python scripts/generate.py \
      --prompts prompts/${kind}.jsonl --run-dir "$run" 2>&1 | grep --line-buffered -v -e Warning -e warn_once
  echo "=== $(date '+%F %T') score $run"
  conda run --no-capture-output -n atomrtl python scripts/score.py "$run"
done
echo "=== $(date '+%F %T') all done"
