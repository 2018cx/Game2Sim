"""Read-only geometric audit of saved joint/payload samples in an isolated Bullet world."""
import argparse,collections,gzip,json,sys
from pathlib import Path
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.room import Room,ARM,FINGERS

def bound_distance(a,b):
    return max(max(l1-h2,l2-h1) for l1,h1,l2,h2 in zip(*a,*b))

def centered(pos,dim):
    return tuple(x-r for x,r in zip(pos,dim)),tuple(x+r for x,r in zip(pos,dim))

def audit(recordings,stride):
    samples=collections.Counter();furniture_candidates=collections.Counter()
    overlap=collections.Counter();context=collections.Counter()
    closest=(0.020,None); matching=[]
    with ZipFile(recordings) as archives:
        for fn in sorted(archives.namelist()):
            if not fn.endswith(".jsonl.gz"):continue
            name=Path(fn).name;seed=int(name.split("-")[-1].split(".")[0]);r=Room(seed)
            try:
                bodies={name:b for b,name in r.parts.items()}
                touching={name:(b,r.call("getAABB",b)) for name,b in r.furniture.items()}
                visuals={name:centered(*v) for name,v in r.context.items() if name!="mount_plate"}
                if not matching:
                    for name,b in bodies.items():
                        visual=r.call("getVisualShapeData",b)[0];collision=r.call("getCollisionShapeData",b,-1)[0]
                        delta=max(abs(a-c) for a,c in zip(visual[3],collision[3]))
                        delta=max([delta]+[abs(a-c) for a,c in zip(visual[5],collision[5])])
                        matching.append({"object":name,"visual_collision_box_extent_or_origin_delta_m":delta})
                with gzip.GzipFile(fileobj=archives.open(fn)) as fh:
                    for k,ln in enumerate(fh):
                        if k%stride:continue
                        state=json.loads(ln)
                        for j,v in zip((*ARM,*FINGERS),state["joints"]):
                            r.call("resetJointState",r.hand,j,v[0],v[1])
                        samples["trajectory_frames"]+=1
                        entities=[("panda",r.hand,tuple(range(-1,12)))]
                        for tag in state["held"]:
                            if tag not in bodies:continue
                            o=bodies[tag]
                            r.call("resetBasePositionAndOrientation",o,*state["poses"][tag])
                            entities.append((tag,o,(-1,)))
                            samples["held_payload_samples"]+=1
                        r.call("performCollisionDetection")
                        for entity,body,links in entities:
                            bounds=[(j,r.call("getAABB",body,j)) for j in links]
                            for name,(obj,bb) in touching.items():
                                if min(bound_distance(a,bb) for _,a in bounds)>.02:continue
                                furniture_candidates[(entity,name)]+=1
                                prox=r.call("getClosestPoints",body,obj,.02)
                                if not prox:continue
                                q=min(c[8] for c in prox)
                                if q<closest[0]:closest=(q,(fn,state["t"],entity,name))
                                if q<-.001:overlap[(entity,name)]+=1
                            for name,bb in visuals.items():
                                if any(bound_distance(a,bb)<0 for _,a in bounds):context[(entity,name)]+=1
            finally:r.close()
    return {"sampling_stride":stride,"samples":samples,"matching_moving_primitive_geometry":matching,
            "furniture_narrow_phase_checks":sum(furniture_candidates.values()),
            "closest_sampled_furniture_gap_m":closest[0],"closest_location":closest[1],
            "furniture_penetration_over_1mm":{"/".join(k):v for k,v in overlap.items()},
            "distant_visual_aabb_overlap_candidates":{"/".join(k):v for k,v in context.items()},
            "note":"Sampled recorded trajectories, not a guarantee over every allowed action. Mount plate is intentionally coincident with the anchored base. Non-collision architectural context is screened by conservative AABBs, physical furniture by Bullet signed distance. No endpoints or scores altered."}

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("recordings",type=Path);cli.add_argument("--stride",type=int,default=6);args=cli.parse_args()
    assert args.stride>=1
    print(json.dumps(audit(args.recordings,args.stride),indent=2))
