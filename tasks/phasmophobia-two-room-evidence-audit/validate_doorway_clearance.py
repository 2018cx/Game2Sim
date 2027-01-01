"""Check actual native collision hulls and carried object geometry against visual doorway fixtures."""
import argparse,gzip,json
from pathlib import Path
import numpy as np
from env.physics import FieldRobot
from env.render import load

def validate(records):
 out=[]
 for path in sorted(records.glob('*.jsonl.gz')):
  seed=int(path.name[4:6]);rows=load(path);r=FieldRobot(seed);m=r.model;d=r.data;mj=r.mj
  try:
   obstacles=np.array([m.geom(n).id for n in ('room_wall_half_A','door_post_A','door_lintel_A','room_wall_half_B','door_post_B','door_lintel_B')]);
   moving=np.array([i for i in range(m.ngeom) if m.geom_bodyid[i]>0 and m.geom_contype[i]!=0]);radius=m.geom_rbound[moving];half=m.geom_size[obstacles];
   step=1 if seed==0 else 3;checked=0;hits=[];minimum=.10
   for row in rows[::step]:
    d.qpos[:]=row['qpos'];mj.mj_kinematics(m,d)
    # Bounding sphere/AABB cull: exact GJK geometry check on every retained pair.
    near=np.maximum(np.abs(d.geom_xpos[moving,None,:]-d.geom_xpos[obstacles][None,:,:])-half[None,:,:],0)
    candidates=np.argwhere(np.linalg.norm(near,axis=-1)<radius[:,None]+.10)
    for i,j in candidates:
     a,b=int(moving[i]),int(obstacles[j]);dist=mj.mj_geomDistance(m,d,a,b,.10,None);checked+=1;minimum=min(minimum,dist)
     if dist<-.001:hits.append((row['t'],a,b,float(dist)))
   assert not hits,(path.name,hits[:10]);out.append({'record':path.name,'sampled_frames':len(rows[::step]),'stride':step,'exact_candidate_checks':checked,'min_clearance_capped_m':round(float(minimum),6),'overlap_count':len(hits)})
   print(out[-1],flush=True)
  finally:r.close()
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('records',type=Path);p.add_argument('out',type=Path);a=p.parse_args();v=validate(a.records);assert len(v)==17;a.out.write_text(json.dumps(v,indent=2)+'\n')
