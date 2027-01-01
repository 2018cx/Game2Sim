"""Real Bullet camera captures of the actual replay, without source-game assets."""
import argparse,sys,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.trial import run
from env.workshop import Workshop
from policies.plans import press
from PIL import Image,ImageDraw,ImageFont
def stills(seed):
 a=Workshop(seed)
 try:
  for v in ("overview","shop","wrist","object"):
   Image.frombytes("RGBA",(1024,620),a.rgb(1024,620,v)).convert("RGB").save("evidence/"+v+".png")
  x,y=a.xy["left"];a.move(x,y,.35);a.grip(True);a.move(x,y,.081);a.wait(.2)
  assert not a.game.locked["left"]
  Image.frombytes("RGBA",(1024,620),a.rgb(1024,620,"work")).convert("RGB").save("evidence/working.png")
  Image.frombytes("RGBA",(1024,620),a.rgb(1024,620,"wrist")).convert("RGB").save("evidence/latch.png")
  # Demonstrate the handled object when actually held in the articulated fingers.
  a.move(x,y,.35);a.grip(False);press(a,"right")
  x,y,z=a.pos(a.lid);a.move(x,y,.35);a.move(x,y,z+.034);a.grip(True);a.move(x,y,.35)
  assert a.lid in a.scratch()[1]
  Image.frombytes("RGBA",(1024,620),a.rgb(1024,620,"work")).convert("RGB").save("evidence/handling.png")
  Image.frombytes("RGBA",(1024,620),a.rgb(1024,620,"wrist")).convert("RGB").save("evidence/handled-object.png")
 finally:a.close()
def video(seed,mode,record):
 plan="qualifying_spare" if mode=="win" else "under_condition_spare"
 out=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x720","-framerate","24","-i","-","-an","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-preset","fast","-crf","23","-movflags","+faststart",f"evidence/{mode}-{seed}.mp4"],stdin=subprocess.PIPE)
 font={n:ImageFont.load_default(n) for n in (16,20,22,30)}
 last=[-1.]
 def render(a,s):
  terminal=any(x["event"]=="trial_end" for x in s["events"])
  if not terminal and s["t"]-last[0]<.4999:return
  elapsed=s["t"]-last[0] if last[0]>=0 else .5;last[0]=s["t"]
  im=Image.new("RGB",(1280,720),(19,25,33));d=ImageDraw.Draw(im)
  d.text((24,13),"CAR MECHANIC SIMULATOR 2021 / GAME2SIM",font=font[16],fill=(112,221,187))
  d.text((24,39),"Franka Panda / Airbox service",font=font[30],fill=(237,243,246))
  d.text((697,22),f"Seed {seed} / simulated {s['t']:.2f}s / 1x replay",font=font[20],fill=(227,231,236))
  d.text((697,51),"QUALIFYING SPARE 92%" if mode=="win" else "UNDER-CONDITION SPARE 48%",font=font[20],fill=(249,190,86))
  main=Image.frombytes("RGBA",(456,238),a.rgb(456,238,"work",shadow=0)).convert("RGB")
  im.paste(main.resize((1190,528),Image.Resampling.LANCZOS),(24,91))
  d=ImageDraw.Draw(im);d.rectangle((930,99,1245,312),fill=(17,23,29),outline=(80,193,174),width=2)
  d.text((943,106),"MODEL VIEW / WRIST",font=font[16],fill=(112,221,187))
  wrist=Image.frombytes("RGBA",(240,150),a.rgb(240,150,"wrist",0)).convert("RGB")
  im.paste(wrist.resize((291,166),Image.Resampling.LANCZOS),(942,132))
  d=ImageDraw.Draw(im);d.text((24,636),f"ORDER MIN 80%   /   STOCK L {a.conditions[0]}% R {a.conditions[1]}%   /   CLIPS {a.game.locked}",font=font[20],fill=(221,230,235))
  action=s["action"];action=action["tool"] if isinstance(action,dict) else action
  d.text((24,674),f"TOOL {action.upper()}    |    SUB-GOALS {len(a.game.goals)}/9",font=font[20],fill=(148,184,201))
  d.text((858,642),f"SCORE {a.game.score:.1f}/100",font=font[22],fill=(112,221,187))
  if terminal:d.text((858,675),"ORDER ACCEPTED" if a.game.completed else "REJECTED: BELOW CONDITION",font=font[20],fill=(112,221,187) if a.game.completed else (250,166,105))
  for _ in range(36 if terminal else max(1,round(24*elapsed))):out.stdin.write(im.tobytes())
 try:r=run(plan,seed,recording=record,frame_sink=render)
 finally:out.stdin.close();assert out.wait()==0
 assert r["completed"]==(mode=="win"),r
 print(json.dumps({k:r[k] for k in ("completed","seconds","source_score","benchmark_score")}))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=81);p.add_argument("--mode",choices=("win","lose","stills"));p.add_argument("--record")
 a=p.parse_args()
 if a.mode=="stills":stills(a.seed)
 else:video(a.seed,a.mode,a.record)
