"""Probe native collision enablement in bounded simulated poses, never real hardware."""
import argparse
from itertools import product
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from env.market import Market
from env.scene import world


def audit():
    m=Market(0); mj,n=m.mj,m.np
    model,data=m.model,m.data
    hold=data.qpos.copy()
    bodies={i:model.body(i).name for i in range(model.nbody)}
    baseg={i for i in range(model.ngeom) if bodies[int(model.geom_bodyid[i])] in ("base_link","link_mast")}
    toolg={i for i in range(model.ngeom) if any(s in bodies[int(model.geom_bodyid[i])]
              for s in ("wrist","gripper","rubber_tip","link_arm","link_lift","d405"))}
    enabled=lambda i: bool(model.geom_contype[i] or model.geom_conaffinity[i])
    valid=lambda i,j: bool((model.geom_contype[i]&model.geom_conaffinity[j]) or
                           (model.geom_conaffinity[i]&model.geom_contype[j]))
    exclusions={frozenset((el.get("body1"),el.get("body2"))) for el in ET.fromstring(world(0)).findall("contact/exclude")}
    possible=set()
    for i,j in product(filter(enabled,baseg),filter(enabled,toolg)):
        pair=frozenset((bodies[int(model.geom_bodyid[i])],bodies[int(model.geom_bodyid[j])]))
        if valid(i,j) and pair not in exclusions:
            possible.add((i,j))
    assert possible

    def contacts():
        result=[]
        for ix,c in enumerate(data.contact):
            a,b=map(int,c.geom)
            if (a,b) in possible or (b,a) in possible:
                f=n.zeros(6); mj.mj_contactForce(model,data,ix,f)
                result.append((a,b,float(c.dist),float(f[0])))
        return result

    def instance(a,b,d,force):
        return {"bodies":[bodies[int(model.geom_bodyid[k])] for k in (a,b)],
                "geom_ids":[a,b],"groups":[int(model.geom_group[k]) for k in (a,b)],
                "masks":[[int(model.geom_contype[k]),int(model.geom_conaffinity[k])] for k in (a,b)],
                "signed_distance_m":round(d,8),"computed_normal_force_N":round(force,6)}

    default_pose=contacts()
    assert not default_pose
    hits=[]; count=0
    try:
        for lift,ext,yaw,pitch,roll in product((.025,.06,.12,.21,.35,.55,.70,.92,1.025),
                    (0.,.06,.14),(-1.30,-.65,0.,.79,1.57,2.35,3.14,3.92,4.35),
                    (-1.50,-1.0,-.5,0.,.50),(0.,1.50,-1.50)):
            data.qpos[:]=hold;data.qvel[:]=0
            body=(lift,ext/4,ext/4,ext/4,ext/4,yaw,pitch,roll)
            data.qpos[m.qpos_indices[3:11]]=body
            # Only a within-joint-range simulator qpos diagnostic. Align PD targets;
            # do not step or command an actual robot into any folded pose.
            for command,val in zip(("lift","arm","wrist_yaw","wrist_pitch","wrist_roll"),(lift,ext,yaw,pitch,roll)):
                data.ctrl[model.actuator(command).id]=val
            mj.mj_forward(model,data); count+=1
            found=[x for x in contacts() if -.006<x[2]<-1e-5 and x[3]>1e-3]
            if found:
                best=min(found,key=lambda x:abs(x[2]))
                hits.append({"pose_lift_extension_yaw_pitch_roll":[lift,ext,yaw,pitch,roll],
                             **instance(*best)})
                if len(hits)>=4:
                    break
    finally:
        m.close()
    return {"manufacturer_exclusion_count_retained":len(exclusions),"nonexcluded_mask_compatible_base_or_mast_arm_or_wrist_pairs":len(possible),
            "default_safe_pose_no_self_contact":not default_pose,"bounded_kinematic_poses_screened":count,
            "positive_self_contacts":hits,"scope":"Compiled simulator narrowphase/solver; in-bounds kinematic diagnostics, not a task policy motion or real robot test. Manufacturer exclusions remain."}


if __name__=="__main__":
    pp=argparse.ArgumentParser(description=__doc__);pp.add_argument("report",type=Path);a=pp.parse_args()
    result=audit();a.report.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
    if not result["positive_self_contacts"]:
        raise SystemExit("No verified positive contact found in this sweep")
