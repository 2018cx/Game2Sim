"""Measure actual body/joint speeds from native qvel (not command parameters)."""
import argparse
import gzip
import json
import math
from pathlib import Path

from env.market import Market


def main(path):
    m=Market(0)
    try:
        names=("base_x","base_y","base_yaw","joint_lift","joint_arm_l0","joint_arm_l1","joint_arm_l2","joint_arm_l3")
        d=[m.model.jnt_dofadr[m.model.joint(x).id] for x in names]
    finally:
        m.close()
    peaks={name:[0.,None] for name in ("base_translation","base_yaw","lift","extension")}
    loaded={name:[0.,None] for name in peaks}
    n=0; last=None
    try:
        with gzip.open(path,"rt") as f:
            for s in f:
                r=json.loads(s); n+=1; last=r
                v=[r["qvel"][i] for i in d]
                vals=(math.hypot(*v[:2]),abs(v[2]),abs(v[3]),abs(sum(v[4:])))
                for key,value in zip(peaks,vals):
                    if value>peaks[key][0]:
                        peaks[key]=[value,r["t"]]
                    if r["grip_skus"] and value>loaded[key][0]:
                        loaded[key]=[value,r["t"]]
    except (EOFError, json.JSONDecodeError):
        pass
    return {"sampled_native_frames":n,"last_sample_t_s":last["t"],"last_action":last["act"],
            "stock":last["stocked"],"paid":last["paid"],"peak_speed_and_time":peaks,
            "peak_loaded_speed_and_time":loaded}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('recordings',nargs='+',type=Path);a=p.parse_args()
    print(json.dumps({f.name:main(f) for f in a.recordings},indent=2))
