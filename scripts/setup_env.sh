#!/bin/bash
# One-time setup without root: a Python venv in .venv and the EDA tools in tools/:
#   tools/icarus12       Icarus Verilog 12.0 (conda-forge build, via a standalone micromamba) for scoring:
#                        verilog-eval's testbenches need Icarus 12 (Icarus 14 rejects their use-before-declare)
#   tools/oss-cad-suite  Yosys, Verilator (and a newer Icarus, not used for scoring)
#   scripts/setup_env.sh                 # then: source env.sh
# Overrides: PYTHON (interpreter for the venv, >= 3.10; default python3), OSS_CAD_DATE (oss-cad-suite release).
# Safe to rerun: an existing .venv is updated and an existing oss-cad-suite is kept.
set -eo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
OSS_CAD_DATE=${OSS_CAD_DATE:-2026-12-28}

"$PY" -c 'import sys; assert sys.version_info >= (3, 10), f"need Python >= 3.10, got {sys.version}"'
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

if [ ! -x tools/oss-cad-suite/bin/yosys ]; then
  mkdir -p tools
  f="oss-cad-suite-linux-x64-${OSS_CAD_DATE//-/}.tgz"
  echo "downloading $f (~650 MB)"
  curl -fL --retry 3 -sS -o "tools/$f" "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/$OSS_CAD_DATE/$f"
  tar -xzf "tools/$f" -C tools
  rm "tools/$f"
fi

if [ ! -x tools/icarus12/bin/iverilog ]; then
  mkdir -p tools/bin
  [ -x tools/bin/micromamba ] || curl -fsSL https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C tools bin/micromamba
  MAMBA_ROOT_PREFIX="$PWD/tools/mamba" tools/bin/micromamba create -y -q -p tools/icarus12 -c conda-forge "iverilog=12.0=ha738cfc_1"
  MAMBA_ROOT_PREFIX="$PWD/tools/mamba" tools/bin/micromamba clean -y -q -a || true
fi

source env.sh
echo "--- installed"
python -c 'import sys, torch, transformers; print("python", sys.version.split()[0], "| torch", torch.__version__,
  "CUDA", torch.version.cuda, "| GPU visible:", torch.cuda.is_available(), "| transformers", transformers.__version__)'
yosys -V
verilator --version
echo "scoring with: $(command -v iverilog) ($(iverilog -V 2>/dev/null | head -1))"
echo "--- done. Next: source env.sh; python scripts/download_models.py <model ...>"
