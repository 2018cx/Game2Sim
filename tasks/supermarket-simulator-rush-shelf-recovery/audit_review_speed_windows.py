"""Verify selected/encoded frame timing against native event ticks."""
import argparse
import gzip
import json
from fractions import Fraction
from pathlib import Path
import subprocess

RATE=Fraction(125,6)

def audit(recording, video, manifest):
    rows=[json.loads(x) for x in gzip.open(recording,"rt")]
    truth={}
    for row in rows:
        for event in row["events"]:
            k=event["event"]
            if k=="grip_contact" and "first_grasp" not in truth:
                truth["first_grasp"]=event["t"]
            elif k=="shelf_stocked":
                truth[f"stocked_{event['sku']}"]=event["t"]
            elif k=="checkout_paid":
                truth[f"checkout_{event['sku']}"]=event["t"]
            elif k in ("round_complete","urgent_customer_left"):
                truth[k]=event["t"]
    frames=json.loads(manifest.read_text())
    exact={f["physics_step"]:f for f in frames}
    assert len(exact)==len(frames)
    assert frames[0]["video_first_frame"]==0
    for a,b in zip(frames,frames[1:]):
        assert a["video_first_frame"]+a["frame_count"]==b["video_first_frame"]
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
              "-show_entries","stream=avg_frame_rate,nb_frames,duration","-of","json",str(video)]))["streams"][0]
    assert Fraction(info["avg_frame_rate"])==RATE
    assert int(info["nb_frames"])==frames[-1]["video_first_frame"]+frames[-1]["frame_count"]
    windows=[]
    for name,t in truth.items():
        keys=list(dict.fromkeys(round(r["t"]/.008) for r in rows if t-2.0-1e-8<=r["t"]<=t+min(.24,rows[-1]["t"]-t)+1e-8))
        # The terminal state is faithfully written twice by the native recorder.
        # Its repeated pose remains one encoded terminal hold, not a second timestep.
        assert keys and all(k in exact for k in keys),(name,keys)
        selected=[exact[k] for k in keys]
        assert selected[0]["t"]<=t-2.0+.049 and selected[-1]["t"]>=t-.049,(name,t)
        for a,b in zip(selected,selected[1:]):
            assert a["frame_count"]==1 and b["video_first_frame"]==a["video_first_frame"]+1
            assert 0<b["t"]-a["t"]<=.049
        windows.append({"event":name,"event_t_s":t,"first_native_t_s":selected[0]["t"],
                        "last_native_t_s":selected[-1]["t"],"native_selected_frames":len(selected),
                        "first_encoded_frame":selected[0]["video_first_frame"],
                        "last_encoded_frame":selected[-1]["video_first_frame"]})
    assert "first_grasp" in truth and any(k.startswith("stocked_") for k in truth)
    return {"frame_rate":str(RATE),"encoded_frame_count":int(info["nb_frames"]),
            "normal_rate_window_verified":True,"terminal_hold_frames":frames[-1]["frame_count"],"events":windows}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("recordings",type=Path);p.add_argument("media",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    result={k:audit(a.recordings/("win-00.jsonl.gz" if k=="win" else "lose-00.jsonl.gz"),a.media/f"market-{k}.mp4",a.media/f"market-{k}.frames.json") for k in ("win","loss")}
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    print("All critical event windows contain every native record at the exact encoded frame rate.")
