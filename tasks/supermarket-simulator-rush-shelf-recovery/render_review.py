"""Stream final native MJCF state recordings into a 720p review video."""
import argparse,gzip,json,subprocess
from pathlib import Path
from PIL import Image,ImageFont
from env.market import Market
from env.render import draw_dashboard,event_caption,WIDTH,HEIGHT,IN_W,IN_H,FPS

def play(m,path,out,plan,seed):
    # Scan events only, avoiding retention of tens of thousands of contact arrays.
    event_times=[]
    with gzip.open(path,'rt') as src:
        for line in src:
            r=json.loads(line)
            event_times.extend(e["t"] for e in r["events"] if e["event"] in ("checkout_paid","round_complete","urgent_customer_left"))
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}","-framerate",FPS,"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","24","-pix_fmt","yuv420p","-threads","2","-movflags","+faststart",str(out)]
    writer=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    last_caption="Replenish, then use the register"
    next_idx=0; n=0
    try:
        with gzip.open(path,'rt') as src:
            for idx,line in enumerate(src):
                row=json.loads(line); terminal=None
                for event in row["events"]:
                    caption=event_caption(event)
                    if caption:
                        last_caption=caption
                        if event["event"] in ("urgent_customer_left","round_complete"): terminal=caption
                if idx<next_idx and not terminal: continue
                speed=5 if any(abs(row["t"]-t)<.5 for t in event_times) else 55
                hold=2 if plan=="bulk_first" and speed==55 else 1
                m.data.qpos[:]=row["qpos"];m.data.qvel[:]=row["qvel"];m.data.ctrl[:]=row["ctrl"]
                m.mj.mj_forward(m.model,m.data)
                scene=m.image("overview",WIDTH,HEIGHT)
                wrist=m.image("wrist",WIDTH,HEIGHT)
                # Downsample the same native camera pixels, not an external observer.
                import numpy as np
                wrist=np.asarray(Image.fromarray(wrist).resize((IN_W,IN_H),Image.Resampling.BILINEAR))
                im=draw_dashboard(scene,wrist,row,plan,seed,speed,last_caption,terminal,ImageFont)
                blob=im.tobytes()
                for _ in range(hold): writer.stdin.write(blob)
                n+=1
                if n%10==0: print(plan,n,"frame",idx,flush=True)
                if terminal:
                    for _ in range(42):writer.stdin.write(im.tobytes())
                    break
                next_idx=idx+speed*hold
    finally:
        writer.stdin.close();rc=writer.wait()
    if rc or not terminal: raise RuntimeError('render failed or missing terminal event')
    print(out,'frames',n,'terminal',terminal,flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--recordings",required=True);ap.add_argument("--out",required=True);ap.add_argument("--condition",choices=("win","lose","both"),default="both");ap.add_argument("--head",action="store_true")
    a=ap.parse_args(); root=Path(a.recordings); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    m=Market(0)
    try:
        for condition,plan in (("win","urgent_first"),("lose","bulk_first")):
            if a.condition not in ("both",condition): continue
            play(m,root/f"{condition}-00.jsonl.gz",out/f"market-{condition if condition=='win' else 'loss'}.mp4",plan,0)
        if a.head:
            import base64
            from env.agent import call
            with gzip.open(root/"win-00.jsonl.gz","rt") as src:
                for line in src:
                    row=json.loads(line)
                    if row["t"]>=18.: break
            m.data.qpos[:]=row["qpos"]; m.data.qvel[:]=row["qvel"]; m.data.ctrl[:]=row["ctrl"]
            m.mj.mj_forward(m.model,m.data)
            native=call(m,{"tool":"observe","args":{"camera":"head"}})
            (out/"market-native-head-camera.png").write_bytes(base64.b64decode(native["png_b64"]))
    finally:m.close()
if __name__=='__main__':main()
