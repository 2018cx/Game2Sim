"""Check original non-collidable decor against actual recorded MuJoCo bodies.

Broad phase uses a conservative moving collision-geom bounding sphere and
static box half extents. Narrow phase is MuJoCo's signed geometry distance.
Report sampled state results, not a continuous-path certificate. Floor mats
and optical scanner cue are intentionally excluded: they depict texture and
light, not obstacles. This audit does not test arbitrary agent actions.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
import gzip
import hashlib
import fcntl
import json
from pathlib import Path
import re
import zipfile

from env.market import Market


NAMED_DECOR = re.compile(
    r"^(checkout_(fascia|belt|sign_frame|banner|front_gasket)$|cash_drawer$|register_lcd$|lcd_post$|"
    r"shipping_crate_|shipping_tape_|decor_sku_|side_.*_rail_|rear_(upper_wall|crown_channel|wall_baseboard)$|"
    r"(side_upper_panel|wall_fill_shell|wall_fill_lens|cross_rail|wall_lamp_angle|batten_bracket|ceiling_led_shell|ceiling_led_lens)_|"
    r"door_(panel|window|handle)$|trim_|.*_banner$|.*_stile_|shelf_price_card_)"
)


def setup(m):
    mj, n = m.mj, m.np
    model=m.model
    body_names={i:mj.mj_id2name(model,mj.mjtObj.mjOBJ_BODY,i)
                for i in range(model.nbody)}
    base=model.body("base_link").id
    def robot(b):
        while b>0:
            if b==base:
                return True
            b=int(model.body_parentid[b])
        return False
    moving=n.array([i for i in range(model.ngeom)
                    if (model.geom_contype[i] or model.geom_conaffinity[i])
                    and (robot(int(model.geom_bodyid[i])) or
                         (m.geoms[i] or "").startswith("carton_"))],dtype=int)
    decor=n.array([i for i in range(model.ngeom)
                   if NAMED_DECOR.match(m.geoms[i] or "")
                   and not model.geom_contype[i] and not model.geom_conaffinity[i]
                   and model.geom_type[i]==mj.mjtGeom.mjGEOM_BOX],dtype=int)
    assert len(moving)>6 and len(decor)>=25,(len(moving),len(decor),body_names[base])
    return moving,decor,model.geom_rbound[moving],model.geom_size[decor]


def audit(path,out,stride=3,clearance=.03):
    summary={}
    with ExitStack() as es:
        if path.is_file():
            z=es.enter_context(zipfile.ZipFile(path))
            names=sorted(n for n in z.namelist() if re.fullmatch(r"(?:win|lose)-\d\d\.jsonl\.gz",n))
            open_source=z.open
        else:
            names=sorted(f.name for f in path.glob("*.jsonl.gz")
                         if re.fullmatch(r"(?:win|lose)-\d\d\.jsonl\.gz",f.name))
            def open_source(name):
                return (path/name).open("rb")
        assert names
        for name in names:
            seed=int(name.split("-")[1].split(".")[0])
            m=Market(seed); mj,n=m.mj,m.np
            moving,decor,rad,half=setup(m)
            distances=Counter(); deepest={}; minimum=clearance; count=frames=0
            pos=m.data.geom_xpos
            # Decor boxes have no rotation in the procedural scene.
            assert n.max(n.abs(m.data.geom_xmat[decor]-n.eye(3).reshape(9)))<1e-9
            dpos=pos[decor].copy()
            broad=half[None,:,:]+rad[:,None,None]+clearance
            with open_source(name) as raw, gzip.open(raw,"rt") as src:
                for ix,line in enumerate(src):
                    frames+=1
                    row=json.loads(line)
                    if ix%stride and not any(e["event"] in ("round_complete","urgent_customer_left") for e in row["events"]):
                        continue
                    count+=1
                    m.data.qpos[:]=row["qpos"]
                    mj.mj_kinematics(m.model,m.data)
                    close=n.all(n.abs(pos[moving,None,:]-dpos[None,:,:])<=broad,axis=2)
                    for i,j in zip(*n.where(close)):
                        a,b=int(moving[i]),int(decor[j])
                        d=float(mj.mj_geomDistance(m.model,m.data,a,b,clearance,None))
                        minimum=min(minimum,d)
                        if d<-.003:
                            body=m.model.body(int(m.model.geom_bodyid[a])).name
                            moving_name=m.geoms[a] or f"{body}:geom{a}"
                            pair=f"{moving_name} | {m.geoms[b]}"
                            distances[pair]+=1
                            if pair not in deepest or d<deepest[pair]["distance_m"]:
                                deepest[pair]={"distance_m":round(d,7),"t_s":row["t"]}
            m.close()
            summary[name]={"samples":count,"frames":frames,"min_distance_m_capped":round(minimum,7),
                           "overlap_pair_samples":sum(distances.values()),
                           "overlaps":[{"pair":p,"samples":k,**deepest[p]} for p,k in distances.most_common()]}
            print(name,summary[name],flush=True)
    result={"stride":stride,"threshold_m":-.003,"scope":"camera-only modeled clutter vs robot collision proxies and cartons; no continuous-path claim",
            "samples_total":sum(r["samples"] for r in summary.values()),"recordings":summary}
    out.write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("recordings",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--stride",type=int,default=3)
    a=p.parse_args()
    if a.stride<1:
        p.error("stride must be positive")
    # A content-keyed lock prevents duplicate large geometry audits when the
    # media and reproduction reviews overlap in time.
    h=hashlib.sha256(str(a.stride).encode())
    def add(path):
        with Path(path).open("rb") as raw:
            for b in iter(lambda:raw.read(2**20),b""): h.update(b)
    add(__file__)
    files=[a.recordings] if a.recordings.is_file() else sorted(a.recordings.glob("*.jsonl.gz"))
    for f in files: h.update(f.name.encode());add(f)
    signature=h.hexdigest()
    marker=a.out.with_suffix(".clearance-cache")
    with a.out.with_suffix(".clearance-lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if marker.is_file() and a.out.is_file() and marker.read_text().strip()==signature:
            print("Reused completed exact-input clearance diagnostic",a.out,flush=True)
        else:
            audit(a.recordings,a.out,a.stride)
            marker.write_text(signature+"\n")
