"""Render genuine same-source native simulation live, never reconstruct poses for a film."""
import sys,os,json,hashlib,subprocess,base64,io,collections,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
repo=Path(sys.argv[1]).resolve();folder=repo/'tasks'/sys.argv[2];condition=sys.argv[3];seed=int(sys.argv[4]);out=Path(sys.argv[5]).resolve();out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(folder),str(repo/'skills/game2sim/scripts')];import trials
from env.factory import Factory
from level8_public_geometry_adapter import PlayerAPI
from env.rules import TIME_FACTOR,DEMAND,DEADLINE
spec=trials.load_task(folder);code=trials.code_of(folder,spec);commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();model_script=Path(sys.argv[6]).resolve();stem=f'{folder.name}-{condition}-{seed}';video=out/f'{stem}.mp4';raw=out/f'{stem}.jsonl.gz';frames=out/f'{stem}-native-frames.jsonl';W,H,FPS=1280,720,20;STRIDE=120;PLAYBACK=STRIDE/240*FPS
ff=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
font=lambda n:ImageFont.load_default(n)
labels={'plate':'IRON PLATE','gear':'IRON GEAR','circuit':'CIRCUIT','science':'SCIENCE PACK','belt':'YELLOW BELT'}
class LiveCapture:
 capture_stride=STRIDE
 def __init__(self):self.n=0;self.first=None;self.last=None;self.seen=0;self.stills={};self.log=frames.open('w')
 def __call__(self,sim,frame):
  # Same native simulator's model-facing cameras and same physics state.
  ob=sim.observe();ims=ob.pop('images_jpeg_base64');obs_raw={k:base64.b64decode(v) for k,v in ims.items()};wrist=Image.open(io.BytesIO(obs_raw['wrist'])).convert('RGB')
  raw_pixels=sim.render_rgb(900,530,(1.10,.98,1.42),(.25,0,.10),57,up=(0,0,1));main=Image.frombytes('RGBA',(900,530),raw_pixels).convert('RGB');canvas=Image.new('RGB',(W,H),(18,26,34));canvas.paste(main,(12,95));canvas.paste(wrist.resize((344,215),Image.Resampling.LANCZOS),(924,100));d=ImageDraw.Draw(canvas)
  t=float(sim.game.t);source=t/TIME_FACTOR;left=max(0.,300.-source)
  d.text((18,14),'SUPPLY CHALLENGE / LEVEL 8',font=font(26),fill=(109,231,207));d.text((18,48),f'{folder.name} | seed {seed} | {condition}',font=font(17),fill=(218,228,237));d.text((670,14),f'SOURCE TIME LEFT {left:06.2f}s',font=font(22),fill=(243,247,250));d.text((670,48),f'Physical {t:.1f}s | clock ×{TIME_FACTOR:g} | playback ×{PLAYBACK:g}',font=font(16),fill=(160,180,198));d.text((926,78),'ACTUAL NATIVE ROBOT WRIST',font=font(15),fill=(109,231,207));d.text((926,330),'SOURCE SUPPLY TARGETS',font=font(19),fill=(109,231,207))
  for i,(k,q) in enumerate(DEMAND.items()):
   n=min(q,sim.game.shipped[k]);y=356+i*45;d.text((926,y),f'{labels[k]} {n}/{q}',font=font(16),fill=(235,243,247));d.rectangle((926,y+20,1259,y+28),fill=(49,60,69));
   if n:d.rectangle((926,y+20,926+round(333*n/q),y+28),fill=(70,188,137))
  d.text((18,646),f'RECIPE: {str(sim.game.current_recipe or "none").upper()} | SHIPPED {sim.game.delivered}/13 | CONVEYOR {"RUN" if sim.conveyor_running else "STOP"}',font=font(18),fill=(218,228,237));d.text((18,679),f'LEVEL POINTS {float(sim.game.source_score):.1f} | PROGRESS {sim.game.score:.1f}%',font=font(20),fill=(109,231,207));d.text((926,589),'SOURCE TIME BONUS 3.6/s',font=font(15),fill=(160,180,198));d.text((926,619),'COMPLETE' if sim.game.completed else ('TIME EXPIRED' if sim.game.timed_out else 'ROUND IN PROGRESS'),font=font(18),fill=(109,231,207) if sim.game.completed else (232,191,112))
  pixels=canvas.tobytes();ff.stdin.write(pixels);new=sim.game.events[self.seen:];self.seen=len(sim.game.events)
  record={'frame':self.n,'native_tick':sim.steps,'physical_s':round(t,5),'source_s':round(source,5),'source_score':sim.game.source_score,'benchmark_score':sim.game.score,'shipment_counts':dict(sim.game.shipped),'game_done':sim.game.completed or sim.game.timed_out,'native_overview_jpeg_sha256':hashlib.sha256(obs_raw['overview']).hexdigest(),'native_wrist_jpeg_sha256':hashlib.sha256(obs_raw['wrist']).hexdigest(),'native_main_rgba_sha256':hashlib.sha256(raw_pixels).hexdigest(),'native_hud_rgb_sha256':hashlib.sha256(pixels).hexdigest(),'native_conveyor_running':sim.conveyor_running,'events_since_previous':[e['event'] for e in new]};self.log.write(json.dumps(record,separators=(',',':'))+'\n');self.first=record if self.first is None else self.first;self.last=record;self.n+=1
  if self.n==1:
   main.save(out/'native-scene-start.png');(out/'native-policy-wrist.jpg').write_bytes(obs_raw['wrist']);self.stills['scene-start']=t;self.stills['policy-wrist']=t
  # Real exact native still of produced and carried objects, not diagnostic spawn.
  if 'robot-working' not in self.stills and frame.get('held'):
   main.save(out/'native-robot-working.png');self.stills['robot-working']=t
  if 'conveyor-output' not in self.stills and sim.conveyor_running:
   for b,a in sim.items.items():
    if a['origin']!='belt_out1':continue
    x,y,z=sim.pos(b);crop=sim.render_rgb(800,600,(x+.29,y+.26,.43),(x,y,.053),44,up=(0,0,1));Image.frombytes('RGBA',(800,600),crop).convert('RGB').save(out/'native-conveyor-output.png');self.stills['conveyor-output']=t;break
  if 'finished-belt' not in self.stills:
   for b,a in sim.items.items():
    if a['kind']!='belt':continue
    x,y,z=sim.pos(b);crop=sim.render_rgb(800,600,(x+.24,y+.21,.37),(x,y,z),42,up=(0,0,1));Image.frombytes('RGBA',(800,600),crop).convert('RGB').save(out/'native-finished-belt.png');self.stills['finished-belt']=t;break
 def close(self):self.log.close()
