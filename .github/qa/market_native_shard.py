"""Run exact nonwin Market controls with physical rate evidence, compact log receipts."""
import base64,csv,hashlib,io,json,os,pathlib,subprocess,sys,tarfile
root=pathlib.Path(__file__).resolve().parents[2];model,span,expected=sys.argv[1:];folder=root/'tasks'/model
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
assert trials.code_of(folder,trials.load_task(folder))==expected
seeds=list(range(int(span.split('-')[0]),int(span.split('-')[1])+1));(folder/'results').mkdir(exist_ok=True)
env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
for k in ('MARKET_FULL_RECORDINGS','GAME2SIM_CAPTURE_DIR','GAME2SIM_VIDEO_CAPTURE_DIR'):env.pop(k,None)
subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/run_trials.py'),str(folder),'--again','--only','lose,lose_rule_off,shortcut','--seeds',span],env=env,check=True)
rows=list(csv.DictReader((folder/'results/trials.csv').open())); e={'lose':(0,1,0.0,'urgent_customer_left'),'lose_rule_off':(1,0,9.48,'round_complete'),'shortcut':(0,1,0.0,'urgent_customer_left')}
assert {(r['condition'],int(r['seed'])) for r in rows}=={(c,s) for c in e for s in seeds} and len(rows)==len(seeds)*3
for r in rows:
 c,s=r['condition'],r['seed'];a=e[c];assert r['code']==expected and int(r['trial'])==0 and (int(r['completed']),int(r['timed_out']),float(r['source_score']),r['prohibited_action'])==(a[0],a[1],a[2],''),r
 t=folder/r['trace_ref'];assert t.is_file() and json.loads(t.read_text().splitlines()[-1])['event']==a[3]
 audit=json.loads(r['notes'].split('native per-tick motor audit=',1)[1]);assert audit['native_physics_ticks']>0 and max(audit['max_abs_joint_limit_excursion'])<=1e-7,audit
paths=[folder/'results/trials.csv']+[folder/r['trace_ref'] for r in rows];buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz') as t:
 for path in sorted(set(paths)):t.add(path,arcname=str(path.relative_to(folder)),recursive=False)
blob=buf.getvalue();assert len(blob)<250_000;print(f'SHARD_RECEIPT {model} {span} {expected} {len(rows)} {len(blob)} {hashlib.sha256(blob).hexdigest()}',flush=True)
s=base64.b64encode(blob).decode()
for i in range(0,len(s),3000):print(f'SHARD_DATA {i//3000:04d} {s[i:i+3000]}',flush=True)
print('SHARD_END',flush=True)
