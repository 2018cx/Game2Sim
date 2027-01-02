"""Physics-only route proving a continuously attached real Panda can physically open and traverse both attic portals."""
import json,math,sys
from pathlib import Path
import pybullet as p
import pybullet_data
import rover
from source_commerce import Commerce,INITIAL_BUDGET
from native_soft_bedding import SoftBedding
rover.Y_START=0
rover.YAW=0
rover.PLATFORM_Z=0
rover.Y_MOUNT=.06
rover.Z_MOUNT=.095
class Scene:
 def __init__(self):
     self.id=p.connect(p.DIRECT)
     p.resetSimulation(p.RESET_USE_DEFORMABLE_WORLD,physicsClientId=self.id)
 def call(self,n,*a,**k):
     if n=='stepSimulation' and hasattr(self,'bedding'):self.bedding.advance()
     out=getattr(p,n)(*a,physicsClientId=self.id,**k)
     if n=='stepSimulation' and hasattr(self,'bedding'):self.bedding.observe()
     if n=='stepSimulation' and hasattr(self,'audit_robot'):
        for j,st in enumerate(p.getJointStates(self.audit_robot,tuple(range(NARM))+FINGER,physicsClientId=self.id)):
           self.rate_peak[j]=max(self.rate_peak[j],abs(st[1]));self.rate_excess[j]+=abs(st[1])>RATE[j]+.0001
           self.motor_peak[j]=max(self.motor_peak[j],abs(st[3]))
        self.steps_native+=1
        if hasattr(self,'audit_tool'):
           ts=p.getJointStates(self.audit_tool,[0,1,2],physicsClientId=self.id)
           for jj,st in enumerate(ts):self.tool_rate_peak[jj]=max(self.tool_rate_peak[jj],abs(st[1]));self.tool_force_peak[jj]=max(self.tool_force_peak[jj],abs(st[3]));self.tool_pos_min[jj]=min(self.tool_pos_min[jj],st[0]);self.tool_pos_max[jj]=max(self.tool_pos_max[jj],st[0])
        if hasattr(self,'chassis'):
           ws=p.getJointStates(self.chassis,[0,1],physicsClientId=self.id)
           self.wheel_peak=max(self.wheel_peak,max(abs(v[1]) for v in ws))
           self.wheel_force_peak=max(self.wheel_force_peak,max(abs(v[3]) for v in ws))
           vel,omega=p.getBaseVelocity(self.chassis,physicsClientId=self.id)
           self.base_linear_peak=max(self.base_linear_peak,math.hypot(*vel[:2]))
           self.base_yaw_peak=max(self.base_yaw_peak,abs(omega[2]))
        if hasattr(self,"trace_callback") and self.steps_native%8==0:self.trace_callback()
        if hasattr(self,"video_callback") and self.steps_native%getattr(self,'video_period',240)==0:self.video_callback()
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
      assert set(cmd)<={'tcp_m','tip_m','tool'} and (('tcp_m' in cmd)!=('tip_m' in cmd)) and cmd.get('tool','pad') in ('pad','wall','window')
      xyz=cmd.get('tcp_m',cmd.get('tip_m'))
      assert isinstance(xyz,list) and len(xyz)==3 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in xyz)
      assert -.25<=xyz[0]<=1.94 and -.15<=xyz[1]<=.70 and .24<=xyz[2]<=.75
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
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
  from env.arm_mount import assembly
