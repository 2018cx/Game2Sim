"""Render a read-only native Bullet playback of the exact validated seed41 raw trajectory.
No policy or physics trial is run; set display poses only on a separate viewer world.
Camera parameters and mechanism/part/joint states are from actual native records.
"""
from pathlib import Path
from collections import Counter
import argparse,gzip,json,hashlib,io,math,os,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
import pybullet as p
ap=argparse.ArgumentParser();ap.add_argument('--condition',choices=('win','lose'),required=True);ap.add_argument('--task',type=Path,required=True);ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--trace',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--raw-sha',required=True);ap.add_argument('--trace-sha',required=True);a=ap.parse_args()
a.out.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(a.raw.read_bytes())==a.raw_sha and sha(a.trace.read_bytes())==a.trace_sha
sys.path[:0]=[str(a.task.resolve()),str(Path(__file__).resolve().parents[2]/'skills/game2sim/scripts')]
import trials
model=os.environ['GAME2SIM_MODEL']; role='first' if model=='factorio-belt-budget' else 'second'
assert a.task.name==model and model in ('factorio-belt-budget','factorio-belt-budget-xarm6')
code='7a58f43c13' if role=='first' else '4d1f5ad296'
assert trials.code_of(a.task,trials.load_task(a.task))==code
robot_label='Franka Emika Panda' if role=='first' else 'UFACTORY xArm6'
media_tag=role if a.condition=='win' else role+'-lose'
from env.factory import Factory,MOVABLE
from env import rules
TIME_FACTOR=float(getattr(rules,"TIME_FACTOR",1.0))
from factorio_audit_review_b import audit_seed
winning=a.condition=='win'
audit=audit_seed(a.task,role,41,a.trace,a.raw) if winning else None
with gzip.open(a.raw,'rt') as f:states=[json.loads(l) for l in f]
trace=[json.loads(l) for l in a.trace.read_text().splitlines()]
keyevents={'furnace_access_opened','output_drawer_pulled','selector_pressed','recipe_finished','delivered','budget_exhausted','trial_end'}
native_events=[e for f in states for e in f['events'] if e['event'] in keyevents]
assert native_events==[e for e in trace if e['event'] in keyevents]
if not winning:
 assert trace[-1]['event']=='trial_end' and trace[-1]['completed'] is False
 assert sum(e['event']=='budget_exhausted' for e in trace)==1
assert states[-1]['benchmark_score']==(100 if winning else 0) and len(states)>100
# Unmodified task and named real Kinova Gen3+Franka-hand mesh assembly are used for rendering.
# No physics ticks are advanced in this playback after native viewer initialization.
sim=Factory(41);bodies={item['name']:b for b,item in sim.items.items()}
original_kinds={item['name']:item['kind'] for item in sim.items.values()}
out=a.out/f'{role}-{a.condition}-41.mp4';camera=a.out/f'{role}-{a.condition}-41.camera.jsonl'
ff=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate','24','-i','-','-an','-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-preset','fast','-crf','23','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
fonts={k:ImageFont.load_default(k) for k in (14,15,18,20,23,27,31)}
produced=Counter();delivered=0;seen=False;items_seen=set();prev_t=None;pending=None;written=0;target_frames=0.;last_paint=-1.
event_t=[e['t'] for e in native_events if e['event'] in ('furnace_access_opened','output_drawer_pulled','selector_pressed','delivered','budget_exhausted','trial_end')]
def flush(row,end,end_hold=False):
 global written,target_frames
 t,pixels,tempo,snapshot,metadata=row
 ideal_start=target_frames;target_frames+=36 if end_hold else 24*(end-t)/tempo
 repeat=max(1,round(target_frames)-written)
 for _ in range(repeat):ff.stdin.write(pixels)
 m={'seed':41,'raw_line':metadata['line'],'state_sha256':metadata['state_sha256'],'sim_s':t,'sim_span_end_s':t if end_hold else end,'time_scale':tempo,'video_start_frame':written,'video_frames':repeat,'fps':24,'views':metadata['views'],'events':snapshot}
 m['ideal_video_start_frame']=ideal_start;m['ideal_video_end_frame']=target_frames
 mf.write(json.dumps(m,separators=(',',':'))+'\n');written+=repeat
