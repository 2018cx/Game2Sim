"""Export 24 actual encoded-video frames and check their visible HUD against native logs."""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont
from render_review import playback_rows


def rows(path,plan):
    selected=[]; pos=0
    for row,speed,hold,_,terminal in playback_rows(path,plan):
        selected.append((pos,row,speed))
        pos+=hold+(42 if terminal else 0)
    n=len(selected)
    grip=next(i for i,(_,r,_) in enumerate(selected) if any(e["event"]=="grip_contact" for e in r["events"]))
    chosen={0,grip-1,grip,n-1}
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


def ocr(im):
    b=io.BytesIO()
    im.crop((34,62,670,127)).resize((1272,130),Image.Resampling.LANCZOS).save(b,format="PNG")
    r=subprocess.run(["tesseract","stdin","stdout","--psm","6"],input=b.getvalue(),
                     capture_output=True,check=True)
    return r.stdout.decode().strip()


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
            observed=ocr(im)
            expected=f"Clock {row['t']:05.1f} s Receipts ${row['score_cents']/100:.2f} Stock {len(row['stocked'])}/6"
            normalized=" ".join(observed.split())
            m=re.search(r"Clock\s*([0-9.]+)\s*s.*?Receipts\s*[$S]?\s*(\d+\.\d{2}).*?Stock\s*(\d+)\s*/\s*6",normalized,re.I)
            assert m and (float(m[1]),float(m[2]),int(m[3]))==(round(row["t"],1),row["score_cents"]/100,len(row["stocked"])),(frame,expected,observed)
            assert re.search(r"seed\s+00",normalized,re.I) and plan.replace("_"," ") in normalized.lower(),(frame,observed)
            d.text((x+10,y+361),f"Encoded frame {frame:03} | {expected}",font=font,fill=(229,246,242))
            outputs.append({"frame":frame,"sim_seconds":row["t"],"visible_hud":observed,"expected":expected})
        terminal=selected[-1][1]; official=table[cond,"0"]
        assert float(official["seconds"])==terminal["t"] and float(official["source_score"])==terminal["score_cents"]/100
        sheet.save(a.out/f"market-{stem}-12-decoded-frame-contact-sheet.jpg",quality=88)
        report[stem]={"terminal_official_trial_seconds":terminal["t"],"terminal_official_score":terminal["score_cents"]/100,
                      "sample_count":12,"samples":outputs}
    (a.out/"market-24-frame-hud-audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Two 12-frame decoded H264 grids; all 24 visible HUD clocks, scores, stock counts, seeds and plans matched.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("recordings","media","table","out"):
        p.add_argument(name,type=Path)
    main(p.parse_args())
