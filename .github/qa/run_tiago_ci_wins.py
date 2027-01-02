"""Official exact TIAGo native wins; grouped independent CI, no render/upload."""
from pathlib import Path
import argparse,os,subprocess,sys,hashlib,json,csv,shutil
p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--out',required=True);p.add_argument('--review-b',required=True);p.add_argument('--seeds',required=True);a=p.parse_args()
root=Path(a.repo).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);T=root/'tasks/supermarket-simulator-rush-shelf-recovery-tiago';U=root/'skills/game2sim/scripts';sys.path.insert(0,str(U));import trials
code='1f4f1998be';assert trials.code_of(T,trials.load_task(T))==code and not trials.not_committed(T)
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
assert all(1<=s<16 for s in seeds) and len(seeds)==len(set(seeds))
for seed in seeds:
 B=out/f'seed-{seed:02d}';B.mkdir(exist_ok=False);raw=B/'recordings';raw.mkdir()
 env={**os.environ,'MARKET_FULL_RECORDINGS':str(raw),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','MALLOC_ARENA_MAX':'1','MALLOC_TRIM_THRESHOLD_':'131072','PYTHONUNBUFFERED':'1'}
 subprocess.run([sys.executable,str(U/'run_trials.py'),str(T),'--only','win','--seeds',str(seed)],env=env,check=True)
 rows=[r for r in csv.DictReader((T/'results/trials.csv').open()) if r['seed']==str(seed)];assert len(rows)==1;r=rows[0];assert r['condition']=='win' and r['seed']==str(seed) and r['code']==code and r['completed']=='1' and r['timed_out']=='0' and float(r['source_score'])==9.48 and not r['prohibited_action'] and r['simulator_build']=='MuJoCo 3.3.7'
 assert str(os.environ['GITHUB_SHA']).startswith(r['commit']);q=json.loads(r['notes'].split('native per-tick motor audit=',1)[1]);v=dict(zip(q['controlled_joint_names'],q['max_abs_joint_velocity']));forces=dict(zip(q['controlled_actuator_names'],q['max_abs_actuator_force']));lo=dict(zip(q['controlled_joint_names'],q['min_joint_pos']));hi=dict(zip(q['controlled_joint_names'],q['max_joint_pos']));assert max(q['max_abs_joint_limit_excursion'])<=1e-6 and q['peak_planar_base_speed_mps']<=.300001 and q['native_physics_ticks']>0
 for j,lim in enumerate([1.95,1.95,2.35,2.35,1.95,1.76,1.76],1):assert v[f'arm_{j}_joint']<=lim+1e-6
 for j,lim in enumerate([43,43,26,26,3,6.6,6.6],1):assert forces[f'arm_position_{j}_position']<=lim+1e-6
 assert v['torso_lift_joint']<=.050001
 for n in ('gripper_left_finger_joint','gripper_right_finger_joint'):assert v[n]<=.050001 and lo[n]>=-1e-6 and hi[n]<=.040001
 for n,lim in {'base_x_cmd':175,'base_y_cmd':175,'base_yaw_cmd':18,'torso_lift_joint_position':500,'gripper_left_finger_position':5.197,'gripper_right_finger_position':5.197,'head_1_joint_position':5.197,'head_2_joint_position':5.197}.items():assert forces[n]<=lim+1e-6
 record=raw/f'win-{seed:02d}.jsonl.gz';assert record.is_file() and record.stat().st_size>0;record_sha=sha(record);review=B/f'review-b-seed{seed}.json';subprocess.run([sys.executable,str(Path(a.review_b).resolve()),'--model','tiago','--recordings',str(raw),'--table',str(T/'results/trials.csv'),'--seed',str(seed),'--out',str(review)],check=True)
 # Actual original row/trace, serialized as a one-row official table for validation.
 tab=B/'official-trials.csv'
 with tab.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r));w.writeheader();w.writerow(r)
 trace=B/f'official-win-{seed}-0.jsonl';shutil.copy2(T/r['trace_ref'],trace)
 files=[tab,trace,record,review]
 receipt={'format':'game2sim-tiago-ci-actual-win-v1','model':'tiago','seed':seed,'condition':'win','runtime_digest':code,'actual_ci_commit':os.environ['GITHUB_SHA'],'actual_ci_run_id':os.environ['GITHUB_RUN_ID'],'source_asset_pin':'75baad4273c9baa79bbafd158a96098831a96b3a','source_asset_manifest_sha256':sha(manifest),'source_assets_verified':asset_count,'official_row':r,'motor_audit':q,'files':[{'path':str(f.relative_to(B)),'sha256':sha(f),'bytes':f.stat().st_size} for f in files]}
 receipt_path=B/'actual-win-receipt.json';receipt_path.write_text(json.dumps(receipt,indent=2)+'\n');print('TIAGO_ACTUAL_WIN_SUCCESS',seed,code,r['start'],record_sha,sha(receipt_path),flush=True)
