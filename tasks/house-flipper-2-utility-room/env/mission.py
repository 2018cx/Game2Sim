"""Physics-only route proving a continuously attached real Panda can physically open and traverse both attic portals."""
import json,math,sys
from pathlib import Path
import pybullet as p
import pybullet_data
import rover
rover.Y_START=0
rover.YAW=0
rover.PLATFORM_Z=0
rover.Y_MOUNT=.06
rover.Z_MOUNT=.095
class Scene:
 def __init__(self):
     self.id=p.connect(p.DIRECT)
 def call(self,n,*a,**k):
     out=getattr(p,n)(*a,physicsClientId=self.id,**k)
     if n=='stepSimulation' and hasattr(self,'audit_robot'):
        for j,st in enumerate(p.getJointStates(self.audit_robot,tuple(range(NARM))+FINGER,physicsClientId=self.id)):
           self.rate_peak[j]=max(self.rate_peak[j],abs(st[1]));self.rate_excess[j]+=abs(st[1])>RATE[j]+.0001
           self.motor_peak[j]=max(self.motor_peak[j],abs(st[3]))
        self.steps_native+=1
        if hasattr(self,'chassis'):
           ws=p.getJointStates(self.chassis,[0,1],physicsClientId=self.id)
           self.wheel_peak=max(self.wheel_peak,max(abs(v[1]) for v in ws))
           self.wheel_force_peak=max(self.wheel_force_peak,max(abs(v[3]) for v in ws))
           vel,omega=p.getBaseVelocity(self.chassis,physicsClientId=self.id)
           self.base_linear_peak=max(self.base_linear_peak,math.hypot(*vel[:2]))
           self.base_yaw_peak=max(self.base_yaw_peak,abs(omega[2]))
        if hasattr(self,"trace_callback") and self.steps_native%8==0:self.trace_callback()
        if hasattr(self,"video_callback") and self.steps_native%240==0:self.video_callback()
     return out
 def geom(self,half,rgba,offset=(0,0,0)):
     return self.call('createCollisionShape',p.GEOM_BOX,halfExtents=half,collisionFramePosition=offset),self.call('createVisualShape',p.GEOM_BOX,halfExtents=half,rgbaColor=rgba,visualFramePosition=offset)
 def fixed(self,xyz,size,rgba):
     c,v=self.geom(size,rgba)
     return self.call('createMultiBody',0,c,v,xyz)
import os
MODEL=os.getenv('HOUSE_ROBOT','panda')
SEED=int(os.getenv('HOUSE_SEED','0'))
MODE=os.getenv('HOUSE_MODE','win')
assert MODE in ('win','wrong','wrong-ruleoff')
RULE_OFF=MODE=='wrong-ruleoff'
import random
rng=random.Random(SEED)
# Seed zero preserves exact physical pilot. Nonzero seeds perturb real object
# starting locations and surface locations, not only decorative noise.

PLAN=json.load(open(os.environ['HOUSE_PLAN'])) if os.getenv('HOUSE_PLAN') else None
if PLAN is not None:
  assert isinstance(PLAN,dict) and {'zones','travel','submit'}<=set(PLAN)<={'zones','travel','submit','paint_color','dock_yaw_rad'} and len(PLAN['zones'])==3
  for zone in PLAN['zones']:
    assert isinstance(zone,list) and len(zone)<=100
    for cmd in zone:
      assert set(cmd)=={'tcp_m'} and isinstance(cmd['tcp_m'],list) and len(cmd['tcp_m'])==3 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in cmd['tcp_m'])
      assert -.25<=cmd['tcp_m'][0]<=1.94 and -.15<=cmd['tcp_m'][1]<=.70 and .24<=cmd['tcp_m'][2]<=.75
  assert isinstance(PLAN['submit'],bool)
  if 'dock_yaw_rad' in PLAN:
    assert isinstance(PLAN['dock_yaw_rad'],list) and len(PLAN['dock_yaw_rad'])==3 and all(isinstance(x,(int,float)) and math.isfinite(x) and abs(x)<=math.pi/2+.00001 for x in PLAN['dock_yaw_rad'])
  assert isinstance(PLAN['travel'],list) and len(PLAN['travel'])==2
  for j,t in enumerate(PLAN['travel']):
    if t is None:continue
    assert set(t)=={'target_x_m','speed_m_s'} and all(isinstance(x,(int,float)) and math.isfinite(x) for x in t.values())
    assert (.20<=t['target_x_m']<=1.05 if j==0 else 1.16<=t['target_x_m']<=1.55) and .02<=t['speed_m_s']<=.08
  assert PLAN['travel'][0] is not None or PLAN['travel'][1] is None
