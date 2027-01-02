#!/usr/bin/env python3
"""Run ONE frozen source mission with simulator-native streaming capture.
Designed for independent GitHub runner jobs, not local simulation.
No uploads; emits exact media/source/raw receipts to OUT."""
import argparse,gzip,hashlib,json,os,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--root',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
p.add_argument('--role',choices=('panda-win','panda-lose','iiwa-win','xarm6-win'),required=True)
p.add_argument('--seed',type=int,required=True);p.add_argument('--source-sha',required=True);p.add_argument('--portable-sha',required=True)
p.add_argument('--ledger',choices=('benchmark-v1','renovation-v2'),required=True)
a=p.parse_args(); robot,condition=a.role.split('-');model='house-flipper-2-utility-room'+('' if robot=='panda' else '-'+robot)
folder=a.root.resolve()/'tasks'/model;envfolder=folder/'env';out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
def sha(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
assert (envfolder/'original-source.sha256').read_text().strip()==a.source_sha
assert sha(envfolder/'mission.py')==a.portable_sha
assert 0<=a.seed<16
env=os.environ.copy()
for k in list(env):
 if k.startswith('HOUSE_'):del env[k]
env.update(HOUSE_ROBOT=robot,HOUSE_SEED=str(a.seed),HOUSE_MODE=('wrong' if condition=='lose' else 'win'),HOUSE_TRACE=str(out/'trace.jsonl.gz'),HOUSE_VIDEO_MP4=str(out/'native.mp4'),PYTHONPATH=str(folder),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
with (out/'render.log').open('w') as log: subprocess.run([sys.executable,str(envfolder/'mission.py'),str(out/'native.json')],cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
r=json.loads((out/'native.json').read_text());assert r['robot']==robot and r['seed']==a.seed and r['source_objectives_total']==18
expected={'win':(100,3,1000,True),'lose':(100*15/18,2,833 if a.ledger=='benchmark-v1' else 812,False)}[condition]
assert abs(r['score']-expected[0])<1e-6 and r['earned_stars']==expected[1] and r['adapted_game_payout']==expected[2] and r['completed']==expected[3]
# Avoid accidental reuse or recut of a clip from another drive.
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_format','-of','json',str(out/'native.mp4')]))
v=probe['streams'][0]; duration=float(probe['format']['duration']);assert (v['width'],v['height'])==(1280,720) and v['codec_name']=='h264' and duration>0
assert v['avg_frame_rate']=='30/1'
# source native samples every 24 physics ticks (10 Hz) and emits at 30 fps
assert abs(duration*3-r['native_steps']/240)<2.0, (duration,r['native_steps'])
frame_time=max(0,duration-1/30)
# Use actual decoded frame, no layout drawing or synthetic screenshot.
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-sseof','-1','-i',str(out/'native.mp4'),'-vf','select=eq(n\\,0)','-frames:v','1','-q:v','2',str(out/'screenshot.jpg')],check=True)
assert (out/'screenshot.jpg').stat().st_size>1000
PHYS=['tick','time_s','poses','joint_position_rad_or_m','joint_velocity_rad_or_m_s','joint_motor_torque_or_force','door_joint','button_joint','contacts','soft_bedding_nodes','tool_joints','commerce_item_poses','commerce_budget','checkout_switch_joints','purchased','furnished','object_goals','portal_state']
if a.ledger=='benchmark-v1':PHYS=[k for k in PHYS if k not in ('commerce_item_poses','checkout_switch_joints')]
h=hashlib.sha256();n=0;l=None
with gzip.open(out/'trace.jsonl.gz','rt') as f:
 for line in f:
  l=json.loads(line);n+=1;h.update(json.dumps({k:l[k] for k in PHYS},sort_keys=True,separators=(',',':'),allow_nan=False).encode());h.update(b'\n')
assert l['action']['tool']=='terminal' and l['tick']==r['native_steps'] and l['action']['submitted']==r['submitted']
if a.ledger=='renovation-v2':assert l['source_stars']==r['earned_stars'] and abs(l['benchmark_score']-r['score'])<1e-8
else:
 raw_count=sum(len(l[k]) for k in ('score_goals','object_goals','portal_state','purchased','furnished'))
 assert min(3,raw_count*3//18)==r['earned_stars'] and abs(100*raw_count/18-r['score'])<1e-8 and (round(1000*raw_count/18) if r['submitted'] else 0)==r['adapted_game_payout']
meta=dict(ledger_schema=a.ledger,robot=robot,condition=condition,seed=a.seed,source_sha256=a.source_sha,portable_driver_sha256=a.portable_sha,github_sha=os.getenv('GITHUB_SHA'),github_run_id=os.getenv('GITHUB_RUN_ID'),native_steps=r['native_steps'],native_trace_frames=n,physical_sha256=h.hexdigest(),benchmark_score=r['score'],earned_stars=r['earned_stars'],adapted_payout=r['adapted_game_payout'],submitted=r['submitted'],completed=r['completed'],duration_s=duration,playback_speed=3,video_resolution=[1280,720],native_video_fps=10,video_playback_fps=30,screenshot_at_approx_s=max(0,duration-1),files={name:dict(sha256=sha(out/name),bytes=(out/name).stat().st_size) for name in ('native.mp4','screenshot.jpg','trace.jsonl.gz','native.json','render.log')})
(out/'media-receipt.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta))
