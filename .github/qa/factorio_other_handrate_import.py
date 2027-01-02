"""Verify exact branch artifacts prior to aggregation or separate media proof."""
from pathlib import Path
import csv, hashlib, io, json, os, re, sys, tarfile
root=Path(__file__).resolve().parents[2]
model=os.environ['GAME2SIM_MODEL']
role='first' if model=='factorio-belt-budget' else 'second'
assert model in ('factorio-belt-budget','factorio-belt-budget-xarm6')
task=root/'tasks'/model
prefix='factorio-panda-handrate' if role=='first' else 'factorio-xarm6-handrate-c6602d'
narm=7 if role=='first' else 6
caps=[87]*4+[12]*3 if role=='first' else [50,50,32,32,32,20]
native_speed=2.10 if role=='first' else 2.4
sys.path.insert(0,str(root/'skills/game2sim/scripts'))
import trials
from factorio_audit_review_b import audit_seed
code='7a58f43c13' if role=='first' else 'c6602d7598'
source='b2bacc215261e475d363655e44e0631eeca00a4f'
assert trials.code_of(task,trials.load_task(task))==code
op,incoming=sys.argv[1:];incoming=Path(incoming)
assert op in ('all','media')
allrows=[];wins=[];motors=[]
sha=lambda b:hashlib.sha256(b).hexdigest()
expected={'win':(1,4,100,''),'lose':(0,0,0,''),'lose_rule_off':(1,4,100,''),'shortcut':(0,0,0,'unprocessed_delivery')}
spans=[f'{i}-{i+1}' for i in range(41,57,2)] if op=='all' else ['41-42']
for span in spans:
 pre=f'{prefix}-{span}'
 m=json.loads((incoming/f'{pre}.manifest.json').read_text())
 assert m['span']==span and m['source_commit']==source and m['runtime_digest']==code and m['native_wins']==2 and m['model_id']==task.name and m['rows']==8
 low,high=map(int,span.split('-'))
 with tarfile.open(incoming/f'{pre}.tar.gz','r:gz') as f:
  members={j.name:j for j in f.getmembers()}
  assert len(members)==len(f.getmembers()) and set(members)==set(m['files'])|{'manifest.json'}
  assert all(j.isfile() and 0<j.size<20_000_000 for j in members.values())
  assert json.loads(f.extractfile(members['manifest.json']).read())==m
  for name,meta in m['files'].items():
   assert name=='results/trials.csv' or name=='downloads/recordings/oem-applied-motor.jsonl' or re.fullmatch(r'results/traces/(win|lose|lose_rule_off|shortcut)-\d+-0\.jsonl|downloads/recordings/win-\d+\.jsonl\.gz',name)
   raw=f.extractfile(members[name]).read()
   assert meta=={'size':len(raw),'sha256':sha(raw)}
   if name=='results/trials.csv':
    rows=list(csv.DictReader(io.StringIO(raw.decode())))
   elif name.endswith('oem-applied-motor.jsonl'):
    motor=[json.loads(l) for l in raw.splitlines()]
   elif op=='all' or name.endswith(('win-41.jsonl.gz','win-41-0.jsonl','lose-41-0.jsonl')):
    file=task/name;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(raw)
 assert m['motor_audit']==motor and len(motor)==len(rows)==8
 assert {(r['condition'],int(r['seed'])) for r in rows}=={(c,s) for c in expected for s in (low,high)}
 for (seed,c),mm in zip(((seed,c) for seed in (low,high) for c in expected),motor):
  row=next(r for r in rows if r['condition']==c and int(r['seed'])==seed)
  assert row['code']==code and row['commit']==source[:7] and row['timed_out']=='0' and row['trial']=='0'
  assert (int(row['completed']),float(row['source_score']),float(row['benchmark_score']),row['prohibited_action'])==expected[c]
  assert (mm['seed'],int(mm['completed']),mm['source_score'],mm['benchmark_score'])==(seed,*expected[c][:3])
  assert mm['force_overruns']==mm['speed_overruns']==[0]*narm and mm['finger_speed_overruns']==[0]*2 and mm['solver_ticks']==mm['arm_motion_ticks']+36 and mm['active_command_caps_Nm']==caps
  assert not mm['timed_out'] and len(mm['max_motor_Nm'])==len(mm['max_abs_rad_s'])==narm
  assert all(v<=c+1e-8 for v,c in zip(mm['max_motor_Nm'],caps))
  assert all(v<=native_speed+1e-8 for v in mm['max_abs_rad_s'])
  assert all(v<=.05+1e-8 for v in mm['finger_max_abs_m_s'])
  assert abs(mm['ended_sim_s']-float(row['seconds']))<=.001 and len({r['start'] for r in rows if int(r['seed'])==seed})==1
  motors.append({**mm,'condition':c})
  if c=='win' and (op=='all' or seed==41):
   proof=audit_seed(task,role,seed,task/row['trace_ref'],task/'downloads/recordings'/f'win-{seed}.jsonl.gz')
   assert proof==next(entry['evidence'] for entry in m['wins'] if entry['seed']==seed)
   wins.append(next(entry for entry in m['wins'] if entry['seed']==seed))
 allrows.extend(rows)
if op=='media':
 rec=task/'downloads/recordings/win-41.jsonl.gz'; trace=task/'results/traces/win-41-0.jsonl'
 print(sha(rec.read_bytes()),sha(trace.read_bytes()));sys.exit()
trials.write_rows(task/'results/trials.csv',allrows)
audit={'runtime_digest':code,'model_id':model,'role':role,'caps_Nm':caps,'native_speed_rad_s':native_speed,'matrix_validation_run':53262184684,'source_commit':source,'rows':len(allrows),'wins':len(wins),
       'solver_ticks':sum(m['solver_ticks'] for m in motors),
       'max_actual_motor_Nm':[max(m['max_motor_Nm'][i] for m in motors) for i in range(narm)],
       'max_actual_rad_s':[max(m['max_abs_rad_s'][i] for m in motors) for i in range(narm)],
       'max_actual_finger_m_s':[max(m['finger_max_abs_m_s'][i] for m in motors) for i in range(2)],
       'trace_rows':motors,'review_b_wins':wins}
assert len(allrows)==64 and len(wins)==16
out=root/'other-handrate-aggregate';out.mkdir(exist_ok=True)
(out/f'{role}-motor-review-b.json').write_text(json.dumps(audit,indent=2)+'\n')
print({k:v for k,v in audit.items() if k not in ('trace_rows','review_b_wins')})
