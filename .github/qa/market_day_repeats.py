import csv,hashlib,json,os,pathlib,subprocess,sys,tarfile,tempfile
role,task,code=sys.argv[1:];root=pathlib.Path(__file__).resolve().parents[2];folder=root/'tasks'/task
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
assert trials.code_of(folder,trials.load_task(folder))==code
d=pathlib.Path(tempfile.mkdtemp());name=f'market-day-{role}-53309586623-compact-results.tar.gz';p=d/name
subprocess.run(['gh','release','download','game2sim-market-day-native-staging-20270102','-R','2018cx/Game2Sim','-p',name,'--dir',str(d)],check=True)
with tarfile.open(p) as t:
 for m in t:
  k=pathlib.PurePosixPath(m.name);assert not k.is_absolute() and '..' not in k.parts and (m.isfile() or m.isdir())
 t.extractall(d/'ref',filter='data')
ref=d/'ref'
target=next(ref.glob('**/trials.csv'));refrows=list(csv.DictReader(target.open()));assert len(refrows)==64
expected={(int(x['seed']),x['condition']):x for x in refrows}
env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
selected=[]
for seed in [0,9]:
 subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/run_trials.py'),str(folder),'--again','--seeds',str(seed)],env=env,check=True)
 rows=[r for r in csv.DictReader((folder/'results/trials.csv').open()) if int(r['seed'])==seed]
 assert len(rows)==4
 for r in rows:
  old=expected[(seed,r['condition'])]
  fields=['completed','source_score','timed_out','prohibited_action','start','code']
  assert all(r[k]==old[k] for k in fields),(seed,r['condition'],[(k,old[k],r[k]) for k in fields if old[k]!=r[k]])
  newev=[json.loads(x) for x in (folder/r['trace_ref']).read_text().splitlines()]
  oldev=[json.loads(x) for x in (target.parent/pathlib.PurePosixPath(old['trace_ref']).relative_to('results')).read_text().splitlines()]
  assert newev==oldev,(seed,r['condition'],newev[-1],oldev[-1])
  selected.append({'seed':seed,'condition':r['condition'],'source_score':r['source_score'],'completed':r['completed'],'start':r['start'],'actual_trace_sha256':hashlib.sha256((folder/r['trace_ref']).read_bytes()).hexdigest(),'exact_events_equal':True})
receipt={'role':role,'code':code,'separate_actual_calls':[0,9],'compared':selected,'reference_run':53309586623,'source_commit':os.environ['GITHUB_SHA'],'actual_run':os.environ['GITHUB_RUN_ID']}
out=d/f'market-day-{role}-independent-repeats-{os.environ["GITHUB_RUN_ID"]}.json';out.write_text(json.dumps(receipt,indent=2))
print('ACTUAL_INDIVIDUAL_REPEATS_OK',json.dumps(receipt),flush=True)
subprocess.run(['gh','release','upload','game2sim-market-day-native-staging-20270102','-R','2018cx/Game2Sim',str(out)],check=True)
