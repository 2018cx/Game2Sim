"""Export 24 actual encoded-video frames and check their visible HUD against native logs."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from env.render import draw_dashboard,WIDTH,HEIGHT,IN_W,IN_H
from render_review import playback_rows


def rows(path,plan):
    selected=[]; pos=0
    for row,speed,hold,_,terminal in playback_rows(path,plan):
        selected.append((pos,row,speed))
        pos+=hold+(42 if terminal else 0)
    n=len(selected)
    grip=next(i for i,(_,r,_) in enumerate(selected) if any(e["event"]=="grip_contact" for e in r["events"]))
    chosen={0,grip-1,grip,n-1}
    # Ensure the first scored placement and receipt events are represented,
    # in addition to the grasp, restart and end.
    stock=next((i for i,(_,r,_) in enumerate(selected) if any(e["event"]=="shelf_stocked" for e in r["events"])),None)
    if stock is not None: chosen.add(stock)
    for i,(_,r,_) in enumerate(selected):
        if any(e["event"]=="checkout_paid" for e in r["events"]):
            chosen.add(i)
    for i in (round(x*(n-1)/11) for x in range(12)):
        if len(chosen)<12:
            chosen.add(i)
    for i in range(n):
        if len(chosen)>=12:
            break
        chosen.add(i)
    return [selected[i] for i in sorted(chosen)]


def decode(path,indices):
    filt="+".join(f"eq(n\\,{i})" for i in indices)
    out=subprocess.run(["ffmpeg","-v","error","-threads","1","-filter_threads","1","-i",str(path),
                        "-vf",f"select={filt}","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"],
                       capture_output=True,check=True).stdout
    frame=1280*720*3
    assert len(out)==len(indices)*frame
    return [Image.frombytes("RGB",(1280,720),out[i:i+frame]) for i in range(0,len(out),frame)]


def check_visible_hud(im,row,plan,speed):
    # Compare the actual encoded/decoded HUD's pixels against the reference
    # raster reconstructed from the independent native recording row. Also
    # ensure that each wrong value/label is independently rejected.
    actual=np.asarray(im)[64:152,34:662].astype(np.float32)
    blank=np.zeros((HEIGHT,WIDTH,3),dtype=np.uint8)
    wrist=np.zeros((IN_H,IN_W,3),dtype=np.uint8)
    def expected(r,seed=0,p=plan):
        rendered=draw_dashboard(blank,wrist,r,p,seed,speed,"",None,ImageFont)
        return np.asarray(rendered)[64:152,34:662].astype(np.float32)
    correct=expected(row)
    ma=float(np.abs(actual-correct).mean())
    assert ma<6,ma
    variants={"wrong_clock":expected(dict(row,t=row["t"]+.7)),
              "wrong_receipt":expected(dict(row,score_cents=row["score_cents"]+5)),
              "wrong_stock":expected(dict(row,stocked=row["stocked"][:-1] if row["stocked"] else [0])),
              "wrong_plan":expected(row,p="bulk_first" if plan=="urgent_first" else "urgent_first"),
              "wrong_seed":expected(row,seed=1)}
    tests={}
    for name,bad in variants.items():
        mask=np.max(np.abs(correct-bad),axis=2)>50
        assert mask.sum()>5
        right=float(np.abs(actual[mask]-correct[mask]).mean())
        wrong=float(np.abs(actual[mask]-bad[mask]).mean())
        assert right<wrong/3,(name,right,wrong)
        tests[name]={"right_mae":round(right,3),"wrong_mae":round(wrong,3)}
    return {"visible_raster_mae":round(ma,4),"mutations_rejected":tests}


def main(a):
    table={(r["condition"],r["seed"]):r for r in csv.DictReader(a.table.open())}
    report={}
    for cond,stem,plan in (("win","win","urgent_first"),("lose","loss","bulk_first")):
        selected=rows(a.recordings/f"{cond}-00.jsonl.gz",plan)
        assert len(selected)==12
        frames=decode(a.media/f"market-{stem}.mp4",[i for i,_,_ in selected])
        sheet=Image.new("RGB",(640*3,386*4),(21,27,26));d=ImageDraw.Draw(sheet)
        font=ImageFont.load_default(size=18)
        outputs=[]
        for k,(im,(frame,row,speed)) in enumerate(zip(frames,selected)):
            x,y=(k%3)*640,(k//3)*386
            sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),(x,y))
            observed=check_visible_hud(im,row,plan,speed)
            expected=f"Clock {row['t']:05.1f} s Receipts ${row['score_cents']/100:.2f} Stock {len(row['stocked'])}/6"
            d.text((x+10,y+361),f"Encoded frame {frame:03} | {expected}",font=font,fill=(229,246,242))
            outputs.append({"frame":frame,"sim_seconds":row["t"],"decoded_hud_pixel_check":observed,"expected":expected})
        terminal=selected[-1][1]; official=table[cond,"0"]
        assert float(official["seconds"])==terminal["t"] and float(official["source_score"])==terminal["score_cents"]/100
        sheet.save(a.out/f"market-{stem}-12-decoded-frame-contact-sheet.jpg",quality=88)
        report[stem]={"terminal_official_trial_seconds":terminal["t"],"terminal_official_score":terminal["score_cents"]/100,
                      "sample_count":12,"samples":outputs}
    (a.out/"market-24-frame-hud-audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Two 12-frame decoded H264 grids; all 24 visible HUD rasters correspond to actual native trace clock, score, stock, seed and plan; 120 incorrect variants rejected.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("recordings","media","table","out"):
        p.add_argument(name,type=Path)
    main(p.parse_args())
