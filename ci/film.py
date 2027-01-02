"""Stream recorded v4 native MuJoCo states to a silent reviewer film; no re-simulation."""
import argparse,bisect,gzip,hashlib,json,math,os,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('--robot',required=True,choices=('tidybot','stretch3','tiago'))
p.add_argument('--seed',type=int,required=True);p.add_argument('--record',type=Path,required=True)
p.add_argument('--out',type=Path,required=True);p.add_argument('--label',required=True)
p.add_argument('--fps',type=int,default=12);p.add_argument('--scale-quiet',type=float,default=1.)
p.add_argument('--preview',type=float);p.add_argument('--width',type=int,default=1280);p.add_argument('--height',type=int,default=720)
a=p.parse_args();assert 8<=a.fps<=24 and 1<=a.scale_quiet<=8
root=Path(os.environ.get('GHOST_V4_SOURCE_ROOT','/tmp/game2sim-ghost-equal-budget-round'))
sys.path.insert(0,str(root/a.robot))
from env.physics import FieldRobot
names={'tidybot':'Stanford TidyBot','stretch3':'Hello Robot Stretch 3','tiago':'PAL Robotics TIAGo'}
events_of_interest={'house_entered','survey_sample','instrument_deployed','evidence_observed','journal_selected','truck_returned','identified','unsolved','investigation_timeout','stopped'}
flags={'grip_contact','grip_contact_lost'}|events_of_interest
special={};light=[]
with gzip.open(a.record,'rt') as f:
 for i,line in enumerate(f):
  row=json.loads(line)
  if a.preview is not None and row['t']>a.preview:break
  es=[e for e in row.get('events',[]) if e['event'] in flags]
  light.append((i,float(row['t']),es))
  for e in es:
   kind=e['event']
   if kind in events_of_interest and kind not in special:special[kind]=i
assert light and light[0][1]<=.001
n=len(light);ts=[z[1] for z in light];window=[]
for _,t,es in light:
 if es:
  lo=max(0,t-.6); hi=min(ts[-1],t+.6)
  if window and lo<=window[-1][1]:window[-1][1]=max(window[-1][1],hi)
  else:window.append([lo,hi])
clock=[0.]
w=0
for i in range(1,n):
 t=(ts[i-1]+ts[i])/2
 while w<len(window) and t>window[w][1]:w+=1
 factor=1. if w<len(window) and window[w][0]<=t<=window[w][1] else a.scale_quiet
 clock.append(clock[-1]+(ts[i]-ts[i-1])/factor)
count=max(2,int(math.ceil(clock[-1]*a.fps))+1); schedule=[min(n-1,max(0,bisect.bisect_right(clock,j/a.fps)-1)) for j in range(count)]
schedule[0]=0;schedule[-1]=n-1
# Every outcome phase is shown using its exact recorded row, rather than a synthetic interpolation.
for s in list(special.values()):
 k=min(count-2,max(1,round(clock[s]*a.fps)));schedule[k]=s
schedule.sort()
a.out.parent.mkdir(parents=True,exist_ok=True)
still_dir=a.out.parent/(a.out.stem+'-stills');still_dir.mkdir(exist_ok=True)
checkpoints={0:'01-truck-start',special.get('survey_sample',-1):'02-physical-survey',
    special.get('journal_selected',-3):'03-journal-contact',n-1:'04-contract-outcome'}
