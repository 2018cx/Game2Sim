#!/usr/bin/env bash
set -euo pipefail
role="$1";model="$2";run="$3";tag=game2sim-market-day-native-staging-20270102
test "$(gh release view "$tag" -R 2018cx/Game2Sim --json isDraft --jq .isDraft)" = true
d=$(mktemp -d); name="market-day-$role-0-1-$run.tar.gz"
gh release download "$tag" -R 2018cx/Game2Sim -p "$name" --dir "$d"
python - "$d/$name" "$d/raw.jsonl.gz" "$model" "$run" <<'PY'
import tarfile,sys,pathlib,json,hashlib
p,out=map(pathlib.Path,sys.argv[1:3]);model,run=sys.argv[3:];t=tarfile.open(p)
r=json.load(t.extractfile('./receipt.json'));assert r['model']==model and r['github_sha']=='ba05ba254104fecaa6d1996e598a54d5b212b81f' and r['github_run_id']==run
data=t.extractfile('./recordings/win-00.jsonl.gz').read();meta=next(x['raw'] for x in r['records'] if x['condition']=='win' and x['seed']==0)
assert hashlib.sha256(data).hexdigest()==meta['sha256'] and len(data)==meta['bytes'];out.write_bytes(data)
PY
cd "tasks/$model"
export MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=. python ../../.github/qa/day_native_stills_v2.py "$d/raw.jsonl.gz" "$d/stills"
cd ../..
pkg="$d/market-day-$role-stills-v2-$run.tar.gz";tar -C "$d/stills" -czf "$pkg" .
sha256sum "$pkg";gh release upload "$tag" -R 2018cx/Game2Sim "$pkg"