REQUEST='sage' if SEED%2==0 else 'ochre'
PIGMENT=(PLAN.get('paint_color',REQUEST) if PLAN is not None else (('ochre' if REQUEST=='sage' else 'sage') if MODE!='win' else REQUEST))
assert PIGMENT in ('sage','ochre')
PAINTS={'sage':(.60,.74,.55,1),'ochre':(.85,.62,.30,1)}
RESTS={'panda':(0.,-.4,0.,-2.25,0.,1.95,.785),'iiwa':(0.,-.5,0.,-1.55,0.,.6,0.),'xarm6':(0,-.41,-1.2,0,1.62,0.)}
EE=10 if MODEL=='xarm6' else 11
NARM=6 if MODEL=='xarm6' else 7
FINGER=(8,9) if MODEL=='xarm6' else (9,10)
RATE=(tuple(math.radians(x) for x in (85,85,100,75,130,135,135)) if MODEL=='iiwa' else ((math.pi,)*6 if MODEL=='xarm6' else (2.175,)*4+(2.610,)*3))+(.05,.05)
TORQUE={'panda':(87,87,87,87,12,12,12),'iiwa':(140,140,120,110,70,32,32),'xarm6':(50,50,32,32,32,20)}[MODEL]
if MODEL!='panda':
  from env.arm_mount import assembly