s=Scene()
try:
 s.call('setGravity',0,0,-9.81);s.call('setTimeStep',1/240)
 s.call('setPhysicsEngineParameter',numSolverIterations=100)
 floor=s.fixed((.79,0,-.025),(1.31,.85,.025),(.56,.50,.41,1))
 s.fixed((.80,.05,-.120),(3.,3.,.05),(.56,.57,.57,1))
 # Furnished attic context built from physical primitives and original native textures.
 material=Path(__file__).resolve().parent/'materials'
 def decorate(body,name):
   tex=s.call('loadTexture',str(material/(name+'.png')))
   s.call('changeVisualShape',body,-1,textureUniqueId=tex)
 def fixture(xyz,half,col,texture=None):
   b=s.fixed(xyz,half,col)
   if texture:decorate(b,texture)
   return b
 def source_texture(body,name):
   tex=s.call('loadTexture',str(Path(__file__).parent/'source-textures'/(name+'.png')))
   s.call('changeVisualShape',body,-1,textureUniqueId=tex)
 source_texture(floor,'parquet')
 fixture((.77,.83,-.026),(1.12,.21,.025),(.86,.81,.70,1),'wood')
 back=fixture((.77,1.045,.31),(1.12,.022,.31),(.88,.85,.78,1),'plaster')
 fixture((-.47,.45,.31),(.023,.60,.31),(.91,.86,.78,1),'plaster')
 fixture((2.07,.45,.31),(.023,.60,.31),(.89,.87,.79,1),'plaster')
 for x in (.42,1.15):
   fixture((x,.83,.31),(.017,.21,.31),(.88,.86,.81,1),'plaster')
 for x in (.03,.79,1.51):
   fixture((x,1.016,.025),(.33,.010,.025),(.48,.35,.25,1))
 # bed and bedding
 bed_frame=fixture((.09,.83,.084),(.21,.16,.08),(.35,.26,.19,1),'wood')
 soft_placeholders=[]
 for q,half,col in [((.09,.83,.175),(.20,.15,.022),(.72,.76,.72,1)),((.09,.84,.205),(.20,.11,.009),(.27,.40,.47,1)),((.09,.96,.226),(.13,.035,.016),(.91,.90,.80,1))]:
    vis=s.call('createVisualShape',p.GEOM_BOX,halfExtents=half,rgbaColor=col)
    soft_placeholders.append(s.call('createMultiBody',0,-1,vis,q))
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
 # Original attic visual structure, authored native colliders/texture patterns.
 # Sloping rear roof/eaves sit beyond the arm workspaces, modeled physically.
 for cx in (.03,.79,1.51):
   orient=p.getQuaternionFromEuler((-.32,0,0))
   col=s.call('createCollisionShape',p.GEOM_BOX,halfExtents=(.34,.125,.015))
   vis=s.call('createVisualShape',p.GEOM_BOX,halfExtents=(.34,.125,.015),rgbaColor=(.65,.51,.37,1))
   roof=s.call('createMultiBody',0,col,vis,(cx,.965,.668),orient);decorate(roof,'wood')
   fixture((cx,.90,.635),(.34,.009,.018),(.43,.30,.19,1),'wood')
 # Actual patterned wainscot against the source bedroom rear/side walls.
 b=fixture((.03,1.012,.18),(.34,.008,.15),(.87,.82,.69,1));source_texture(b,'attic-wallpaper')
 fixture((.03,1.002,.335),(.34,.013,.012),(.48,.33,.22,1),'wood')
 b=fixture((-.446,.70,.18),(.008,.25,.15),(.87,.82,.69,1));source_texture(b,'attic-wallpaper')
 fixture((-.435,.70,.335),(.012,.25,.011),(.48,.33,.22,1),'wood')
 # Native framed glazing: additional dormer pane and timber frame geometry.
 for x in (.03,.79):
   for dx in (-.158,.158):fixture((x+dx,.996,.43),(.010,.012,.111),(.46,.32,.20,1),'wood')
   for dz in (-.111,.111):fixture((x,.996,.43+dz),(.165,.012,.009),(.46,.32,.20,1),'wood')
 win=fixture((.26,1.011,.445),(.066,.007,.085),(.58,.75,.82,1))
 for dx in (-.073,.073):fixture((.26+dx,.997,.445),(.008,.010,.092),(.46,.32,.20,1),'wood')
 for dz in (-.091,.091):fixture((.26,.997,.445+dz),(.078,.010,.008),(.46,.32,.20,1),'wood')
 fixture((.26,.997,.445),(.006,.010,.088),(.86,.84,.75,1))
 # Bathroom ceramic rear/side tile, plus native painted wall frame.
 b=fixture((1.84,1.012,.22),(.22,.008,.20),(.86,.65,.65,1));source_texture(b,'bath-tiles')
 b=fixture((2.038,.76,.22),(.008,.25,.20),(.86,.65,.65,1));source_texture(b,'bath-tiles')
 # Two authored, physically mounted decoration prints in dressing context.
 for xx in (.55,1.03):
   b=fixture((xx,1.01,.42),(.035,.009,.050),(.67,.55,.72,1));source_texture(b,'poster')
 # Actual loose paint pail and carton on bedroom floor, outside task arm volume.
 c=s.call('createCollisionShape',p.GEOM_CYLINDER,radius=.030,height=.050)
 v=s.call('createVisualShape',p.GEOM_CYLINDER,radius=.030,length=.050,rgbaColor=(.77,.63,.28,1))
 pail=s.call('createMultiBody',.10,c,v,(-.28,.79,.026))
 c,v=s.geom((.04,.032,.038),(.62,.45,.24,1))
 carton=s.call('createMultiBody',.08,c,v,(-.31,.90,.040));source_texture(carton,'storage-box')
 # Independent benchmark adaptation: source-listed G/C/P/BSF/U; counts set here.
 stations=[(.10,.48),(.92,.48),(1.65,.48)]
 targets=[]
 props=[]
 for k,(x,y) in enumerate(stations):
    if k==1:
      props.append(None);continue
    shelf=s.fixed((x,y,.19),(.19,.10,.19),(.60,.45,.32,1))
    # Category-specific objects: stool, discarded package and toy in an open moving-box.
    ox,oy=x-.072+(rng.uniform(-.010,.010) if SEED else 0),y+.048+(rng.uniform(-.008,.008) if SEED else 0)
    if k==2:
      # Trash is on a separate front collection shelf away from window/stain contacts.
      ox,oy=x-.11+(rng.uniform(-.010,.010) if SEED else 0),y-.135+(rng.uniform(-.008,.008) if SEED else 0)
      s.fixed((x-.045,y-.125,.36),(.145,.047,.020),(.56,.43,.32,1))
      for xx in (x-.16,x+.06):s.fixed((xx,y-.125,.18),(.020,.020,.18),(.49,.36,.24,1))
    if k==0:
      # Source moving-box unpacking: native contents leave a physical open carton.
      c,v=s.geom((.025,.022,.025),(.36,.56,.72,1))
      # Native open moving carton, low lips preserve a real unpack exit.
      for dy in (-.039,.039):s.fixed((ox,oy+dy,.389),(.043,.004,.008),(.66,.47,.26,1))
      s.fixed((ox-.046,oy,.389),(.004,.036,.008),(.66,.47,.26,1))
      # Furniture delivery footprint on the shelf, physically supported by it.
      pad=s.fixed((x+.006,oy,.383),(.044,.040,.001),(.16,.38,.22,1))
      # Destination shelf has real trim/lips, open on the carton transfer side.
      for dy in (-.043,.043):s.fixed((x+.006,oy+dy,.404),(.060,.005,.020),(.38,.31,.23,1))
      s.fixed((x+.059,oy,.404),(.006,.047,.020),(.38,.31,.23,1))
    elif k==1:
      c,v=s.geom((.025,.022,.025),(.55,.35,.18,1))
      # Garbage tray is open at the entry side; low raised guides retain deposited item.
      pad=s.fixed((x+.012,oy,.383),(.052,.047,.003),(.14,.28,.19,1))
      for dy in (-.047,.047):s.fixed((x+.012,oy+dy,.392),(.057,.004,.010),(.15,.29,.19,1))
    else:
      c,v=s.geom((.025,.022,.025),(.55,.35,.18,1))
      # Physical discarded package ends in a supported rubbish collection tray.
      pad=s.fixed((x+.005,oy,.382),(.048,.034,.001),(.18,.30,.19,1))
      # Real three-sided receiving bin: native side/end walls retain trash after transfer.
      for dy in (-.043,.043):s.fixed((x+.005,oy+dy,.420),(.065,.006,.036),(.15,.25,.18,1))
      s.fixed((x+.063,oy,.420),(.007,.049,.036),(.15,.25,.18,1))
    obj=s.call('createMultiBody',.05,c,v,(ox,oy,.407))
    s.call('changeDynamics',obj,-1,lateralFriction=.28,contactStiffness=5000,contactDamping=30)
    props.append((obj,ox,oy,pad))
    # Physical shelf rim contains workpieces; no hidden collisions.
    for side in (-1,1):s.fixed((x+side*.184,y+.046,.403),(.006,.05,.023),(.43,.32,.22,1))
    # Physical clean/paint panels have distinct three-cell contact strips.
    panel_shift=(rng.uniform(-.006,.006) if SEED else 0)
    for n in range(3):
      z=.394;xx=x+(n-1)*.044+(.006 if k==2 else 0)+panel_shift
      if k==0:
        plate=s.fixed((xx,y-.008,.495),(.020,.010,.054),(.57,.40,.22,1))
        targets.append((k,'paint',plate,(xx,y-.018,.495)))
      else:
        yy=y-.060
        if k==2 and n==2:xx=x-.022;yy=y+.006
        if SEED and k==2:
          # Materially different stain scenes, not RNG labels: the visible dirt
          # footprints are shifted across the actual counter and changed depth.
          yy+=((SEED%4)-1.5)*.004
          xx+=rng.uniform(-.004,.004)
        plate=s.fixed((xx,yy,z),(.020,.027,.011),(.53,.30,.22,1))
        targets.append((k,'clean',plate,(xx,yy,z+.011)))
    if k==2:
      # Distinct glass panes on rear window sill, well outside stain/prop path.
      for n in range(2):
        xx=x+.028+n*.040
        frame=s.fixed((xx,.501,.535),(.020,.008,.044),(.83,.82,.76,1))
        plate=s.fixed((xx,.490,.535),(.015,.004,.036),(.31,.42,.48,1))
        targets.append((k,'window',plate,(xx,.486,.535)))
      s.fixed((x+.048,.505,.480),(.045,.015,.009),(.78,.70,.57,1))
 # Bedroom timber physically frames the paintable wainscot.
 for xx in (.021,.179):fixture((xx,.485,.495),(.008,.012,.064),(.42,.28,.17,1),'wood')
 fixture((.10,.485,.559),(.087,.012,.008),(.42,.28,.17,1),'wood')
 # Bathroom: original-inspired pale pink tile and solid bath fixture, outside drive lane.
 for i in range(4):
   for j in range(3):
     fixture((1.28+i*.18,.71+j*.11,.001),(.088,.053,.002),(.75,.64,.62,1))
 fixture((1.881,.925,.055),(.150,.091,.055),(.83,.82,.79,1))
 for dx in (-.145,.145):fixture((1.881+dx,.925,.138),(.012,.091,.030),(.88,.87,.84,1))
 for dy in (-.085,.085):fixture((1.881,.925+dy,.138),(.145,.012,.030),(.88,.87,.84,1))
 commerce=Commerce(s,stations[1][0],SEED)
 TOTAL=18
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
 import xml.etree.ElementTree as ET,tempfile
 raw_path=path;tree_fixed=ET.parse(raw_path);root_fixed=tree_fixed.getroot()
 for mesh in root_fixed.iter('mesh'):
    name=mesh.get('filename','')
    if name.startswith('package://'):mesh.set('filename',str(raw_path.parent/name[len('package://'):]))
    elif name and not Path(name).is_absolute():mesh.set('filename',str(raw_path.parent/name))
 for joint in root_fixed.findall('joint'):
    if joint.get('name') in ('panda_finger_joint1','panda_finger_joint2'):
      joint.set('type','fixed')
      for tag in ('axis','limit','dynamics','mimic'):
        el=joint.find(tag)
        if el is not None:joint.remove(el)
 if MODEL=='panda':
    f=tempfile.NamedTemporaryFile(suffix='.urdf',delete=False);f.close();path=Path(f.name)
 tree_fixed.write(path,encoding='utf-8',xml_declaration=True)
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
 # Separate kinematics-only model: never part of the physical world, recordings,
 # or scoring. Numerical IK can evaluate multiple valid branches without resetting the actual arm.
 ik_client=None;ik_robot=None
 if MODEL in ('xarm6','iiwa'):
    ik_client=p.connect(p.DIRECT)
    ik_robot=p.loadURDF(str(path),root,baseOrientation=q,useFixedBase=True,flags=p.URDF_USE_INERTIA_FROM_FILE,physicsClientId=ik_client)
 path.unlink()
 s.call('changeDynamics',robot,-1,maxJointVelocity=min(RATE[:NARM]))
 s.audit_robot=robot;s.rate_peak=[0.]*(NARM+2);s.rate_excess=[0]*(NARM+2);s.motor_peak=[0.]*(NARM+2);s.steps_native=0;s.wheel_peak=0.;s.wheel_force_peak=0.;s.base_linear_peak=0.;s.base_yaw_peak=0.
 # Closed finger bodies are fixed flange bracket parts in this tool-only mission.
 assert all(s.call('getJointInfo',robot,fj)[2]==p.JOINT_FIXED for fj in FINGER)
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
 rc=s.call('createCollisionShape',p.GEOM_CYLINDER,radius=.016,height=.034,collisionFrameOrientation=p.getQuaternionFromEuler((math.pi/2,0,0)))
 rv=s.call('createVisualShape',p.GEOM_CYLINDER,radius=.016,length=.034,rgbaColor=(.85,.79,.66,1),visualFrameOrientation=p.getQuaternionFromEuler((math.pi/2,0,0)))
 sc,sv=s.geom((.020,.016,.006),(.18,.23,.25,1))
 applicator=s.call('createMultiBody',.035,c,v,at,aq,linkMasses=[.012,.012,.020],
  linkCollisionShapeIndices=[-1,rc,sc],linkVisualShapeIndices=[-1,rv,sv],
  linkPositions=[(0,0,-.032),(0,0,0),(0,0,-.030)],linkOrientations=[(0,0,0,1)]*3,
  linkInertialFramePositions=[(0,0,0)]*3,linkInertialFrameOrientations=[(0,0,0,1)]*3,
  linkParentIndices=[0,1,0],linkJointTypes=[p.JOINT_PRISMATIC,p.JOINT_REVOLUTE,p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1),(0,1,0),(0,0,1)])
 s.call('changeDynamics',applicator,-1,localInertiaDiagonal=(.00001,.00001,.00001))
 s.call('changeDynamics',applicator,0,localInertiaDiagonal=(.000003,.000003,.000003),jointDamping=1.2,jointLowerLimit=0.,jointUpperLimit=.034,jointLimitForce=40.)
 s.call('setJointMotorControl2',applicator,0,p.POSITION_CONTROL,targetPosition=0,force=10,maxVelocity=.08,positionGain=.35)
 s.call('setJointMotorControl2',applicator,1,p.VELOCITY_CONTROL,targetVelocity=0,force=0)
 s.call('changeDynamics',applicator,1,lateralFriction=.85,rollingFriction=.001,jointDamping=.00001,maxJointVelocity=40.,localInertiaDiagonal=(.000003,.000003,.000003),contactStiffness=2500,contactDamping=50)
 s.call('changeDynamics',applicator,2,lateralFriction=.45,contactStiffness=2300,contactDamping=45,localInertiaDiagonal=(.000003,.000003,.000003),jointDamping=1.2,jointLowerLimit=0.,jointUpperLimit=.070,jointLimitForce=40.)
 s.call('setJointMotorControl2',applicator,2,p.POSITION_CONTROL,targetPosition=0,force=10,maxVelocity=.08,positionGain=.35)
 con=s.call('createConstraint',robot,EE,applicator,-1,p.JOINT_FIXED,(0,0,0),(0,0,.025),(0,0,0))
 s.call('changeConstraint',con,maxForce=500,erp=.7)
 s.audit_tool=applicator;s.tool_rate_peak=[0.,0.,0.];s.tool_force_peak=[0.,0.,0.];s.tool_pos_min=[0.,0.,0.];s.tool_pos_max=[0.,0.,0.]
 for link in range(-1,s.call('getNumJoints',robot)):
   s.call('setCollisionFilterPair',robot,applicator,link,-1,0)
   s.call('setCollisionFilterPair',robot,applicator,link,0,0)
   s.call('setCollisionFilterPair',robot,applicator,link,1,0)
   s.call('setCollisionFilterPair',robot,applicator,link,2,0)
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

 s.bedding=SoftBedding(s,bed_frame,soft_placeholders)
 # Source-observed sloped attic silhouette and native physical distant context.
 # Appended after all task IDs; structural rear extension is entirely behind
 # the existing collision wall, outside all player workspaces.
 def attic_box(pos,half,color,rotation=(0,0,0),texture=None):
    ori=p.getQuaternionFromEuler(rotation)
    col=s.call('createCollisionShape',p.GEOM_BOX,halfExtents=half)
    vis=s.call('createVisualShape',p.GEOM_BOX,halfExtents=half,rgbaColor=color)
    b=s.call('createMultiBody',0,col,vis,pos,ori)
    if texture:decorate(b,texture)
    return b
 # Warm rear plaster and timber-framed visible sloping roof (cutaway front).
 for cx in (.03,.79,1.51):
    attic_box((cx,1.087,.80),(.34,.014,.19),(.78,.73,.60,1),texture='plaster')
    attic_box((cx,1.23,1.025),(.35,.22,.022),(.33,.22,.15,1),rotation=(-.58,0,0),texture='wood')
    for dx in (-.27,0.,.27):
       attic_box((cx+dx,1.17,.99),(.017,.20,.017),(.37,.25,.16,1),rotation=(-.58,0,0),texture='wood')
    attic_box((cx,1.074,.99),(.34,.015,.022),(.42,.30,.19,1),texture='wood')
    attic_box((cx,1.074,.68),(.34,.014,.018),(.48,.33,.20,1),texture='wood')
 # Two intersecting diagonal beams provide readable attic truss silhouettes,
 # beyond the occluding rear physical wall and inaccessible to the arm.
 for cx in (.03,.79,1.51):
    for dx,ang in ((-.17,-.67),(.17,.67)):
       attic_box((cx+dx,1.075,.795),(.205,.012,.015),(.42,.28,.17,1),rotation=(0,ang,0),texture='wood')
 # Native noninteractive back-wall wardrobe/sink detailing, outside the tool envelope.
 for xx in (1.56-.10,1.56+.10):
    attic_box((xx,.935,.310),(.009,.055,.012),(.91,.92,.91,1))
 for yy in (.879,.986):
    attic_box((1.56,yy,.310),(.10,.009,.012),(.91,.92,.91,1))
 attic_box((1.56,.982,.345),(.012,.012,.035),(.58,.63,.64,1))
 attic_box((1.56,.959,.373),(.012,.027,.011),(.65,.70,.72,1))
 for xx in (.68,.90):
    attic_box((xx+.058,.795,.24),(.011,.010,.025),(.61,.49,.30,1))
 # Native room context beyond the original world floor, not overlaid imagery.
 attic_box((.78,2.76,1.05),(3.4,.10,1.65),(.34,.39,.42,1))
 attic_box((-2.35,.85,1.05),(.10,2.0,1.65),(.37,.42,.45,1))
 attic_box((3.85,.85,1.05),(.10,2.0,1.65),(.37,.42,.45,1))

 rover.command(s,0,0.)
 for _ in range(160):s.call('stepSimulation')
 start=rover.base_pose(s)[0]
 seed_layout={'seed':SEED,'requested_pigment':REQUEST,'native_initial_prop_positions':[s.call('getBasePositionAndOrientation',e[0])[0] for e in props if e],
  'visible_surface_locations':[(zone,kind,point) for zone,kind,b,point in targets],
  'native_checkout_items':[{'name':e['name'],'button_center':e['button_xyz'],'initial_item_center':s.call('getBasePositionAndOrientation',e['object'])[0],'destination':e['target']} for e in commerce.entries]}
 hit=[];wheel_contact_steps=0;peak_v=peak_tau=peak_attach_error=0;phantom_contact=0; contact=[0,0]; opening=[0.,0.]
 rover.command(s,0.,0.)
 def capture(name,score):
    if not os.getenv('HOUSE_CAPTURE'):return
    s.bedding.sync_visual()
    from PIL import Image,ImageDraw
    eye=(.82,-1.85,1.70)
    vm=p.computeViewMatrix(eye,(.78,.35,.20),(0,0,1))
    pm=p.computeProjectionMatrixFOV(54,16/9,.04,8)
    import numpy as np
    _,_,rgba,_,_=s.call('getCameraImage',960,540,viewMatrix=vm,projectionMatrix=pm,renderer=p.ER_TINY_RENDERER,lightDirection=(-.85,-1.4,2.1),lightColor=(1.,.95,.86),lightAmbientCoeff=.45,lightDiffuseCoeff=.78,lightSpecularCoeff=.12,shadow=1)
    im=Image.fromarray(np.asarray(rgba,dtype=np.uint8).reshape(540,960,4),'RGBA').convert('RGB')
    d=ImageDraw.Draw(im);d.rectangle((4,4,350,75),fill=(24,34,38))
    d.text((15,12),'ATTIC COMMISSION | '+MODEL,fill='white')
    d.text((15,35),f'Objectives {score}/{TOTAL} | Stars {min(3,score*3//TOTAL)} | Budget {commerce.budget}',fill=(218,236,197))
    d.text((15,53),('Payout '+str(round(1000*score/TOTAL)) if name=='finish' and globals().get('submitted',False) else 'Source-derived adaptation | native physics'),fill='white')
    im.save(Path(sys.argv[1]).with_name(MODEL+'-'+name+'.jpg'),quality=90)
    if os.getenv('HOUSE_CLOSEUP'):
      bp,bq=rover.base_pose(s);eye=(bp[0]-.38,bp[1]-.78,1.05);look=(bp[0]+.12,.60,.37)
      vm=p.computeViewMatrix(eye,look,(0,0,1));pm=p.computeProjectionMatrixFOV(68,16/9,.04,8)
      _,_,rgba,_,_=s.call('getCameraImage',1280,720,viewMatrix=vm,projectionMatrix=pm,renderer=p.ER_TINY_RENDERER,lightDirection=(-.85,-1.4,2.1),lightColor=(1.,.95,.86),lightAmbientCoeff=.45,lightDiffuseCoeff=.78,lightSpecularCoeff=.12,shadow=1)
      close=Image.fromarray(np.asarray(rgba,dtype=np.uint8).reshape(720,1280,4),'RGBA').convert('RGB')
      dr=ImageDraw.Draw(close);dr.rectangle((8,8,350,47),fill=(24,34,38));dr.text((18,20),f'Objectives {score}/{TOTAL} | Stars {min(3,score*3//TOTAL)} | Budget {commerce.budget}',fill='white')
      close.save(Path(sys.argv[1]).with_name(MODEL+'-'+name+'-actor.jpg'),quality=90)
 s.workspace_history=[];s.reference_commerce_item=None
 goals=set(); covered=set(); arm_steps=0; work_zone=-1; work_yaw=0.; recovery_slow=False; prop_slow=False; prop_goals=set(); contact_traces={};roller_traces={};squeegee_traces={};prop_contact_positions={};prop_contact_links={}
 def done_count():
    return len(goals)+len(prop_goals)+len(hit)+len(commerce.purchased)+sum(commerce.furnished(e) for e in commerce.entries)
 if os.getenv('HOUSE_TRACE'):
   import gzip
   tracefile=gzip.open(os.environ['HOUSE_TRACE'],'wt',encoding='utf-8',compresslevel=3)
   def trace_frame():
      world={str(i):s.call('getBasePositionAndOrientation',i) for i in [s.chassis,robot,bumper,applicator]+[x[0] for x in props if x]+[e['object'] for e in commerce.entries]}
      joints=s.call('getJointStates',robot,tuple(range(NARM))+FINGER)
      native_contacts=s.call('getContactPoints',bodyA=applicator)
      tracefile.write(json.dumps({'tick':s.steps_native,'time_s':s.steps_native/240,'poses':world,
          'joint_position_rad_or_m':[q[0] for q in joints],'joint_velocity_rad_or_m_s':[q[1] for q in joints],
          'joint_motor_torque_or_force':[q[3] for q in joints],
          'door_joint': [s.call('getJointState',d,0)[0] for d in doors],
          'button_joint':s.call('getJointState',finish,0)[0],
          'contacts':[[c[2],c[3],c[4],c[5],c[6],c[9]] for c in native_contacts], 'soft_bedding_nodes':{q['name']:s.bedding.positions(q).tolist() for q in s.bedding.parts}, 'tool_joints':s.call('getJointStates',applicator,[0,1,2]),
          'commerce_budget':commerce.budget,'purchased':sorted(commerce.purchased),'furnished':sorted(e['name'] for e in commerce.entries if commerce.furnished(e)),'score_goals':sorted(goals),'object_goals':sorted(prop_goals),'portal_state':hit,
          'action':getattr(s,'current_action',{})},separators=(',',':'))+'\n')
   s.trace_callback=trace_frame;trace_frame()
 if os.getenv('HOUSE_VIDEO') or os.getenv('HOUSE_VIDEO_MP4'):
   from PIL import Image,ImageDraw
   import numpy as np
   folder=Path(os.environ['HOUSE_VIDEO']) if os.getenv('HOUSE_VIDEO') else None
   if folder:folder.mkdir(parents=True,exist_ok=True)
   stream=None
   if os.getenv('HOUSE_VIDEO_MP4'):
      import subprocess
      out=Path(os.environ['HOUSE_VIDEO_MP4']);out.parent.mkdir(parents=True,exist_ok=True)
      stream=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
      s.video_period=24 # 10 real simulator frames/s, played at 30fps (3x speed).
   frames=[0]
   def render(view,proj,w,h):
      _,_,rgba,_,_=s.call('getCameraImage',w,h,viewMatrix=view,projectionMatrix=proj,renderer=p.ER_TINY_RENDERER,lightDirection=(-.85,-1.4,2.1),lightColor=(1.,.95,.86),lightAmbientCoeff=.45,lightDiffuseCoeff=.78,lightSpecularCoeff=.12,shadow=1)
      return Image.fromarray(np.asarray(rgba,dtype=np.uint8).reshape(h,w,4)).convert('RGB')
   def video_frame():
      s.bedding.sync_visual()
      bp,bq=rover.base_pose(s)
      eye=(bp[0]-.38,bp[1]-.78,1.05);look=(bp[0]+.12,.60,.37)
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
      d.rectangle((8,8,610,113),fill=(24,34,38))
      d.text((20,14),'ATTIC COMMISSION | '+MODEL,fill='white')
      d.text((20,36),f'Objectives {done_count()}/{TOTAL} | Stars {min(3,done_count()*3//TOTAL)} | Budget {commerce.budget} | Score {100*done_count()/TOTAL:.1f}',fill=(218,236,197))
      d.text((20,56),f'Plan {"public control" if PLAN is not None else MODE} | seed {SEED} | Sim {s.steps_native/240:.1f}s | playback 3x',fill='white')
      d.text((20,74),f'Paint {sum(k=="paint" for _,k,_ in goals)}/3 | Stains {sum(k=="clean" for _,k,_ in goals)}/3 | Windows {sum(k=="window" for _,k,_ in goals)}/2 | Request: {REQUEST}',fill=(220,231,213))
      d.text((20,91),f'Purchase {len(commerce.purchased)}/3 | Furnish {sum(commerce.furnished(e) for e in commerce.entries)}/3 | Unpack/Waste {len(prop_goals)}/2 | Doors {len(hit)}/2',fill=(220,231,213))
      if globals().get('submitted',False):
         d.text((630,20),f'Job submitted | Payout {round(1000*done_count()/TOTAL)}',fill=(218,236,197))
      elif globals().get('submission_attempted',False):
         d.text((630,20),'Turn-in denied | One star required',fill=(245,190,145))
      if stream is not None:stream.stdin.write(im.tobytes())
      if folder:im.save(folder/f'{frames[0]:05d}.jpg',quality=80)
      frames[0]+=1
   s.video_callback=video_frame;video_frame()
 def workspace_switch(far,home=False):
    # KUKA's longer elbow envelope requires a different physical standoff
    # for horizontal tools. This is low-level hardware workspace control.
    if MODEL!='iiwa' or work_zone not in (0,1,2):return
    target_y=s.dock_home_y if home or (not far and work_zone==0) else -.36 if far else -.16
    if abs(target_y-s.workspace_target_y)<.015:return
    before=rover.base_pose(s)[0];tick0=s.steps_native
    s.current_action={'tool':'native_workspace_standoff','far':far}
    for jj in (0,2):s.call('setJointMotorControl2',applicator,jj,p.POSITION_CONTROL,targetPosition=0.,force=10,maxVelocity=.08)
    for jj,a in enumerate(rest):s.call('setJointMotorControl2',robot,jj,p.POSITION_CONTROL,targetPosition=a,force=min(TORQUE[jj],65. if jj<4 else 22.),maxVelocity=.40)
    for _ in range(1000):s.call('stepSimulation')
    s.call('removeConstraint',s.active_dock)
    turn_base(math.pi/2)
    s.current_action={'tool':'native_workspace_standoff','target_y_m':target_y,'far':far}
    for _ in range(3600):
      bp,bq=rover.base_pose(s);dy=target_y-bp[1];yaw=p.getEulerFromQuaternion(bq)[2]
      if abs(dy)<.012:break
      err=math.atan2(math.sin(math.pi/2-yaw),math.cos(math.pi/2-yaw))
      rover.command(s,max(-.060,min(.060,1.2*dy)),max(-.25,min(.25,2.5*err)))
      s.call('stepSimulation')
    rover.command(s,0.,0.)
    for _ in range(150):s.call('stepSimulation')
    turn_base(work_yaw)
    pose,quat=s.call('getBasePositionAndOrientation',s.chassis)
    s.active_dock=s.call('createConstraint',s.chassis,-1,-1,-1,p.JOINT_FIXED,(0,0,0),(0,0,0),pose,childFrameOrientation=quat)
    s.call('changeConstraint',s.active_dock,maxForce=350.,erp=.5)
    s.tool_far=far;s.workspace_target_y=target_y
    s.workspace_history.append({'zone':work_zone,'far':far,'requested_y':target_y,'before':before,'after':rover.base_pose(s)[0],'native_ticks':s.steps_native-tick0})
    print('native_tool_workspace',MODEL,work_zone,far,rover.base_pose(s)[0],flush=True)
 def multibranch_ik(pt,orn,down_yaw=False):
    # Compute feasible IK branches on the separate exact kinematic model only.
    bp,bq=s.call('getBasePositionAndOrientation',robot)
    p.resetBasePositionAndOrientation(ik_robot,bp,bq,physicsClientId=ik_client)
    low=[p.getJointInfo(ik_robot,j,physicsClientId=ik_client)[8] for j in range(NARM)]
    high=[p.getJointInfo(ik_robot,j,physicsClientId=ik_client)[9] for j in range(NARM)]
    current=[v[0] for v in s.call('getJointStates',robot,list(range(NARM)))]
    for jj,a in enumerate(current):p.resetJointState(ik_robot,jj,a,physicsClientId=ik_client)
    virtual_x,virtual_q=p.getLinkState(ik_robot,EE,computeForwardKinematics=True,physicsClientId=ik_client)[4:6]
    actual_x,actual_q=s.call('getLinkState',robot,EE,computeForwardKinematics=True)[4:6]
    # Align the separate exact kinematic base using the measured live flange.
    # This corrects differing inertial/root frame conventions only.
    tx,tq=p.multiplyTransforms(actual_x,actual_q,*p.invertTransform(virtual_x,virtual_q))
    cb,cq=p.multiplyTransforms(tx,tq,bp,bq)
    p.resetBasePositionAndOrientation(ik_robot,cb,cq,physicsClientId=ik_client)
    seeds=[current,list(rest)]
    if MODEL=='xarm6':seeds.append([1.44,-.86,-.43,2.68,.31,-1.13])
    else:seeds.extend([[.5,.5,0,-1.7,0,-.6,0],[-.5,.3,.7,-1.8,0,1.,0],[0,.4,-.8,-1.8,.3,-.9,.5]])
    best=None
    orns=[orn] if not down_yaw else [p.getQuaternionFromEuler((math.pi,0,yy)) for yy in (0.,math.pi,math.pi/2,-math.pi/2)]
    for target_orn in orns:
     for seed in seeds:
       for j,a in enumerate(seed):p.resetJointState(ik_robot,j,max(low[j],min(high[j],a)),physicsClientId=ik_client)
       cand=p.calculateInverseKinematics(ik_robot,EE,pt,target_orn,maxNumIterations=220,residualThreshold=1e-6,lowerLimits=low,upperLimits=high,jointRanges=[b-a for a,b in zip(low,high)],restPoses=seed,physicsClientId=ik_client)
       if any(not low[j]-.001<=cand[j]<=high[j]+.001 for j in range(NARM)):continue
       for j,a in enumerate(cand[:NARM]):p.resetJointState(ik_robot,j,a,physicsClientId=ik_client)
       x,o=p.getLinkState(ik_robot,EE,computeForwardKinematics=True,physicsClientId=ik_client)[4:6]
       dot=min(1.,abs(sum(a*b for a,b in zip(o,target_orn))))
       err=math.dist(pt,x)+.08*(2*math.acos(dot))+.0008*sum(abs(a-b) for a,b in zip(cand,current))
       if best is None or err<best[0]:best=(err,cand,target_orn)
    if best is None:raise ValueError('no feasible native robot IK branch')
    return best[1],best[2]
 def arm_move(pt,steps=180,watch=None,wall=False,rolling=False):
    global arm_steps
    workspace_switch(wall)
    if recovery_slow:steps*=2
    if MODEL=='xarm6' and wall:steps=max(steps,360)
    if prop_slow:steps*=3 if MODEL=='iiwa' or PLAN is not None else 2
    if wall and not rolling:steps=int(steps*1.4)
    s.current_action={'tool':'move','tcp_m':pt,'hold_ticks':steps,'orientation':'wall' if wall else 'pad'}
    s.call('setJointMotorControl2',applicator,0,p.POSITION_CONTROL,targetPosition=.034 if rolling else 0.,force=10,maxVelocity=.08,positionGain=.35)
    s.call('setJointMotorControl2',applicator,2,p.POSITION_CONTROL,targetPosition=.070 if wall and not rolling else 0.,force=10,maxVelocity=.08,positionGain=.35)
    orn=p.getQuaternionFromEuler((-math.pi/2 if wall else math.pi,0,0. if wall else work_yaw))
    if MODEL=='xarm6' and wall:
      q,orn=multibranch_ik(pt,orn)
      current=[x[0] for x in s.call('getJointStates',robot,list(range(NARM)))]
      steps=max(steps,int(max(abs(a-b) for a,b in zip(q,current))/.30*240)+120)
    elif MODEL=='iiwa' and work_zone in (1,2):
      q,orn=multibranch_ik(pt,orn,down_yaw=not wall)
      current=[x[0] for x in s.call('getJointStates',robot,list(range(NARM)))]
      steps=max(steps,int(max(abs(a-b) for a,b in zip(q,current))/.16*240)+100)
    elif MODEL=='iiwa' and wall:
      lower=[s.call('getJointInfo',robot,j)[8] for j in range(NARM)];upper=[s.call('getJointInfo',robot,j)[9] for j in range(NARM)]
      rp=[a[0] for a in s.call('getJointStates',robot,list(range(NARM)))]
      q=s.call('calculateInverseKinematics',robot,EE,pt,orn,maxNumIterations=250,residualThreshold=1e-6,lowerLimits=lower,upperLimits=upper,jointRanges=[b-a for a,b in zip(lower,upper)],restPoses=rp)
    else:q=s.call('calculateInverseKinematics',robot,EE,pt,orn,maxNumIterations=100,residualThreshold=1e-5)
    for j,v in enumerate(q[:NARM]):
      s.call('setJointMotorControl2',robot,j,p.POSITION_CONTROL,targetPosition=v,force=min(TORQUE[j],(65. if j<4 else 22.) if MODEL=='iiwa' else ((35. if j<2 else 24. if j<5 else 12.) if MODEL=='xarm6' and wall else (20. if j<4 else 8.))),maxVelocity=(.18 if MODEL=='iiwa' else (.20 if PLAN is not None else .35)) if prop_slow else (.28 if wall and not rolling else (.25 if recovery_slow else .40)))
    for i in range(steps):
      s.call('stepSimulation');arm_steps+=1
      if work_zone==1:
        commerce.observe(applicator)
        # Reference uses the same actual contact/position feedback available to
        # a physical controller to stop pushing once the supported bay is reached.
        if PLAN is None and s.reference_commerce_item is not None:
          e=s.reference_commerce_item;op=s.call('getBasePositionAndOrientation',e['object'])[0]
          if s.call('getContactPoints',bodyA=e['object'],bodyB=e['pad']) and op[1]-e['start'][1]>.045 and abs(op[0]-e['target'][0])<.036:
            for jj,state in enumerate(s.call('getJointStates',robot,list(range(NARM)))):
              s.call('setJointMotorControl2',robot,jj,p.POSITION_CONTROL,targetPosition=state[0],force=min(TORQUE[jj],(65. if jj<4 else 22.) if MODEL=='iiwa' else (20. if jj<4 else 8.)),maxVelocity=.20)
            for _ in range(70):s.call('stepSimulation');arm_steps+=1
            break
      elif work_zone in (0,2):
        obj,_,_,_=props[work_zone]
        rows=[(actor,c) for actor in (robot,applicator) for c in s.call('getContactPoints',bodyA=actor,bodyB=obj) if c[9]>.04]
        if rows:
          prop_contact_positions.setdefault(work_zone,[]).append(s.call('getBasePositionAndOrientation',obj)[0])
          prop_contact_links.setdefault(work_zone,set()).update((actor,c[3]) for actor,c in rows)
      if watch is not None:
        cs=s.call('getContactPoints',bodyA=applicator,bodyB=watch)
        if any(c[9]>.04 for c in cs):
          contact_traces.setdefault(watch,[]).append(s.call('getBasePositionAndOrientation',applicator)[0])
          if any(c[9]>.04 and c[3]==1 for c in cs):
            roller_traces.setdefault(watch,[]).append((s.call('getLinkState',applicator,1)[0],s.call('getJointState',applicator,1)[0]))
          if any(c[9]>.04 and c[3]==2 for c in cs):squeegee_traces.setdefault(watch,[]).append(s.call('getLinkState',applicator,2)[0])
      if PLAN is not None:
        watched={q[2] for q in targets}|{q[0] for q in props if q}
        actual=s.call('getBasePositionAndOrientation',applicator)[0]
        for c in s.call('getContactPoints',bodyA=applicator):
          if c[2] in watched and c[9]>.04:
            contact_traces.setdefault(c[2],[]).append(actual)
            if c[3]==1:roller_traces.setdefault(c[2],[]).append((s.call('getLinkState',applicator,1)[0],s.call('getJointState',applicator,1)[0]))
            if c[3]==2:squeegee_traces.setdefault(c[2],[]).append(s.call('getLinkState',applicator,2)[0])
    if MODEL=='xarm6' and wall and os.getenv('HOUSE_DEBUG_IK'):
      actual=s.call('getLinkState',robot,EE,computeForwardKinematics=True)[4]
      state=[v[0] for v in s.call('getJointStates',robot,list(range(NARM)))]
      print('physical_ik_tracking',tuple(round(v,4) for v in pt),tuple(round(v,4) for v in actual),round(max(abs(a-b) for a,b in zip(q,state)),4),flush=True)
 def servo_tip(pt,tool='pad',watch=None):
    # Generic closed-loop physical end-effector controller. No goal IDs,
    # scoring info or route are available; all corrections are native pose
    # feedback toward the player's requested world point.
    link=1 if tool=='wall' else 2 if tool=='window' else -1
    wall=tool in ('wall','window');rolling=tool=='wall'
    offset=.066 if tool=='window' else .027 if tool=='wall' else .025
    nominal=[pt[0],pt[1]-offset if wall else pt[1],pt[2] if wall else pt[2]+offset]
    for k in range(6):
      arm_move(tuple(nominal),240,watch=watch,wall=wall,rolling=rolling)
      actual=s.call('getLinkState',applicator,link)[0] if link>=0 else s.call('getBasePositionAndOrientation',applicator)[0]
      err=[a-b for a,b in zip(pt,actual)]
      if math.sqrt(sum(e*e for e in err))<.006:break
      for jj,e in enumerate(err):nominal[jj]+=max(-.034,min(.034,.65*e))
      nominal[0]=max(stations[work_zone][0]-.24,min(stations[work_zone][0]+.24,nominal[0]))
      nominal[1]=max(.10,min(.70,nominal[1]));nominal[2]=max(.26,min(.74,nominal[2]))
    return actual
 def prop_pass(zone):
    obj,ox,oy,pad=props[zone];pos=s.call('getBasePositionAndOrientation',obj)[0];vel=s.call('getBaseVelocity',obj)[0]
    trace=prop_contact_positions.get(zone,[])
    motion=max((math.dist(a,b) for a,b in zip(trace,trace[1:])),default=0.) if trace else 0.
    # Spatial span while actual robot/tool contacts, not a sampled reward.
    span=math.dist(tuple(min(q[j] for q in trace) for j in range(3)),tuple(max(q[j] for q in trace) for j in range(3))) if trace else 0.
    return len(trace)>=3 and span>.015 and pos[0]-ox>.025 and abs(pos[1]-oy)<.075 and pos[2]>.37 and s.call('getContactPoints',bodyA=obj,bodyB=pad) and math.sqrt(sum(e*e for e in vel))<.02
 def move_prop(zone):
    global prop_slow,recovery_slow
    obj,ox,oy,pad=props[zone];target=s.call('getBasePositionAndOrientation',pad)[0]
    prop_slow=MODEL!='panda';recovery_slow=MODEL=='panda'
    if MODEL!='panda':
      pos=s.call('getBasePositionAndOrientation',obj)[0]
      if pos[2]>.35 and not prop_pass(zone):
        # Model-specific low-level reference path follows actual native contact;
        # slower approach and small physical increments established on these arms.
        ax,ay=pos[0]-.050,pos[1]
        arm_move((ax,.32,.69),260);arm_move((ax,ay,.67),260)
        arm_move((ax,ay,.52),200);arm_move((ax,ay,.460),160)
        zz=.436 if zone==0 else .441
        for i in range(60):
          xx=ax+i*(.003 if MODEL=='iiwa' else .004)
          arm_move((xx,ay,zz),80,watch=obj)
          op=s.call('getBasePositionAndOrientation',obj)[0]
          if op[2]<.35:break
          if s.call('getContactPoints',bodyA=obj,bodyB=pad) and op[0]-ox>.025 and abs(op[1]-oy)<.035:break
        arm_move((xx,ay,.65),240)
        for _ in range(150):s.call('stepSimulation')
    for attempt in range(8 if MODEL!='panda' else 5):
      pos=s.call('getBasePositionAndOrientation',obj)[0]
      if prop_pass(zone) or pos[2]<.35:break
      dx,dy=target[0]-pos[0],target[1]-pos[1];dist=math.hypot(dx,dy)
      if dist<.008:break
      ux,uy=dx/dist,dy/dist
      # Real native pad pushing from the opposite side, controlled against measured body pose.
      start=(pos[0]-.052*ux,pos[1]-.052*uy)
      step=min(.022 if MODEL=='iiwa' else .035 if MODEL=='xarm6' else .075,dist)
      end=(pos[0]+step*ux,pos[1]+step*uy)
      arm_move((start[0],.32,.69),260)
      arm_move((start[0],start[1],.67),260)
      servo_tip((start[0],start[1],pos[2]+.014),'pad',watch=obj)
      servo_tip((end[0],end[1],pos[2]+.014),'pad',watch=obj)
      arm_move((end[0],end[1],.67),260)
      for _ in range(140):s.call('stepSimulation')
    recovery_slow=False;prop_slow=False
    if prop_pass(zone):prop_goals.add(zone)
    print('native source prop',zone,prop_pass(zone),s.call('getBasePositionAndOrientation',obj)[0],len(prop_contact_positions.get(zone,[])),flush=True)
 def player_move(cmd):
    q=cmd.get('tcp_m',cmd.get('tip_m'));tool=cmd.get('tool','pad')
    if abs(q[0]-stations[work_zone][0])>.25:raise ValueError('outside dock workspace')
    if 'tip_m' in cmd:servo_tip(q,tool)
    else:arm_move(q,180,wall=tool in ('wall','window'),rolling=tool=='wall')
 def cell_pass(kind,b):
    trace=contact_traces.get(b,[])
    if kind=='paint':
      rr=roller_traces.get(b,[])
      return len(rr)>=8 and max(q[0][0] for q in rr)-min(q[0][0] for q in rr)>.010 and max(q[1] for q in rr)-min(q[1] for q in rr)>.12
    if kind=='window':trace=squeegee_traces.get(b,[])
    return len(trace)>=8 and max(q[0] for q in trace)-min(q[0] for q in trace)>.008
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
    global work_zone,work_yaw,recovery_slow,prop_slow
    work_zone=zone
    work_yaw=(math.pi/2 if MODEL=='iiwa' else 0.) if PLAN is None else PLAN.get('dock_yaw_rad',[0.,0.,0.])[zone]
    if abs(work_yaw)>.001:turn_base(work_yaw)
    pose,quat=s.call('getBasePositionAndOrientation',s.chassis)
    # Physical dock holds base at actual arrived pose, not a reset or teleport.
    dock=s.call('createConstraint',s.chassis,-1,-1,-1,p.JOINT_FIXED,(0,0,0),(0,0,0),pose,childFrameOrientation=quat)
    s.call('changeConstraint',dock,maxForce=350.,erp=.5)
    s.active_dock=dock;s.dock_home_y=rover.base_pose(s)[0][1];s.workspace_target_y=s.dock_home_y;s.tool_far=False
    rover.command(s,0.,0.)
    for _ in range(100):s.call('stepSimulation')
    if zone==1:
      prop_slow=MODEL!='panda'
      if PLAN is not None:
        for cmd in PLAN['zones'][zone]:
          player_move(cmd)
      else:
        for e in commerce.entries:
          x,y,z=e['button_xyz'];arm_move((x,y,z+.12),200)
          for dz in (.045,.035,.025,.018,.012):
            arm_move((x,y,z+dz),180)
            if e['name'] in commerce.purchased:break
          if e['name'] not in commerce.purchased:
            for attempt in range(3):
              arm_move((x,y,z+.15),220)
              arm_move((x,y,z+.05),180)
              pos=s.call('getBasePositionAndOrientation',applicator)[0]
              tx=x+(x-pos[0]);ty=y+(y-pos[1]);tz=z+.04
              arm_move((tx,ty,tz),220)
              arm_move((tx,ty,tz-.014),220)
              if e['name'] in commerce.purchased:break
          if e['name'] not in commerce.purchased:
            for dz in (.015,.009,.004):
              servo_tip((x,y,z+dz),'pad')
              if e['name'] in commerce.purchased:break
          arm_move((x,y,z+.13),180)
        for e in commerce.entries:
          if e['name'] not in commerce.purchased:continue
          ox,oy,oz=e['start'];tx,ty,tz=e['target']
          arm_move((ox,oy-.055,.57),240);arm_move((ox,oy-.055,oz+.025),220)
          s.reference_commerce_item=e
          for k in range(48 if MODEL!='panda' else 34):
            arm_move((ox,oy-.055+k*(.004 if MODEL!='panda' else .006),oz+.025),85 if MODEL!='panda' else 115)
            p0=s.call('getBasePositionAndOrientation',e['object'])[0]
            if s.call('getContactPoints',bodyA=e['object'],bodyB=e['pad']) and p0[1]-oy>.045:break
          s.reference_commerce_item=None
          arm_move((tx,ty,.58),240)
          for _ in range(150):s.call('stepSimulation')
          for attempt in range(3):
            if commerce.furnished(e):break
            op=s.call('getBasePositionAndOrientation',e['object'])[0]
            if op[2]<.35:break
            dx,dy=tx-op[0],ty-op[1];dist=math.hypot(dx,dy)
            if dist<.006:break
            ux,uy=dx/dist,dy/dist
            ax,ay=op[0]-.05*ux,op[1]-.05*uy
            bx,by=op[0]+min(.055,dist)*ux,op[1]+min(.055,dist)*uy
            arm_move((ax,ay,.58),240)
            arm_move((ax,ay,op[2]+.025),210)
            s.reference_commerce_item=e
            arm_move((bx,by,op[2]+.025),260)
            s.reference_commerce_item=None
            arm_move((bx,by,.60),240)
            for _ in range(120):s.call('stepSimulation')
      prop_slow=False
      for j,a in enumerate(rest):s.call('setJointMotorControl2',robot,j,p.POSITION_CONTROL,targetPosition=a,force=min(TORQUE[j],87. if j<4 else 12.),maxVelocity=.40)
      for _ in range(1200):s.call('stepSimulation')
      workspace_switch(False,home=True)
      s.call('removeConstraint',s.active_dock)
      if abs(work_yaw)>.001:turn_base(0.)
      print('source commerce',commerce.report(),flush=True)
      return
    if PLAN is not None:
      prop_slow=MODEL=='xarm6'
      for cmd in PLAN['zones'][zone]:
        player_move(cmd)
      for k,kind,b,target in targets:
        if k!=zone:continue
        trace=contact_traces.get(b,[])
        if cell_pass(kind,b):
          covered.add((zone,kind,b))
          if kind!='paint' or PIGMENT==REQUEST or RULE_OFF:goals.add((zone,kind,b))
          s.call('changeVisualShape',b,-1,rgbaColor=PAINTS[PIGMENT] if kind=='paint' else (.88,.85,.76,1))
      obj,ox,oy,pad=props[zone]
      op=s.call('getBasePositionAndOrientation',obj)[0]
      if prop_pass(zone):prop_goals.add(zone)
    else:
      move_prop(zone)
      # Force-limited end-effector touches actual physical panel. A pad cell is credited only upon real positive contact.
      for k,kind,b,target in (targets+list(reversed(targets))):
        if k!=zone or (zone,kind,b) in covered:continue
        x,y,z=target
        if kind in ('paint','window'):
          if kind=='window':arm_move((x-.016,.35,.66),300,wall=MODEL=='iiwa')
          arm_move((x-.016,y-.10,z+.025),300,wall=True,rolling=kind=='paint')
          for dy in ((.100,.090,.085,.080,.075,.070,.065,.060) if kind=='window' else (.080,.070,.060,.052,.045,.040,.035,.030,.025)):
            arm_move((x-(.024 if kind=='window' else .016),y-dy,z),180,watch=b,wall=True,rolling=kind=='paint')
            arm_move((x+(.028 if kind=='window' else .023),y-dy,z),250,watch=b,wall=True,rolling=kind=='paint')
            if kind=='window' and not cell_pass(kind,b):
              arm_move((x-.024,y-dy,z),280,watch=b,wall=True)
            if MODEL!='panda' or kind=='window':print('source surface',kind,b,dy,'tool',s.call('getLinkState',applicator,1 if kind=='paint' else 2)[0],'n',len(roller_traces.get(b,[])) if kind=='paint' else len(squeegee_traces.get(b,[])),flush=True)
            if cell_pass(kind,b):
              covered.add((zone,kind,b))
              if kind!='paint' or PIGMENT==REQUEST or RULE_OFF:goals.add((zone,kind,b))
              s.call('changeVisualShape',b,-1,rgbaColor=PAINTS[PIGMENT] if kind=='paint' else (.70,.83,.87,1));break
          if not cell_pass(kind,b):
            for uu in (-.016,.016,-.016,.018):
              servo_tip((x+uu,y-.003,z),'wall' if kind=='paint' else 'window',watch=b)
              if cell_pass(kind,b):
                covered.add((zone,kind,b))
                if kind!='paint' or PIGMENT==REQUEST or RULE_OFF:goals.add((zone,kind,b))
                s.call('changeVisualShape',b,-1,rgbaColor=PAINTS[PIGMENT] if kind=='paint' else (.70,.83,.87,1));break
          arm_move((x,y-.10,z+.025),300,wall=True,rolling=kind=='paint')
          if kind=='window':arm_move((x,.35,.66),300,wall=MODEL=='iiwa')
          continue
        arm_move((x-.010,y,z+.12))
        for zz in (z+.035,z+.018,z+.002,z-.012):
          arm_move((x-.010,y,zz),100,watch=b)
          arm_move((x+.010,y,zz),150,watch=b)
          trace=contact_traces.get(b,[])
          if cell_pass(kind,b):
            covered.add((zone,kind,b))
            if kind!='paint' or PIGMENT==REQUEST or RULE_OFF:goals.add((zone,kind,b))
            s.call('changeVisualShape',b,-1,rgbaColor=PAINTS[PIGMENT] if kind=='paint' else (.88,.85,.76,1));break
        if not cell_pass(kind,b):
          for uu in (-.013,.013,-.013):
            servo_tip((x+uu,y,z+.006),'pad',watch=b)
            if cell_pass(kind,b):
              covered.add((zone,kind,b));goals.add((zone,kind,b))
              s.call('changeVisualShape',b,-1,rgbaColor=(.88,.85,.76,1));break
        arm_move((x,y,z+.12))
      if not prop_pass(zone):move_prop(zone)
    if prop_pass(zone):prop_goals.add(zone)
    else:prop_goals.discard(zone)
    recovery_slow=False;prop_slow=False
    for j,a in enumerate(rest):s.call('setJointMotorControl2',robot,j,p.POSITION_CONTROL,targetPosition=a,force=min(TORQUE[j],87. if j<4 else 12.),maxVelocity=.65)
    for _ in range(1200):s.call('stepSimulation')
    workspace_switch(False,home=True)
    s.call('removeConstraint',s.active_dock)
    if abs(work_yaw)>.001:turn_base(0.)
    print('service',zone,'completed',len(goals),flush=True)
 capture("start",0)
 service(0)
 capture("bedroom",done_count())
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
      capture("dressing",done_count())
   if travel_index==1 and xy[0]>(1.49 if PLAN is None else PLAN['travel'][1]['target_x_m']):reached_final=True;break
 rover.command(s,0.,0.)
 for _ in range(160):s.call('stepSimulation')
 service(2) if reached_final and abs(xy[0]-1.49)<.065 else None
 # Arrive at the physical finish station after all three work bays. No direct score mutation.
 submitted=False;submission_attempted=False;submission_eligible=False;submit_contact_ticks=0;max_button_displacement=0.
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
    if submit_contact_ticks>=10:
      # Original source job can be turned in only after attaining one star.
      # Preserve the actual hardware press even if the job is not yet eligible.
      submission_attempted=True
      submission_eligible=min(3,done_count()*3//TOTAL)>=1
      submitted=submission_eligible
      break
 rover.command(s,0.,0.)
 for _ in range(240):s.call("stepSimulation")
 for zone,entry in enumerate(props):
    if entry is None:continue
    obj,ox,oy,pad=entry
    pos=s.call('getBasePositionAndOrientation',obj)[0]
    vv=s.call('getBaseVelocity',obj)[0]
    if prop_pass(zone):prop_goals.add(zone)
    else:prop_goals.discard(zone)
 capture("finish",done_count())
 if hasattr(s,"video_callback"):
    s.video_callback()
    if stream is not None:stream.stdin.close();assert stream.wait()==0
    del s.video_callback
 rover.command(s,0.,0.)
 for _ in range(100):s.call('stepSimulation')
 end=rover.base_pose(s)[0]
 if hasattr(s,"trace_callback"):
   s.current_action={"tool":"terminal","submitted":submitted,"submission_attempted":submission_attempted,"submission_eligible":submission_eligible};s.trace_callback();tracefile.close();del s.trace_callback
 payout=round(1000*done_count()/TOTAL) if submitted else 0
 cell_audit=[]
 for zone,kind,b,pt in targets:
    rr=roller_traces.get(b,[]);ss=squeegee_traces.get(b,[]);cc=contact_traces.get(b,[])
    cell_audit.append(dict(zone=zone,kind=kind,body=b,positive_contact_ticks=len(cc),native_contact_x_m=max(q[0] for q in cc)-min(q[0] for q in cc) if cc else 0,
       roller_contact_ticks=len(rr),roller_rotation_span_rad=max(q[1] for q in rr)-min(q[1] for q in rr) if rr else 0,
       squeegee_contact_ticks=len(ss),squeegee_x_span_m=max(q[0] for q in ss)-min(q[0] for q in ss) if ss else 0,
       credited=(zone,kind,b) in goals))
 detail=dict(actual_seed_layout=seed_layout,native_workspace_history=s.workspace_history,prop_contact_native={str(k):{'ticks':len(v),'span_m':math.dist(tuple(min(q[j] for q in v) for j in range(3)),tuple(max(q[j] for q in v) for j in range(3))),'actor_links':sorted(prop_contact_links.get(k,set()))} for k,v in prop_contact_positions.items()},soft_bedding_audit=s.bedding.audit(),native_fixed_finger_flange_bracket=True,native_global_arm_speed_cap=min(RATE[:NARM]),articulated_tool_native_stroke_min=s.tool_pos_min,articulated_tool_native_stroke_max=s.tool_pos_max,articulated_tool_native_joint_stops=(.034,None,.070),articulated_tool_native_stop_force_N=40.,articulated_tool_command_speed_caps=(.08,40.,.08),articulated_tool_rate_peak=s.tool_rate_peak,articulated_tool_motor_force_peak=s.tool_force_peak,adapted_game_payout=payout,earned_stars=min(3,done_count()*3//TOTAL),cell_audit=cell_audit,commerce=commerce.report(),source_objectives_total=TOTAL,actual_roller_contacts={str(k):len(v) for k,v in roller_traces.items()},actual_squeegee_contacts={str(k):len(v) for k,v in squeegee_traces.items()},all_wheel_rate_peak=s.wheel_peak, all_wheel_motor_torque_peak=s.wheel_force_peak, all_base_linear_speed_peak=s.base_linear_peak, all_base_yaw_rate_peak=s.base_yaw_peak, robot=MODEL, seed=SEED, mode=MODE, requested_pigment=REQUEST, applied_pigment=PIGMENT, physical_covered_cells=sorted(covered), rule_off=RULE_OFF, native_joint_rate_limits=RATE, native_joint_rate_peaks=s.rate_peak,native_joint_rate_excess=s.rate_excess,native_motor_torque_peaks=s.motor_peak,native_steps=s.steps_native, trial='source-derived Room for my grandson: wall rolling, stains, windows, purchase and furnishing, source category counts adapted', score=100*done_count()/TOTAL, submitted=submitted,submission_attempted=submission_attempted,submission_eligible=submission_eligible,button_contact_ticks=submit_contact_ticks,max_button_displacement=max_button_displacement, completed=(submitted and done_count()==TOTAL), credited_cells=sorted(goals), contact_score=100*len(goals)/len(targets), prop_goals=sorted(prop_goals), prop_positions=[s.call('getBasePositionAndOrientation',o)[0] for o,x,y,b in (entry for entry in props if entry)], contact_trace_counts={str(k):len(v) for k,v in contact_traces.items()}, arm_steps=arm_steps,start=start,end=end,
       door_bumper_contact_ticks=contact, peak_hinge_rotation_rad=opening, portal_crossings=hit,wheel_contact_steps=wheel_contact_steps,base_max_speed_m_s=peak_v,
       imposed_wheel_force_limit_nm=rover.TORQUE,actual_peak_wheel_torque_nm=peak_tau,
       wall_contact_ticks=phantom_contact,max_bolted_arm_position_deviation_m=peak_attach_error)
 print(json.dumps(detail,indent=2))
 Path(sys.argv[1]).write_text(json.dumps(detail,indent=2)+'\n')
 if PLAN is None:assert min(contact)>0 and min(opening)>.7
 if PLAN is None:assert len(hit)==2 and wheel_contact_steps>700 and phantom_contact==0
 assert peak_tau<=rover.TORQUE+1e-6 and peak_v<rover.MAX_V and peak_attach_error<.015
finally:
 if 'ik_client' in globals() and ik_client is not None:p.disconnect(physicsClientId=ik_client)
 s.call('disconnect')
