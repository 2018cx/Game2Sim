#!/usr/bin/env bash
set -euo pipefail
seeds="$1"
repo_root="$PWD"; official="$repo_root/skills/game2sim/scripts"; taskname=car-mechanic-simulator-2021-airbox-service-xarm6
mkdir -p /tmp/replay-download /tmp/replay-out /tmp/replay-source
gh release download "$DRAFT_TAG" -R 2018cx/Game2Sim -p 'car-normal-xarm6-v10-success-*-f386023e3d-53311260834-1*' --dir /tmp/replay-download
(cd /tmp/replay-download; sha256sum -c *.SHA256SUM)
python ci/normal-order/merge_normal_exact.py /tmp/replay-download /tmp/replay-merged --model xarm6 --code f386023e3d --run 53311260834
cp -a "tasks/$taskname" /tmp/replay-source/
task="/tmp/replay-source/$taskname"
mkdir -p "$task/results"; cp -a /tmp/replay-merged/results/. "$task/results/"
python "$official/run_trials.py" "$task" --merge > /tmp/replay-out/merge.log
python "$official/run_trials.py" "$task" --replay --seeds "$seeds" --endings | tee /tmp/replay-out/native-independent-replay.log
cp /tmp/replay-merged/MERGE.json /tmp/replay-out/
printf '%s\n' "$seeds" > /tmp/replay-out/seeds.txt
bash ci/normal-order/upload_verified.sh /tmp/replay-out "car-normal-xarm6-independent-replay-${seeds//,/-}-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
