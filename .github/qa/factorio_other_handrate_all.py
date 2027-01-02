"""Actual exact Kinova Gen3 native shards; validate official rows and full raw wins before export."""
from pathlib import Path
import csv,gzip,hashlib,json,os,subprocess,sys,tarfile
root=Path(__file__).resolve().parents[2]
model=os.environ['GAME2SIM_MODEL'];code=os.environ['GAME2SIM_OEM_CODE']
role='first' if model=='factorio-belt-budget' else 'second'
prefix='factorio-panda-handrate' if role=='first' else 'factorio-xarm6-handrate-c6602d'
narm=7 if role=='first' else 6
folder=root/'tasks'/model
sys.path.insert(0,str(root/'skills/game2sim/scripts'))
import trials
from factorio_audit_review_b import audit_seed
span,condtext=sys.argv[1:]
jobs={f'{i}-{i+1}':'win,lose,lose_rule_off,shortcut' for i in range(41,57,2)}
assert jobs[span]==condtext
assert trials.code_of(folder,trials.load_task(folder))==code
lo,hi=map(int,(span+'-'+span if '-' not in span else span).split('-'))
seeds=range(lo,hi+1);conditions=condtext.split(',')
table=folder/'results/trials.csv'
assert not table.exists() or not trials.read_rows(table),'CI evidence is not isolated'
rawdir=folder/'downloads/recordings';rawdir.mkdir(parents=True,exist_ok=True)
assert not list(rawdir.glob('win-*.jsonl.gz'))
receipt=rawdir/'oem-applied-motor.jsonl'
assert not receipt.exists()
env={**os.environ,'GAME2SIM_OEM_RECEIPT':str(receipt),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','GAME2SIM_CAPTURE_DIR':str(rawdir)}
subprocess.run([sys.executable,str(root/'.github/qa/factorio_other_handrate_runner.py'),str(folder),'--again','--only',condtext,'--seeds',str(lo)+'-'+str(hi),'--repeats','1'],env=env,check=True)
assert trials.code_of(folder,trials.load_task(folder))==code
rows=trials.read_rows(table)
assert len(rows)==len(seeds)*len(conditions) and {(r['condition'],int(r['seed'])) for r in rows}=={(c,s) for c in conditions for s in seeds}
expected={'win':(1,4,100,''),'lose':(0,0,0,''),'lose_rule_off':(1,4,100,''),'shortcut':(0,0,0,'unprocessed_delivery')}
files=[table,receipt];audit=[]
motor=[json.loads(line) for line in receipt.read_text().splitlines()]
assert len(motor)==len(rows)
ordered=[(s,c) for s in seeds for c in conditions]
for (s,c),m in zip(ordered,motor):
 assert (m['seed'],int(m['completed']),m['source_score'],m['benchmark_score'])==(s,*expected[c][:3]),(s,c,m)
 assert not m['timed_out'] and m['force_overruns']==m['speed_overruns']==[0]*narm and m['finger_speed_overruns']==[0]*2 and m['solver_ticks']==m['arm_motion_ticks']+36
 row=next(r for r in rows if r['condition']==c and int(r['seed'])==s)
 assert abs(m['ended_sim_s']-float(row['seconds']))<=.001
for s in seeds:
 assert len({r['start'] for r in rows if int(r['seed'])==s})==1
for r in rows:
 c,s=r['condition'],int(r['seed']); e=expected[c]
 assert r['task_id']==model and r['code']==code and r['trial']=='0' and r['timed_out']=='0'
 assert (int(r['completed']),float(r['source_score']),float(r['benchmark_score']),r['prohibited_action'])==e
 assert r['trace_ref']==f'results/traces/{c}-{s}-0.jsonl'
 trace=folder/r['trace_ref'];events=[json.loads(l) for l in trace.read_text().splitlines()]
 assert events[-1]['event']=='trial_end' and events[-1]['completed']==bool(e[0]) and abs(events[-1]['t']-float(r['seconds']))<=.001
 assert ('unprocessed_delivery' in [x['event'] for x in events])==(c=='shortcut')
 files.append(trace)
 if c=='win':
  raw=rawdir/f'win-{s}.jsonl.gz'
  item=audit_seed(folder,role,s,trace,raw)
  audit.append({'model_id':model,'seed':s,'subgoals':item['scored_subgoals_lower_bound'],'action_kinds':['opening','pulling','pressing'],'trace_ref':r['trace_ref'],'evidence':item})
  files.append(raw)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=root/'other-handrate-ci-out';out.mkdir(exist_ok=True)
manifest={'model_id':model,'runtime_digest':code,'span':span,'conditions':conditions,'rows':len(rows),'native_wins':len(audit),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'files':{str(p.relative_to(folder)): {'size':p.stat().st_size,'sha256':sha(p)} for p in files},'wins':audit,'motor_audit':motor}
manifestpath=out/f'{prefix}-{span}.manifest.json';manifestpath.write_text(json.dumps(manifest,indent=2)+'\n')
bundle=out/f'{prefix}-{span}.tar.gz'
with tarfile.open(bundle,'w:gz') as tf:
 for p in sorted(set(files)):tf.add(p,arcname=str(p.relative_to(folder)),recursive=False)
 tf.add(manifestpath,arcname='manifest.json',recursive=False)
print(f'OTHER_HANDRATE_NATIVE_RECEIPT {span} {code} {len(rows)} {len(audit)} {bundle.stat().st_size} {sha(bundle)}',flush=True)
print(json.dumps({'authoritative_actual_rows':len(rows),'native_wins':len(audit),'archive_sha256':sha(bundle)}),flush=True)
