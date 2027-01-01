"""Retiming, rate HUD and contact sheet for a real model-camera replay and its full trace."""
import argparse,gzip,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

W,H=1280,720; FPS=24
EVENTS={"trash_collected","stain_removed","patch_painted","submit_button",
        "wrong_finish_submission","work_order_completed","incomplete_submission"}

def trace_map(record):
    prior=None;groups=[];times=[];index=0;prev_held=()
    with gzip.open(record,"rt") as f:
        for line in f:
            row=json.loads(line);t=row["t"]
            held=tuple(sorted(row["held"]))
            if held!=prev_held:times.append(t);prev_held=held
            times.extend(e["t"] for e in row["events"] if e["event"] in EVENTS)
            terminal=any(x["event"]=="trial_end" for x in row["events"])
            if not terminal and round(t*240)%60:continue
            if not terminal and prior is not None and t-prior<.4999:continue
            elapsed=t-prior if prior is not None else .5
            groups.append((t,index,terminal));index+=36 if terminal else max(1,round(12*elapsed))
            prior=t
    assert groups[0][0]==0 and groups[-1][2] and index>0 and times
    return groups,sorted(set(times)),index

def selection(frames):
    # Compact arithmetic runs; FFmpeg's expression parser cannot safely
    # resolve hundreds of chained eq predicates on all supported builds.
    assert frames==sorted(set(frames))
    runs=[];i=0
    while i<len(frames):
        if i+1==len(frames):
            runs.append(f"eq(n\\,{frames[i]})")
            break
        step=frames[i+1]-frames[i];j=i+2
        while j<len(frames) and frames[j]-frames[j-1]==step:j+=1
        lo,hi=frames[i],frames[j-1]
        runs.append(f"between(n\\,{lo}\\,{hi})*not(mod(n-{lo}\\,{step}))")
        i=j
    assert len(runs)<=52, "fixture frame cadence requires a streamed fallback"
    return "+".join(runs)

def retime(video,record,out,seed):
    groups,events,old_frames=trace_map(record)
    old_probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=nb_frames",
        "-select_streams","v:0","-of","json",str(video)]))
    assert int(old_probe["streams"][0]["nb_frames"])==old_frames,(old_probe,old_frames)
    ix=selection([n for _,n,_ in groups])
    proc=subprocess.Popen(["ffmpeg","-v","error","-threads","1","-i",str(video),"-vf","select="+ix,
        "-fps_mode","passthrough","-pix_fmt","rgb24","-f","rawvideo","-threads","1","-"],stdout=subprocess.PIPE)
    enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24",
        "-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","-","-an","-c:v","libx264","-threads","1",
        "-pix_fmt","yuv420p","-preset","veryfast","-crf","23","-movflags","+faststart",str(out)],stdin=subprocess.PIPE)
    sheet=Image.new("RGB",(6*256,4*144),(25,31,29));font=ImageFont.load_default(20)
    visible=0; counts={"1":0,"2":0};schedule=[];time_out=0.
    try:
        for j,(t,source,terminal) in enumerate(groups):
            data=proc.stdout.read(W*H*3)
            assert len(data)==W*H*3,(source,len(data))
            after=groups[j+1][0] if not terminal else t
            factor=1 if terminal or any(t<=x+.5 and after>=x-2.0 for x in events) else 2
            time_out+=(after-t)/factor if not terminal else 1.5
            n=max(1,round(FPS*time_out)-visible)
            im=Image.frombytes("RGB",(W,H),data)
            d=ImageDraw.Draw(im);d.rectangle((682,14,1240,50),fill=(23,30,27))
            d.text((685,22),f"Seed {seed} | simulated {t:.2f}s | {factor}x replay",font=font,fill=(227,231,236))
            pixels=im.tobytes()
            for _ in range(n):enc.stdin.write(pixels)
            schedule.append({"sim_t_start":t,"sim_t_end":after,"replay_rate":factor,
                             "source_frame":source,"output_first_frame":visible,"output_frames":n})
            visible+=n;counts[str(factor)]+=n
    finally:
        enc.stdin.close();proc.stdout.close()
    assert proc.wait()==enc.wait()==0
    for event in events:
        assert all(x["replay_rate"]==1 for x in schedule if x["sim_t_start"]<=event+.5 and x["sim_t_end"]>=event-2)
    assert 0<visible/FPS<300 and len(schedule)==len(groups) and counts["1"] and counts["2"]
    final_points=[round(i*(visible-1)/23) for i in range(24)]
    select=selection(final_points)
    decoded=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-i",str(out),
        "-vf","select="+select+",scale=256:144","-fps_mode","passthrough","-pix_fmt","rgb24",
        "-f","rawvideo","-threads","1","-"])
    block=256*144*3;assert len(decoded)==24*block,len(decoded)
    for i in range(24):
        tile=Image.frombytes("RGB",(256,144),decoded[i*block:(i+1)*block])
        sheet.paste(tile,((i%6)*256,(i//6)*144))
    sheet.save(out.with_name(out.stem+"-contact-sheet.png"))
    report={"seed":seed,"source_frames":old_frames,"video_frames":visible,"video_seconds":visible/FPS,
            "terminal_simulated_seconds":groups[-1][0],"output_fps":FPS,"frames_by_factor":counts,
            "contact_sheet_tiles":24,"important_event_times_s":events,"schedule":schedule,
            "note":"Retiming repeats frames from the exact physical API-camera replay. No interpolation or physics edits. All source observation instants preserved. Times reflect cut speed, not simulation progress."}
    out.with_name(out.stem+"-timing.json").write_text(json.dumps(report,indent=2)+"\n")
    print({k:report[k] for k in ("source_frames","video_frames","video_seconds","frames_by_factor","contact_sheet_tiles")})

if __name__=="__main__":
    cli=argparse.ArgumentParser();cli.add_argument("video",type=Path);cli.add_argument("record",type=Path)
    cli.add_argument("out",type=Path);cli.add_argument("--seed",type=int,default=102)
    a=cli.parse_args();retime(a.video,a.record,a.out,a.seed)
