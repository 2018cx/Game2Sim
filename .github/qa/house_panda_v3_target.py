"""Exact actual hard-regression native win pilot, with all raw diagnostic proof preserved whether pass or fail."""
import json,os,pathlib,subprocess,sys,tarfile,hashlib
from house_lh_verify import verify_win,sha
P=pathlib.Path;repo=P(__file__).resolve().parents[2];root=repo/'tasks/house-flipper-2-utility-room';runner=repo/'skills/game2sim/scripts';sys.path[:0]=[str(root),str(runner)]
import trials
seed=int(sys.argv[1]);code=sys.argv[2];out=P(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
assert trials.code_of(root,trials.load_task(root))==code
src={p.relative_to(root).as_posix():sha(p) for d in ('env','policies') for p in (root/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts}|{'task.json':sha(root/'task.json')}
rate=root/'results/rate-audit';rec=root/'recordings';rate.mkdir(parents=True);rec.mkdir()
env={**os.environ,'GAME2SIM_CAPTURE_DIR':str(rec),'GAME2SIM_SPEED_AUDIT_DIR':str(rate),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
for k in ('GAME2SIM_VIDEO_CAPTURE_DIR','GAME2SIM_CAPTURE_LOSS'):env.pop(k,None)
proc=subprocess.run([sys.executable,'-u',str(runner/'run_trials.py'),str(root),'--only','win','--seeds',str(seed),'--repeats','1'],env=env)
assert trials.code_of(root,trials.load_task(root))==code and all(sha(root/k)==v for k,v in src.items())
rows=trials.read_rows(root/'results/trials.csv');proof=None;err=''
try:
 assert proc.returncode==0 and len(rows)==1 and int(rows[0]['seed'])==seed
 row=rows[0];proof=verify_win(root,row,rec/f'win-{seed}.jsonl.gz',root/row['trace_ref'],rate/f'win-{seed}.json',code)
except Exception as e:err=type(e).__name__+': '+str(e)
files=[p for p in (root/'results').rglob('*') if p.is_file() and p.suffix in ('.json','.jsonl','.csv')]+list(rec.glob('*.jsonl.gz'))
prefix=f'house-panda-v3-target-{os.environ["GITHUB_RUN_ID"]}-{seed}'
receipt={'qualified_targeted_win':proof is not None,'targeted_only_not_full_matrix':True,'seed':seed,'runtime':code,'source_commit':subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(),'github_run_id':os.environ['GITHUB_RUN_ID'],'source_file_sha256':src,'physical_proof':proof,'error':err,'actual_rows':rows,'actual_native_assets':{p.relative_to(root).as_posix():sha(p) for p in files}}
r=root/'target-receipt.json';r.write_text(json.dumps(receipt,indent=2,sort_keys=True));pack=out/(prefix+'.tar.gz')
with tarfile.open(pack,'w:gz',compresslevel=1) as t:
 for p in [*files,r]:t.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
(out/(prefix+'.sha256.json')).write_text(json.dumps({'name':pack.name,'sha256':sha(pack),'bytes':pack.stat().st_size,'receipt_sha256':sha(r),'qualified_targeted_win':proof is not None},indent=2))
print('HOUSE_PANDA_V3_TARGET',json.dumps({'seed':seed,'runtime':code,'qualified_targeted_win':proof is not None,'actual_rows':rows,'error':err,'diagnostic_archive_sha256':sha(pack)},sort_keys=True),flush=True)
sys.exit(0 if proof is not None else 1)
