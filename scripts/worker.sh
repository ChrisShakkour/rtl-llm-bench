#!/bin/bash
# Run one generation worker here (for local runs start it in a detached tmux session):
#   setsid -f tmux new-session -d -s <name> "scripts/worker.sh configs/experiments/<x>.yaml > logs/<name>.log 2>&1"
# Uses .venv via env.sh (scripts/setup_env.sh); without it falls back to the conda env $RTLBENCH_ENV (default dchat).
# Other overrides: RTLBENCH_EDA_BIN (Icarus), OLLAMA_URL.
set -eo pipefail
cd "$(dirname "$0")/.."
if [ -f .venv/bin/activate ]; then
  source env.sh
else
  source "$HOME/miniforge3/etc/profile.d/conda.sh"
  conda activate "${RTLBENCH_ENV:-dchat}"
  export PATH="$PATH:$HOME/miniforge3/bin" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True   # Icarus
fi
export HF_HUB_OFFLINE=1   # weights must already be cached (scripts/download_models.py)
export PATH="$PATH:$HOME/.local/ollama/bin"
python -u -m rtlbench run "$@"
echo "=== $(date '+%F %T') worker done"
