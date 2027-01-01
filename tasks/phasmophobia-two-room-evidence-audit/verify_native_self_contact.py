"""Isolated simulated contact diagnostic; does not advance or alter gameplay."""
import argparse
import json
from pathlib import Path

import numpy as np

from env.physics import FieldRobot

FOLD = np.array([-1.1511254371487127, 1.8437903006929135, -.03498295844928467,
                 1.7781010430433288, -1.7209060092559665, .9640329281923274,
                 -1.6409183950034285])


def probe():
    r = FieldRobot(0)
    m, mj = r.model, r.mj
    d = mj.MjData(m)
    try:
        base = int(m.jnt_bodyid[m.joint("joint_x").id])
        def native(body):
            while body and body != base:
                body = int(m.body_parentid[body])
            return body == base
        active = {i for i in range(m.ngeom) if native(int(m.geom_bodyid[i])) and m.geom_contype[i] != 0}
        assert len(active) == 26 and m.nexclude == 6
        origin = r.data.qpos.copy()
        origin[r.native_q[:3]] = [0., -.2, 0.]
        original_arm = origin[r.native_q[3:]]
        def contacts(fraction):
            q = origin.copy()
            q[r.native_q[3:]] = (1-fraction)*original_arm + fraction*FOLD
            d.qpos[:] = q
            d.ctrl[:] = r.data.ctrl
            d.ctrl[r.native_a] = q[r.native_q]
            mj.mj_forward(m, d)
            result = []
            for j, c in enumerate(d.contact):
                a, b = int(c.geom1), int(c.geom2)
                if a not in active or b not in active:
                    continue
                a_body, b_body = int(m.geom_bodyid[a]), int(m.geom_bodyid[b])
                if (a_body == base) == (b_body == base):
                    continue
                force = np.zeros(6)
                mj.mj_contactForce(m, d, j, force)
                result.append({"bodies": [m.body(a_body).name,m.body(b_body).name],
                               "geom_ids": [a,b], "signed_distance_m": float(c.dist),
                               "normal_response_nonzero": bool(force[0] > 0)})
            return q[r.native_q[3:]].tolist(), result
        def passes(rows):
            return any(row["signed_distance_m"] < -.0008 and row["normal_response_nonzero"]
                       for row in rows)
        assert not contacts(0)[1]
        for i in range(1, 129):
            if passes(contacts(i/128)[1]):
                break
        else:
            raise AssertionError("no active arm-to-mobile-base self-contact")
        lo, hi = (i-1)/128, i/128
        for _ in range(25):
            mid = (lo+hi)/2
            if passes(contacts(mid)[1]):
                hi = mid
            else:
                lo = mid
        joints, rows = contacts(hi)
        assert passes(rows)
        assert min(row["signed_distance_m"] for row in rows) > -.006, rows
        return {"method": "Isolated MuJoCo forward/contact probe; no gameplay changes or physical actuator test.",
                "active_native_hulls": len(active), "native_mechanical_exclusions": int(m.nexclude),
                "neutral_arm_to_mobile_base_contacts": 0, "fold_fraction": hi,
                "joint_radians": joints, "contacts": rows}
    finally:
        r.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path)
    a=p.parse_args(); report=probe()
    a.out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
