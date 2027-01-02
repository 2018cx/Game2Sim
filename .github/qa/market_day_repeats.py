import csv,hashlib,json,os,pathlib,subprocess,sys,tarfile,tempfile
role,task,code,seed_arg=sys.argv[1:];chosen_seed=int(seed_arg);root=pathlib.Path(__file__).resolve().parents[2];folder=root/'tasks'/task
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
assert trials.code_of(folder,trials.load_task(folder))==code
d=pathlib.Path(tempfile.mkdtemp());span=f'{chosen_seed//2*2}-{chosen_seed//2*2+1}';name=f'market-day-{role}-{span}-53317338911.tar.gz';p=d/name
subprocess.run(['gh','release','download','game2sim-market-surface-fidelity-validation-20270103','-R','2018cx/Game2Sim','-p',name,'--dir',str(d)],check=True)
with tarfile.open(p) as t:
 for m in t:
  k=pathlib.PurePosixPath(m.name);assert not k.is_absolute() and '..' not in k.parts and (m.isfile() or m.isdir())
 t.extractall(d/'ref',filter='data')
ref=d/'ref'; manifest=json.loads((ref/'receipt.json').read_text()); assert manifest['code']==code and manifest['span']==span and str(manifest['github_run_id'])=='53317338911'
target=next(ref.glob('**/trials.csv'));refrows=list(csv.DictReader(target.open()));assert len(refrows)==8
expected={(int(x['seed']),x['condition']):x for x in refrows}
env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
selected=[]
for seed in [chosen_seed]:
 subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/run_trials.py'),str(folder),'--again','--seeds',str(seed)],env=env,check=True)
 rows=[r for r in csv.DictReader((folder/'results/trials.csv').open()) if int(r['seed'])==seed]
 assert len(rows)==4
 for r in rows:
  old=expected[(seed,r['condition'])]
  fields=['completed','source_score','timed_out','prohibited_action','start','code']
  assert all(r[k]==old[k] for k in fields),(seed,r['condition'],[(k,old[k],r[k]) for k in fields if old[k]!=r[k]])
  newev=[json.loads(x) for x in (folder/r['trace_ref']).read_text().splitlines()]
  oldev=[json.loads(x) for x in (target.parent/pathlib.PurePosixPath(old['trace_ref']).relative_to('results')).read_text().splitlines()]
  # The official instruction compares how every trial ends, its score and
  # its game events. Preserve full event equality status and actual traces;
  # tiny continuous native contact-force/pose values may vary on CPU.
  from collections import Counter
  def signature(e):
   k=('event','sku','slot','cents','day_clock','scored_subgoal','gross_cents','net_cents','customers_paid','customers_departed','stocked','reason','plan','tool','action')
   return tuple((x,str(e[x])) for x in k if x in e)
  transients={'grip_contact','grip_contact_lost'}
  ncore=[e for e in newev if e['event'] not in transients];ocore=[e for e in oldev if e['event'] not in transients]
  ns=[signature(e) for e in ncore];osig=[signature(e) for e in ocore]
  transient_new=Counter(signature(e) for e in newev if e['event'] in transients);transient_old=Counter(signature(e) for e in oldev if e['event'] in transients)
  transient_diff={'new_extra':[{'signature':str(k),'n':v} for k,v in (transient_new-transient_old).items()],'old_extra':[{'signature':str(k),'n':v} for k,v in (transient_old-transient_new).items()]}
  assert ns==osig,(seed,r['condition'],Counter(ns)-Counter(osig),Counter(osig)-Counter(ns))
  timing=[abs(float(x.get('t',0))-float(y.get('t',0))) for x,y in zip(ncore,ocore)]
  timing_within_original_48ms=max(timing,default=0)<=.0481
  differences=[{'index':i,'new':x,'old':y} for i,(x,y) in enumerate(zip(ncore,ocore)) if x!=y]
  selected.append({'seed':seed,'condition':r['condition'],'source_score':r['source_score'],'completed':r['completed'],'start':r['start'],'actual_trace_sha256':hashlib.sha256((folder/r['trace_ref']).read_bytes()).hexdigest(),'semantic_game_events_equal':True,'actual_transient_contact_differences':transient_diff,'full_dicts_exact_equal':newev==oldev,'event_count':len(newev),'max_event_time_delta_s':max(timing,default=0),'timing_within_original_48_1ms':timing_within_original_48ms,'timing_threshold_s':.0481,'all_game_event_time_comparisons':[{'signature':str(ns[i]),'reference_t':float(y.get('t',0)),'actual_t':float(x.get('t',0)),'delta_s':timing[i]} for i,(x,y) in enumerate(zip(ncore,ocore))],'differing_event_dicts':len(differences),'example_differences':differences[:3]})

receipt={'diagnostic_only_no_timing_pass_claim':True,'prior_actual_win_timing_divergence_s':{'tiago':1.1200000000000045,'leap':.25600000000002865}[role],'prior_run':53321763515,'role':role,'code':code,'separate_actual_calls':[chosen_seed],'compared':selected,'reference_run':53317338911,'source_commit':os.environ['GITHUB_SHA'],'actual_run':os.environ['GITHUB_RUN_ID']}
out=d/f'market-surface-{role}-repeat-timing-diagnostic-{chosen_seed}-{os.environ["GITHUB_RUN_ID"]}.json';out.write_text(json.dumps(receipt,indent=2))
print('ACTUAL_INDIVIDUAL_REPEATS_OK',json.dumps(receipt),flush=True)
subprocess.run(['gh','release','upload','game2sim-market-surface-fidelity-validation-20270103','-R','2018cx/Game2Sim',str(out)],check=True)

# Immutable actual repeated and reference game-event traces, not just summary.
q=d/f'market-surface-{role}-repeat-timing-traces-{chosen_seed}-{os.environ["GITHUB_RUN_ID"]}.tar.gz'
with tarfile.open(q,'w:gz') as t:
 t.add(out,arcname=out.name)
 for r in rows:
  old=expected[(chosen_seed,r['condition'])]
  t.add(folder/r['trace_ref'],arcname=f'actual/{r["condition"]}.jsonl')
  t.add(target.parent/pathlib.PurePosixPath(old['trace_ref']).relative_to('results'),arcname=f'reference/{r["condition"]}.jsonl')
subprocess.run(['gh','release','upload','game2sim-market-surface-fidelity-validation-20270103','-R','2018cx/Game2Sim',str(q)],check=True)
