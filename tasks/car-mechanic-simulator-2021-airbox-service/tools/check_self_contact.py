'''Native positive/negative contact proof in the actual task and bare published model.'''
import json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pybullet as p,pybullet_data
from env.workshop import Workshop,ARM_JOINTS,FINGERS
Q=[.17964079315415504,-1.0760562151430944,-1.5539583948652957,-2.8974820107842634,-1.4228545451499885,2.0473016997366753,-2.456232365231096,.039999897335659174,.040000033136061805]
def check(call,b):
 for j,q in zip(ARM_JOINTS+FINGERS,Q):
  call('resetJointState',b,j,q);call('setJointMotorControl2',b,j,p.POSITION_CONTROL,targetPosition=q,force=87 if j<4 else 20 if j>=9 else 12)
 call('performCollisionDetection');before=[(v[3],v[4],v[8],v[9]) for v in call('getContactPoints',b,b) if tuple(sorted((v[3],v[4])))==(0,4)]
 fixed=[v[8] for v in call('getClosestPoints',b,b,0,linkIndexA=6,linkIndexB=8)];filtered=[v[8] for v in call('getContactPoints',b,b) if tuple(sorted((v[3],v[4])))==(6,8)]
 call('stepSimulation');after=[(v[3],v[4],v[8],v[9]) for v in call('getContactPoints',b,b) if tuple(sorted((v[3],v[4])))==(0,4)]
 return {'before_solver':before,'after_solver':after,'rigid_overlap_closest_points':fixed,'filtered_rigid_pair_contacts':filtered}
c=p.connect(p.DIRECT)
try:
 call=lambda n,*a,**k:getattr(p,n)(*a,physicsClientId=c,**k)
 b=call('loadURDF',pybullet_data.getDataPath()+'/franka_panda/panda.urdf',(0,.28,0),p.getQuaternionFromEuler((0,0,-math.pi/2)),useFixedBase=True,flags=p.URDF_USE_INERTIA_FROM_FILE);before=check(call,b)
finally:p.disconnect(c)
a=Workshop(91)
try:after=check(a.call,a.tool)
finally:a.close()
assert not before['before_solver'] and not before['after_solver'];assert after['before_solver'] and any(x[-1]>0 for x in after['after_solver']);assert not after['filtered_rigid_pair_contacts']
print(json.dumps({'actual_prior_record':'win-91, t=33.7 s','q':Q,'published_flags_negative_control':before,'actual_v3_Workshop_positive_control':after,'fixed_multilink_pair_excluded_but_nonadjacent_active':True},indent=2))