model=FieldRobot(a.seed)
camera=model.mj.MjvCamera();model.mj.mjv_defaultCamera(camera)
camera.elevation=-22;camera.distance=2.35
camera_cam='base' if a.robot=='tidybot' else 'head'
fonts={q:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size=q) for q in [13,14,16,18,19,22,25,27]}
W,H=1280,720
def focal(r,x,y):
 # Inspection camera only. Never changes physics or the public model cameras.
 ax,ay=map(float,model.base)
 np=model.np
 mj=model.mj
 inside_truck=-5.48<ay<-3.25
 if inside_truck:
  target=np.array([ax-.16,ay,.82])
  pool=[(az,-25,1.25) for az in (180,155,205,130,230,90,270,0)]
 else:
  target=np.array([ax,ay,.82])
  pool=[(az,el,zoom) for az,el,zoom in ((110,-65,2.65),(190,-69,2.60),(65,-72,2.60),(280,-75,2.85),(0,-81,2.75))]
 group=np.ones(6,dtype=np.uint8)
 rgeom=np.zeros(1,dtype=np.int32)
 samples=(target+np.array([0.,0.,.23]),target+np.array([.20,0.,.04]),target+np.array([-.20,0.,.04]))
 def sight(az,el,zoom):
  A,E=math.radians(az),math.radians(el)
  eye=target-zoom*np.array([math.cos(E)*math.cos(A),math.cos(E)*math.sin(A),math.sin(E)])
  # Stay inside the truck wall/roof rather than pointing at it from behind.
  if inside_truck and not (-1.68<eye[0]<1.68 and -5.32<eye[1]<-3.26 and eye[2]<1.88):
   return -20.
  v=0.
  for point in samples:
   d=point-eye;L=float(np.linalg.norm(d))
   hit=mj.mj_ray(model.model,model.data,eye,d/L,group,1,-1,rgeom)
   if 0.<=hit<L-.45:
    v-=1.
   else:v+=1.
  return v
 az,el,zoom=max(pool,key=lambda p:sight(*p))
 camera.lookat[:]=target;camera.azimuth=az;camera.elevation=el;camera.distance=zoom
 model.renderer.update_scene(model.data,camera=camera,scene_option=getattr(model,'visual_option',None))
 return model.renderer.render().copy()
def contain(canvas,rgb,rect):
 x,y,w,h=rect;im=Image.fromarray(rgb);k=min(w/im.width,h/im.height)
 im=im.resize((max(1,round(im.width*k)),max(1,round(im.height*k))),Image.Resampling.BILINEAR)
 canvas.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
def composition(row,ext,primary,aux,cur,last):
 im=Image.new('RGB',(W,H),(14,23,25));d=ImageDraw.Draw(im)
 def text(x,y,s,size=16,col=(226,239,236)):d.text((x,y),str(s),font=fonts[size],fill=col)
 def block(rect):d.rounded_rectangle(rect,radius=9,fill=(25,39,42),outline=(58,81,81),width=1)
 text(22,10,f"Phasmophobia · full investigation contract     |     {names[a.robot]}",25)
 text(24,46,f"{a.label}  /  seed {a.seed:02d}     |     MuJoCo state-recording replay",16,(165,197,195))
 block((20,80,810,682));block((824,80,1260,362));block((824,372,1260,682))
 contain(im,ext,(28,108,774,431))
 text(36,85,'EXTERNAL VIEW  ·  SAME NATIVE SIMULATOR',16,(168,224,207))
 text(834,87,'ACTIVE NATIVE '+row.get('camera',camera_cam).upper()+' CAMERA',14,(168,224,207))
 contain(im,primary,(832,110,420,242))
 contain(im,aux,(835,407,194,140))
 text(835,378,'WRIST / NAV CAMERA',14,(168,224,207))
 t=row['t'];e=row['evidence'];state=row.get('contract_state',{})
 tr=state.get('entered_house',False);back=state.get('returned_to_truck',False)
 color=(160,228,190) if row['score']==100 else (238,192,134) if 'UNSOLVED' in last else (222,238,234)
 text(42,548,f'Benchmark score {row["score"]:g} / 100',27,color)
 text(42,585,f'Actual time {t:06.2f} s / {state.get("time_limit_s",420):g} s   ·   Sanity {state.get("sanity_percent",100):g}%',18)
 text(42,618,last,19,(175,228,205))
 text(42,650,('Quiet portions may be accelerated; material events stay near real time.' if a.scale_quiet>1 else 'Continuous 1× native render of the recorded physical trajectory.'),13)
 text(1044,406,'NATIVE CONTRACT',14,(168,224,207))
 for j,(v,yes) in enumerate(((('House entered'),tr),(('Both rooms read'),len(row['survey'])==2),(('Tools deployed'),len(row['deployed'])==3),(('All clues observed'),len(e)==3),(('Back in truck'),back))):
  text(1044,435+29*j,('✓ ' if yes else '○ ')+v,14,(166,220,193) if yes else (170,187,186))
 text(835,563,"Survey: "+(', '.join(f'{r}: {v} C' for r,v in row['survey'].items()) or '—'),14)
 text(835,591,f'T: {e.get("thermometer","—")} C · EMF: {e.get("emf","—")} · Writing: {e.get("book","—")}',14)
 text(835,619,'Physical journal: '+(cur or 'not selected'),14)
 text(24,695,'Native camera pixels retain aspect ratio. Source state and timing receipt auditable.',13,(157,186,184))
 return im.resize((a.width,a.height),Image.Resampling.BILINEAR) if (a.width,a.height)!=(W,H) else im
