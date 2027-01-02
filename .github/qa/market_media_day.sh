#!/usr/bin/env bash
set -euo pipefail
role="$1";model="$2";run="$3";tag=game2sim-market-day-native-staging-20270102
test "$(gh release view "$tag" -R 2018cx/Game2Sim --json isDraft --jq .isDraft)" = true
d=$(mktemp -d)
name="market-day-$role-0-1-$run.tar.gz"
gh release download "$tag" -R 2018cx/Game2Sim -p "$name" --dir "$d"
raw="$d/raw";mkdir "$raw"
python - "$d/$name" "$raw" "$model" "$run" <<'PY'
import tarfile,sys,pathlib,json,hashlib
p,out=map(pathlib.Path,sys.argv[1:3]);model,run=sys.argv[3:];t=tarfile.open(p,'r:gz')
r=json.load(t.extractfile('./receipt.json'));assert r['model']==model and r['span']=='0-1' and r['github_sha']=='ba05ba254104fecaa6d1996e598a54d5b212b81f' and r['github_run_id']==run
for n in ('win-00.jsonl.gz','lose-00.jsonl.gz'):
 member='./recordings/'+n
 if member in t.getnames():
  data=t.extractfile(member).read();dest=out/n;dest.write_bytes(data)
  if n.startswith('win'):
   meta=next(x['raw'] for x in r['records'] if x['condition']=='win' and x['seed']==0)
   assert hashlib.sha256(data).hexdigest()==meta['sha256'] and len(data)==meta['bytes']
  else:
   import gzip
   with gzip.open(dest,'rt') as f:
    last=None
    for line in f:last=json.loads(line)
   assert last['day_state']['closed'] and last['score_cents']==549 and last['day_state']['ledger']['gross_cents']==549
PY
out="$d/out";mkdir "$out"
cd "tasks/$model"
export MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [ "$role" = stretch ]; then condition=both;else condition=win;fi
python render_review.py --recordings "$raw" --out "$out" --condition "$condition"
PYTHONPATH=. python ../../.github/qa/day_native_stills.py "$raw/win-00.jsonl.gz" "$out/stills"
cd ../..
for f in "$out"/*.mp4; do
 ffprobe -v error -show_entries stream=width,height -show_entries format=duration -of json "$f" > "$f.ffprobe.json"
 python - "$f.ffprobe.json" <<'PY_MEDIA'
import json,sys
r=json.load(open(sys.argv[1]));assert float(r['format']['duration'])<=300 and r['streams'][0]['width']>=1280 and r['streams'][0]['height']>=720
print(r)
PY_MEDIA
done
pkg="$d/market-day-$role-native-media-$run.tar.gz"
tar -C "$out" -czf "$pkg" .
sha256sum "$pkg"
gh release upload "$tag" -R 2018cx/Game2Sim "$pkg"
