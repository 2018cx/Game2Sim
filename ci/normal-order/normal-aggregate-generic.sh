#!/usr/bin/env bash
set -euo pipefail
model="$1"; code="$2"; matrixrun="$3"; version="$4"; include_loss="$5"
repo=2018cx/Game2Sim;tag=game2sim-car-normal-order-v10-native-staging-20270102;rid=507705783
taskname=car-mechanic-simulator-2021-airbox-service
if [ "$model" != panda ]; then taskname="$taskname-$model"; fi
repo_root="$PWD"; official="$repo_root/skills/game2sim/scripts"; prefix="normal-$version-"
mkdir -p /tmp/normal-shards /tmp/normal-release /tmp/normal-compact /tmp/normal-qualified
gh release download "$tag" -R "$repo" -p "car-normal-$model-$version-success-*-$code-$matrixrun-1*" --dir /tmp/normal-shards
if gh api "repos/$repo/releases/$rid" --jq '.assets[].name' | grep "^car-normal-$model-$version-reverified-.*-$code-$matrixrun-1" >/dev/null; then
  gh release download "$tag" -R "$repo" -p "car-normal-$model-$version-reverified-*-$code-$matrixrun-1*" --dir /tmp/normal-shards
fi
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
p=Path(sys.argv[1]);actual=code_of(p,json.loads((p/'task.json').read_text()))
print('actual exact runtime',actual);assert actual==sys.argv[2]
PY
python "$official/run_trials.py" "$task" --merge | tee /tmp/normal-compact/merge.log
python "$official/check_task.py" "$task" --strict --write | tee /tmp/normal-compact/official-strict-check.log
cp /tmp/normal-merged/MERGE.json /tmp/normal-compact/
for proof in /tmp/normal-merged/reverification-part-*.json; do [ ! -e "$proof" ] || cp "$proof" /tmp/normal-compact/; done
cp -a /tmp/normal-merged/rate "$task/results" /tmp/normal-compact/
modes=(win); if [ "$include_loss" = yes ]; then modes+=(lose); fi
for mode in "${modes[@]}"; do
  record="/tmp/normal-merged/raw/$mode-81.jsonl.gz"
  (cd "$task"; python tools/media_timeline.py "$record" "$mode" "/tmp/normal-release/$model-$mode.mp4" --seed 81)
  (cd "$task"; python tools/verify_decoded_video.py "$record" "/tmp/normal-release/$model-$mode.mp4" "/tmp/normal-release/$model-$mode.json") | tee "/tmp/normal-compact/$model-$mode-decoded.json"
  ffprobe -v error -show_streams -show_format "/tmp/normal-release/$model-$mode.mp4" > "/tmp/normal-compact/$model-$mode-ffprobe.txt"
  cp "/tmp/normal-release/$model-$mode.json" /tmp/normal-compact/
done
(cd "$task"; python tools/record_stills.py /tmp/normal-merged/raw/win-81.jsonl.gz --seed 81 --out /tmp/normal-compact/stills)
tar -C /tmp/normal-merged -cf - raw | gzip -1 > "/tmp/normal-release/$model-recordings.tar.gz"
cp /tmp/normal-compact/stills/"$model"-*.jpg /tmp/normal-release/
tar czf "/tmp/normal-release/$model-native-receipts.tar.gz" -C /tmp/normal-compact .
python - "$prefix" <<'PY'
from pathlib import Path
import sys
p=Path('/tmp/normal-release')
for f in sorted(p.iterdir()):f.rename(f.with_name(sys.argv[1]+f.name))
PY
(cd /tmp/normal-release; sha256sum "$prefix"* > "$prefix$model-SHA256SUMS"; sha256sum -c "$prefix$model-SHA256SUMS")
gh release upload "$tag" /tmp/normal-release/* -R "$repo"
gh api "repos/$repo/releases/$rid" --jq "{draft,assets:[.assets[]|select(.name|startswith(\"$prefix$model-\"))|{name,id,size,digest}]}" > "/tmp/normal-compact/remote-$model-assets.json"
python - "$model" <<'PY'
import json,hashlib,sys
from pathlib import Path
d=Path('/tmp/normal-release');m=json.loads(Path('/tmp/normal-compact/remote-'+sys.argv[1]+'-assets.json').read_text())
assert m['draft'];by={x['name']:x for x in m['assets']};assert len(by)==len(list(d.iterdir()))
for p in d.iterdir():
 a=by[p.name];assert a['size']==p.stat().st_size and a['digest']=='sha256:'+hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),p
print('exact qualified native media/receipts remote verified',len(by))
PY
cat /tmp/normal-compact/MERGE.json
cat "/tmp/normal-compact/remote-$model-assets.json"
