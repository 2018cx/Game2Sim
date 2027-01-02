"""Run exact native Factorio non-winning conditions and export compact scored event receipts."""
import base64,csv,hashlib,io,json,os,pathlib,subprocess,sys,tarfile
root=pathlib.Path(__file__).resolve().parents[2]; model,span,expected=sys.argv[1:];folder=root/'tasks'/model
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
code=trials.code_of(folder,trials.load_task(folder));assert code==expected,(code,expected)
seeds=list(range(int(span.split('-')[0]),int(span.split('-')[1])+1));(folder/'results').mkdir(exist_ok=True)
env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
for k in ('GAME2SIM_CAPTURE_DIR','GAME2SIM_VIDEO_CAPTURE_DIR'):env.pop(k,None)
subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/run_trials.py'),str(folder),'--again','--only','lose,lose_rule_off,shortcut','--seeds',span],env=env,check=True)
rows=list(csv.DictReader((folder/'results/trials.csv').open())); expected_conditions={'lose':(0,0,0,''),'lose_rule_off':(1,4,100,''),'shortcut':(0,0,0,'unprocessed_delivery')}
assert {(r['condition'],int(r['seed'])) for r in rows}=={(c,s) for c in expected_conditions for s in seeds};assert len(rows)==len(seeds)*3
for r in rows:
 c,s=r['condition'],r['seed'];e=expected_conditions[c];assert r['code']==expected and int(r['trial'])==0 and (int(r['completed']),int(r['timed_out']),int(float(r['source_score'])),float(r['benchmark_score']),r['prohibited_action'])==(e[0],0,e[1],e[2],e[3]),r
 trace=folder/r['trace_ref'];assert trace.is_file();last=json.loads(trace.read_text().splitlines()[-1]);assert last['event']=='trial_end' and bool(last['completed'])==bool(e[0])
paths=[folder/'results/trials.csv']+[folder/r['trace_ref'] for r in rows];buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz') as t:
 for path in sorted(set(paths)):t.add(path,arcname=str(path.relative_to(folder)),recursive=False)
blob=buf.getvalue();assert len(blob)<250_000;print(f'SHARD_RECEIPT {model} {span} {expected} {len(rows)} {len(blob)} {hashlib.sha256(blob).hexdigest()}',flush=True)
s=base64.b64encode(blob).decode()
for i in range(0,len(s),3000):print(f'SHARD_DATA {i//3000:04d} {s[i:i+3000]}',flush=True)
print('SHARD_END',flush=True)
