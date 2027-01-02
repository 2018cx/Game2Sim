"""Native compact dressing-room shop: model-actuated three purchase plungers,
budget ledger, and physically supported actual furniture. No automatic purchase."""
import math,random
from pathlib import Path
import pybullet as p
NAMES=('poster','dresser','storage-box')
COSTS=(40,120,30) # explicit benchmark adaptation of original variable game prices
INITIAL_BUDGET=250
class Commerce:
 def __init__(self,s,center,seed=0):
  self.s=s;self.entries=[];self.purchased=set();self.budget=INITIAL_BUDGET
  self.contact_ticks={};self.travel_peak={};self.object_contacts={}
  # A physical shelf attached to the dressing cabinet.
  for dx in (-.155,.155):
   for yy in (.405,.555):s.fixed((center+dx,yy,.18),(.019,.019,.18),(.55,.42,.29,1))
  shelf=s.fixed((center,.48,.36),(.19,.115,.015),(.55,.42,.29,1))
  # Real rear shelf edge and dividers protect the three furnishing bays;
  # front remains open to the player's native item push.
  s.fixed((center,.590,.415),(.185,.007,.040),(.53,.38,.27,1))
  for xx in (center-.1425,center-.0475,center+.0475,center+.1425):
   s.fixed((xx,.548,.402),(.005,.038,.024),(.53,.38,.27,1))
  # Separate spring-loaded switches on the front checkout ledge.
  s.fixed((center,.312,.36),(.17,.055,.015),(.30,.34,.32,1))
  order=list(range(3));rng=random.Random(0xA771+seed)
  if seed:rng.shuffle(order)
  for j,(name,cost) in enumerate(zip(NAMES,COSTS)):
   lane=order[j];x=center+(lane-1)*.090;y=.312
   c,v=s.geom((.023,.020,.008),(.17,.60,.26,1))
   button=s.call('createMultiBody',0,basePosition=(x,y,.387),
    linkMasses=[.045],linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],
    linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],
    linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],
    linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1)])
   s.call('setJointMotorControl2',button,0,p.POSITION_CONTROL,targetPosition=0,force=1.0,maxVelocity=.10,positionGain=.25)
   yitem=.448+(rng.uniform(-.009,.009) if seed else 0);xitem=center+(lane-1)*.095+(rng.uniform(-.005,.005) if seed else 0)
   # Miniature, rigid collision bodies recognizably distinct; a mounted poster stand,
   # closed drawer chest and lidded storage carton.
   h=(.028,.020,.035) if j==0 else ((.030,.025,.026) if j==1 else (.025,.022,.020))
   tint=((.62,.52,.75,1),(.48,.31,.18,1),(.67,.55,.26,1))[j]
   c=s.call('createCollisionShape',p.GEOM_BOX,halfExtents=h)
   # Native visual shape array stays inside exactly the same physical bounding
   # box, preserving body mass, collider, contact and scoring semantics.
   if j==0:
    details=[((.026,.006,.032),(0,.008,0),(.36,.27,.18,1)),
             ((.022,.003,.028),(0,.001,.001),(.67,.54,.72,1)),
             ((.021,.002,.008),(0,-.003,-.009),(.32,.45,.52,1)),
             ((.026,.018,.005),(0,0,-.030),(.48,.34,.22,1))]
   elif j==1:
    details=[((.028,.022,.024),(0,.002,0),(.49,.34,.23,1)),
             ((.027,.003,.009),(0,-.021,.012),(.61,.45,.31,1)),
             ((.027,.003,.009),(0,-.021,-.011),(.56,.40,.27,1)),
             ((.007,.002,.002),(0,-.023,.012),(.75,.65,.41,1)),
             ((.007,.002,.002),(0,-.023,-.011),(.75,.65,.41,1))]
   else:
    details=[((.024,.021,.016),(0,0,-.003),(.67,.53,.29,1)),
             ((.025,.022,.004),(0,0,.016),(.79,.67,.41,1)),
             ((.008,.001,.003),(0,-.021,.003),(.35,.28,.19,1))]
   v=s.call('createVisualShapeArray',shapeTypes=[p.GEOM_BOX]*len(details),halfExtents=[d[0] for d in details],visualFramePositions=[d[1] for d in details],rgbaColors=[d[2] for d in details])
   obj=s.call('createMultiBody',.04,c,v,(xitem,yitem,.376+h[2]))
   s.call('changeDynamics',obj,-1,lateralFriction=.32,contactStiffness=5000,contactDamping=30)
   targetx=center+(lane-1)*.095;pad=s.fixed((targetx,.542,.377),(.038,.036,.002),(.18,.37,.23,1))
   self.entries.append(dict(name=name,cost=cost,button=button,button_xyz=(x,y,.387),object=obj,start=(xitem,yitem,.376+h[2]),pad=pad,target=(targetx,.542,.377)))
 def observe(self,tool):
  for e in self.entries:
   name=e['name'];button=e['button'];obj=e['object']
   st=self.s.call('getJointState',button,0)[0]
   self.travel_peak[name]=max(self.travel_peak.get(name,0.),-st)
   if any(c[4]==0 and c[9]>.04 for c in self.s.call('getContactPoints',bodyA=tool,bodyB=button)) and st<-.003:
    self.contact_ticks[name]=self.contact_ticks.get(name,0)+1
    if self.contact_ticks[name]>=10 and name not in self.purchased and self.budget>=e['cost']:
     self.purchased.add(name);self.budget-=e['cost']
     self.s.call('changeVisualShape',button,0,rgbaColor=(.22,.35,.80,1))
   if any(c[9]>.04 for c in self.s.call('getContactPoints',bodyA=tool,bodyB=obj)):
    self.object_contacts[name]=self.object_contacts.get(name,0)+1
 def furnished(self,e):
  p0=self.s.call('getBasePositionAndOrientation',e['object'])[0]
  v=self.s.call('getBaseVelocity',e['object'])[0]
  return (e['name'] in self.purchased and self.object_contacts.get(e['name'],0)>2
    and p0[1]-e['start'][1]>.045 and abs(p0[0]-e['target'][0])<.040
    and bool(self.s.call('getContactPoints',bodyA=e['object'],bodyB=e['pad']))
    and math.sqrt(sum(x*x for x in v))<.03)
 def report(self):
  return dict(initial_budget=INITIAL_BUDGET,budget=self.budget,purchases=sorted(self.purchased),
   furnished=[e['name'] for e in self.entries if self.furnished(e)],actual_button_contact_ticks=self.contact_ticks,
   actual_switch_peak_travel_m=self.travel_peak,actual_item_contact_ticks=self.object_contacts,
   item_positions={e['name']:self.s.call('getBasePositionAndOrientation',e['object'])[0] for e in self.entries})
