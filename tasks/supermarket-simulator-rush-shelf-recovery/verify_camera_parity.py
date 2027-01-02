"""Check native API pixels, head display orientation, and encoded clip timing/FOV."""
import argparse
import base64
import hashlib
import json
from io import BytesIO
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

from env.agent import call
from env.market import Market
from env.render import HEIGHT, IN_H, IN_W, WIDTH
from render_review import letterbox, playback_rows, restore


def pixels(m, cam):
    response=call(m,{"tool":"observe","args":{"camera":cam}})
    assert response["camera"]==cam and "png_b64" in response
    return np.asarray(Image.open(BytesIO(base64.b64decode(response["png_b64"],validate=True))).convert("RGB"))


def check_source(value, expected):
    assert value==expected, "camera source or pre-encode pixels do not match the selected simulator frame"


def sha(pixels):
    return hashlib.sha256(pixels.tobytes()).hexdigest()


def encoded_inset(path,index):
    x,y=WIDTH-IN_W-27,HEIGHT-IN_H-35
    proc=subprocess.run(["ffmpeg","-v","error","-threads","1","-filter_threads","1","-i",str(path),"-vf",
                         f"select=eq(n\\,{index}),format=rgb24,crop={IN_W}:{IN_H}:{x}:{y}",
                         "-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],
                        capture_output=True,check=True)
    return np.frombuffer(proc.stdout,dtype=np.uint8).reshape(IN_H,IN_W,3)


def identity(recordings,media,cond):
    filename="market-win.mp4" if cond=="win" else "market-loss.mp4"
    paths=[recordings/f"{cond}-00.jsonl.gz",media/filename,
           (media/filename).with_suffix(".frames.json"),Path(__file__)]
    found={}
    for path in paths:
        h=hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda:f.read(2**20),b""):h.update(block)
        found[path.name]=h.hexdigest()
    return found


