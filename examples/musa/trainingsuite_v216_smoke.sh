#!/usr/bin/env bash
set -euo pipefail

# Run inside TrainingSuite:v2.1.6.
# The script checks TorchMUSA, generates a MUSA copy of this checkout, and then
# imports the generated swift package. It is intentionally small; real training
# commands can use the generated directory as PYTHONPATH.

REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
OUTPUT_DIR=${OUTPUT_DIR:-"${REPO_ROOT}_musa"}

python3 "${REPO_ROOT}/scripts/musa/musify_ms_swift.py" \
  --src "${REPO_ROOT}" \
  --dst "${OUTPUT_DIR}"

PYTHONPATH="${OUTPUT_DIR}:${PYTHONPATH:-}" python3 - <<'PY'
import torch
import torch_musa
import swift

print("torch", torch.__version__)
print("torch_musa", torch_musa.__version__)
print("musa_available", torch.musa.is_available())
print("musa_device_count", torch.musa.device_count())
print("swift", getattr(swift, "__version__", "unknown"))
PY
