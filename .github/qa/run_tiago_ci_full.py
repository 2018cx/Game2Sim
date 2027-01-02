"""Run official complete paired native 4-condition seeds; retain actual raw wins.
Optional seed0 native renderer. No network, no release upload.
"""
from pathlib import Path
import argparse,os,subprocess,sys,hashlib,json,csv,shutil
p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--out',required=True);p.add_argument('--review-b',required=True);p.add_argument('--motor-audit',required=True);p.add_argument('--seeds',required=True);p.add_argument('--code',required=True);p.add_argument('--verify-media');p.add_argument('--media',action='store_true');a=p.parse_args()
root=Path(a.repo).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);T=root/'tasks/supermarket-simulator-rush-shelf-recovery-tiago';U=root/'skills/game2sim/scripts';sys.path.insert(0,str(U));import trials
code=a.code;assert trials.code_of(T,trials.load_task(T))==code and not trials.not_committed(T);assert str(os.environ['GITHUB_SHA']).startswith(trials.commit_of(T))
manifest=T/'ROBOT-ASSETS-SHA256SUMS.txt';asset_root=T/'downloads/tiago';asset_count=0
def sha(f):
 h=hashlib.sha256()
 with Path(f).open('rb') as r:
  for b in iter(lambda:r.read(1<<20),b''):h.update(b)
 return h.hexdigest()
for line in manifest.read_text().splitlines():
 digest,name=line.split(None,1);name=name.strip().lstrip('*');assert sha(asset_root/name)==digest,(name,digest);asset_count+=1
assert not (T/'results/trials.csv').exists(),'CI task directory must not contain old/mixed trials'
seeds=[]
for piece in a.seeds.split(','):
 x,sep,y=piece.partition('-');seeds.extend(range(int(x),int(y or x)+1))
assert all(0<=s<16 for s in seeds) and len(seeds)==len(set(seeds))
assert not a.media or (seeds==[0] and a.verify_media)
expected={'win':1,'lose':0,'lose_rule_off':1,'shortcut':0}
for seed in seeds:
 B=out/f'seed-{seed:02d}';B.mkdir(exist_ok=False);raw=B/'recordings';raw.mkdir()
 env={**os.environ,'MARKET_FULL_RECORDINGS':str(raw),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','MALLOC_ARENA_MAX':'1','MALLOC_TRIM_THRESHOLD_':'131072','PYTHONUNBUFFERED':'1'}
 subprocess.run([sys.executable,str(U/'run_trials.py'),str(T),'--seeds',str(seed)],env=env,check=True)
 rows=[r for r in csv.DictReader((T/'results/trials.csv').open()) if r['seed']==str(seed)];assert len(rows)==4 and {r['condition'] for r in rows}==set(expected) and len({r['start'] for r in rows})==1
 for r in rows:
  assert r['code']==code and r['completed']==str(expected[r['condition']]) and r['timed_out']==str(1-expected[r['condition']]) and float(r['source_score'])==(9.48 if expected[r['condition']] else 0) and not r['prohibited_action'] and r['simulator_build']=='MuJoCo 3.3.7' and str(os.environ['GITHUB_SHA']).startswith(r['commit'])
 record=raw/f'win-{seed:02d}.jsonl.gz';assert record.is_file() and record.stat().st_size>0;record_sha=sha(record);review=B/'review-b.json';motors=B/'native-motor-audit.json'
 subprocess.run([sys.executable,str(Path(a.review_b).resolve()),'--model','tiago','--recordings',str(raw),'--table',str(T/'results/trials.csv'),'--seed',str(seed),'--out',str(review)],check=True)
 subprocess.run([sys.executable,str(Path(a.motor_audit).resolve()),'--model','tiago','--table',str(T/'results/trials.csv'),'--seed',str(seed),'--out',str(motors)],check=True)
 tab=B/'official-trials.csv'
 with tab.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 files=[tab,record,review,motors];trace_files={}
 for r in rows:
  trace=B/r['trace_ref'];trace.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(T/r['trace_ref'],trace);files.append(trace);trace_files[r['trace_ref']]=sha(trace)
 if seed==0:
  loss=raw/'lose-00.jsonl.gz';assert loss.is_file() and loss.stat().st_size>0;files.append(loss)
 if a.media:
  media=B/'media';media.mkdir();rend_env={**env,'MUJOCO_GL':'egl','LIBGL_ALWAYS_SOFTWARE':'1','LP_NUM_THREADS':'1'}
  subprocess.run([sys.executable,'render_review.py','--recordings',str(raw),'--out',str(media),'--condition','win'],cwd=T,env=rend_env,check=True)
  subprocess.run([sys.executable,'capture_stills.py','--record',str(record),'--out',str(media/'stills'),'--blind-only'],cwd=T,env=rend_env,check=True)
  video=media/'market-win.mp4';vproof=media/'native-video-verification.json';subprocess.run([sys.executable,str(Path(a.verify_media).resolve()),'--record',str(record),'--video',str(video),'--renderer',str(T/'render_review.py'),'--record-sha',record_sha,'--condition','win','--out',str(vproof)],check=True)
  files.extend([video,video.with_suffix('.frames.json'),video.with_suffix('.render.done'),vproof,*list((media/'stills').glob('*'))])
 receipt={'format':'game2sim-tiago-ci-full-paired-native-v1','model':'tiago','seed':seed,'runtime_digest':code,'actual_ci_commit':os.environ['GITHUB_SHA'],'actual_ci_run_id':os.environ['GITHUB_RUN_ID'],'source_asset_pin':'75baad4273c9baa79bbafd158a96098831a96b3a','source_asset_manifest_sha256':sha(manifest),'source_assets_verified':asset_count,'official_rows':rows,'official_trace_sha256':trace_files,'includes_native_media':bool(a.media),'files':[{'path':str(f.relative_to(B)),'sha256':sha(f),'bytes':f.stat().st_size} for f in files]}
 receipt_path=B/'actual-paired-receipt.json';receipt_path.write_text(json.dumps(receipt,indent=2)+'\n');print('TIAGO_ACTUAL_PAIRED_SUCCESS',seed,code,rows[0]['start'],record_sha,sha(receipt_path),flush=True)
