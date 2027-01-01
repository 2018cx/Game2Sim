"""Efficient reviewer video from exact raw recorded state, none synthesized."""
import argparse,subprocess,hashlib,json
from bisect import bisect_right
from pathlib import Path
from env.physics import FieldRobot
from env.render import WIDTH,HEIGHT,MODEL_VIEWPORT,WRIST_VIEWPORT,draw,load

def render(record,seed,plan,out):
 rows=load(record);m=FieldRobot(seed)
 whole=m.mj.Renderer(m.model,height=180,width=320)
 cam=m.mj.MjvCamera();m.mj.mjv_defaultCamera(cam);cam.elevation=-48;cam.distance=2.8
 # A contact-threshold event can occur between regular 48 ms snapshots.
 # Always include the last pre-contact and first contact-bearing raw snapshots.
 paired=sorted({max(0,j+d) for j,r in enumerate(rows)
                if any(e['event']=='grip_contact' for e in r['events']) for d in (-1,0)})
 moments=[e['t'] for row in rows for e in row['events'] if e['event'] in ('survey_sample','instrument_deployed','evidence_observed','identified','unsolved')]
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate','10','-i','-','-an','-c:v','libx264','-preset','ultrafast','-crf','24','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE);i=last=0;latest='Collect evidence before choosing a ghost';n=0;manifest=[]
 try:
  while True:
   row=rows[i]
   for r in rows[last:i+1]:
    for e in r['events']:
     if e['event']=='survey_sample':latest=f"Room {e['room']}: {e['celsius']} C"
     if e['event']=='instrument_deployed':latest=f"Placed {e['instrument']} in room {e['room']}"
     if e['event']=='evidence_observed':latest=f"{e['instrument']} reading: {e['reading']}"
     if e['event'] in ('identified','unsolved'):latest=f"{e['event'].upper()}: {e['guess']}, corroborated={e['corroborated']}"
   last=i+1
   stride=6 if any(abs(row['t']-t)<=.8 for t in moments) else 24
   next_i=min(len(rows)-1,i+stride)
   forced=bisect_right(paired,i)
   if forced<len(paired):next_i=min(next_i,paired[forced])
   speed=round((rows[next_i]['t']-row['t'])*10,2)
   m.data.qpos[:]=row['qpos'];m.data.qvel[:]=row['qvel'];m.data.ctrl[:]=row['ctrl'];m.update_displays(row['evidence']);m.mj.mj_forward(m.model,m.data)
   main=m.image(row['camera']);wrist=main if row['camera']=='wrist' else m.image('wrist');cam.lookat[:]=(*m.base,.64);cam.azimuth=75 if m.base[1]>0 else -75;whole.update_scene(m.data,camera=cam)
   im=draw(main,wrist,whole.render(),row,seed,plan,speed,latest)
   def crop(roi):
    x,y,w,h=roi;return im.crop((x,y,x+w,y+h)).tobytes()
   manifest.append({'video_frame':n,'recorded_state':i,'sim_time_s':row['t'],'model_camera':row['camera'],
                    'native_rgb_sha256':hashlib.sha256(main.tobytes()).hexdigest(),'wrist_rgb_sha256':hashlib.sha256(wrist.tobytes()).hexdigest(),
                    'model_inset_sha256':hashlib.sha256(crop(MODEL_VIEWPORT)).hexdigest(),'wrist_inset_sha256':hashlib.sha256(crop(WRIST_VIEWPORT)).hexdigest()})
   p.stdin.write(im.tobytes());n+=1
   if i==len(rows)-1:
    for _ in range(20):p.stdin.write(im.tobytes())
    break
   i=next_i
 finally:
  p.stdin.close();rc=p.wait();m.close();whole.close()
 if rc:raise RuntimeError('encoding failed')
 out.with_suffix('.frames.json').write_text(json.dumps({'seed':seed,'plan':plan,'api_size':[640,480],'model_viewport':MODEL_VIEWPORT,'wrist_viewport':WRIST_VIEWPORT,'terminal_hold_frames':20,'contact_state_indices':paired,'frames':manifest},indent=2)+'\n')
 print(f'{out}: {n} actual trajectory frames + terminal hold',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--plan',required=True);p.add_argument('--record',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();render(a.record,a.seed,a.plan,a.out)
