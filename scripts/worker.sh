#!/bin/bash
# Run one generation worker here (for local runs start it in a detached tmux session):
#   setsid -f tmux new-session -d -s <name> "scripts/worker.sh configs/experiments/<x>.yaml > logs/<name>.log 2>&1"
# Environment overrides: RTLBENCH_ENV (conda env, default dchat), RTLBENCH_EDA_BIN (Icarus), OLLAMA_URL.
set -eo pipefail
cd "$(dirname "$0")/.."
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate "${RTLBENCH_ENV:-dchat}"
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1
export PATH="$PATH:$HOME/miniforge3/bin:$HOME/.local/ollama/bin"   # Icarus, Ollama
python -u -m rtlbench run "$@"
echo "=== $(date '+%F %T') worker done"
