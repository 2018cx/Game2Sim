"""Render silent annotated replays from actual Bullet trials; record 20 Hz state."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

# Allow invocation with python tools/replay_media.py from the task folder.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.trial import run

LABELS = {"fuel":"COAL IN","ore":"ORE IN","plate_out":"PLATE OUT",
          "gear_in":"GEAR CELL IN","gear_out":"GEAR OUT","belt_plate":"PLATE IN",
          "belt_gear":"GEAR IN","belt_out0":"BELT OUT","belt_out1":"BELT OUT",
          "ship0":"SHIP","ship1":"SHIP","ship2":"SHIP","ship3":"SHIP"}
W,H = 1280,720

def renderer(output,seed,plan):
    import numpy as np
    import pybullet as p
    from PIL import Image,ImageDraw,ImageFont
    from env.layout import PAD_TOP
    fonts={}
    for size in (14,16,18,20,23,27,32):
        fonts[size]=ImageFont.load_default(size)
    out=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo",
                        "-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate","24","-i","-",
                        "-an","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-preset","fast",
                        "-crf","23","-movflags","+faststart",str(output)],stdin=subprocess.PIPE)
    camera = np.array(p.computeProjectionMatrixFOV(47,1216/532,.04,6.)).reshape(4,4,order="F")
    view = np.array(p.computeViewMatrix((.32,-.04,2.),(.32,0,0),(0,1,0))).reshape(4,4,order="F")
    last_paint=[-1.0]
    seen_products=set()
    def view_pixels(sim,w,h,name):
        eye,target,fov=sim.camera(name)
        v=p.computeViewMatrix(eye,target,(0,1,0))
        q=p.computeProjectionMatrixFOV(fov,w/h,.04,6.)
        _,_,rgba,_,_=sim.call("getCameraImage",w,h,v,q,renderer=p.ER_TINY_RENDERER,shadow=0,
                             lightDirection=(-1,-2,4),lightColor=(1,.97,.91),lightAmbientCoeff=.62,
                             lightDiffuseCoeff=.70,flags=p.ER_NO_SEGMENTATION_MASK)
        return rgba.tobytes()

    def render(sim,state):
        if plan=="reserve_plates":
            for body,obj in list(sim.items.items()):
                kind=obj["kind"]
                if kind not in ("plate","gear","belt") or kind in seen_products or body in sim._contacts()[1]:
                    continue
                x,y,z=sim.pos(body)
                # A native camera screenshot of this actual output body
                # on its recipe tray, not a separately staged material set.
                ww,hh=1280,720
                eye=(x+.25,y-.26,z+.30);target=(x,y,z)
                _,_,rgba,_,_=sim.call("getCameraImage",ww,hh,p.computeViewMatrix(eye,target,(0,0,1)),
                    p.computeProjectionMatrixFOV(43,ww/hh,.04,6.),renderer=p.ER_TINY_RENDERER,
                    shadow=1,lightDirection=(-1,-2,4),lightColor=(1,.97,.91),
                    lightAmbientCoeff=.62,lightDiffuseCoeff=.70,flags=p.ER_NO_SEGMENTATION_MASK)
                Image.frombytes("RGBA",(ww,hh),rgba.tobytes()).convert("RGB").save(output.parent/f"factorio-panda-product-{kind}.png")
                seen_products.add(kind)
        terminal=any(x["event"]=="trial_end" for x in state["events"])
        near_event = state["t"] < 2.5 or state["t"] > (94.0 if plan=="reserve_plates" else 84.0)
        cadence = .25 if near_event else 1.0
        if not terminal and state["t"]-last_paint[0]<cadence-1e-5:
            return
        elapsed = state["t"]-last_paint[0] if last_paint[0]>=0 else cadence
        last_paint[0]=state["t"]
        im=Image.new("RGB",(W,H),(16,25,35))
        dr=ImageDraw.Draw(im)
        dr.text((32,18),"GAME2SIM / FACTORIO",font=fonts[16],fill=(108,229,202))
        dr.text((32,42),"Finite-batch belt line",font=fonts[32],fill=(243,247,250))
        dr.text((690,26),("RESERVE TWO PLATES" if plan=="reserve_plates"
                          else "SPEND ALL SIX PLATES ON GEARS"),font=fonts[20],fill=(246,196,92))
        tempo=3
        if terminal or near_event:
            tempo=1
        dr.text((690,54),f"Seed {seed}   |   simulated {state['t']:.1f} s   |   playback {tempo}x",font=fonts[18],fill=(209,220,230))
        z=float(state["source_score"])
        main=Image.frombytes("RGBA",(456,200),view_pixels(sim,456,200,"overview")).convert("RGB")
        im.paste(main.resize((1216,532),Image.Resampling.LANCZOS),(32,95))
        dr=ImageDraw.Draw(im)
        for name,label in LABELS.items():
            x,y = sim.xy[name]
            projected=camera @ view @ np.array([x,y-.035,PAD_TOP,1])
            px=int((projected[0]/projected[3]+1)*608)+32
            py=int((1-projected[1]/projected[3])*266)+95
            dr.rounded_rectangle((px-40,py-10,px+40,py+9),radius=3,fill=(24,35,45))
            dr.text((px,py),label,font=fonts[14],fill=(233,239,243),anchor="mm")
        dr.rounded_rectangle((941,103,1234,305),6,fill=(18,30,41),outline=(43,204,185),width=2)
        dr.text((952,111),"WRIST CAMERA",font=fonts[14],fill=(108,229,202))
        wrist=Image.frombytes("RGBA",(204,117),view_pixels(sim,204,117,"wrist")).convert("RGB")
        im.paste(wrist.resize((272,156),Image.Resampling.LANCZOS),(951,137))
        dr=ImageDraw.Draw(im)
        action=state["action"]
        a=action["tool"] if isinstance(action,dict) else action
        dr.text((32,642),f"PLATES {sim.game.produced['plate']}  /  GEARS {sim.game.produced['gear']}  /  BELTS CRAFTED {int(z)}",font=fonts[20],fill=(217,227,237))
        dr.text((32,671),f"TOOL {a.upper()}  |  ACTIVE RECIPE(S) {', '.join(sorted(sim.game.busy)) or 'NONE'}",font=fonts[16],fill=(136,169,186))
        dr.text((777,642),f"DELIVERED {sim.game.delivered}/4   SCORE {state['benchmark_score']:.0f}/100",font=fonts[23],fill=(108,229,202))
        budget = [entry for entry in sim.game.events if entry["event"]=="budget_exhausted"]
        if terminal:
            dr.text((777,674),"COMPLETE" if sim.game.completed else "STOP: NO DIRECT IRON PLATE LEFT",font=fonts[18],
                    fill=(105,223,169) if sim.game.completed else (248,171,109))
        elif budget:
            dr.text((777,674),"NO DIRECT IRON PLATE LEFT",font=fonts[18],fill=(248,171,109))
        pixels=im.tobytes()
        for _ in range(36 if terminal else max(1,round(24*elapsed/tempo))):
            out.stdin.write(pixels)
    def finish():
        out.stdin.close()
        if out.wait()!=0:
            raise RuntimeError("video encoder failed")
    return render,finish

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed",type=int,required=True)
    ap.add_argument("--condition",choices=("win","lose"),required=True)
    ap.add_argument("--video",type=Path)
    ap.add_argument("--trajectory",type=Path,required=True)
    a=ap.parse_args()
    plan={"win":"reserve_plates","lose":"all_gears"}[a.condition]
    sink,end=(None,lambda:None) if not a.video else renderer(a.video,a.seed,plan)
    try:
        result=run(plan,a.seed,recording=a.trajectory,frame_sink=sink)
    finally:
        end()
    assert result["completed"] == (a.condition=="win"), result["notes"]
    print(json.dumps({k:result[k] for k in ("completed","timed_out","seconds","source_score",
                                            "benchmark_score","notes")}))

if __name__=="__main__":
    main()
