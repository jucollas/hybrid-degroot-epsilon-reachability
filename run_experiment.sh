#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

EXPERIMENT_NAME="set_mega_test_01"

echo "========================================"
echo "Starting experiment: $EXPERIMENT_NAME"
echo "========================================"

echo "[1/2] Generating graphs..."
bash "$PROJECT_ROOT/tools/graph_generation/run_generate_set_test.sh"

echo "[2/2] Running experiment..."
python -m runs.run_test_save_all --folder_test "$EXPERIMENT_NAME"

echo "========================================"
echo "Experiment completed successfully!"
echo "========================================"
