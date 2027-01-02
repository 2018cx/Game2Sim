"""Run actual native physical conditions once and format real results with official Game2Sim row logic; no synthetic trials."""
import collections,gzip,hashlib,json,math,os,subprocess,sys
from pathlib import Path
repo=Path(sys.argv[1]).resolve();folder=(repo/'tasks'/sys.argv[2]).resolve();seeds=[int(v) for v in sys.argv[3].split(',')];dest=Path(sys.argv[4]).resolve();dest.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(repo/'skills/game2sim/scripts'))
import trials,run_trials
spec=trials.load_task(folder);version={'commit':trials.commit_of(folder) or 'no-git','code':trials.code_of(folder,spec)}
assert not trials.not_committed(folder),(folder,trials.not_committed(folder));print('EXACT_SOURCE',version,flush=True)
CONDITIONS=trials.conditions_of(spec);assert set(CONDITIONS)=={'win','lose','lose_rule_off','shortcut'}
rows=[];summary=[];errors=[]
raw=dest/'raw';raw.mkdir(exist_ok=True);traces=dest/'results/traces';traces.mkdir(parents=True,exist_ok=True)
for seed in seeds:
 for c,(plan,off) in CONDITIONS.items():
  print('ACTUAL',folder.name,seed,c,flush=True);d=dest/'native'/f'{c}-{seed}';d.mkdir(parents=True,exist_ok=True);env=os.environ.copy();env.pop('GAME2SIM_CAPTURE_DIR',None)
  if c=='win':env['GAME2SIM_CAPTURE_DIR']=str(raw)
  command=[sys.executable,str(repo/'.github/qa/level8_control_rate_pilot.py'),str(folder),str(seed),str(d),c]
  with (d/'native-pilot.log').open('w') as log:done=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,env=env)
  if done.returncode:
   errors.append({'seed':seed,'condition':c,'process_exit':done.returncode});print('FAILED_NATIVE_PROCESS',seed,c,done.returncode,flush=True);continue
  a=json.loads((d/'actual-trial.json').read_text());rates=json.loads((d/'native-rate-receipt.json').read_text());row,trace=run_trials.play(lambda real_plan,real_seed,real_off:a,spec,(c,plan,off,seed,0),version);assert trace and row['condition']==c
  (dest/row['trace_ref']).write_text(trace);rows.append(row)
  goals=collections.Counter(e['material'] for e in a['events'] if e['event']=='delivered');events=collections.Counter(e['event'] for e in a['events']);expected={'plate':4,'gear':3,'circuit':3,'science':1,'belt':2};good=True
  if c in ('win','lose_rule_off'):good=a['completed'] and goals==expected and a['benchmark_score']==100 and events['native_conveyor_arrival']>=5
  elif c=='lose':good=not a['completed'] and a['timed_out'] and a['source_score']==0 and math.isclose(a['benchmark_score'],100*11/13) and goals=={k:v for k,v in expected.items() if k!='belt'} and a['seconds']==1500 and events['native_conveyor_arrival']>=5
  else:good=not a['completed'] and a['benchmark_score']==0 and not goals and events['unprocessed_delivery']>=3
  good_rate=not any(rates['arm_effort_overruns']+rates['arm_rate_overruns']+rates['finger_rate_overruns']+rates['roller_rate_overruns']+rates['roller_effort_overruns'])
  record=None
  if c=='win' and a['completed']:
   path=raw/f'win-{seed}.jsonl.gz';assert path.is_file();gzsha=hashlib.sha256();content=hashlib.sha256();first=last=None;frames=0;native_contact=0;roller_peak=0.;recorded_goals=collections.Counter();arrival=0
   with path.open('rb') as f:
    for block in iter(lambda:f.read(1<<20),b''):gzsha.update(block)
   with gzip.open(path,'rb') as f:
    for line in f:
     content.update(line);frame=json.loads(line);first=frame if first is None else first;last=frame;frames+=1
     roller_peak=max(roller_peak,max(map(abs,frame['conveyor_roller_rad_s']),default=0));native_contact+=len(frame['contacts'])
     for e in frame['events']:
      if e['event']=='delivered':recorded_goals[e['material']]+=1
      if e['event']=='native_conveyor_arrival':arrival+=1
   assert first['t']==0 and last['benchmark_score']==100 and recorded_goals==expected and arrival>=5 and native_contact>0 and roller_peak>1 and abs(last['t']-a['seconds'])<.02
   assert events['furnace_access_opened']>=1 and events['output_drawer_pulled']>=1 and events['selector_pressed']>=1
   assert events['recipe_finished']==39
   record={'path':str(path.relative_to(dest)),'bytes':path.stat().st_size,'sha256':gzsha.hexdigest(),'uncompressed_sha256':content.hexdigest(),'frames':frames,'end_t':last['t'],'contact_entries':native_contact,'roller_peak_rad_s':roller_peak,'native_arrivals':arrival,'scored_subgoals':len(recorded_goals),'scored_units':sum(recorded_goals.values()),'non_grasp_action_counts':{k:events[k] for k in ('furnace_access_opened','output_drawer_pulled','selector_pressed')},'finished_recipes':events['recipe_finished']}
  summary.append({'seed':seed,'condition':c,'completed':a['completed'],'seconds':a['seconds'],'source_score':a['source_score'],'benchmark_score':a['benchmark_score'],'actual_typed_shipments':goals,'actual_event_counts':events,'rate':{k:v for k,v in rates.items() if k!='overshoot_witnesses'},'record':record,'pass':good and good_rate});print('NATIVE_RESULT',folder.name,seed,c,'score',a['benchmark_score'],'rate_pass',good_rate,'condition_pass',good,flush=True)
  if not (good and good_rate):errors.append({'seed':seed,'condition':c,'condition_pass':good,'rate_pass':good_rate})
trials.write_rows(dest/'results/trials.csv',rows);(dest/'summary.json').write_text(json.dumps({'source':version,'model':folder.name,'seeds':seeds,'actual_summary':summary,'errors':errors},indent=2)+'\n');print('ACTUAL_SUMMARY',folder.name,len(rows),len(errors),flush=True);assert len(rows)==len(seeds)*4 and not errors,errors
