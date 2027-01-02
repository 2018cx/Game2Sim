"""Render actual best blind-model trajectory with its true plan label."""
import hashlib,json,gzip,pathlib,sys
from env.market import Market
from render_review import play
raw=pathlib.Path(sys.argv[1]);label=sys.argv[2];out=pathlib.Path(sys.argv[3]);out.parent.mkdir(parents=True,exist_ok=True)
m=Market(0)
try:play(m,raw,out,label,0)
finally:m.close()
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
with gzip.open(raw,'rt') as f:
 n=0;last=None
 for line in f:last=json.loads(line);n+=1
manifest={'label':label,'raw_sha256':sha(raw),'media_sha256':sha(out),'frames_sha256':sha(out.with_suffix('.frames.json')),'actual_states':n,'actual_final_time':last['t'],'actual_gross_cents':last['score_cents'],'actual_day_state':last['day_state'],'actual_terminal_events':last['events']}
out.with_suffix('.receipt.json').write_text(json.dumps(manifest,indent=2))
