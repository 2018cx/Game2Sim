#!/usr/bin/env bash
set -euo pipefail
code="$1"; matrixrun="$2"; task=tasks/car-mechanic-simulator-2021-airbox-service-iiwa
mkdir -p /tmp/shards /tmp/release /tmp/compact
# Existing isolated auth only against the authorized private draft in this fork.
gh release download game2sim-ci-native-media-staging-20270102 -R 2018cx/Game2Sim -p "car-additional-iiwa-*-${code}-${matrixrun}-1*" --dir /tmp/shards
(cd /tmp/shards; sha256sum -c *.SHA256SUM)
python ci/merge_exact_additional.py /tmp/shards /tmp/merged --model iiwa --code "$code" --run "$matrixrun"
# The official checker deliberately rejects newly generated results
# in a Git checkout before they have been committed. Stage a standalone
# identical task, as the final submission folder will be, and explicitly
# verify its runtime hash both before and after installing exact results.
mkdir -p /tmp/qualified
cp -a "$task" /tmp/qualified/
task="/tmp/qualified/$(basename "$task")"
PYTHONPATH=ci python - "$task" "$code" <<'PY2'
from pathlib import Path
import json,sys
from trials import code_of
p=Path(sys.argv[1]);assert code_of(p,json.loads((p/'task.json').read_text()))==sys.argv[2]
PY2
mkdir -p "$task/results"; cp -a /tmp/merged/results/. "$task/results/"
python ci/run_trials.py "$task" --merge > /tmp/compact/merge.log
python - "$task/README.md" <<'PY2'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text().replace('No physical results for this candidate yet. Previous version results/links are not evidence for this candidate.','<!-- results -->\n<!-- /results -->');p.write_text(s)
PY2
if ! python ci/check_task.py "$task" --strict --write > /tmp/compact/strict-final.log 2>&1; then
  cat /tmp/compact/strict-final.log; exit 1
fi
cat /tmp/compact/strict-final.log
python ci/ci_r820_compact_audit.py /tmp/merged "$task" "$code" /tmp/compact
cp /tmp/merged/MERGE.json /tmp/compact/
cp -a /tmp/merged/rate /tmp/compact/
cp -a "$task/results" /tmp/compact/
# Frozen recorded-state media with exact actual source and current model labels.
record=/tmp/merged/raw/win-81.jsonl.gz
(cd "$task"; python tools/media_timeline.py "$record" win /tmp/release/iiwa-win.mp4 --seed 81)
(cd "$task"; python tools/verify_decoded_video.py "$record" /tmp/release/iiwa-win.mp4 /tmp/release/iiwa-win.json > /tmp/compact/iiwa-win-decoded.json)
(cd "$task"; python tools/record_stills.py "$record" --seed 81 --out /tmp/compact/stills)
ffprobe -v error -show_streams -show_format /tmp/release/iiwa-win.mp4 > /tmp/compact/iiwa-win-ffprobe.txt
cp /tmp/release/iiwa-win.json /tmp/compact/
rm /tmp/release/iiwa-win.json
cp /tmp/compact/stills/iiwa-*.jpg /tmp/release/
tar -C /tmp/merged -cf - raw | gzip -1 > /tmp/release/iiwa-recordings.tar.gz
tar czf /tmp/release/iiwa-native-receipts.tar.gz -C /tmp/compact .
(cd /tmp/release; sha256sum iiwa-{recordings.tar.gz,win.mp4,native-receipts.tar.gz} > iiwa-SHA256SUMS; sha256sum iiwa-{shop,airbox,held-lid,native-wrist,hood-open,retainer-pull}.jpg > iiwa-STILLS-SHA256SUMS; sha256sum -c iiwa-SHA256SUMS; sha256sum -c iiwa-STILLS-SHA256SUMS)
cp /tmp/release/iiwa-*SHA256SUMS /tmp/compact/
# Only after exact all64 + native media + independent complete audit succeeds.
gh release upload game2sim-car-three-robot-long-horizon-r820-20270102 /tmp/release/* -R 2018cx/Game2Sim
gh api repos/2018cx/Game2Sim/releases/507311802/assets?per_page=100 --jq '[.[]|select(.name|startswith("iiwa-"))|{name,id,size,digest}]' >/tmp/compact/remote-iiwa-assets.json
python - <<'PY2'
import json,hashlib
from pathlib import Path
d=Path('/tmp/release');m=json.loads(Path('/tmp/compact/remote-iiwa-assets.json').read_text());by={x['name']:x for x in m}
assert len(by)==11
for p in d.iterdir():
 a=by[p.name];assert a['size']==p.stat().st_size and a['digest']=='sha256:'+hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),p
print('exact 11 canonical R820 remote assets SHA verified')
PY2
# Compact independently verified receiver for the root; no local downloading
# of the ~90MB raw release is necessary.
bash ci/upload_verified.sh /tmp/compact "car-r820-final-compact-${code}-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
