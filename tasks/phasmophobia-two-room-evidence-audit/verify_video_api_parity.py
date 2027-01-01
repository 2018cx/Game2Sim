"""Independent native-camera parity proof at real physical contact snapshots."""
import argparse
import base64
import hashlib
import io
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from env.physics import FieldRobot
from env.render import load


def digest(raw):
    return hashlib.sha256(raw.tobytes()).hexdigest()


def checked(cmd):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout


def appearance(path, manifest, rows):
    probes = {0, len(manifest["frames"]) - 1}
    by_state = {entry["recorded_state"]: entry for entry in manifest["frames"]}
    indices = {max(0, i + d) for i, row in enumerate(rows)
               if any(e["event"] == "grip_contact" for e in row["events"]) for d in (-1, 0)}
    assert sorted(indices) == manifest["contact_state_indices"]
    assert indices and all(i in by_state for i in indices)
    for i in indices:
        probes.add(by_state[i]["video_frame"])
    probe = checked(["ffprobe", "-v", "error", "-select_streams", "v:0",
                     "-count_frames", "-show_entries", "stream=width,height,avg_frame_rate,nb_read_frames,pix_fmt",
                     "-of", "json", str(path)])
    stream = json.loads(probe)["streams"][0]
    assert (stream["width"], stream["height"], stream["avg_frame_rate"]) == (1280,720,"10/1")
    assert int(stream["nb_read_frames"]) == len(manifest["frames"]) + manifest["terminal_hold_frames"]
    selection = "+".join("eq(n\\,%d)" % i for i in sorted(probes))
    frames = checked(["ffmpeg", "-v", "error", "-threads", "2", "-filter_threads", "2", "-i", str(path), "-vf",
                      f"select={selection}",
                      "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"])
    decoded = np.frombuffer(frames,dtype=np.uint8).reshape(len(probes),720,1280,3)
    return dict(zip(sorted(probes), decoded)), stream


def api(robot, row, camera):
    robot.data.qpos[:] = row["qpos"]
    robot.data.qvel[:] = row["qvel"]
    robot.data.ctrl[:] = row["ctrl"]
    robot.update_displays(row["evidence"])
    robot.mj.mj_forward(robot.model, robot.data)
    return np.array(Image.open(io.BytesIO(base64.b64decode(robot.observe(camera)["png_b64"]))).convert("RGB"))


def parity(record, video):
    manifest = json.loads(video.with_suffix(".frames.json").read_text())
    rows = load(record)
    decoded, stream = appearance(video, manifest, rows)
    robot = FieldRobot(manifest["seed"])
    detail = []
    distinct_neighbor = False
    try:
        for f, actual in decoded.items():
            entry = manifest["frames"][f]
            idx = entry["recorded_state"]
            row = rows[idx]
            assert entry["model_camera"] == row["camera"] and entry["sim_time_s"] == row["t"]
            errors = {}
            for kind, camera, raw_key, region_key in (
                ("model",row["camera"],"native_rgb_sha256","model_inset_sha256"),
                ("wrist","wrist","wrist_rgb_sha256","wrist_inset_sha256"),
            ):
                raw = api(robot, row, camera)
                assert raw.shape == (480,640,3)
                assert np.array_equal(raw,robot.image(camera))
                assert digest(raw) == entry[raw_key]
                x,y,w,h = manifest[f"{kind}_viewport"]
                assert 640*h == 480*w
                region = np.asarray(Image.fromarray(raw).resize((w,h),Image.Resampling.LANCZOS))
                assert digest(region) == entry[region_key]
                # Pure RGB differs after lossy H.264, but the decoded raster must remain
                # very close to the exact uniformly scaled native image at the same timestamp.
                loss = float(np.abs(region.astype(np.int16)-actual[y:y+h,x:x+w]).mean())
                assert loss < 8, (idx,kind,loss)
                errors[kind] = round(loss,4)
                other = api(robot,row,"base" if camera == "wrist" else "wrist")
                assert digest(other) != entry[raw_key]
                distorted = Image.fromarray(raw).resize((w,h-16),Image.Resampling.LANCZOS)
                canvas = Image.new("RGB",(w,h))
                canvas.paste(distorted,(0,8))
                assert digest(np.asarray(canvas)) != entry[region_key]
                if idx > 0 and idx in manifest["contact_state_indices"]:
                    alternate_tick = api(robot,rows[idx-1],camera)
                    distinct_neighbor |= digest(alternate_tick) != entry[raw_key]
            detail.append({"video_frame":f,"recorded_state":idx,"t":row["t"],
                           "camera":row["camera"],"grip_skus":row["grip_skus"],
                           "contact_events":[e for e in row["events"] if e["event"]=="grip_contact"],
                           "h264_rgb_mae":errors})
        assert distinct_neighbor
    finally:
        robot.close()
    return {"video":video.name,"stream":stream,"frames":detail,
            "controls":["wrong camera rejected","adjacent tick rejected","nonuniform resize rejected"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("record",type=Path); p.add_argument("video",type=Path); p.add_argument("out",type=Path)
    a=p.parse_args(); checked=parity(a.record,a.video)
    a.out.write_text(json.dumps(checked,indent=2)+"\n")
    print(a.video.name, len(checked["frames"]), "API parity frames; 3 negative controls")


if __name__=="__main__":
    main()