def audit(recordings,media,condition="both"):
    result={"api_native_size_w_h":{},"head_old_camera_right_world_z":[],"clips":{}}
    m=Market(0)
    try:
        for cond,plan in (("win","urgent_first"),("lose","bulk_first")):
            if condition not in ("both",cond): continue
            filename=f"market-{cond if cond=='win' else 'loss'}.mp4"
            cached_file=media/"market-loss-parity.json"
            cached_key=media/"market-loss-parity.identity.json"
            if cond=="lose" and condition=="both" and cached_file.is_file() and cached_key.is_file():
                if json.loads(cached_key.read_text())==identity(recordings,media,cond):
                    completed=json.loads(cached_file.read_text())
                    assert completed["clips"][filename]["adjacent_grasp_source_rejected"]
                    assert completed["clips"][filename]["nonuniform_resize_rejected"]
                    if result["api_native_size_w_h"]:
                        assert result["api_native_size_w_h"]==completed["api_native_size_w_h"]
                    else:
                        result["api_native_size_w_h"]=completed["api_native_size_w_h"]
                    result["head_old_camera_right_world_z"].extend(completed["head_old_camera_right_world_z"])
                    result["clips"][filename]=completed["clips"][filename]
                    result["loss_reused_exact_verified_inputs"]=True
                    continue
            indexed=[]; cursor=0
            for row,_,hold,_,terminal in playback_rows(recordings/f"{cond}-00.jsonl.gz",plan):
                indexed.append((cursor,row))
                cursor+=hold+(42 if terminal else 0)
            length=len(indexed)
            g=next(i for i,(_,row) in enumerate(indexed)
                   if any(e["event"]=="grip_contact" for e in row["events"]))
            assert g>0 and abs(indexed[g][1]["t"]-indexed[g-1][1]["t"]-.048)<.002
            before,grasp=indexed[g-1][1],indexed[g][1]
            evt=next(e for e in grasp["events"] if e["event"]=="grip_contact")
            assert 0<=grasp["t"]-evt["t"]<.049 and evt["sku"] in grasp["grip_skus"] and evt["sku"] not in before["grip_skus"]
            carton=f'carton_{evt["sku"]}'
            def fingers(row):
                return sorted({finger for finger in ("finger_left","finger_right")
                               if any(carton in c[:2] and finger in c[:2] for c in row["contacts"])})
            assert fingers(before)==[] and fingers(grasp)==["finger_left","finger_right"]
            chosen=dict((indexed[i][0],indexed[i][1]) for i in (0,g-1,g,(2*length)//3,length-1))
            rows_actual=json.loads((media/filename).with_suffix(".frames.json").read_text())
            assert len(rows_actual)==length
            manifest={e["video_first_frame"]:e for e in rows_actual}
            assert len(manifest)==length
            captured=[]
            for index,row in chosen.items():
                restore(m,row)
                wrist=pixels(m,"wrist")
                assert wrist.shape==(480,640,3)
                assert np.array_equal(wrist,m.camera_rgb("wrist"))
                expected=letterbox(wrist)
                assert np.all(expected[:,:40]==[17,30,31]) and np.all(expected[:,-40:]==[17,30,31])
                sidecar=manifest[index]
                assert (sidecar["t"],sidecar["seed"],sidecar["plan"],sidecar["physics_step"],sidecar["camera"])==(
                    row["t"],0,plan,round(row["t"]/.008),"wrist")
                check_source(sidecar["source_rgb_sha256"],sha(wrist))
                check_source(sidecar["pre_encode_inset_rgb_sha256"],sha(expected))
                shown=encoded_inset(media/filename,index)
                err=np.abs(shown.astype(np.int16)-expected.astype(np.int16))
                # The mp4 is lossy; its lossless pre-encode image is an exact resize.
                assert err.mean()<6 and np.quantile(err,.95)<18,(filename,index,err.mean(),np.quantile(err,.95))
                captured.append({"video_frame":index,"sim_seconds":row["t"],"mean_absolute_rgb_error":round(float(err.mean()),3),
                                 "p95_absolute_rgb_error":float(np.quantile(err,.95))})
            wrong_pre_grasp=manifest[indexed[g-1][0]]["source_rgb_sha256"]
            right_grasp=manifest[indexed[g][0]]["source_rgb_sha256"]
            assert wrong_pre_grasp!=right_grasp, "adjacent grasp poses must be discriminable"
            restore(m,indexed[g][1]); wrist=pixels(m,"wrist")
            stretched=np.asarray(Image.fromarray(wrist).resize((IN_W,IN_H),Image.Resampling.BILINEAR))
            def reject(candidate,expected):
                try:
                    check_source(candidate,expected)
                except AssertionError:
                    return True
                raise AssertionError("mutated image unexpectedly matched")
            result["clips"][filename]={"samples":captured,
                "adjacent_grasp_source_rejected":reject(wrong_pre_grasp,right_grasp),
                "nonuniform_resize_rejected":reject(sha(stretched),manifest[indexed[g][0]]["pre_encode_inset_rgb_sha256"]),
                "grasp_adjacent_sim_seconds":[before["t"],grasp["t"]],
                "finger_to_carton_contacts":[fingers(before),fingers(grasp)],
                "carton":carton}
            # Test all optical streams from the exact same simulator pose.
            m.close()
            for row in (indexed[g-1][1],indexed[g][1]):
                restore(m,row)
                raw=m.image("head",640,480)
                head=pixels(m,"head")
                # Camera x axis in world coordinates. After CCW pixel rotation
                # old right becomes display up. Positive Z is world up.
                right_z=float(m.data.cam_xmat[m.cam_ids["head"]].reshape(3,3)[2,0])
                assert right_z>.85 and np.array_equal(np.rot90(raw),head)
                result["head_old_camera_right_world_z"].append(round(right_z,8))
                nav=pixels(m,"nav")
                assert nav.shape==wrist.shape and np.array_equal(m.camera_rgb("nav"),nav)
                for cam,im in (("head",head),("wrist",wrist),("nav",nav)):
                    result["api_native_size_w_h"][cam]=[im.shape[1],im.shape[0]]
        return result
    finally:
        m.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("recordings",type=Path)
    p.add_argument("media",type=Path)
    p.add_argument("report",type=Path)
    p.add_argument("--condition",choices=("both","win","lose"),default="both")
    a=p.parse_args()
    result=audit(a.recordings,a.media,a.condition)
    a.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
