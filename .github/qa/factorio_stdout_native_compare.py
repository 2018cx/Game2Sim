"""Bind genuinely regenerated current trials and native recordings to prior evidence."""
import csv,gzip,hashlib,json,os,sys,tarfile
from pathlib import Path
root=Path(__file__).resolve().parents[2];model=os.environ['GAME2SIM_MODEL'];task=root/'tasks'/model
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
span=os.environ['GAME2SIM_SPAN']; lo,hi=map(int,span.split('-')); seeds=list(range(lo,hi+1)); code=os.environ['GAME2SIM_CODE']; previous=os.environ['GAME2SIM_OLD_CODE']
assert trials.code_of(task,trials.load_task(task))==code
prior=Path('/tmp/factorio-prior'); captures=Path('/tmp/factorio-current-native'); out=Path('factorio-stdout-proof');out.mkdir(exist_ok=True)
def digest(f):
 h=hashlib.sha256()
 for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
 return h.hexdigest()
def fhash(p):
 with p.open('rb') as f:return digest(f)
def gz_digest(p):
 with gzip.open(p,'rb') as f:return digest(f)
old={};new={}
for p,d in [(prior/'trials.csv',old),(task/'results/trials.csv',new)]:
 for r in csv.DictReader(p.open()):
  k=(int(r['seed']),r['condition'],r['trial']);assert k not in d;d[k]=r
assert set(old)==set(new) and len(old)==64
chosen={k for k in new if k[0] in seeds};assert len(chosen)==8
proof=[]
for k in sorted(chosen):
 a,b=old[k],new[k];assert a['code']==previous and b['code']==code
 other={n:(a[n],b[n]) for n in a if n not in ('commit','code') and a[n]!=b[n]};assert not other,(k,other)
 p=prior/a['trace_ref'];q=task/b['trace_ref'];h=fhash(p);assert h==fhash(q),(k,h,fhash(q))
 proof.append({'seed':k[0],'condition':k[1],'trial':int(k[2]),'official_trace_ref':b['trace_ref'],'old_trace_sha256':h,'current_trace_sha256':h,'all_nonsource_row_fields_identical':True})
raw=[]
with tarfile.open('/tmp/factorio-old-recordings.tar.gz','r:gz') as tf:
 for s in seeds:
  candidates=[m for m in tf.getmembers() if m.isfile() and Path(m.name).name==f'win-{s}.jsonl.gz'];assert len(candidates)==1,(s,[m.name for m in candidates]);m=candidates[0]
  with tf.extractfile(m) as f:
   with gzip.GzipFile(fileobj=f) as g:prior_digest=digest(g)
  fresh=captures/f'win-{s}.jsonl.gz';actual=gz_digest(fresh);assert prior_digest==actual,(s,prior_digest,actual)
  raw.append({'seed':s,'condition':'win','prior_archive_member':m.name,'uncompressed_prior_sha256':prior_digest,'uncompressed_current_sha256':actual,'current_compressed_sha256':fhash(fresh),'identical_native_recording_bytes_after_gzip':True})
if 41 in seeds and os.environ.get('GAME2SIM_LOSS_RAW'):
 p=Path('/tmp/factorio-old-lose-41.jsonl.gz');q=Path(os.environ['GAME2SIM_LOSS_RAW']);h=gz_digest(p);actual=gz_digest(q);assert h==actual,(model,'loss',h,actual)
 raw.append({'seed':41,'condition':'lose','prior_archive_member':p.name,'uncompressed_prior_sha256':h,'uncompressed_current_sha256':actual,'current_compressed_sha256':fhash(q),'identical_native_recording_bytes_after_gzip':True})
rate=[json.loads(line) for line in Path(os.environ['GAME2SIM_RECEIPT']).read_text().splitlines()];assert len(rate)==8 and all(r['solver_ticks']>0 and not any(r['arm_force_overruns']+r['arm_speed_overruns']+r['finger_speed_overruns']) for r in rate)
for i,s in enumerate(seeds):
 for j,c in enumerate(('win','lose','lose_rule_off','shortcut')):
  r=rate[4*i+j];x=new[(s,c,'0')];assert r['seed']==s and r['completed']==(x['completed']=='1') and r['timed_out']==(x['timed_out']=='1') and float(x['source_score'])==r['source_score'] and float(x['benchmark_score'])==r['benchmark_score'];r['condition']=c
with (out/'current-trials.csv').open('w') as f:
 wr=csv.DictWriter(f,fieldnames=list(next(iter(new.values()))));wr.writeheader();wr.writerows(new[k] for k in sorted(chosen))
for r in proof:
 p=task/r['official_trace_ref'];q=out/p.name;q.write_bytes(p.read_bytes())
(out/'proof.json').write_text(json.dumps({'model':model,'current_code':code,'prior_code':previous,'span':span,'official_8_trial_rows':proof,'raw_gzip_byte_equivalence':raw,'every_solver_tick_audit':rate,'prior_recordings_archive_sha256':fhash(Path('/tmp/factorio-old-recordings.tar.gz'))},indent=2)+'\n')
print(model,span,'8 actual official rows and exact traces reproduced;',len(raw),'native recording contents identical; ticks',sum(r['solver_ticks'] for r in rate),flush=True)