def show(state,line):
 global seen
 for j,q in zip(MOVABLE,state['joint_rad_or_m']):sim.call('resetJointState',sim.tool,j,q)
 for b,q in ((sim.hatch,state['hatch_joint_m']),(sim.drawer,state['drawer_joint_m']),(sim.selector,state['selector_joint_m'])):sim.call('resetJointState',b,0,q)
 wanted=state['pieces']
 for name in list(bodies):
  if name not in wanted:
   sim.call('removeBody',bodies.pop(name));original_kinds.pop(name,None)
 for name,d in wanted.items():
  kind=d['kind']; pos,ori=d['pose']
  if name not in bodies:
   b=sim.call('createMultiBody',.06,sim.part_collision,sim.part_looks[kind],pos,ori)
   if kind in ('ore','coal'):sim.call('changeVisualShape',b,-1,textureUniqueId=sim.mineral_palette)
   bodies[name]=b;original_kinds[name]=kind
  assert original_kinds[name]==kind
  sim.call('resetBasePositionAndOrientation',bodies[name],pos,ori)
 if state['belt_recipe_configured'] and not seen:
  sim.call('changeVisualShape',sim.selector,0,rgbaColor=(.22,.77,.38,1));seen=True
 im=Image.new('RGB',(1280,720),(16,25,35));draw=ImageDraw.Draw(im)
 draw.text((16,12),'GAME2SIM / FACTORIO',font=fonts[18],fill=(108,229,202));draw.text((16,36),f'Finite-batch belt line · {robot_label}',font=fonts[27],fill=(243,247,250))
 draw.text((950,15),f"Seed 41 | clock {state['t']/TIME_FACTOR:.1f}s",font=fonts[20],fill=(243,247,250))
 draw.text((700,15),f"Left {max(0,210-state['t']/TIME_FACTOR):.1f}s",font=fonts[18],fill=(243,247,250))
 draw.text((950,42),f"SCORE {state['benchmark_score']:.0f}/100",font=fonts[23],fill=(108,229,202))
 views={}
 for x,y,w,h,view,label in ((16,102,928,580,'shop','NATIVE SCOPED PLAYER CAMERA'),(960,116,304,190,'overview','NATIVE OVERVIEW INSET'),(960,354,304,190,'wrist','NATIVE WRIST INSET')):
  draw.text((x,y-23),label,font=fonts[15],fill=(108,229,202))
  c=state['camera'][view];iw,ih=(768,480) if view=='shop' else (416,260)
  native=Image.frombytes('RGBA',(iw,ih),sim.render_rgb(iw,ih,c['eye_m'],c['look_at_m'],c['fov_deg'])).convert('RGB')
  if view!='shop':
   buf=io.BytesIO();native.save(buf,'JPEG',quality=83);source_jpeg=buf.getvalue();native=Image.open(io.BytesIO(source_jpeg)).convert('RGB')
  else:source_jpeg=None
  if view=='wrist' and state['held'] and not (a.out/f'{media_tag}-native-wrist.png').exists():
   native.save(a.out/f'{media_tag}-native-wrist.png')
  inset=native.resize((w,h),Image.Resampling.LANCZOS);im.paste(inset,(x,y))
  if view=='shop':
   snap=None
   if line==1:snap='start'
   elif state['held'] and not (a.out/f'{media_tag}-native-held.png').exists():snap='held'
   elif any(e['event']=='output_drawer_pulled' for e in state['events']):snap='drawer'
   elif any(e['event']=='trial_end' for e in state['events']):snap='terminal'
   if snap:native.save(a.out/f'{media_tag}-native-{snap}.png')
  views[view]={'rect_xywh':[x,y,w,h],'camera':c,'native_rgb_sha256':sha(native.tobytes()),'composited_rgb_sha256':sha(inset.tobytes()),'reconstructed_jpeg_sha256':sha(source_jpeg) if source_jpeg else None}
 draw.text((960,568),f"PLATES {produced['plate']}  GEARS {produced['gear']}",font=fonts[18],fill=(217,227,237))
 draw.text((960,594),f"BELTS {produced['belt']}  DELIVERED {delivered}/4",font=fonts[18],fill=(217,227,237))
 act=state['action'];act=act.get('tool','') if isinstance(act,dict) else act
 draw.text((960,620),f"ACTION: {str(act).upper()}",font=fonts[16] if 16 in fonts else fonts[15],fill=(217,227,237))
 draw.text((960,646),f"Physical t={state['t']:.1f}s",font=fonts[15],fill=(217,227,237))
 draw.text((960,668),'GOAL: 4 BELTS' if state is not states[-1] else ('COMPLETE' if winning else 'STOP: PLATE BUDGET'),font=fonts[15],fill=(108,229,202) if winning else (248,171,109))
 draw.text((16,690),f'Native recorded playback; physical seconds shown separately, source clock = physical / {TIME_FACTOR:g}.',font=fonts[15],fill=(158,177,196))
 # Optional actual product still from state containing output product, exact native pose.
 for name,d in wanted.items():
  kind=d['kind'];x,y,z=d['pose'][0]
  if kind not in ('plate','gear','belt') or kind in items_seen or name in state['held']:continue
  rgb=sim.render_rgb(1280,720,(x+.25,y-.26,z+.30),(x,y,z),43,up=(0,0,1))
  Image.frombytes('RGBA',(1280,720),rgb).convert('RGB').save(a.out/f'{media_tag}-product-{kind}.png');items_seen.add(kind)
 return im.tobytes(),views
