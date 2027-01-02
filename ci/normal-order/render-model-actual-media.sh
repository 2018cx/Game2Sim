#!/usr/bin/env bash
set -euo pipefail
label=$1;round=$2;robot=$3;code=$4;run=$5;version=${6:-v17}
repo=2018cx/Game2Sim;tag=game2sim-car-normal-order-v10-native-staging-20270102;release=507705783
archive=car-normal-$version-model-$label-$round-$robot-$code-$run-1
prefix=normal-$version-model-$label-$round-$robot-$code
name=car-mechanic-simulator-2021-airbox-service;if [ "$robot" != panda ];then name="$name-$robot";fi
official="$PWD/skills/game2sim/scripts";mkdir -p /tmp/model-media-input /tmp/model-media /tmp/model-media-verified
gh release download "$tag" -R "$repo" -p "$archive.tar.gz" -p "$archive.SHA256SUM" --dir /tmp/model-media-input
(cd /tmp/model-media-input;sha256sum -c "$archive.SHA256SUM";tar xzf "$archive.tar.gz")
python - "$code" "$robot" <<'PY'
from pathlib import Path
import json,hashlib,sys
p=Path('/tmp/model-media-input');x=json.loads((p/'model-receipt.json').read_text());assert x['runtime_digest']==sys.argv[1] and x['robot']==sys.argv[2] and x['public_interface_version']=='v17-visible-native-geometry-v2';assert x['recording_sha256']==hashlib.file_digest((p/'native-model-recording.jsonl.gz').open('rb'),'sha256').hexdigest()
print('ACTUAL MODEL MEDIA RECEIPT',x['model_name'],x['robot'],x['score'],x['completed'],x['scored_goals'])
PY
(cd "tasks/$name"; PYTHONPATH="$official:$PWD" python - "$code" <<'PY'
import json,sys
from pathlib import Path
from trials import code_of
actual=code_of(Path('.'),json.loads(Path('task.json').read_text()));assert actual==sys.argv[1];print('Exact native renderer source',actual)
PY
 python tools/media_timeline.py /tmp/model-media-input/native-model-recording.jsonl.gz model "/tmp/model-media/$prefix.mp4" --seed 81
 python tools/verify_decoded_video.py /tmp/model-media-input/native-model-recording.jsonl.gz "/tmp/model-media/$prefix.mp4" "/tmp/model-media/$prefix.json" > "/tmp/model-media/$prefix-decoded-parity.json")
ffprobe -v error -show_streams -show_format "/tmp/model-media/$prefix.mp4" > "/tmp/model-media/$prefix-ffprobe.txt"
cp /tmp/model-media-input/model-receipt.json "/tmp/model-media/$prefix-receipt.json"
# Existing immutable full raw+receipt archive remains the model recording URL.
(cd /tmp/model-media;sha256sum "$prefix"* > "$prefix-SHA256SUMS";sha256sum -c "$prefix-SHA256SUMS")
gh release upload "$tag" /tmp/model-media/* -R "$repo"
gh api repos/$repo/releases/$release --jq "{draft,assets:[.assets[]|select(.name|startswith(\"$prefix\"))|{id,name,size,digest}]}" > /tmp/model-media-verified/remote.json
python - <<'PY'
import json,hashlib
from pathlib import Path
p=Path('/tmp/model-media');x=json.loads(Path('/tmp/model-media-verified/remote.json').read_text());assert x['draft'];a={v['name']:v for v in x['assets']};assert len(a)==len(list(p.iterdir()))
for f in p.iterdir():assert a[f.name]['size']==f.stat().st_size and a[f.name]['digest']=='sha256:'+hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
print('Verified exact actual independent model video and parity private asset',json.dumps(x))
PY
