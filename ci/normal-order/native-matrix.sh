#!/usr/bin/env bash
set -euo pipefail
task="$1"; seeds="$2"; out="$3"; code="$4"
mkdir -p "$out/raw" "$out/rate"
trap 'if [ -d "$task/results" ]; then mkdir -p "$out/results"; cp -a "$task/results/." "$out/results/"; fi' EXIT
export GAME2SIM_RATE_AUDIT_DIR="$out/rate"
export GAME2SIM_CAPTURE_DIR="$out/raw"
python skills/game2sim/scripts/run_trials.py "$task" --only win --seeds "$seeds" --repeats 1
if [[ "$seeds" == 81,* ]]; then
  python skills/game2sim/scripts/run_trials.py "$task" --only lose --seeds "$seeds" --repeats 1
  unset GAME2SIM_CAPTURE_DIR
  python skills/game2sim/scripts/run_trials.py "$task" --only lose_rule_off,shortcut --seeds "$seeds" --repeats 1
else
  unset GAME2SIM_CAPTURE_DIR
  python skills/game2sim/scripts/run_trials.py "$task" --only lose,lose_rule_off,shortcut --seeds "$seeds" --repeats 1
fi
mkdir -p "$out/results"; cp -a "$task/results/." "$out/results/"
PYTHONPATH=skills/game2sim/scripts python ci/normal-order/verify_native.py matrix "$task" "$out" "$seeds" "$code"
