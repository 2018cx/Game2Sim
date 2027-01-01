"""Export true camera video during a deterministic Bullet replay."""
import argparse,sys,json,subprocess,base64,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.trial import run
from PIL import Image,ImageDraw,ImageFont,ImageOps
def letterbox(image, size, fill=(17,23,29)):
 canvas=Image.new("RGB",size,fill); fitted=ImageOps.contain(image,size,Image.Resampling.LANCZOS)
 canvas.paste(fitted,((size[0]-fitted.width)//2,(size[1]-fitted.height)//2));return canvas
def api_image(jpeg):
 return Image.open(io.BytesIO(base64.b64decode(jpeg))).convert("RGB")
CAPTURE_SIZES={"overview":(1232,528),"wrist":(291,166)}
def capture_views(a,plan):
 # Use the same public API and current physical tick for both displayed panels.
 images=a.observe()["images_jpeg_base64"]
 return {k:{"key":(a.seed,plan,a.steps,k),"jpeg":base64.b64decode(images[k]),"image":letterbox(api_image(images[k]),size)}
         for k,size in CAPTURE_SIZES.items()}
def video(seed,mode,record=None):
 out=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x720","-framerate","24","-i","-","-an","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-preset","fast","-crf","23","-movflags","+faststart",f"evidence/{mode}-{seed}.mp4"],stdin=subprocess.PIPE)
 font={n:ImageFont.load_default(n) for n in (16,20,22,30)}
 last=[None]
 def render(a,s):
  terminal=any(x["event"]=="trial_end" for x in s["events"])
  if last[0] is not None and not terminal and s["t"]-last[0]<.4999:return
  elapsed=s["t"]-last[0] if last[0] is not None else .5;last[0]=s["t"]
  im=Image.new("RGB",(1280,720),(23,30,27));d=ImageDraw.Draw(im)
  d.text((24,13),"HOUSE FLIPPER 2 / GAME2SIM",font=font[16],fill=(151,219,178))
  d.text((24,37),"Utility room work order",font=font[30],fill=(239,242,231))
  d.text((685,22),f"Seed {seed} | simulated {s['t']:.2f}s | 2x replay",font=font[20],fill=(227,231,236))
  requested=a.game.request;d.text((685,51),f"PLAN: {mode.upper()} | CLIENT FINISH: {requested.upper()}",font=font[20],fill=(240,200,118))
  views=capture_views(a,mode)
  im.paste(views["overview"]["image"],(24,91))
  d=ImageDraw.Draw(im);d.rectangle((930,99,1245,312),fill=(17,23,29),outline=(80,193,174),width=2)
  d.text((943,106),"MODEL VIEW / WRIST",font=font[16],fill=(151,219,178))
  im.paste(views["wrist"]["image"],(942,132))
  d=ImageDraw.Draw(im);d.text((24,636),f"TRASH {len(a.game.trash)}/3    STAINS {len(a.game.stains)}/3    PAINTED {len(a.game.paint)}/4",font=font[20],fill=(221,230,235))
  d.text((24,672),f"TOOL {s['action']['tool'].upper()}   |   MATCHING SUBGOALS {a.game.goals}/10",font=font[20],fill=(148,184,201))
  d.text((866,641),f"SCORE {a.game.score}/100",font=font[22],fill=(151,219,178))
  if terminal:
   d.text((866,673),"ORDER ACCEPTED" if a.game.completed else "REJECTED: WRONG FINISH",font=font[20],fill=(151,219,178) if a.game.completed else (250,166,105))
  for _ in range(36 if terminal else max(1,round(12*elapsed))):out.stdin.write(im.tobytes())
 try:r=run(mode,seed,recording=record,frame_sink=render)
 finally:out.stdin.close();assert out.wait()==0
 assert r["completed"]==(mode=="win"),r
 print(json.dumps({k:r[k] for k in ("completed","seconds","source_score","benchmark_score")}))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=101);p.add_argument("--mode",choices=("win","lose"),required=True);p.add_argument("--record");a=p.parse_args();video(a.seed,a.mode,a.record)
