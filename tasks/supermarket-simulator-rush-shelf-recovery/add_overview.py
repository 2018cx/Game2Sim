"""Add a synchronized, unrestricted reviewer-only full-base inset to a clip."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from env.market import Market
from env.render import FPS, load
from PIL import Image, ImageDraw, ImageFont


def indices(frames):
    last=len(frames)-1
    moments=[e["t"] for row in frames for e in row["events"]
             if e["event"] in ("checkout_paid","urgent_customer_left","round_complete")]
    i=0
    while True:
        yield i
        if i==last:
            for _ in range(42):
                yield i
            break
        rate=1 if any(abs(frames[i]["t"]-t)<=2 for t in moments) else 5
        i=min(last,i+rate)


def render(infile,recording,output,seed):
    rows=load(recording)
    m=Market(seed)
    w,h=320,180
    camera=m.mj.MjvCamera()
    m.mj.mjv_defaultCamera(camera)
    camera.azimuth=-90
    camera.elevation=-39
    camera.distance=2.65
    head=m.mj.Renderer(m.model,height=h,width=w,max_geom=1000)
    label=ImageFont.load_default(size=15)
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        inset=Path(tmp)/"tracking.mp4"
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size",f"{w}x{h}","-framerate",FPS,"-i","-","-c:v","libx264","-threads","2",
             "-preset","fast","-crf","24","-pix_fmt","yuv420p",str(inset)]
        q=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for index in indices(rows):
                row=rows[index]
                m.data.qpos[:]=row["qpos"]
                m.data.qvel[:]=row["qvel"]
                m.mj.mj_forward(m.model,m.data)
                camera.lookat[:]=(*m.base,.61)
                head.update_scene(m.data,camera=camera)
                img=Image.fromarray(head.render())
                dr=ImageDraw.Draw(img)
                dr.rectangle((0,0,w,23),fill=(17,30,31))
                dr.text((8,4),"WHOLE ROBOT  /  REVIEW VIEW",font=label,fill=(220,239,229))
                dr.rectangle((0,0,w-1,h-1),outline=(21,48,43),width=2)
                q.stdin.write(img.tobytes())
                count+=1
        finally:
            q.stdin.close()
            code=q.wait()
            head.close()
            m.close()
        if code:
            raise RuntimeError("Tracking camera could not be encoded")
        n=["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=nb_frames","-of","csv=p=0",str(infile)]
        expected=int(subprocess.check_output(n,text=True).strip())
        if count!=expected:
            raise RuntimeError(f"Replay video frame mismatch: expected {expected}, generated {count}")
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(infile),"-i",str(inset),
             "-filter_complex","[0:v][1:v]overlay=x=W-w-27:y=23:shortest=1","-c:v","libx264",
             "-threads","2","-preset","fast","-crf","21","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
        subprocess.run(cmd,check=True)
        if int(subprocess.check_output([*n[:-1],str(output)],text=True).strip())!=count:
            raise RuntimeError("Overlaid evidence lost frames")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    p.add_argument("--record",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--seed",type=int,required=True)
    a=p.parse_args()
    render(a.input,a.record,a.output,a.seed)


if __name__=="__main__":
    main()
