"""Render recorded physical states: first-person, wrist, and whole robot views."""
import argparse,gzip,json,subprocess
from pathlib import Path
from env.physics import FieldRobot
WIDTH,HEIGHT=1280,720
FPS="125/6"
def load(path):
 with gzip.open(path,"rt") as f:return [json.loads(l) for l in f]

def draw(im,wrist,whole,row,seed,plan,rate,latest):
 from PIL import Image,ImageDraw,ImageFont
 im=Image.fromarray(im);d=ImageDraw.Draw(im)
 def txt(x,y,s,z=22,col=(236,241,232)):d.text((x,y),s,font=ImageFont.load_default(size=z),fill=col)
 d.rounded_rectangle((16,15,760,165),radius=10,fill=(21,29,31))
 txt(30,27,"TWO-ROOM INVESTIGATION   /   SIMULATED EVIDENCE",24)
 txt(30,62,f"{plan}  |  Seed {seed:02}  |  {rate}x  |  Clock {row['t']:.2f}s",21)
 sv=row["survey"];ev=row["evidence"]
 txt(30,90,"Survey " + "   ".join(f"{k}: {v} C" for k,v in sv.items()) if sv else "Survey: no samples",20)
 txt(30,118,"Evidence: "+", ".join(f"{k} {v}" for k,v in ev.items()) if ev else "Evidence: waiting",20)
 txt(30,144,f"Tools placed {len(row['deployed'])}/3      Identification score {row['score']}",17)
 for yy,arr,name in ((20,whole,"WHOLE ROBOT / REVIEW"),(505,wrist,"WRIST CAMERA")):
  x=937;d.rectangle((x-5,yy-3,x+325,yy+202),fill=(21,29,31));txt(x+3,yy+2,name,15)
  im.paste(Image.fromarray(arr),(x,yy+21))
 d.rounded_rectangle((18,618,906,705),radius=9,fill=(21,29,31))
 txt(32,629,f"Motion: {row['act']}",20);txt(32,657,latest,19)
 return im
def render(record,seed,plan,out):
 from PIL import Image
 rows=load(record);m=FieldRobot(seed)
 wrist=m.mj.Renderer(m.model,height=180,width=320)
 whole=m.mj.Renderer(m.model,height=180,width=320)
 cam=m.mj.MjvCamera();m.mj.mjv_defaultCamera(cam);cam.elevation=-45;cam.distance=2.6
 moments=[e["t"] for row in rows for e in row["events"] if e["event"] in ("evidence_observed","identified","unsolved")]
 out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
 cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x720","-framerate",FPS,"-i","-","-an","-c:v","libx264","-preset","fast","-crf","24","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE);i=last=0;latest="Collect evidence before choosing a ghost"
 try:
  while True:
   row=rows[i]
   for r in rows[last:i+1]:
    for e in r["events"]:
     if e["event"]=="survey_sample": latest=f"Room {e['room']}: {e['celsius']} C"
     if e["event"]=="instrument_deployed":latest=f"Placed {e['instrument']} in room {e['room']}"
     if e["event"]=="evidence_observed":latest=f"{e['instrument']} reading: {e['reading']}"
     if e["event"] in ("identified","unsolved"):latest=f"{e['event'].upper()}: {e['guess']}, corroborated={e['corroborated']}"
   last=i+1
   rate=1 if any(abs(row["t"]-t)<=1.3 for t in moments) else 5
   m.data.qpos[:]=row["qpos"];m.data.qvel[:]=row["qvel"];m.data.ctrl[:]=row["ctrl"]
   m.update_displays(row["evidence"]);m.mj.mj_forward(m.model,m.data)
   main=m.image(row["camera"],WIDTH,HEIGHT);wrist.update_scene(m.data,camera="wrist")
   cam.lookat[:]=(*m.base,.64);cam.azimuth=90 if m.base[1]>0 else -90
   whole.update_scene(m.data,camera=cam)
   im=draw(main,wrist.render(),whole.render(),row,seed,plan,rate,latest)
   if i==0:im.save(out.with_suffix(".png"))
   blob=im.tobytes();p.stdin.write(blob)
   if i==len(rows)-1:
    for _ in range(42):p.stdin.write(blob)
    break
   i=min(len(rows)-1,i+rate)
 finally:
  p.stdin.close();rc=p.wait();m.close();wrist.close();whole.close()
 if rc:raise RuntimeError("render failed")
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--seed",type=int,required=True);p.add_argument("--plan",required=True);p.add_argument("--record",required=True);p.add_argument("--out",required=True)
 a=p.parse_args();render(a.record,a.seed,a.plan,a.out)
if __name__=="__main__":main()
