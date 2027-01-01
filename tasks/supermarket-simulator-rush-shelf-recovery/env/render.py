"""Render real full-state trajectories to complete 1280×720 review clips."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

from env.market import Market
from env.rules import URGENT_DEADLINE

WIDTH,HEIGHT=1280,720
IN_W,IN_H=320,180
FPS="125/6"  # one frame per 0.048 s at 1x


def load(path):
    # Select 5x frame states while preserving every logged event for accurate captions.
    out=[]; pending=[]
    with gzip.open(path,"rt",encoding="utf-8") as src:
        for idx,line in enumerate(src):
            row=json.loads(line); pending.extend(row["events"])
            if idx%5==0:
                row["events"]=pending; pending=[]; out.append(row)
        if row["t"]!=out[-1]["t"] or pending:
            row["events"]=pending; out.append(row)
    return out


def draw_dashboard(im, inset, frame, plan, seed, rate, latest, terminal, Font):
    from PIL import Image,ImageDraw
    im=Image.fromarray(im)
    ink=(242,246,242)
    d=ImageDraw.Draw(im)
    def msg(x,y,title,size=22,color=ink):
        d.text((x,y),title,fill=color,font=Font.load_default(size=size))
    d.rounded_rectangle((22,19,682,156),radius=12,fill=(17,30,31),outline=(82,103,102),width=2)
    msg(39,30,"RUSH SHELF RECOVERY  /  SIMULATION",25)
    msg(39,67,f"Seed {seed:02d}  |  {plan.replace('_',' ')}  |  {rate}x playback",22,(184,211,204))
    msg(39,99,f"Clock {frame['t']:05.1f} s    Receipts ${frame['score_cents']/100:.2f}    Stock {len(frame['stocked'])}/6",23)
    red="PAID" if 0 in frame["paid"] else f"DUE {URGENT_DEADLINE:.0f}s"
    purple="PAID" if 5 in frame["paid"] else "WAITING"
    msg(39,126,f"Red {red}    |    Purple {purple}",18,(230,177,158) if 0 not in frame["paid"] else (161,224,177))
    x,y=WIDTH-IN_W-27,HEIGHT-IN_H-35
    d.rounded_rectangle((x-5,y-22,x+IN_W+5,y+IN_H+5),radius=7,fill=(17,30,31))
    msg(x+8,y-20,"WRIST CAMERA",14,(184,211,204))
    im.paste(Image.fromarray(inset),(x,y))
    d.rounded_rectangle((22,HEIGHT-103,918,HEIGHT-28),radius=12,fill=(17,30,31))
    msg(38,HEIGHT-90,f"Motion: {frame['act'].replace('_',' ')}",18,(184,211,204))
    msg(38,HEIGHT-63,terminal or latest,22)
    return im


def event_caption(e):
    from env.scene import COLOR_NAMES
    names={"shelf_stocked": lambda: f"Supported shelf placement: {COLOR_NAMES[e['sku']]}",
           "checkout_paid": lambda: f"Reader accepted {COLOR_NAMES[e['sku']]} ticket  +${e['cents']/100:.2f}",
           "direct_scan_blocked":lambda:"Reader rejected direct-from-receiving scan",
           "urgent_customer_left":lambda:"FAIL: red ticket expired before checkout",
           "round_complete":lambda:"PASS: both tickets paid; stock threshold met"}
    return names[e["event"]]() if e["event"] in names else None


def render(recording,seed,plan,output):
    from PIL import ImageFont
    frames=load(recording)
    if len(frames)<2:
        raise ValueError("recording ended before the scene could be played")
    output=Path(output)
    output.parent.mkdir(exist_ok=True,parents=True)
    moments=[e["t"] for row in frames for e in row["events"]
             if e["event"] in ("checkout_paid","urgent_customer_left","round_complete")]
    firstcam=Market(seed)
    second=firstcam.mj.Renderer(firstcam.model,height=IN_H,width=IN_W,max_geom=1000)
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size",f"{WIDTH}x{HEIGHT}","-framerate",FPS,"-i","-","-an","-c:v","libx264","-preset","veryfast",
             "-crf","24","-pix_fmt","yuv420p","-threads","2","-movflags","+faststart",str(output)]
    writer=subprocess.Popen(command,stdin=subprocess.PIPE)
    latest="Replenish, then use the register"
    idx=last=0
    try:
        while True:
            row=frames[idx]
            terminal=None
            for item in frames[last:idx+1]:
                for event in item["events"]:
                    caption=event_caption(event)
                    if caption:
                        latest=caption
                        if event["event"] in ("urgent_customer_left","round_complete"):
                            terminal=caption
            last=idx+1
            stride=1 if any(abs(row["t"]-t)<=.5 for t in moments) else 6
            rate=5*stride
            firstcam.data.qpos[:]=row["qpos"]
            firstcam.data.qvel[:]=row["qvel"]
            firstcam.data.ctrl[:]=row["ctrl"]
            firstcam.mj.mj_forward(firstcam.model,firstcam.data)
            scene=firstcam.image("overview",WIDTH,HEIGHT)
            second.update_scene(firstcam.data,camera=firstcam.cam_ids["wrist"],scene_option=firstcam.visual_option)
            im=draw_dashboard(scene,second.render(),row,plan,seed,rate,latest,terminal,ImageFont)
            if idx==0:
                im.save(output.with_suffix(".png"))
            blob=im.tobytes()
            writer.stdin.write(blob)
            if idx==len(frames)-1:
                for _ in range(42):
                    writer.stdin.write(blob)
                break
            idx=min(len(frames)-1,idx+stride)
    finally:
        writer.stdin.close()
        bad=writer.wait()
        firstcam.close()
        second.close()
    if bad:
        raise RuntimeError(f"ffmpeg exited with status {bad}")


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--seed",type=int,required=True)
    a.add_argument("--plan",required=True)
    a.add_argument("--record",required=True)
    a.add_argument("--out",required=True)
    p=a.parse_args()
    render(p.record,p.seed,p.plan,p.out)


if __name__=="__main__":
    main()
