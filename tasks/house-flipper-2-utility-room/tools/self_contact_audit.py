"""Native Panda tests: real self-contact witness, hard hand-speed cap, swept geometry."""
import argparse,collections,gzip,json,sys
from pathlib import Path
from zipfile import ZipFile
from itertools import combinations
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pybullet as p
from env.room import ARM,FINGERS,HAND_MAX_MPS,PANDA_FLAGS,Room

# A deliberate folded witness only in the isolated audit. Not a task policy.
WITNESS=(0.17964079315415504,-1.0760562151430944,-1.5539583948652957,
         -2.8974820107842634,-1.4228545451499885,2.0473016997366753,
         -2.456232365231096,0.039999897335659174,0.040000033136061805)

def joints(room,angles):
    for link,q in zip((*ARM,*FINGERS),angles):
        room.call("resetJointState",room.hand,link,q)

def near(room,a,b,dist=.025):
    return room.call("getClosestPoints",room.hand,room.hand,dist,linkIndexA=a,linkIndexB=b)

def active(room,a,b):
    return room.call("getContactPoints",room.hand,room.hand,linkIndexA=a,linkIndexB=b)

def minimum(rows):
    return min((r[8] for r in rows),default=None)

def reset_witness(room):
    joints(room,WITNESS)
    room.call("performCollisionDetection")
    return minimum(near(room,0,4))

def probe():
    root=Room(101)
    try:
        starts=[root.call("getJointState",root.hand,j)[0] for j in FINGERS]
        root.jaws(0)
        speeds=[0.,0.]
        for _ in range(220):
            root.step(1)
            for i,j in enumerate(FINGERS):
                speeds[i]=max(speeds[i],abs(root.call("getJointState",root.hand,j)[1]))
        ends=[root.call("getJointState",root.hand,j)[0] for j in FINGERS]
        assert all(x>.039 for x in starts) and all(x<.002 for x in ends)
        assert all(HAND_MAX_MPS-.001<d<=HAND_MAX_MPS+.0001 for d in speeds),speeds
        a=reset_witness(root);assert a is not None and a<-.001,a
        root.call("stepSimulation")
        contacts=active(root,0,4)
        forces=[r[9] for r in contacts]
        assert max(forces,default=0)>1,contacts
        fixed=minimum(near(root,6,8))
        assert fixed is not None and fixed<0 and not active(root,6,8), fixed
        # Same exact witness; only this diagnostic pair is now disabled.
        root.call("setCollisionFilterPair",root.hand,root.hand,0,4,0)
        b=reset_witness(root)
        assert abs(a-b)<1e-8
        root.call("stepSimulation")
        assert not active(root,0,4),"collision filter off did not remove diagnostic contact"
        return {"seed":root.seed,"urdf_flags":PANDA_FLAGS,"nominal_limit_m_s":HAND_MAX_MPS,
                "free_close_peak_m_s":speeds,"joint_starts_m":starts,"joint_ends_m":ends,
                "collision_pair":[0,4],"contact_enabled_gap_m":a,"contact_enabled_forces_n":forces,
                "same_geometry_disabled_gap_m":b,"disabled_contact_count":0,
                "excluded_rigid_native_pair":[6,8],"excluded_pair_inherent_gap_m":fixed}
    finally:
        root.close()

def bound(a,b):
    return max(max(a0-b1,b0-a1) for a0,a1,b0,b1 in zip(*a,*b))

def audit_archive(path,stride):
    frames=0; broad=0; mins={};hits=collections.Counter();force_path=collections.Counter()
    maximal_finger_speeds=[0.,0.];r=Room(101)
    try:
        shapes=[j for j in range(-1,12) if r.call("getCollisionShapeData",r.hand,j)]
        parent={j:r.call("getJointInfo",r.hand,j)[16] for j in range(r.call("getNumJoints",r.hand))}
        rigid={(6,8)}
        pairs=[(a,b) for a,b in combinations(shapes,2) if parent.get(b)!=a and (a,b) not in rigid]
        with ZipFile(path) as z:
            for name in sorted(z.namelist()):
                if not name.endswith(".jsonl.gz"):continue
                with gzip.GzipFile(fileobj=z.open(name)) as fi:
                    for i,line in enumerate(fi):
                        st=json.loads(line)
                        for k,j in enumerate(st["joints"][-2:]):maximal_finger_speeds[k]=max(maximal_finger_speeds[k],abs(j[1]))
                        for c in st["contacts"]:
                            if c[:2]==["panda","panda"] and c[-1]>.1: force_path[f"{min(c[2:4])}/{max(c[2:4])}"]+=1
                        if i%stride:continue
                        frames+=1;joints(r,[j[0] for j in st["joints"]])
                        r.call("performCollisionDetection")
                        boxes={j:r.call("getAABB",r.hand,j) for j in shapes}
                        for a,b in pairs:
                            if bound(boxes[a],boxes[b])>.01:continue
                            broad+=1
                            d=minimum(near(r,a,b,.01))
                            if d is None:continue
                            pair=f"{a}/{b}"
                            if pair not in mins or mins[pair]["distance_m"]>d:
                                mins[pair]={"distance_m":d,"time_s":st["t"],"recording":name}
                            if d<-.001:hits[pair]+=1
        return {"sampling_stride":stride,"frames":frames,"nonadjacent_moving_pairs":len(pairs),
                "narrow_phase_checks":broad,"worst_signed_gap_by_pair":mins,
                "samples_penetration_gt_1mm":hits,"observed_self_contact_samples_gt_point1n":force_path,
                "actual_sampled_finger_peak_m_s":maximal_finger_speeds,
                "note":"Trajectory geometry only. Filtering in the recorded simulator is separate from this proximity scan."}
    finally:r.close()

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--recordings",type=Path);ap.add_argument("--stride",type=int,default=12)
    args=ap.parse_args();assert args.stride>=1
    print(json.dumps(audit_archive(args.recordings,args.stride) if args.recordings else probe(),indent=2))