sink=LiveCapture()
try:
 # Review the frozen independent model script with the identical restricted
 # public interface before executing actual native actions. No hidden plan.
 import ast,builtins
 src=model_script.read_text();tree=ast.parse(src,filename=model_script.name)
 allowed_api={'observe','geometry','move','grasp','release','wait'};methods={'get','lower','replace','append','join','items','values','keys','startswith','endswith','sort','copy','count','index','extend','pop'};names={'next','min','max','range','int','float','str','len','sum','abs','any','all','list','tuple','dict','set','enumerate','zip','round','sorted','bool','print','isinstance','Exception','ValueError','RuntimeError','TypeError'}
 for n in ast.walk(tree):
  assert not isinstance(n,(ast.Import,ast.ImportFrom,ast.With,ast.AsyncWith,ast.Await,ast.Yield,ast.YieldFrom,ast.Global,ast.Nonlocal,ast.ClassDef,ast.Delete))
  if isinstance(n,ast.Name):assert not ((n.id.startswith('_') and n.id!='_') or n.id in {'open','eval','exec','compile','globals','locals','getattr','setattr','delattr','vars','dir','type','object','__import__','input','help','breakpoint'})
  if isinstance(n,ast.Attribute):
   assert isinstance(n.ctx,ast.Load)
   assert n.attr in (allowed_api if isinstance(n.value,ast.Name) and n.value.id=='api' else methods)
  if isinstance(n,ast.FunctionDef):assert not n.name.startswith('_')
 env={'__builtins__':{n:getattr(builtins,n) for n in names}};exec(compile(tree,model_script.name,'exec'),env,env);assert callable(env['play'])
 sim=Factory(seed,recording=raw,frame_sink=sink)
 try:
  try:notes=env['play'](PlayerAPI(sim))
  except (Exception,AssertionError) as e:notes=f'error: {type(e).__name__}: {e}'
  sim.game.emit('trial_end',completed=sim.game.completed,notes=notes);sim._record_frame(final=True)
  actual={'completed':sim.game.completed,'timed_out':sim.game.timed_out,'seconds':round(sim.game.t,4),'source_score':sim.game.source_score,'benchmark_score':sim.game.score,'start':sim.start,'events':sim.game.events,'notes':notes}
 finally:sim.close()
finally:
 ff.stdin.close();assert ff.wait()==0;sink.close()
assert sink.first['native_tick']==0 and abs(sink.last['physical_s']-actual['seconds'])<.03 and sink.n>=1
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','json',str(video)]));v=probe['streams'][0];assert int(v['width'])==1280 and int(v['height'])==720 and int(v['nb_frames'])==sink.n and abs(float(v['duration'])-sink.n/FPS)<.1
# Native raw source and complete film each hashed without loading the entire file.
def file_info(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for z in iter(lambda:f.read(1<<20),b''):h.update(z)
 return {'name':p.name,'bytes':p.stat().st_size,'sha256':h.hexdigest()}
manifest={'exact_runtime_digest':code,'exact_source_commit':commit,'robot':folder.name,'condition':condition,'seed':seed,'model_player_script_sha256':hashlib.sha256(model_script.read_bytes()).hexdigest(),'actual_terminal':{k:x for k,x in actual.items() if k not in ('events','start')},'raw_frame_events':dict(collections.Counter(e['event'] for e in actual['events'])),'native_video_capture_stride_ticks':STRIDE,'video_fps':FPS,'constant_physical_playback_factor':PLAYBACK,'frame_count':sink.n,'first_native_frame':sink.first,'last_native_frame':sink.last,'stills_native_physical_times_s':sink.stills,'ffprobe':probe,'assets':[file_info(p) for p in out.iterdir() if p.is_file()]};(out/'native-media-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({k:manifest[k] for k in ('exact_runtime_digest','robot','condition','actual_terminal','frame_count','stills_native_physical_times_s')},indent=2),flush=True)