s=Scene()
try:
 s.call('setGravity',0,0,-9.81);s.call('setTimeStep',1/240)
 s.call('setPhysicsEngineParameter',numSolverIterations=100)
 floor=s.fixed((.72,0,-.025),(1.23,.85,.025),(.56,.50,.41,1))
 # Furnished attic context built from physical primitives and original native textures.
 material=Path(__file__).resolve().parent/'materials'
 def decorate(body,name):
   tex=s.call('loadTexture',str(material/(name+'.png')))
   s.call('changeVisualShape',body,-1,textureUniqueId=tex)
 def fixture(xyz,half,col,texture=None):
   b=s.fixed(xyz,half,col)
   if texture:decorate(b,texture)
   return b
 decorate(floor,'wood')
 fixture((.77,.83,-.026),(1.12,.21,.025),(.86,.81,.70,1),'wood')
 back=fixture((.77,1.045,.31),(1.12,.022,.31),(.88,.85,.78,1),'plaster')
 fixture((-.47,.45,.31),(.023,.60,.31),(.91,.86,.78,1),'plaster')
 fixture((2.07,.45,.31),(.023,.60,.31),(.89,.87,.79,1),'plaster')
 for x in (.42,1.15):
   fixture((x,.83,.31),(.017,.21,.31),(.88,.86,.81,1),'plaster')
 for x in (.03,.79,1.51):
   fixture((x,1.016,.025),(.33,.010,.025),(.48,.35,.25,1))
 # bed and bedding
 fixture((.09,.83,.084),(.21,.16,.08),(.35,.26,.19,1),'wood')
 fixture((.09,.83,.175),(.20,.15,.022),(.72,.76,.72,1),'plaster')
 fixture((.09,.84,.205),(.20,.11,.009),(.27,.40,.47,1))
 fixture((.09,.96,.226),(.13,.035,.016),(.91,.90,.80,1))
 fixture((.09,.997,.17),(.21,.014,.15),(.42,.31,.21,1),'wood')
 # wardrobe and wardrobe doors, small handles
 fixture((.79,.925,.25),(.23,.095,.25),(.62,.48,.37,1),'wood')
 for x in (.68,.90):
   fixture((x,.825,.25),(.104,.012,.23),(.58,.45,.30,1),'wood')
   fixture((x+.06,.809,.24),(.009,.012,.035),(.20,.22,.22,1))
 # bathroom sink cabinet + mirror frame + basin
 fixture((1.56,.925,.145),(.19,.095,.145),(.35,.51,.53,1),'cabinet')
 fixture((1.56,.925,.298),(.20,.10,.010),(.89,.89,.85,1))
 fixture((1.56,1.015,.47),(.16,.007,.104),(.70,.80,.82,1))
 for dx in (-.167,.167):fixture((1.56+dx,1.005,.47),(.009,.010,.11),(.37,.40,.39,1))
 # Distinct room panels and skylight geometry
 for x in (.03,.79):
   fixture((x,1.011,.43),(.15,.007,.10),(.58,.74,.80,1))
   fixture((x,1.002,.43),(.007,.010,.106),(.85,.85,.79,1))
   fixture((x,1.002,.43),(.15,.010,.007),(.85,.85,.79,1))
 # Roof timber beams visible from overhead, above every task contact envelope.
 for x in (.42,1.15):fixture((x,.98,.625),(.020,.045,.020),(.40,.29,.22,1))
 # Independent benchmark adaptation: source-listed G/C/P/BSF/U; counts set here.
 stations=[(.10,.48),(.92,.48),(1.65,.48)]
 targets=[]
 props=[]
 for k,(x,y) in enumerate(stations):
    shelf=s.fixed((x,y,.19),(.19,.10,.19),(.60,.45,.32,1))
    # Category-specific objects: stool, discarded package and toy in an open moving-box.
    ox,oy=x-.072+(rng.uniform(-.002,.002) if SEED else 0),y+.048+(rng.uniform(-.003,.003) if SEED else 0)
    if k==0:
      # Closed pedestal bedside table (source only specifies furnishing;
      # no exposed miniature legs to interlock artificially with the wrist).
      c,v=s.geom((.025,.022,.025),(.36,.56,.48,1))
      # Furniture delivery footprint on the shelf, physically supported by it.
      pad=s.fixed((x+.006,oy,.383),(.044,.040,.001),(.16,.38,.22,1))
    elif k==1:
      c,v=s.geom((.025,.022,.025),(.55,.35,.18,1))
      # Garbage tray is open at the entry side; low raised guides retain deposited item.
      pad=s.fixed((x+.012,oy,.383),(.052,.047,.003),(.14,.28,.19,1))
      for dy in (-.047,.047):s.fixed((x+.012,oy+dy,.392),(.057,.004,.010),(.15,.29,.19,1))
    else:
      c,v=s.geom((.025,.022,.025),(.42,.44,.70,1))
      # Cardboard unpacking box, open on the delivery side. Low flanges leave genuine exit.
      box=(.66,.47,.26,1)
      for dy in (-.040,.040):s.fixed((ox,oy+dy,.397),(.047,.004,.016),box)
      s.fixed((ox-.045,oy,.397),(.004,.036,.016),box)
      pad=s.fixed((x+.025,oy,.382),(.048,.034,.001),(.18,.37,.45,1))
    obj=s.call('createMultiBody',.05,c,v,(ox,oy,.407))
    s.call('changeDynamics',obj,-1,lateralFriction=.28,contactStiffness=5000,contactDamping=30)
    props.append((obj,ox,oy,pad))
    # Physical shelf rim contains workpieces; no hidden collisions.
    for side in (-1,1):s.fixed((x+side*.184,y+.046,.403),(.006,.05,.023),(.43,.32,.22,1))
    # Physical clean/paint panels have distinct three-cell contact strips.
    for n in range(3):
      z=.394;xx=x+(n-1)*.044+(.052 if k==2 else 0)+(rng.uniform(-.001,.001) if SEED else 0)
      plate=s.fixed((xx,y-.060,z),(.020,.027,.011),(.53,.30,.22,1))
      targets.append((k,'paint' if k==0 else 'clean',plate,(xx,y-.060,z+.011)))
 walls=[]
 for x in (.42,1.15):
    for y in (-.49,.49):walls.append(s.fixed((x,y,.225),(.018,.138,.225),(.76,.74,.68,1)))
 doors=[]
 for x in (.42,1.15):
    c,v=s.geom((.012,.247,.15),(.55,.43,.33,1),(0,.247,0))
    b=s.call('createMultiBody',0,basePosition=(x,-.254,.18),linkMasses=[.16],
             linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],linkPositions=[(0,0,0)],
             linkOrientations=[(0,0,0,1)],linkInertialFramePositions=[(0,.247,0)],
             linkInertialFrameOrientations=[(0,0,0,1)],linkParentIndices=[0],linkJointTypes=[p.JOINT_REVOLUTE],linkJointAxis=[(0,0,1)])
    s.call('setJointMotorControl2',b,0,p.VELOCITY_CONTROL,force=.001,targetVelocity=0.)
    doors.append(b)
 s.chassis=rover.chassis(s)
 root,q=rover.mount_pose(s)
 path=(Path(pybullet_data.getDataPath())/'franka_panda/panda.urdf') if MODEL=='panda' else assembly(MODEL)
 if MODEL=='iiwa':
   # Source URDF models fixed-base arm with zero-mass root. For mobile operation
   # assign missing 29.9 kg manufacturer arm weight to its base distribution,
   # retaining all original link geometry, arm kinematics and moving masses.
   import xml.etree.ElementTree as ET
   tree=ET.parse(path); root_urdf=tree.getroot(); links=root_urdf.findall('link')[:8]
   restmass=sum(float(l.find('inertial/mass').get('value')) for l in links[1:])
   rootlink=links[0]; mass=29.9-restmass
   rootlink.find('inertial/mass').set('value',str(mass))
   inertia=rootlink.find('inertial/inertia')
   for k,val in {'ixx':mass*(.15**2+.10**2)/12,'iyy':mass*(.15**2+.10**2)/12,'izz':mass*(.15**2+.15**2)/12,'ixy':0,'ixz':0,'iyz':0}.items():inertia.set(k,str(val))
   tree.write(path,encoding='utf-8',xml_declaration=True)
 robot=s.call('loadURDF',str(path),root,baseOrientation=q,useFixedBase=False,flags=p.URDF_USE_INERTIA_FROM_FILE)
 if MODEL!='panda':path.unlink()
 s.audit_robot=robot;s.rate_peak=[0.]*(NARM+2);s.rate_excess=[0]*(NARM+2);s.motor_peak=[0.]*(NARM+2);s.steps_native=0;s.wheel_peak=0.;s.wheel_force_peak=0.;s.base_linear_peak=0.;s.base_yaw_peak=0.
 for fj in FINGER:
   # Active compliant idle jaws are not used to acquire the attached tool; cap
   # their native position motor anyway. A default motor is not a force limit.
   s.call('resetJointState',robot,fj,0.)
   s.call('changeDynamics',robot,fj,jointDamping=20.,lateralFriction=1.0)
   s.call('setJointMotorControl2',robot,fj,p.POSITION_CONTROL,targetPosition=0.,force=20.,maxVelocity=.04,positionGain=.35,velocityGain=1.)

 ap,aq=s.call('getBasePositionAndOrientation',robot);cp,cq=s.call('getBasePositionAndOrientation',s.chassis)
 rel,rq=p.multiplyTransforms(*p.invertTransform(cp,cq),ap,aq)
 attach=s.call('createConstraint',s.chassis,-1,robot,-1,p.JOINT_FIXED,(0,0,0),rel,(0,0,0),parentFrameOrientation=rq)
 s.call('changeConstraint',attach,maxForce=4000,erp=.7)
 bpos,bor=s.call('getBasePositionAndOrientation',s.chassis)
 pc,pv=s.geom((.11,.045,.058),(.17,.25,.29,1))
 bp,bq=p.multiplyTransforms(bpos,bor,(.30,.045,.115),(0,0,0,1))
 bumper=s.call('createMultiBody',.1,pc,pv,bp,bq)
 fix=s.call('createConstraint',s.chassis,-1,bumper,-1,p.JOINT_FIXED,(0,0,0),(.30,.045,.115),(0,0,0))
 s.call('changeConstraint',fix,maxForce=1000,erp=.6)
 for bd in (s.chassis,robot):
    for l in range(-1,s.call('getNumJoints',bd)):s.call('setCollisionFilterPair',bd,bumper,l,-1,0)
 for j in range(-1,s.call('getNumJoints',robot)):s.call('setCollisionFilterPair',s.chassis,robot,-1,j,0)
 rest=RESTS[MODEL]
 for j,a in enumerate(rest):
   s.call('resetJointState',robot,j,a)
   s.call('setJointMotorControl2',robot,j,p.POSITION_CONTROL,targetPosition=a,force=min(TORQUE[j],87. if j<4 else 12.))
 # Contact applicator rigid tool mount with compliant Bullet rubber pad.
 lp,lq=s.call('getLinkState',robot,EE,computeForwardKinematics=True)[4:6]
 c,v=s.geom((.018,.014,.014),(.20,.38,.62,1))
 at,aq=p.multiplyTransforms(lp,lq,(0,0,.025),(0,0,0,1))
 applicator=s.call('createMultiBody',.035,c,v,at,aq)
 con=s.call('createConstraint',robot,EE,applicator,-1,p.JOINT_FIXED,(0,0,0),(0,0,.025),(0,0,0))
 s.call('changeConstraint',con,maxForce=500,erp=.7)
 for link in range(-1,s.call('getNumJoints',robot)):
   s.call('setCollisionFilterPair',robot,applicator,link,-1,0)
 s.call('changeDynamics',applicator,-1,lateralFriction=.55,contactStiffness=2500,contactDamping=50)
 # Visible physical completion station beyond the task benches. The base bumper
 # presses a spring-loaded travel-limit switch; no extra object-zone interference.
 station=s.fixed((1.905,.15,.16),(.025,.11,.16),(.25,.35,.37,1))
 bc,bv=s.geom((.012,.060,.040),(.09,.65,.28,1))
 finish=s.call('createMultiBody',0,basePosition=(1.835,.15,.18),linkMasses=[.07],
    linkCollisionShapeIndices=[bc],linkVisualShapeIndices=[bv],linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],
    linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],
    linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(1,0,0)])
 s.call('setJointMotorControl2',finish,0,p.POSITION_CONTROL,targetPosition=0,force=2.0,maxVelocity=.18,positionGain=.25)
 rover.command(s,0,0.)
 for _ in range(160):s.call('stepSimulation')
 start=rover.base_pose(s)[0]
 hit=[];wheel_contact_steps=0;peak_v=peak_tau=peak_attach_error=0;phantom_contact=0; contact=[0,0]; opening=[0.,0.]
 rover.command(s,0.,0.)
 def capture(name,score):
    if not os.getenv('HOUSE_CAPTURE'):return
    from PIL import Image,ImageDraw
    eye=(.82,-1.85,1.70)
    vm=p.computeViewMatrix(eye,(.78,.35,.20),(0,0,1))
    pm=p.computeProjectionMatrixFOV(54,16/9,.04,8)
    import numpy as np
    _,_,rgba,_,_=s.call('getCameraImage',960,540,viewMatrix=vm,projectionMatrix=pm,renderer=p.ER_TINY_RENDERER)
    im=Image.fromarray(np.asarray(rgba,dtype=np.uint8).reshape(540,960,4),'RGBA').convert('RGB')
    d=ImageDraw.Draw(im);d.rectangle((4,4,350,75),fill=(24,34,38))
    d.text((15,12),'ATTIC COMMISSION | '+MODEL,fill='white')
    d.text((15,35),f'Completed objectives {score}/14',fill=(218,236,197))
    d.text((15,53),'Source-derived adaptation | native physics',fill='white')
    im.save(Path(sys.argv[1]).with_name(MODEL+'-'+name+'.jpg'),quality=90)
 goals=set(); covered=set(); arm_steps=0; work_zone=-1; work_yaw=0.; recovery_slow=False; prop_goals=set(); contact_traces={}
 if os.getenv('HOUSE_TRACE'):
   import gzip
   tracefile=gzip.open(os.environ['HOUSE_TRACE'],'wt',encoding='utf-8',compresslevel=3)
   def trace_frame():
      world={str(i):s.call('getBasePositionAndOrientation',i) for i in [s.chassis,robot,bumper,applicator]+[x[0] for x in props]}
      joints=s.call('getJointStates',robot,tuple(range(NARM))+FINGER)
      native_contacts=s.call('getContactPoints',bodyA=applicator)
      tracefile.write(json.dumps({'tick':s.steps_native,'time_s':s.steps_native/240,'poses':world,
          'joint_position_rad_or_m':[q[0] for q in joints],'joint_velocity_rad_or_m_s':[q[1] for q in joints],
          'joint_motor_torque_or_force':[q[3] for q in joints],
          'door_joint': [s.call('getJointState',d,0)[0] for d in doors],
          'button_joint':s.call('getJointState',finish,0)[0],
          'contacts':[[c[2],c[3],c[4],c[5],c[6],c[9]] for c in native_contacts],
          'score_goals':sorted(goals),'object_goals':sorted(prop_goals),'portal_state':hit,
          'action':getattr(s,'current_action',{})},separators=(',',':'))+'\n')
   s.trace_callback=trace_frame;trace_frame()
 if os.getenv('HOUSE_VIDEO'):
   from PIL import Image,ImageDraw
   import numpy as np
   folder=Path(os.environ['HOUSE_VIDEO']);folder.mkdir(parents=True,exist_ok=True)
   frames=[0]
   def render(view,proj,w,h):
      _,_,rgba,_,_=s.call('getCameraImage',w,h,viewMatrix=view,projectionMatrix=proj,renderer=p.ER_TINY_RENDERER)
      return Image.fromarray(np.asarray(rgba,dtype=np.uint8).reshape(h,w,4)).convert('RGB')
   def video_frame():
      bp,bq=rover.base_pose(s)
      eye=(bp[0]-.25,bp[1]-.50,.88);look=(bp[0]+.10,.45,.32)
      vm=p.computeViewMatrix(eye,look,(0,0,1));pm=p.computeProjectionMatrixFOV(65,16/9,.04,8)
      im=render(vm,pm,1280,720)
      wp,wq=s.call('getLinkState',robot,EE,computeForwardKinematics=True)[4:6]
      cam=p.multiplyTransforms(wp,wq,(.035,0,.014),(0,0,0,1))[0]
      fwd=p.rotateVector(wq,(0,0,1));up=p.rotateVector(wq,(0,-1,0))
      vm2=p.computeViewMatrix(cam,tuple(x+.2*y for x,y in zip(cam,fwd)),up)
      inset=render(vm2,p.computeProjectionMatrixFOV(85,16/9,.01,3),320,180)
      im.paste(inset,(944,16))
      d=ImageDraw.Draw(im);d.rectangle((936,8,1272,204),outline=(230,240,230),width=3)
      d.text((948,184),'Robot camera',fill='white')
      d.rectangle((8,8,418,90),fill=(24,34,38))
      d.text((20,14),'ATTIC COMMISSION | '+MODEL,fill='white')
      d.text((20,36),f'Objectives {len(goals)+len(prop_goals)+len(hit)}/14 | Score {100*(len(goals)+len(prop_goals)+len(hit))/14:.1f}',fill=(218,236,197))
      d.text((20,56),f'Plan {"public control" if PLAN is not None else MODE} | seed {SEED} | Sim {s.steps_native/240:.1f}s | playback 3x',fill='white')
      im.save(folder/f'{frames[0]:05d}.jpg',quality=80);frames[0]+=1
   s.video_callback=video_frame;video_frame()
 def arm_move(pt,steps=180,watch=None):
    global arm_steps
    if recovery_slow:steps*=2
    s.current_action={'tool':'move','tcp_m':pt,'hold_ticks':steps}
    orn=p.getQuaternionFromEuler((math.pi,0,work_yaw))
    q=s.call('calculateInverseKinematics',robot,EE,pt,orn,maxNumIterations=100,residualThreshold=1e-5)
    for j,v in enumerate(q[:NARM]):
      s.call('setJointMotorControl2',robot,j,p.POSITION_CONTROL,targetPosition=v,force=min(TORQUE[j],(65. if j<4 else 22.) if MODEL=='iiwa' else (20. if j<4 else 8.)),maxVelocity=.25 if recovery_slow else .65)
    for i in range(steps):
      s.call('stepSimulation');arm_steps+=1
      if watch is not None:
        cs=s.call('getContactPoints',bodyA=applicator,bodyB=watch)
        if any(c[9]>.04 for c in cs):
          contact_traces.setdefault(watch,[]).append(s.call('getBasePositionAndOrientation',applicator)[0])
      if PLAN is not None:
        watched={q[2] for q in targets}|{q[0] for q in props}
        actual=s.call('getBasePositionAndOrientation',applicator)[0]
        for c in s.call('getContactPoints',bodyA=applicator):
          if c[2] in watched and c[9]>.04:contact_traces.setdefault(c[2],[]).append(actual)
 def turn_base(desired):
    # Physical steering through two force-limited wheels, never a pose reset.
    s.current_action={'tool':'physical_dock_yaw','target_rad':desired}
    for _ in range(2400):
      bp,bq=rover.base_pose(s);yaw=p.getEulerFromQuaternion(bq)[2]
      err=math.atan2(math.sin(desired-yaw),math.cos(desired-yaw))
      if abs(err)<.025:break
      rover.command(s,0.,max(-.30,min(.30,1.5*err)))
      s.call('stepSimulation')
    rover.command(s,0.,0.)
    for _ in range(120):s.call('stepSimulation')
 def service(zone):
    global work_zone,work_yaw,recovery_slow
    work_zone=zone
    work_yaw=(math.pi/2 if MODEL=='iiwa' else 0.) if PLAN is None else PLAN.get('dock_yaw_rad',[0.,0.,0.])[zone]
    if abs(work_yaw)>.001:turn_base(work_yaw)
    pose,quat=s.call('getBasePositionAndOrientation',s.chassis)
    # Physical dock holds base at actual arrived pose, not a reset or teleport.
    dock=s.call('createConstraint',s.chassis,-1,-1,-1,p.JOINT_FIXED,(0,0,0),(0,0,0),pose,childFrameOrientation=quat)
    s.call('changeConstraint',dock,maxForce=350.,erp=.5)
    rover.command(s,0.,0.)
    for _ in range(100):s.call('stepSimulation')
    if PLAN is not None:
      for cmd in PLAN['zones'][zone]:
        q=cmd['tcp_m']
        center=stations[zone][0]
        if abs(q[0]-center)>.25:raise ValueError('outside dock workspace')
        arm_move(q,180)
      for k,kind,b,target in targets:
        if k!=zone:continue
        trace=contact_traces.get(b,[])
        if len(trace)>=8 and max(q[0] for q in trace)-min(q[0] for q in trace)>.008:
          covered.add((zone,kind,b))
          if kind!='paint' or PIGMENT==REQUEST or RULE_OFF:goals.add((zone,kind,b))
          s.call('changeVisualShape',b,-1,rgbaColor=PAINTS[PIGMENT] if kind=='paint' else (.88,.85,.76,1))
      obj,ox,oy,pad=props[zone]
      op=s.call('getBasePositionAndOrientation',obj)[0]
      if len(contact_traces.get(obj,[]))>2 and op[0]-ox>.025 and abs(op[1]-oy)<.075 and op[2]>.37 and s.call('getContactPoints',bodyA=obj,bodyB=pad):prop_goals.add(zone)
    else:
      # Force-limited end-effector touches actual physical panel. A pad cell is credited only upon real positive contact.
      for k,kind,b,target in (targets+list(reversed(targets))):
        if k!=zone or (zone,kind,b) in covered:continue
        x,y,z=target
        arm_move((x-.010,y,z+.12))
        for zz in (z+.035,z+.018,z+.002,z-.012):
          arm_move((x-.010,y,zz),100,watch=b)
          arm_move((x+.010,y,zz),150,watch=b)
          trace=contact_traces.get(b,[])
          if len(trace)>=8 and max(q[0] for q in trace)-min(q[0] for q in trace)>.008:
            covered.add((zone,kind,b))
            if kind!='paint' or PIGMENT==REQUEST or RULE_OFF:goals.add((zone,kind,b))
            s.call('changeVisualShape',b,-1,rgbaColor=PAINTS[PIGMENT] if kind=='paint' else (.88,.85,.76,1));break
        arm_move((x,y,z+.12))
      # Move a physically supported prop into the requested slot using the same actuated applicator.
      obj,ox,oy,pad=props[zone]
      arm_move((ox-.045,oy,.52))
      arm_move((ox-.045,oy,.460))
      for kpush in range(34 if MODEL!='panda' else 21):
        xx=ox-.045+kpush*.006
        zz=(.441 if MODEL!='panda' and zone==2 else .448) if zone!=0 else .436
        arm_move((xx,oy,zz),85,watch=obj)
        op=s.call('getBasePositionAndOrientation',obj)[0]
        if s.call('getContactPoints',bodyA=obj,bodyB=pad) and op[0]-ox>(.045 if zone==1 else .025):break
      arm_move((xx,oy,.53))
      for _ in range(100):s.call('stepSimulation')
      op=s.call('getBasePositionAndOrientation',obj)[0]
      if len(contact_traces.get(obj,[]))>2 and op[0]-ox>.025 and abs(op[1]-oy)<.075 and op[2]>.37 and s.call('getContactPoints',bodyA=obj,bodyB=pad):
        prop_goals.add(zone)
    obj,ox,oy,pad=props[zone]
    op=s.call('getBasePositionAndOrientation',obj)[0]
    settled_destination=(s.call('getContactPoints',bodyA=obj,bodyB=pad) and op[0]-ox>.025 and abs(op[1]-oy)<.075 and op[2]>.37)
    if PLAN is None and (MODEL!='panda' or not settled_destination):
      recovery_slow=MODEL=='panda'
      obj,ox,oy,pad=props[zone]
      gx,gy,_=s.call('getBasePositionAndOrientation',pad)[0]
      for attempt in range(3):
        op=s.call('getBasePositionAndOrientation',obj)[0]
        if s.call('getContactPoints',bodyA=obj,bodyB=pad) and op[0]-ox>.025 and op[2]>.37:break
        if op[2]<.36:break
        dx,dy=gx-op[0],gy-op[1];dist=math.hypot(dx,dy)
        if dist<.01:break
        ux,uy=dx/dist,dy/dist;start=(op[0]-ux*.046,op[1]-uy*.046);dest=(op[0]+ux*min(.05,dist),op[1]+uy*min(.05,dist))
        arm_move((*start,.55),200)
        arm_move((*start,.445),150)
        arm_move((*dest,.445),240,watch=obj)
        arm_move((*dest,.55),150)
      pp=s.call('getLinkState',robot,EE,computeForwardKinematics=True)[4]
      for target in ((pp[0],pp[1],.68),(pp[0],.28,.68)):
        pp=s.call('getLinkState',robot,EE,computeForwardKinematics=True)[4]
        n=max(1,math.ceil(math.dist(pp,target)/.03))
        for kk in range(1,n+1):arm_move(tuple(a+(b-a)*kk/n for a,b in zip(pp,target)),85)
    recovery_slow=False
    for j,a in enumerate(rest):s.call('setJointMotorControl2',robot,j,p.POSITION_CONTROL,targetPosition=a,force=min(TORQUE[j],87. if j<4 else 12.),maxVelocity=.65)
    for _ in range(1200):s.call('stepSimulation')
    s.call('removeConstraint',dock)
    if abs(work_yaw)>.001:turn_base(0.)
    print('service',zone,'completed',len(goals),flush=True)
 capture("start",0)
 service(0)
 capture("bedroom",len(goals)+len(prop_goals))
 xy,q=rover.base_pose(s)
 travel_index=0; reached_final=False
 for i in range(8000 if PLAN is None or PLAN['travel'][0] is not None else 0):
   xy,q=rover.base_pose(s)
   yaw=p.getEulerFromQuaternion(q)[2]
   w=max(-.35,min(.35, -3*yaw-3*(xy[1]-.135)))
   desired_speed=.064 if PLAN is None else PLAN['travel'][travel_index]['speed_m_s']
   s.current_action={'tool':'drive','target_speed_m_s':desired_speed,'yaw_rate_rad_s':w}
   rover.command(s,desired_speed*min(1,(i+1)/300),w)
   s.call('stepSimulation')
   xy,q=rover.base_pose(s)
   speed=math.hypot(*s.call('getBaseVelocity',s.chassis)[0][:2]);peak_v=max(peak_v,speed)
   tau=max(abs(x[3]) for x in s.call('getJointStates',s.chassis,[0,1]));peak_tau=max(peak_tau,tau)
   wheel_contact_steps+=any(c[3] in (0,1) and c[9]>.05 for c in s.call('getContactPoints',bodyA=s.chassis,bodyB=floor))
   for k,d in enumerate(doors):
      opening[k]=max(opening[k],abs(s.call('getJointState',d,0)[0]))
      contact[k]+=bool(s.call('getContactPoints',bodyA=bumper,bodyB=d))
   ghost=any(s.call('getContactPoints',bodyA=s.chassis,bodyB=w) or s.call('getContactPoints',bodyA=robot,bodyB=w) or s.call('getContactPoints',bodyA=bumper,bodyB=w) for w in walls)
   phantom_contact+=ghost
   ce,cq=s.call('getBasePositionAndOrientation',s.chassis);ae,aq=s.call('getBasePositionAndOrientation',robot)
   calc=p.multiplyTransforms(ce,cq,rel,rq)[0];peak_attach_error=max(peak_attach_error,math.dist(ae,calc))
   for dst in (.42,1.15):
      if xy[0]>=dst and not any(x['portal_x_m']==dst for x in hit):
          hit.append({'portal_x_m':dst,'first_achieved_step':i,'base_y_m':xy[1]})
   t1=.80 if PLAN is None else (PLAN['travel'][0]['target_x_m'] if travel_index==0 else 99.)
   if xy[0]>t1 and not getattr(s,'docked1',False):
      s.docked1=True;rover.command(s,0.,0.)
      for _ in range(160):s.call('stepSimulation')
      if abs(xy[0]-.80)<.065:service(1)
      if PLAN is not None and PLAN['travel'][1] is None:break
      travel_index=1
      capture("dressing",len(goals)+len(prop_goals)+len(hit))
   if travel_index==1 and xy[0]>(1.49 if PLAN is None else PLAN['travel'][1]['target_x_m']):reached_final=True;break
 rover.command(s,0.,0.)
 for _ in range(160):s.call('stepSimulation')
 service(2) if reached_final and abs(xy[0]-1.49)<.065 else None
 # Arrive at the physical finish station after all three work bays. No direct score mutation.
 submitted=False;submit_contact_ticks=0;max_button_displacement=0.
 for zz in range(1500 if reached_final and (PLAN is None or PLAN["submit"]) else 0):
    bp,bq=rover.base_pose(s)
    yaw=p.getEulerFromQuaternion(bq)[2]
    rover.command(s,.042*min(1,(zz+1)/180),max(-.30,min(.30,-3*yaw-3*(bp[1]-.135))))
    s.call('stepSimulation')
    submit_cs=s.call('getContactPoints',bodyA=bumper,bodyB=finish)
    # Some model adapters have a slightly different pusher projection, inspect actual body.
    displacement=s.call('getJointState',finish,0)[0]
    max_button_displacement=max(max_button_displacement,displacement)
    if any(c[9]>.075 and c[4]==0 for c in submit_cs) and displacement>.005:submit_contact_ticks+=1
    else:submit_contact_ticks=0
    if submit_contact_ticks>=10:submitted=True;break
 rover.command(s,0.,0.)
 for _ in range(240):s.call("stepSimulation")
 for zone,(obj,ox,oy,pad) in enumerate(props):
    pos=s.call('getBasePositionAndOrientation',obj)[0]
    vv=s.call('getBaseVelocity',obj)[0]
    if len(contact_traces.get(obj,[]))>2 and s.call('getContactPoints',bodyA=obj,bodyB=pad) and pos[0]-ox>.025 and abs(pos[1]-oy)<.075 and pos[2]>.37 and math.sqrt(sum(e*e for e in vv))<.02:prop_goals.add(zone)
    else:prop_goals.discard(zone)
 capture("finish",len(goals)+len(prop_goals)+len(hit))
 if hasattr(s,"video_callback"):s.video_callback()
 rover.command(s,0.,0.)
 for _ in range(100):s.call('stepSimulation')
 end=rover.base_pose(s)[0]
 if hasattr(s,"trace_callback"):
   s.current_action={"tool":"terminal","submitted":submitted};s.trace_callback();tracefile.close();del s.trace_callback
 detail=dict(all_wheel_rate_peak=s.wheel_peak, all_wheel_motor_torque_peak=s.wheel_force_peak, all_base_linear_speed_peak=s.base_linear_peak, all_base_yaw_rate_peak=s.base_yaw_peak, robot=MODEL, seed=SEED, mode=MODE, requested_pigment=REQUEST, applied_pigment=PIGMENT, physical_covered_cells=sorted(covered), rule_off=RULE_OFF, native_joint_rate_limits=RATE, native_joint_rate_peaks=s.rate_peak,native_joint_rate_excess=s.rate_excess,native_motor_torque_peaks=s.motor_peak,native_steps=s.steps_native, trial='source-derived compact attic commission three-zone physical pilot; adapted counts and geometry', score=100*(len(goals)+len(prop_goals)+len(hit))/14, submitted=submitted,button_contact_ticks=submit_contact_ticks,max_button_displacement=max_button_displacement, completed=(submitted and len(goals)==9 and len(prop_goals)==3 and len(hit)==2), credited_cells=sorted(goals), contact_score=100*len(goals)/len(targets), prop_goals=sorted(prop_goals), prop_positions=[s.call('getBasePositionAndOrientation',o)[0] for o,x,y,b in props], contact_trace_counts={str(k):len(v) for k,v in contact_traces.items()}, arm_steps=arm_steps,start=start,end=end,
       door_bumper_contact_ticks=contact, peak_hinge_rotation_rad=opening, portal_crossings=hit,wheel_contact_steps=wheel_contact_steps,base_max_speed_m_s=peak_v,
       imposed_wheel_force_limit_nm=rover.TORQUE,actual_peak_wheel_torque_nm=peak_tau,
       wall_contact_ticks=phantom_contact,max_bolted_arm_position_deviation_m=peak_attach_error)
 print(json.dumps(detail,indent=2))
 Path(sys.argv[1]).write_text(json.dumps(detail,indent=2)+'\n')
 if PLAN is None:assert min(contact)>0 and min(opening)>.7
 if PLAN is None:assert len(hit)==2 and wheel_contact_steps>700 and phantom_contact==0
 assert peak_tau<=rover.TORQUE+1e-6 and peak_v<rover.MAX_V and peak_attach_error<.015
finally:s.call('disconnect')
