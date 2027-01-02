"""Verify complete draft CI shard and select exact official seed41 native bytes."""
from pathlib import Path
import json,tarfile,hashlib,sys
a=Path(sys.argv[1]);m=Path(sys.argv[2]);task=Path('tasks/factorio-belt-budget-gen3')
manifest=json.loads(m.read_text());assert manifest['model_id']=='factorio-belt-budget-gen3' and manifest['runtime_digest']=='2388891c97' and manifest['span']=='41-42' and manifest['rows']==8 and manifest['native_wins']==2
want=['downloads/recordings/win-41.jsonl.gz','results/traces/win-41-0.jsonl']
with tarfile.open(a,'r:gz') as tf:
 members={j.name:j for j in tf.getmembers()};assert len(members)==len(tf.getmembers())
 assert set(members)==set(manifest['files'])|{'manifest.json'}
 assert all(j.isfile() and j.size<50_000_000 for j in members.values())
 assert json.loads(tf.extractfile(members['manifest.json']).read())==manifest
 for k in want:
  raw=tf.extractfile(members[k]).read();assert len(raw)==manifest['files'][k]['size'] and hashlib.sha256(raw).hexdigest()==manifest['files'][k]['sha256']
  p=task/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
print(manifest['files'][want[0]]['sha256'],manifest['files'][want[1]]['sha256'])