try:
 with camera.open('w') as mf:
  for ix,state in enumerate(states,1):
   t=state['t'];events=[e for e in state['events'] if e['event'] in keyevents]
   for e in events:
    if e['event']=='recipe_finished':produced[e['material']]+=e['count']
    if e['event']=='delivered':delivered+=1
   important=any(e['event'] in keyevents for e in events)
   terminal=any(e['event']=='trial_end' for e in events)
   near=any(abs(t-et)<=1.5 for et in event_t)
   cadence=.15 if near else .70
   if not (important or terminal or last_paint<0 or t-last_paint>=cadence-1e-5):continue
   if pending is not None and t>pending[0]:flush(pending,t);pending=None
   pixels,views=show(state,ix);last_paint=t
   pending=(t,pixels,1 if near or terminal else 3,events,{'line':ix,'state_sha256':sha(json.dumps(state,sort_keys=True,separators=(',',':')).encode()),'views':views})
  assert pending and pending[0]==states[-1]['t'];flush(pending,pending[0],True)
finally:
 ff.stdin.close();ret=ff.wait();sim.close()
assert ret==0 and delivered==(4 if winning else 0) and items_seen==({'plate','gear','belt'} if winning else {'plate','gear'})
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,nb_frames,r_frame_rate,duration','-of','json',str(out)]))['streams'][0]
assert (probe['codec_name'],probe['width'],probe['height'],int(probe['nb_frames']))==('h264',1280,720,written)
manifest={'runtime_digest':code,'model_id':model,'seed':41,'condition':a.condition,'bound_native_raw_sha256':a.raw_sha,'bound_official_trace_sha256':a.trace_sha,'rendering':'read-only native Bullet direct rendering of recorded joint/fixture/body poses and recorded native camera parameters; event-preserving sampling .15s near key events/.70s ordinary, main native 768x480 and insets native416x260 composited to720p; display world only, no new trial or evidence; reconstructed JPEG pixel hashes are not stored source API JPEG hashes','scored_end':states[-1]['benchmark_score'],'raw_states':len(states),'video_frames':written,'ffprobe':probe,'review_b':audit,'files':{f.name:{'size':f.stat().st_size,'sha256':sha(f.read_bytes())} for f in [out,camera,*sorted(a.out.glob(f'{media_tag}-product-*.png')),*sorted(a.out.glob(f'{media_tag}-native-*.png'))]}}
(a.out/f'{role}-{a.condition}-native-media-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({k:manifest[k] for k in ('runtime_digest','seed','video_frames','ffprobe','files')},indent=2))
