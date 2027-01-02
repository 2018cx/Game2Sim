"""Exact standard runner validation shard; preserves failure evidence."""
import csv,gzip,hashlib,json,os,pathlib,subprocess,sys
model,span,out=sys.argv[1:];root=pathlib.Path(__file__).resolve().parents[2]
taskid='house-flipper-2-utility-room'+('' if model=='panda' else '-'+model)
folder=root/'tasks'/taskid;out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);raw=out/'recordings';raw.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
code=trials.code_of(folder,trials.load_task(folder))
seeds=range(int(span.split('-')[0]),int(span.split('-')[1])+1)
env={**os.environ,'HOUSE_VALIDATION_RAW':str(raw.resolve()),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
proc=subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/run_trials.py'),str(folder),'--again','--seeds',span],env=env)
fail=[];details=[]
if proc.returncode:fail.append('standard runner return code '+str(proc.returncode))
table=folder/'results/trials.csv'
rows=list(csv.DictReader(table.open())) if table.exists() else []
expect={'win':(True,100.0),'lose':(False,100*11/14),'lose_rule_off':(True,100.0),'shortcut':(False,100*2/14)}
torque={'panda':[87,87,87,87,12,12,12,20,20],'iiwa':[140,140,120,110,70,32,32,20,20],'xarm6':[50,50,32,32,32,20,20,20]}[model]
actual={(r['condition'],int(r['seed'])) for r in rows}
if actual!={(c,s) for c in expect for s in seeds}:fail.append('coverage mismatch '+str(actual))
for seed in seeds:
  cases={}
  for c,(completed,score) in expect.items():
    p=raw/f'{c}-{seed:02}.native.json'
    if not p.exists():fail.append(f'{seed}/{c}: missing native receipt');continue
    d=json.loads(p.read_text());cases[c]=d
    if bool(d['completed'])!=completed or abs(d['score']-score)>1e-6:fail.append(f'{seed}/{c}: completion/score {d["completed"]}/{d["score"]} expected {completed}/{score}')
    if any(d['native_joint_rate_excess']):fail.append(f'{seed}/{c}: joint rate exceed {d["native_joint_rate_excess"]}')
    if any(a>b+1e-6 for a,b in zip(d['native_motor_torque_peaks'],torque)):fail.append(f'{seed}/{c}: actuator torque exceed {d["native_motor_torque_peaks"]}')
    if d['all_wheel_motor_torque_peak']>2.000001 or d['all_wheel_rate_peak']>7.8001 or d['all_base_linear_speed_peak']>.1301 or d['all_base_yaw_rate_peak']>.8001:fail.append(f'{seed}/{c}: base actuator limit exceed')
    if c!='shortcut' and len(d['physical_covered_cells'])!=9:fail.append(f'{seed}/{c}: incomplete native coverage')
    if c=='win' and not(d['submitted'] and len(d['prop_goals'])==3 and len(d['portal_crossings'])==2):fail.append(f'{seed}/{c}: physical terminal missing')
    if c=='shortcut' and (d['physical_covered_cells'] or d['prop_goals']):fail.append(f'{seed}/{c}: shortcut wrongly credited')
    soft=d.get('soft_bedding_audit',{})
    if set(soft)!={'mattress','quilt','pillow'}:fail.append(f'{seed}/{c}: missing native bedding')
    for name,v in soft.items():
      if v['contact_samples_at_30hz']<10 or v['peak_normal_contact_N']<=0.005 or v['peak_relative_spring_deflection_m']<=0:fail.append(f'{seed}/{c}: no actual soft bedding support/deformation {name}')
      if any(not(-.35<=pt[0]<=.55 and .50<=pt[1]<=1.2 and .02<=pt[2]<=.65) for pt in v['terminal_xyz']):fail.append(f'{seed}/{c}: soft bedding unstable {name}')

    details.append({'seed':seed,'condition':c,'completed':d['completed'],'score':d['score'],'trace_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
  if {'lose','lose_rule_off'}<=cases.keys():
    a,b=cases['lose'],cases['lose_rule_off']
    for k in ('native_steps','physical_covered_cells','prop_positions','native_joint_rate_peaks','native_motor_torque_peaks','portal_crossings','button_contact_ticks','max_button_displacement'):
      if a[k]!=b[k]:fail.append(f'{seed}: rule-off changed actual physics {k}')
  rp=raw/f'win-{seed:02}.jsonl.gz'
  if not rp.exists():fail.append(f'{seed}: missing full native win recording')
  else:
    n=0;last=None
    with gzip.open(rp,'rt') as f:
      for line in f:last=json.loads(line);n+=1
    if not(last and set(last.get('soft_bedding_nodes',{}))=={'mattress','quilt','pillow'} and n>100 and last['action'].get('tool')=='terminal' and last['action'].get('submitted') and len(last['score_goals'])==9 and len(last['object_goals'])==3 and len(last['portal_state'])==2):fail.append(f'{seed}: full native trace terminal mismatch')
for seed in seeds:
  if len({r['start'] for r in rows if int(r['seed'])==seed})!=1:fail.append(f'{seed}: start mismatch')
if folder.joinpath('results').exists():
 import shutil;shutil.copytree(folder/'results',out/'results',dirs_exist_ok=True)
manifest={'model':model,'span':span,'official_code':code,'original_source_sha256':(folder/'env/original-source.sha256').read_text().strip(),'portable_driver_sha256':hashlib.sha256((folder/'env/mission.py').read_bytes()).hexdigest(),'github_sha':os.getenv('GITHUB_SHA'),'github_run_id':os.getenv('GITHUB_RUN_ID'),'rows':len(rows),'expected_rows':4*len(seeds),'passed':not fail,'failures':fail,'actual_cases':details}
(out/'receipt.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest))
sys.exit(bool(fail))