ff=['ffmpeg','-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{a.width}x{a.height}','-framerate',str(a.fps),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-threads','2','-crf','24','-vf','format=yuv420p','-movflags','+faststart',str(a.out)]
process=subprocess.Popen(ff,stdin=subprocess.PIPE)
receipt=[];cur='';latest='Collect your kit from the truck';cursor=-1;prev=-1;im=None
with gzip.open(a.record,'rt') as f:
 try:
  for j,i in enumerate(schedule+[schedule[-1]]*a.fps):
   while cursor<i:
    row=json.loads(next(f));cursor+=1
    for e in row.get('events',[]):
     typ=e['event']
     if typ=='house_entered':latest='Entered the house from the truck'
     elif typ=='survey_sample':latest=f'Room {e["room"]}: measured {e["celsius"]} °C'
     elif typ=='instrument_deployed':latest=f'Supported {e["instrument"]} in room {e["room"]}'
     elif typ=='evidence_observed':latest=f'{e["instrument"].title()} reading: {e["reading"]}'
     elif typ=='journal_selected':cur=e['choice'];latest=f'Physical journal selected: {cur}'
     elif typ=='truck_returned':latest='Returned to truck after investigation'
     elif typ=='identified':latest=f'CONFIRMED: {e["guess"]}; corroborated in truck'
     elif typ=='unsolved':latest=f'UNSOLVED: {e["guess"]}; no valid confirmation'
     elif typ=='investigation_timeout':latest='UNSOLVED: benchmark time exhausted'
     elif typ=='stopped':latest='UNSOLVED: ended without completing the contract'
   if prev!=i:
    model.data.qpos[:]=row['qpos'];model.data.qvel[:]=row['qvel'];model.data.ctrl[:]=row['ctrl']
    model.update_displays(row['evidence']);model.mj.mj_forward(model.model,model.data)
    cam=row.get('camera',camera_cam)
    if cam not in model.cam_ids or cam=='overview':cam=camera_cam
    primary=model.camera_rgb(cam) if hasattr(model,'camera_rgb') else model.image(cam)
    other='wrist' if cam!='wrist' else camera_cam
    aux=model.camera_rgb(other) if hasattr(model,'camera_rgb') else model.image(other)
    ext=focal(row,0,0)
    im=composition(row,ext,primary,aux,cur,latest)
    sh=hashlib.sha256(primary.tobytes()).hexdigest()
    if i in checkpoints:
     key=checkpoints[i];im.save(still_dir/(key+'-hud.png'))
     Image.fromarray(ext).save(still_dir/(key+'-external-native.png'));Image.fromarray(primary).save(still_dir/(key+'-active-native.png'))
    prev=i
   process.stdin.write(im.tobytes())
   receipt.append(dict(frame=j,raw_state=i,native_t=row['t'],native_camera=cam,native_rgb_sha256=sh))
   if j%100==0:print(f'{a.label} {j}/{len(schedule)+a.fps}',flush=True)
 finally:
  process.stdin.close()
  code=process.wait()
  model.close()
 assert code==0
hash_=hashlib.file_digest(a.record.open('rb'),'sha256').hexdigest()
a.out.with_suffix('.json').write_text(json.dumps(dict(raw_sha256=hash_,seed=a.seed,robot=a.robot,fps=a.fps,
    native_t0=ts[0],native_t1=ts[-1],quiet_speed_limit=a.scale_quiet,score=row['score'],special=special,frames=receipt),indent=2)+'\n')
print(a.out,hash_,len(receipt),'frames',row['score'],flush=True)
