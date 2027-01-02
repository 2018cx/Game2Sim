#!/usr/bin/env bash
set -euo pipefail
label="$1"; run="$2"; role="$3"; model_label="$4"; model="$5"
tag=game2sim-market-day-native-staging-20270102; repo=2018cx/Game2Sim
asset="market-day-$label-$role-$run-actual.tar.gz"
test "$(gh release view "$tag" -R "$repo" --json isDraft --jq .isDraft)" = true
d=$(mktemp -d)
gh release download "$tag" -R "$repo" -p "$asset" --dir "$d"
rid=$(gh api "repos/$repo/releases" --paginate --jq ".[] | select(.tag_name==\"$tag\" and .draft==true) | .id")
digest=$(gh api "repos/$repo/releases/$rid/assets?per_page=100" --paginate --jq ".[] | select(.name==\"$asset\") | .digest")
test "$digest" = "sha256:$(sha256sum "$d/$asset" | cut -c -64)"
mkdir "$d/raw" "$d/media"
python - "$d/$asset" "$d/raw" <<'PY'
import tarfile,sys,json,pathlib
p,o=map(pathlib.Path,sys.argv[1:]);t=tarfile.open(p)
for name in ('actual-recording.jsonl.gz','public-result.json','submitted-actions.json'):
 f=next(x for x in t.getmembers() if pathlib.PurePosixPath(x.name).name==name)
 assert f.isfile() and '/' not in f.name.removeprefix('./')
 (o/name).write_bytes(t.extractfile(f).read())
r=json.loads((o/'public-result.json').read_text())
assert r.get('robot')=='stretch' and len(r['scored_subgoals'])==12 and r['completed'] and r['day_closed'] and not r['timed_out'] and r['gross']==948 and r['day_ledger']['net_cents']==328,r
print(r['completed'],r['timed_out'],r['seconds'],r['gross'])
PY
export MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "tasks/$model"
PYTHONPATH=. python ../../.github/qa/model_best_media.py "$d/raw/actual-recording.jsonl.gz" "$model_label" "$d/media/$label-best-actual.mp4"
cd ../..
cp "$d/raw/public-result.json" "$d/media"
ffprobe -v error -show_entries stream=width,height -show_entries format=duration -of json "$d/media/$label-best-actual.mp4" > "$d/media/$label-best-actual.ffprobe.json"
tar -C "$d/media" -czf "$d/market-day-$label-best-media-$run.tar.gz" .
sha256sum "$d/market-day-$label-best-media-$run.tar.gz"
gh release upload "$tag" -R "$repo" "$d/market-day-$label-best-media-$run.tar.gz"
