#!/usr/bin/env bash
set -euo pipefail
model="$1"; code="$2"; run="$3"; version="$4"; seeds="$5"
repo_root="$PWD"; official="$repo_root/skills/game2sim/scripts"; taskname=car-mechanic-simulator-2021-airbox-service
if [ "$model" != panda ]; then taskname="$taskname-$model"; fi
mkdir -p /tmp/replay-download /tmp/replay-out /tmp/replay-source
gh release download "$DRAFT_TAG" -R 2018cx/Game2Sim -p "car-normal-$model-$version-success-*-$code-$run-1*" --dir /tmp/replay-download
if gh api "repos/2018cx/Game2Sim/releases/$DRAFT_RELEASE_ID" --jq '.assets[].name' | grep "^car-normal-$model-$version-reverified-.*-$code-$run-1" >/dev/null; then
  gh release download "$DRAFT_TAG" -R 2018cx/Game2Sim -p "car-normal-$model-$version-reverified-*-$code-$run-1*" --dir /tmp/replay-download
fi
(cd /tmp/replay-download; sha256sum -c *.SHA256SUM)
python ci/normal-order/merge_normal_exact.py /tmp/replay-download /tmp/replay-merged --model "$model" --code "$code" --run "$run"
cp -a "tasks/$taskname" /tmp/replay-source/
task="/tmp/replay-source/$taskname"
mkdir -p "$task/results"; cp -a /tmp/replay-merged/results/. "$task/results/"
python "$official/run_trials.py" "$task" --merge > /tmp/replay-out/merge.log
python "$official/run_trials.py" "$task" --replay --seeds "$seeds" --endings | tee /tmp/replay-out/native-independent-replay.log
cp /tmp/replay-merged/MERGE.json /tmp/replay-out/
printf '%s\n' "$seeds" > /tmp/replay-out/seeds.txt
bash ci/normal-order/upload_verified.sh /tmp/replay-out "car-normal-$model-$version-independent-replay-${seeds//,/-}-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
