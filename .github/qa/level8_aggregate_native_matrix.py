"""Verify genuine external matrix artifacts and raw trajectories, then run official strict checker."""
import collections,gzip,hashlib,json,math,shutil,subprocess,sys,tarfile
from pathlib import Path
repo=Path(sys.argv[1]).resolve();model=sys.argv[2];downloads=Path(sys.argv[3]).resolve();out=Path(sys.argv[4]).resolve();out.mkdir(parents=True,exist_ok=True);folder=repo/'tasks'/model;prefix=sys.argv[5] if len(sys.argv)>5 else 'factorio-level8'
sys.path.insert(0,str(repo/'skills/game2sim/scripts'));import trials
spec=trials.load_task(folder);code=trials.code_of(folder,spec);assert not trials.not_committed(folder);expected={'plate':4,'gear':3,'circuit':3,'science':1,'belt':2};records=[];rows={};receipt_counts=collections.Counter();all_raw=[];ticks=0;peaks={};sampled_finger_motor_peak=[0.,0.];sampled_finger_motor_frames=0;traces=folder/'results/traces';traces.mkdir(parents=True,exist_ok=True)
def digest(path,uncompressed=False):
 h=hashlib.sha256();op=gzip.open if uncompressed else open
 with op(path,'rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
for start in range(41,57,2):
 span=f'{start},{start+1}';d=downloads/f'{prefix}-{model}-{span}-compact';r=downloads/f'{prefix}-{model}-{span}-full-raw';s=json.loads((d/'summary.json').read_text());assert s['source']['code']==code and s['seeds']==[start,start+1] and not s['errors'] and len(s['actual_summary'])==8
 actual={ (x['condition'],int(x['seed'])):x for x in s['actual_summary']};assert len(actual)==8
 for row in trials.read_rows(d/'results/trials.csv'):
  c,seed=row['condition'],int(row['seed']);assert row['code']==code and (c,seed) in actual and (c,seed) not in rows;rows[c,seed]=row;x=actual[c,seed];assert x['pass'] and float(row['benchmark_score'])==round(x['benchmark_score'],6);rt=x['rate'];assert not any(rt['arm_effort_overruns']+rt['arm_rate_overruns']+rt['finger_rate_overruns']+rt['roller_rate_overruns']+rt['roller_effort_overruns']);ticks+=rt['ticks'];receipt_counts[c]+=1
  for k in ('arm_peak_Nm','arm_peak_rad_s','finger_peak_m_s','roller_peak_rad_s','roller_peak_Nm'):
   if k not in peaks:peaks[k]=rt[k]
   else:peaks[k]=[max(a,b) for a,b in zip(peaks[k],rt[k])]
  src=d/row['trace_ref'];dst=folder/row['trace_ref'];shutil.copyfile(src,dst);events=[json.loads(z) for z in src.read_text().splitlines() if z.strip()];assert events[-1]['event']=='trial_end'
  if c=='win':
   rec=x['record'];assert rec and rec['scored_subgoals']==5 and rec['scored_units']==13 and rec['finished_recipes']==39 and rec['native_arrivals']>=5 and all(rec['non_grasp_action_counts'].values());path=r/f'win-{seed}.jsonl.gz';assert path.stat().st_size==rec['bytes'] and digest(path)==rec['sha256'] and digest(path,True)==rec['uncompressed_sha256'];actual_events=[];count=0;first=last=None
   with gzip.open(path,'rt') as f:
    for line in f:
     z=json.loads(line);count+=1;actual_events+=z['events'];first=z if first is None else first;last=z
     for j,motor in enumerate(z['joint_motor_Nm_or_N'][-2:]):
      f=abs(float(motor));assert math.isfinite(f) and f<=16.00001, ('finger motor commanded-16N violation',seed,z['t'],j,f);sampled_finger_motor_peak[j]=max(sampled_finger_motor_peak[j],f)
     sampled_finger_motor_frames+=1
   assert count==rec['frames'] and first['t']==0 and last['benchmark_score']==100 and actual_events==events and last['source_score']==x['source_score'];records.append({'seed':seed,'source':s['source'],'manifest':rec,'relative_path':f'recordings/win-{seed}.jsonl.gz'});all_raw.append(path)
assert len(rows)==64 and len(records)==16 and all(receipt_counts[c]==16 for c in ('win','lose','lose_rule_off','shortcut'));trials.write_rows(folder/'results/trials.csv',rows.values())
checker=subprocess.run([sys.executable,str(repo/'skills/game2sim/scripts/check_task.py'),str(folder),'--strict','--write'],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'official-strict.txt').write_text(checker.stdout);print(checker.stdout,flush=True);assert checker.returncode==0
# Preserve each exact source recording unchanged, and compact complete per-win receipt.
with tarfile.open(out/f'{model}-recordings.tar.gz','w:gz',compresslevel=1) as tar:
 for p in sorted(all_raw):tar.add(p,arcname=f'recordings/{p.name}',recursive=False)
 shutil.copyfile(folder/'results/trials.csv',out/'trials.csv');shutil.copyfile(folder/'README.md',out/'README.md')
# Traces are the actual fresh source rows (not other old task traces).
with tarfile.open(out/'actual-traces.tar.gz','w:gz',compresslevel=3) as tar:
 for row in rows.values():tar.add(folder/row['trace_ref'],arcname=row['trace_ref'],recursive=False)
manifest={'model':model,'exact_runtime_digest':code,'actual_conditions':dict(receipt_counts),'native_every_tick_total':ticks,'actual_rate_peaks':peaks,'all_native_limit_overruns':0,'sampled_native_finger_motor_load':{'frames':sampled_finger_motor_frames,'peak_N':sampled_finger_motor_peak,'configured_motor_cap_N':16.,'sampled_overruns':0},'per_win':sorted(records,key=lambda d:d['seed']),'archives':{p.name:{'bytes':p.stat().st_size,'sha256':digest(p)} for p in out.iterdir() if p.is_file()}};(out/'aggregate-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({k:manifest[k] for k in ('model','exact_runtime_digest','actual_conditions','native_every_tick_total','actual_rate_peaks')},indent=2),flush=True)
