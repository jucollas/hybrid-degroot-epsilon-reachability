
#!/usr/bin/env bash

set -euo pipefail

# Project root (assuming this script is inside tools/experiments)
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

cd "$PROJECT_ROOT"

EXPERIMENT_NAME="set_mega_test_01"

echo "========================================"
echo "Starting experiment: $EXPERIMENT_NAME"
echo "========================================"

# Step 1: Generate graphs
echo "[1/2] Generating graphs..."
./tools/graph_generation/run_generate_set_test.sh 

# Step 2: Execute experiment
echo "[2/2] Running experiment..."
python -m runs.run_test_save_all \
    --folder_test "$EXPERIMENT_NAME"

echo "========================================"
echo "Experiment completed successfully!"
echo "========================================"
