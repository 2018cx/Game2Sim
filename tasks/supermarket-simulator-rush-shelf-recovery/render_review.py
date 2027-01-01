"""Stream final native MJCF state recordings into a 720p review video."""
import argparse,gzip,hashlib,json,subprocess,fcntl
from pathlib import Path
from PIL import Image,ImageFont
from env.market import Market
from env.render import draw_dashboard,event_caption,WIDTH,HEIGHT,IN_W,IN_H,FPS

def playback_rows(path, plan):
    """Return the exact model-backed pose rows selected for review playback."""
    critical_times=set(); first_grip=None
    with gzip.open(path,'rt') as src:
        for ix,line in enumerate(src):
            r=json.loads(line)
            for e in r["events"]:
                event=e["event"]
                if event=="grip_contact" and first_grip is None:
                    first_grip=ix
                    critical_times.add(e["t"])
                if event=="shelf_stocked":
                    critical_times.add(e["t"])
                if event in ("checkout_paid","round_complete","urgent_customer_left"):
                    critical_times.add(e["t"])
    mandatory=set() if first_grip is None else {max(0,first_grip-1),first_grip}
    last_caption="Replenish, then use the register"
    next_idx=0
    with gzip.open(path,'rt') as src:
        for idx,line in enumerate(src):
            row=json.loads(line); terminal=None
            for event in row["events"]:
                caption=event_caption(event)
                if caption:
                    last_caption=caption
                    if event["event"] in ("urgent_customer_left","round_complete"):
                        terminal=caption
            # Every native sample for two seconds before important events, and
            # a short aftermath. The native video FPS is the state logging FPS.
            # Include window entry even if an accelerated stride would skip it.
            normal_rate=any(t-2.0<=row["t"]<=t+.24 for t in critical_times)
            if idx<next_idx and idx not in mandatory and not normal_rate and not terminal:
                continue
            speed=1 if normal_rate else 55
            hold=2 if plan=="bulk_first" and speed==55 else 1
            yield row,0 if terminal else speed,hold,last_caption,terminal
            if terminal:
                return
            next_idx=idx+speed*hold


def restore(m,row):
    m.data.qpos[:]=row["qpos"]
    m.data.qvel[:]=row["qvel"]
    m.data.ctrl[:]=row["ctrl"]
    m.mj.mj_forward(m.model,m.data)


def letterbox(native):
    """Scale all 640x480 API pixels without cropping or aspect distortion."""
    import numpy as np
    src=Image.fromarray(native)
    if src.size!=(640,480):
        raise ValueError(f"expected an exact 640x480 wrist frame, got {src.size}")
    inset=Image.new("RGB",(IN_W,IN_H),(17,30,31))
    fitted=src.resize((240,180),Image.Resampling.BILINEAR)
    inset.paste(fitted,((IN_W-240)//2,0))
    return np.asarray(inset).copy()


def play(m,path,out,plan,seed):
    # Two passes share the actual API render path and avoid keeping two Mesa
    # contexts resident at once. Stored insets total only ~18 MB per clip.
    frames=list(playback_rows(path,plan))
    if not frames or not frames[-1][-1]:
        raise RuntimeError('missing terminal event')
    insets=[]; selections=[]; cursor=0
    for row,_,hold,_,terminal in frames:
        restore(m,row)
        native=m.camera_rgb("wrist")
        inset=letterbox(native)
        insets.append(inset)
        keep=hold+(42 if terminal else 0)
        selections.append({"video_first_frame":cursor,"frame_count":keep,"t":row["t"],"seed":seed,"plan":plan,
                           "camera":"wrist","physics_step":round(row["t"]/.008),
                           "source_rgb_sha256":hashlib.sha256(native.tobytes()).hexdigest(),
                           "pre_encode_inset_rgb_sha256":hashlib.sha256(inset.tobytes()).hexdigest()})
        cursor+=keep
    m.close()
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}","-framerate",FPS,"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","24","-pix_fmt","yuv420p","-threads","2","-movflags","+faststart",str(out)]
    writer=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for n,((row,speed,hold,latest,terminal),inset) in enumerate(zip(frames,insets),1):
            restore(m,row)
            scene=m.image("overview",WIDTH,HEIGHT)
            im=draw_dashboard(scene,inset,row,plan,seed,speed,latest,terminal,ImageFont)
            blob=im.tobytes()
            for _ in range(hold+(42 if terminal else 0)):
                writer.stdin.write(blob)
            if n%10==0:
                print(plan,n,"time",row["t"],flush=True)
    finally:
        writer.stdin.close();rc=writer.wait()
        m.close()
    if rc:
        raise RuntimeError('render failed')
    Path(out).with_suffix(".frames.json").write_text(json.dumps(selections,indent=2)+"\n")
    print(out,'frames',n,'terminal',terminal,flush=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--recordings",required=True);ap.add_argument("--out",required=True);ap.add_argument("--condition",choices=("win","lose","both"),default="both");ap.add_argument("--head",action="store_true")
    a=ap.parse_args(); root=Path(a.recordings); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    # A per-output lock enables parallel, nonduplicated win/loss rendering.
    # A completed marker is tied to the input recording and this renderer.
    for condition,plan in (("win","urgent_first"),("lose","bulk_first")):
        if a.condition not in ("both",condition): continue
        recording=root/f"{condition}-00.jsonl.gz"
        video=out/f"market-{condition if condition=='win' else 'loss'}.mp4"
        lock=video.with_suffix(".render.lock")
        marker=video.with_suffix(".render.done")
        def sha(path):
            h=hashlib.sha256()
            with Path(path).open("rb") as source:
                for b in iter(lambda:source.read(2**20),b""): h.update(b)
            return h.hexdigest()
        identity=sha(recording)+" "+sha(__file__)
        with lock.open("a") as fd:
            fcntl.flock(fd,fcntl.LOCK_EX)
            if marker.is_file() and marker.read_text().strip()==identity and video.is_file() and video.with_suffix(".frames.json").is_file():
                print("Already encoded this exact recording and renderer",video,flush=True)
                continue
            m=Market(0)
            try:
                play(m,recording,video,plan,0)
            finally:m.close()
            marker.write_text(identity+"\n")
    if a.head:
        m=Market(0)
        try:
            import base64
            from env.agent import call
            with gzip.open(root/"win-00.jsonl.gz","rt") as src:
                for line in src:
                    row=json.loads(line)
                    if row["t"]>=18.: break
            restore(m,row)
            native=call(m,{"tool":"observe","args":{"camera":"head"}})
            (out/"market-native-head-camera.png").write_bytes(base64.b64decode(native["png_b64"]))
        finally:m.close()
if __name__=='__main__':main()
