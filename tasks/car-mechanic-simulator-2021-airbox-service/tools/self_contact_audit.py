'''Compare Bullet's active self-contact filters against actual recorded Panda poses.'''
import argparse,collections,gzip,json,math,random,sys
from pathlib import Path
import pybullet as p,pybullet_data
ARM=(0,1,2,3,4,5,6);FINGERS=(9,10)
FLAGS={'published':p.URDF_USE_INERTIA_FROM_FILE,'self':p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION,'self_exclude_parent':p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION|p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT}
class Robot:
 def __init__(self,flag):
  self.c=p.connect(p.DIRECT);self.b=p.loadURDF(pybullet_data.getDataPath()+'/franka_panda/panda.urdf',(0,.28,0),p.getQuaternionFromEuler((0,0,-math.pi/2)),useFixedBase=True,flags=flag,physicsClientId=self.c)
  self.parents={j:p.getJointInfo(self.b,j,physicsClientId=self.c)[16] for j in range(p.getNumJoints(self.b,physicsClientId=self.c))};self.limits=[p.getJointInfo(self.b,j,physicsClientId=self.c)[8:10] for j in ARM+FINGERS]
 def set(self,q):
  for j,x in zip(ARM+FINGERS,q):p.resetJointState(self.b,j,x,physicsClientId=self.c)
  p.performCollisionDetection(physicsClientId=self.c)
 def pairs(self):
  rows=p.getContactPoints(bodyA=self.b,bodyB=self.b,physicsClientId=self.c);out={}
  for v in rows:
   a,b=sorted((v[3],v[4]));depth=max(0.,-v[8]);out[a,b]=max(depth,out.get((a,b),0.))
  return out
 def adjacent(self,pair):
  a,b=pair;return self.parents.get(a)==b or self.parents.get(b)==a
 def close(self):p.disconnect(self.c)
ap=argparse.ArgumentParser();ap.add_argument('records',type=Path,nargs='+');ap.add_argument('--stride',type=int,default=4);args=ap.parse_args()
# parser accidentally aliases module? retain separate namespace.
robots={k:Robot(v) for k,v in FLAGS.items()};rng=random.Random(260101);reference=robots['self_exclude_parent'];report={};positive=None
try:
 for _ in range(400):
  q=[rng.uniform(*l) for l in reference.limits[:7]]+[.04,.04]
  for robot in robots.values():robot.set(q)
  present={k:{str(pair):v for pair,v in robot.pairs().items() if not robot.adjacent(pair) and v>.005} for k,robot in robots.items()}
  if present['self_exclude_parent'] and not present['published']:
   positive={'q':q,'nonadjacent_penetrations_over_5mm':present};break
 assert positive,'no positive-control pose detected'
 for k,robot in robots.items():
  summary=[]
  for path in args.records:
   counters=collections.Counter();worst={};sampled=0
   with gzip.open(path,'rt') as f:
    for i,line in enumerate(f):
     if i%args.stride:continue
     row=json.loads(line);q=[j[0] for j in row['joints']];robot.set(q);sampled+=1
     for pair,depth in robot.pairs().items():
      name=str(pair);counters[name]+=1
      if name not in worst or depth>worst[name]['penetration_m']:worst[name]={'penetration_m':depth,'t':row['t'],'adjacent':robot.adjacent(pair)}
   summary.append({'record':path.name,'sampled':sampled,'frames_contact_per_pair':dict(counters),'worst':worst})
  report[k]=summary
 print(json.dumps({'flags':FLAGS,'positive_control':positive,'stride':args.stride,'results':report},indent=2))
finally:
 for robot in robots.values():robot.close()
