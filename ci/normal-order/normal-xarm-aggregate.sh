#!/usr/bin/env bash
set -euo pipefail
repo=2018cx/Game2Sim
tag=game2sim-car-normal-order-v10-native-staging-20270102
rid=507705783
code=f386023e3d
matrixrun=53311260834
model=xarm6
taskname=car-mechanic-simulator-2021-airbox-service-xarm6
repo_root="$PWD"
official="$repo_root/skills/game2sim/scripts"
mkdir -p /tmp/normal-shards /tmp/normal-release /tmp/normal-compact /tmp/normal-qualified
gh release download "$tag" -R "$repo" -p "car-normal-$model-v10-success-*-$code-$matrixrun-1*" --dir /tmp/normal-shards
(cd /tmp/normal-shards; sha256sum -c *.SHA256SUM)
python ci/normal-order/merge_normal_exact.py /tmp/normal-shards /tmp/normal-merged --model "$model" --code "$code" --run "$matrixrun"
cp -a "tasks/$taskname" /tmp/normal-qualified/
task="/tmp/normal-qualified/$taskname"
cp ci/normal-order/FINAL-README-TEMPLATE.md "$task/README.md"
mkdir -p "$task/results"; cp -a /tmp/normal-merged/results/. "$task/results/"
PYTHONPATH="$official" python - "$task" "$code" <<'PY'
import json,sys
from pathlib import Path
from trials import code_of
p=Path(sys.argv[1]); actual=code_of(p,json.loads((p/'task.json').read_text()))
print('actual exact runtime',actual); assert actual==sys.argv[2]
PY
python "$official/run_trials.py" "$task" --merge | tee /tmp/normal-compact/merge.log
python "$official/check_task.py" "$task" --strict --write | tee /tmp/normal-compact/official-strict-check.log
cp /tmp/normal-merged/MERGE.json /tmp/normal-compact/
cp -a /tmp/normal-merged/rate "$task/results" /tmp/normal-compact/
record=/tmp/normal-merged/raw/win-81.jsonl.gz
(cd "$task"; python tools/media_timeline.py "$record" win /tmp/normal-release/xarm6-win.mp4 --seed 81)
(cd "$task"; python tools/verify_decoded_video.py "$record" /tmp/normal-release/xarm6-win.mp4 /tmp/normal-release/xarm6-win.json) | tee /tmp/normal-compact/xarm6-win-decoded.json
(cd "$task"; python tools/record_stills.py "$record" --seed 81 --out /tmp/normal-compact/stills)
ffprobe -v error -show_streams -show_format /tmp/normal-release/xarm6-win.mp4 > /tmp/normal-compact/xarm6-win-ffprobe.txt
cp /tmp/normal-release/xarm6-win.json /tmp/normal-compact/
# No raw recording duplication outside the remote runner.
tar -C /tmp/normal-merged -cf - raw | gzip -1 > /tmp/normal-release/xarm6-recordings.tar.gz
cp /tmp/normal-compact/stills/xarm6-*.jpg /tmp/normal-release/
tar czf /tmp/normal-release/xarm6-native-receipts.tar.gz -C /tmp/normal-compact .
python - <<'PY'
from pathlib import Path
p=Path('/tmp/normal-release')
for f in sorted(p.iterdir()):
 f.rename(f.with_name('normal-v10-'+f.name))
PY
(cd /tmp/normal-release; sha256sum normal-v10-* > normal-v10-xarm6-SHA256SUMS; sha256sum -c normal-v10-xarm6-SHA256SUMS)
gh release upload "$tag" /tmp/normal-release/* -R "$repo"
gh api "repos/$repo/releases/$rid" --jq '{draft,assets:[.assets[]|select(.name|startswith("normal-v10-xarm6-"))|{name,id,size,digest}]}' > /tmp/normal-compact/remote-xarm6-assets.json
python - <<'PY'
import json,hashlib
from pathlib import Path
d=Path('/tmp/normal-release');m=json.loads(Path('/tmp/normal-compact/remote-xarm6-assets.json').read_text())
assert m['draft'];by={x['name']:x for x in m['assets']};assert len(by)==len(list(d.iterdir()))
for p in d.iterdir():
 a=by[p.name];assert a['size']==p.stat().st_size and a['digest']=='sha256:'+hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),p
print('exact qualified xArm native media/receipts remote verified',len(by))
PY
cat /tmp/normal-compact/MERGE.json
cat /tmp/normal-compact/remote-xarm6-assets.json
