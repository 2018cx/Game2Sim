"""Original utility-room geometry and dynamic object/hand contacts."""
import base64,gzip,io,json,math
from pathlib import Path
import pybullet as p
import pybullet_data
from env.layout import *
from env.rules import Game
from env.detect import Dwell,Stroke
HZ=240;DT=1/HZ
OPEN=.04;CLOSED=.0
HAND_MAX_MPS=.050
PANDA_FLAGS=p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION|p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT
ARM=range(7);FINGERS=(9,10);EE=11
REST=(0.,-.4,0.,-2.25,0.,1.95,.785)
BASE=(0.,-.40,0.)
ORIENT=p.getQuaternionFromEuler((math.pi,0,math.pi/2))
SAGE=(.37,.58,.43,1);OCHRE=(.82,.60,.29,1);CLOTH=(.28,.65,.77,1);WALL=(.83,.80,.72,1);FLOOR=(.48,.41,.35,1);DARK=(.15,.20,.22,1)
PALETTE={"sage":SAGE,"ochre":OCHRE,"cloth":CLOTH}
# TinyRenderer directional approximation of the visible overhead utility fixture.
LIGHT={"lightDirection":(-1,-1.5,3),"lightAmbientCoeff":.43,"lightDiffuseCoeff":.77,"lightSpecularCoeff":.14}
class Room:
    def __init__(self,seed,rules_off=(),recording=None,frame_sink=None):
        self.id=p.connect(p.DIRECT);self.seed=seed;self.layout=layout(seed)
        self.game=Game(self.layout["request"],rules_off);self.steps=0;self.action={"tool":"reset"}
        self.record=gzip.open(recording,"wt",encoding="utf-8") if recording else None
        self.sink=frame_sink;self.last_event=0;self.stable=Dwell(8);self.press=Dwell(8);self.stroke=Stroke()
        self.parts={};self.patches={};self.pad_cells={};self.stain_marks={};self.trash={};self.tools={};self.furniture={};self.context={}
        self.world()
        for _ in range(40):self.call("stepSimulation")
        self.start={"seed":seed,"layout":self.layout,"poses":{tag:[round(x,4) for x in self.pos(b)] for b,tag in self.parts.items()}}
        self.frame()
    def call(self,n,*a,**k):return getattr(p,n)(*a,physicsClientId=self.id,**k)
    def close(self):
        if self.record:self.record.close()
        self.call("disconnect")
    def geom(self,half,rgba,offset=(0,0,0)):
        return self.call("createCollisionShape",p.GEOM_BOX,halfExtents=half,collisionFramePosition=offset),self.call("createVisualShape",p.GEOM_BOX,halfExtents=half,rgbaColor=rgba,visualFramePosition=offset)
    def solid(self,xyz,half,color,mass=0,collide=True):
        c,v=self.geom(half,color)
        return self.call("createMultiBody",mass,c if collide else -1,v,xyz)
    def pos(self,b):return self.call("getBasePositionAndOrientation",b)[0]
    def joints(self):return [s[0] for s in self.call("getJointStates",self.hand,list(ARM)+list(FINGERS))]
    def tcp(self):return self.call("getLinkState",self.hand,EE,computeForwardKinematics=True)[4]
    def ik(self,q):
        return self.call("calculateInverseKinematics",self.hand,EE,q,ORIENT,lowerLimits=self.lower,upperLimits=self.upper,jointRanges=self.ranges,restPoses=self.joints(),maxNumIterations=100,residualThreshold=3e-5)[:7]
    def arm(self,q):
        target=self.ik(q)
        for j,v in enumerate(target):self.call("setJointMotorControl2",self.hand,j,p.POSITION_CONTROL,targetPosition=v,force=87 if j<4 else 12,maxVelocity=2.1,positionGain=.40,velocityGain=1)
    def jaws(self,q):
        for j in FINGERS:self.call("setJointMotorControl2",self.hand,j,p.POSITION_CONTROL,targetPosition=q,force=20,maxVelocity=HAND_MAX_MPS,positionGain=.35,velocityGain=1)
    def store(self,tag,xyz,half,color,mass=.06):
        b=self.solid(xyz,half,color,mass)
        self.call("changeDynamics",b,-1,lateralFriction=1.5,spinningFriction=.03,restitution=0,contactStiffness=8000,contactDamping=80)
        tex=self.call("loadTexture",str(Path(__file__).resolve().parent/"materials"/(tag+".png")))
        self.call("changeVisualShape",b,-1,rgbaColor=(1,1,1,1),textureUniqueId=tex)
        self.parts[b]=tag;return b
    def world(self):
        self.call("setGravity",0,0,-9.81);self.call("setTimeStep",DT);self.call("setPhysicsEngineParameter",numSolverIterations=65,deterministicOverlappingPairs=1)
        self.floor=self.solid((0,0,-.025),(.75,.49,.025),FLOOR)
        mt=Path(__file__).resolve().parent/"materials"
        tile=self.call("loadTexture",str(mt/"tile.png"));plaster=self.call("loadTexture",str(mt/"plaster.png"))
        self.call("changeVisualShape",self.floor,-1,rgbaColor=(1,1,1,1),textureUniqueId=tile)
        # Plaster back wall (front face y=.275), baseboard, two side walls and timber ceiling beam.
        back=self.solid((0,.307,.285),(.62,.032,.285),WALL)
        self.call("changeVisualShape",back,-1,rgbaColor=(1,1,1,1),textureUniqueId=plaster)
        self.solid((0,.267,.025),(.62,.009,.025),(.68,.65,.57,1))
        self.solid((-.635,.02,.29),(.015,.42,.29),(.74,.77,.74,1))
        self.solid((.635,.02,.29),(.015,.42,.29),(.74,.77,.74,1))
        self.solid((0,.375,.58),(.62,.03,.035),(.37,.30,.24,1),collide=False)
        # Upper plaster and rectangular door frame around the utility alcove.
        for x in (-.60,.60):
            self.solid((x,.262,.34),(.014,.015,.33),(.90,.89,.84,1),collide=False)
        self.solid((0,.255,.565),(.60,.016,.025),(.87,.85,.79,1),collide=False)
        self.solid((0,-.485,-.047),(.75,.017,.023),(.25,.23,.21,1),collide=False)
        for tag,(x,z) in self.layout["patches"].items():
            # Seven real contact surfaces. Each patch is divided visually into three strips.
            b=self.solid((x,.268,z),(.055,.007,.050),WALL)
            self.patches[b]=(tag,x,z)
            self.call("changeDynamics",b,-1,lateralFriction=.08,contactStiffness=2600,contactDamping=35)
            self.pad_cells[tag]=[]
            for strip in (-1,0,1):
                col=(.79,.75,.66,1) if tag.startswith("stain") else (.65,.66,.61,1)
                v=self.solid((x+strip*.035,.2604,z),(.0175,.0006,.044),col,collide=False)
                self.pad_cells[tag].append(v)
            # Thin organic grime decals above the same physical painted/wipe coupon.
            if tag.startswith("stain"):
                import random
                r=random.Random(int(tag[-1])+43)
                self.stain_marks[tag]=[]
                for j in range(18):
                    dx=r.uniform(-.038,.038);dz=r.uniform(-.030,.030)
                    dark=(.30+r.random()*.22,.22+r.random()*.17,.14+r.random()*.13,1)
                    rx=r.uniform(.002,.010);rz=r.uniform(.002,.009)
                    verts=[[0,0,0]]
                    for k in range(12):
                        f=r.uniform(.72,1.11);t=math.tau*k/12
                        verts.append([rx*f*math.cos(t),0,rz*f*math.sin(t)])
                    indices=[i for k in range(12) for i in (0,1+k,1+(k+1)%12)]
                    v=self.call("createVisualShape",p.GEOM_MESH,vertices=verts,indices=indices,rgbaColor=dark,specularColor=(.03,.03,.03))
                    bmark=self.call("createMultiBody",0,-1,v,(x+dx,.2594-j*.000008,z+dz))
                    self.stain_marks[tag].append(bmark)
        for i,(x,y) in enumerate(self.layout["trash"]):
            self.solid((x,y,.026),(.052,.045,.026),(.61,.62,.56,1))
            self.trash[i]=self.store("trash"+str(i),(x,y,.076),(.030,.022,.023),[(.66,.25,.19,1),(.34,.49,.66,1),(.78,.68,.45,1)][i])
            # Decorative stripe on actual asset isn't a separate collision body.
        for name,(x,y) in self.layout["tools"].items():
            self.solid((x,y,.026),(.052,.082,.026),(.31,.36,.38,1))
            self.tools[name]=self.store(name,(x,y,.076),(.030,.066,.023),PALETTE[name])
            self.solid((x,y,-.0005),(.052,.062,.001),(.22,.25,.28,1),collide=False)
        # Receptacle has three deliberately separated pockets and a real bottom.
        self.bin=self.solid((.41,-.02,.019),(.095,.190,.019),(.24,.34,.35,1))
        for y in (-.21,.17):self.solid((.41,y,.055),(.095,.009,.04),(.23,.32,.33,1))
        for x in (.315,.505):self.solid((x,-.02,.055),(.008,.181,.04),(.23,.32,.33,1))
        x,y=self.layout["submit"]
        self.solid((x,y,.027),(.04,.04,.027),DARK)
        c,v=self.geom((.019,.019,.009),(.13,.65,.32,1))
        self.button=self.call("createMultiBody",baseMass=0,basePosition=(x,y,.083),linkMasses=[.05],linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1)])
        self.call("setJointMotorControl2",self.button,0,p.POSITION_CONTROL,targetPosition=0,force=2.2,maxVelocity=.35,positionGain=.28)
        self.hand=self.call("loadURDF",str(Path(pybullet_data.getDataPath())/"franka_panda/panda.urdf"),BASE,useFixedBase=True,baseOrientation=p.getQuaternionFromEuler((0,0,math.pi/2)),flags=PANDA_FLAGS)
        # The URDF's link7 collision mesh and hand are rigidly joined through
        # a collisionless frame; their meshes intentionally intersect in every
        # configuration. All moving nonadjacent mesh pairs remain enabled.
        self.call("setCollisionFilterPair",self.hand,self.hand,6,8,0)
        self.lower=[];self.upper=[]
        for j in list(ARM)+list(FINGERS):
            info=self.call("getJointInfo",self.hand,j);self.lower.append(info[8]);self.upper.append(info[9])
        self.ranges=[b-a for a,b in zip(self.lower,self.upper)]
        for j,q in enumerate(REST):self.call("resetJointState",self.hand,j,q)
        for j in FINGERS:
            self.call("resetJointState",self.hand,j,OPEN)
            self.call("changeDynamics",self.hand,j,lateralFriction=2.0,spinningFriction=.02,contactStiffness=8000,contactDamping=80)
        for _ in range(3):
            for j,q in enumerate(self.ik(START)):self.call("resetJointState",self.hand,j,q)
        for j in FINGERS:self.call("resetJointState",self.hand,j,OPEN)
        self.arm(START);self.jaws(OPEN)
        self.fixtures(mt)
    def fixtures(self,mt):
        """Real static furniture in the work bay and visual-only distant room finish."""
        textures={n:self.call("loadTexture",str(mt/(n+".png"))) for n in ("wood","cabinet","concrete","painted_wall","metal")}
        def piece(key,pos,dim,rgba,material=None,touch=True):
            b=self.solid(pos,dim,rgba,collide=touch)
            if material:self.call("changeVisualShape",b,-1,rgbaColor=(1,1,1,1),textureUniqueId=textures[material])
            if touch:self.furniture[key]=b
            else:self.context[key]=(pos,dim)
            return b
        # Slim service cabinets now clear the lateral TCP box. Walls and contact coupons stay unchanged.
        for i,x in enumerate((-.583,.583)):
            pfx=f"cabinet{i}_"
            piece(pfx+"body",(x,.188,.087),(.043,.084,.073),(.37,.47,.46,1),"cabinet")
            piece(pfx+"counter",(x,.187,.170),(.049,.095,.010),(.69,.72,.70,1),"metal")
            piece(pfx+"door",(x,.102,.092),(.037,.003,.060),(.36,.48,.46,1),"cabinet")
            piece(pfx+"pull",(x,.096,.111),(.020,.004,.003),(.12,.14,.13,1))
            for j,yy in enumerate((.121,.254)):
                piece(pfx+f"foot_{j}",(x,yy,.009),(.033,.010,.009),DARK)
            # Folded sink rim around a recessed basin (not a fake one-solid-block sink).
            for j,(dx,dy,sx,sy) in enumerate(((0,-.042,.037,.005),(0,.042,.037,.005),(-.035,0,.005,.040),(.035,0,.005,.040))):
                piece(pfx+f"rim{j}",(x+dx,.204+dy,.183),(sx,sy,.004),(.72,.73,.71,1),"metal")
            piece(pfx+"faucet_stem",(x,.253,.205),(.006,.006,.028),(.62,.67,.68,1),"metal")
            piece(pfx+"faucet_spout",(x,.232,.232),(.006,.022,.006),(.62,.67,.68,1),"metal")
            piece(pfx+"window_sash",(x,.267,.439),(.038,.004,.060),(.26,.31,.31,1))
            piece(pfx+"window_glazing",(x,.263,.439),(.031,.002,.051),(.47,.58,.60,1))
            piece(pfx+"mullion",(x,.260,.439),(.002,.003,.051),(.69,.68,.62,1))
        # Storage shelf against the distant room wall, outside the articulated swept volume.
        piece("utility_shelf",(0,1.032,.744),(.288,.073,.012),(.43,.36,.26,1),"wood")
        for i,x in enumerate((-.23,.23)):
            piece(f"shelf_bracket{i}",(x,1.069,.709),(.009,.024,.024),(.29,.32,.31,1))
        for i,color in enumerate(((.64,.70,.69,1),(.69,.60,.45,1),(.62,.65,.62,1))):
            x=-.15+.127*i
            piece(f"supplies{i}",(x,1.032,.785),(.027,.024,.029),color)
        # Visual architectural extension does not change the small benchmark's physical workspace.
        piece("surrounding_floor",(0,0,-.073),(1.82,1.43,.020),(.41,.41,.39,1),"concrete",False)
        piece("distant_wall",(0,1.13,.67),(1.82,.027,.71),(.64,.64,.60,1),"painted_wall",False)
        piece("distant_skirt",(0,1.097,.054),(1.82,.009,.055),(.31,.34,.32,1),None,False)
        for i,x in enumerate((-1.50,1.50)):
            piece(f"room_partition{i}",(x,.44,.61),(.021,.63,.66),(.63,.62,.58,1),"painted_wall",False)
        piece("outside_service_door",(.67,1.096,.493),(.245,.013,.48),(.51,.52,.46,1),"cabinet",False)
        piece("outside_service_door_trim",(.67,1.08,.976),(.267,.019,.015),(.38,.39,.34,1),None,False)
        piece("door_handle",(.82,1.077,.54),(.031,.007,.006),(.60,.59,.54,1),None,False)
        # A visible inspection light is outside the actuated volume. TinyRenderer uses one shared directional light.
        piece("lamp_post",(-.83,-.43,.465),(.020,.020,.468),(.32,.35,.34,1),"metal",False)
        piece("lamp_support",(-.69,-.43,.933),(.153,.020,.021),(.34,.36,.35,1),"metal",False)
        piece("lamp_housing",(-.53,-.43,.910),(.042,.145,.014),(.45,.49,.46,1),"metal",False)
        piece("lamp_diffuser",(-.53,-.43,.895),(.030,.132,.004),(.98,.94,.80,1),None,False)
        # Visible anchored robot base plate; no scoring or contact geometry changed.
        piece("mount_plate",(0,-.400,.001),(.092,.088,.003),(.52,.54,.52,1),"metal",False)
    def scratch(self):
        raw=self.call("getContactPoints");grip={};supports=set();button=False
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if n<=.035:continue
            if b==self.hand:a,b,ja,jb=b,a,jb,ja
            if a==self.hand and ja in FINGERS:
                if b in self.parts:grip.setdefault(b,set()).add(ja)
                if b==self.button and jb==0 and self.call("getJointState",b,0)[0]<-.007:button=True
            if a==self.bin:a,b=b,a
            if b==self.bin and a in self.trash.values():supports.add(a)
        held={b for b,j in grip.items() if j==set(FINGERS)}
        return raw,held,supports,button
    def clear_stain(self,tag):
        self.game.clear(int(tag[5:]))
        for bmark in self.stain_marks[tag]:
            xx,_,zz=self.pos(bmark)
            self.call("resetBasePositionAndOrientation",bmark,(xx,.306,zz),(0,0,0,1))
    def process(self):
        raw,held,supports,pressed=self.scratch()
        valid=set()
        for i,b in self.trash.items():
            x,y,z=self.pos(b)
            if b in supports and b not in held and .35<x<.47 and -.21<y<.17 and .04<z<.08 and math.sqrt(sum(v*v for v in self.call("getBaseVelocity",b)[0]))<.05:
                valid.add(i)
        for i in self.stable.update(valid):self.game.discard(i)
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if n<.10:continue
            if b in held:a,b=b,a
            if a not in held or b not in self.patches:continue
            name=self.parts[a];tag,x,z=self.patches[b]
            if name not in PALETTE:continue
            if (tag.startswith("stain") and name!="cloth") or (tag.startswith("paint") and name=="cloth"):continue
            # Only actual tool-normal contacts, with the contact patch in the exposed work area.
            px,py,pz=self.pos(a)
            if abs(pz-z)>.039:continue
            done=self.stroke.touch(tag,name,px,x)
            if tag.startswith("paint"):
                i=int(tag[5:]);bins=self.stroke.cells[tag]
                for n,cname in bins.items():self.call("changeVisualShape",self.pad_cells[tag][n],-1,rgbaColor=PALETTE[cname])
                if done:self.game.finish(i,name)
                else:self.game.paint.pop(i,None)
            elif done:self.clear_stain(tag)
        # A single guarded counterfactual: with stain0 contact not required,
        # a physically held cloth may still sweep its existing three lateral
        # bins using the same vertical tolerance, just at a clear standoff.
        # Unavailable in --serve; every other stain/paint/bin/submit guard stays on.
        if "stain0_contact_required" in self.game.off and self.tools["cloth"] in held and 0 not in self.game.stains:
            px,py,pz=self.pos(self.tools["cloth"]);x,z=self.layout["patches"]["stain0"]
            if abs(px-x)<=.062 and abs(pz-z)<=.039 and .105<=py<=.150:
                if self.stroke.touch("stain0","cloth",px,x):
                    self.game.emit("diagnostic_proximity_only_stain",index=0)
                    self.clear_stain("stain0")
        if self.press.update({"submit"} if pressed else set()):
            # Rubbish remains physically in the receptacle in this adaptation.
            # Removing it before the work order is submitted invalidates that goal.
            self.game.trash.intersection_update(valid)
            self.game.emit("submit_button");self.game.submit()
        return raw,held
    def step(self,n):
        before=len(self.game.events)
        for _ in range(n):
            if self.game.ended:break
            self.steps+=1;self.call("stepSimulation");self.game.tick(self.steps*DT)
            if self.steps%4==0:
                raw,held=self.process()
                if self.steps%12==0 or len(self.game.events)!=before:self.frame(raw,held);before=len(self.game.events)
    def move(self,x,y,z):
        if self.game.ended:return
        q=[float(v) for v in (x,y,z)]
        if not all(math.isfinite(v) for v in q) or not(abs(q[0])<=.52 and -.20<=q[1]<=.23 and .022<=q[2]<=.52):raise ValueError("outside workspace")
        self.action={"tool":"move","target_m":q};self.game.emit("command",**self.action)
        start=self.tcp();distance=math.dist(start,q)
        n=max(1,math.ceil(distance/.025))
        for i in range(1,n+1):
            self.arm(tuple(a+(b-a)*i/n for a,b in zip(start,q)));self.step(25)
        self.arm(q);self.step(60)
    def grip(self,closed):
        if self.game.ended:return
        self.action={"tool":"grasp" if closed else "release"};self.game.emit("command",**self.action);self.jaws(CLOSED if closed else OPEN);self.step(math.ceil((OPEN-CLOSED)/HAND_MAX_MPS*HZ)+28)
    def wait(self,s):
        if self.game.ended:return
        if not math.isfinite(s) or not 0<=s<=220:raise ValueError("wait")
        self.action={"tool":"wait","seconds":s};self.game.emit("command",**self.action);self.step(round(s*HZ))
    def camera(self,kind):
        if kind=="wrist":
            # Rigid camera mounting relative to the articulated gripper.
            pose=self.call("getLinkState",self.hand,EE,computeForwardKinematics=True)
            a,q=pose[4],pose[5]
            eye=p.multiplyTransforms(a,q,(-.18,.13,-.08),(0,0,0,1))[0]
            target=p.multiplyTransforms(a,q,(.07,0,.04),(0,0,0,1))[0]
            up=p.rotateVector(q,(0,0,-1))
            return eye,target,76,up
        if kind=="overview":return (.90,-1.13,1.30),(0,-.03,.25),48,(0,0,1)
        return (-.88,-.95,1.10),(0,-.06,.24),53,(0,0,1)
    def rgb(self,w,h,view="overview",shadow=1):
        eye,target,fov,up=self.camera(view);v=p.computeViewMatrix(eye,target,up);proj=p.computeProjectionMatrixFOV(fov,w/h,.02,5)
        _,_,rgba,_,_=self.call("getCameraImage",w,h,v,proj,renderer=p.ER_TINY_RENDERER,shadow=shadow,**LIGHT,flags=p.ER_NO_SEGMENTATION_MASK);return rgba.tobytes()
    def observe(self):
        from PIL import Image
        images={}
        for view in ("overview","wrist"):
            f=io.BytesIO();Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(f,"JPEG",quality=85);images[view]=base64.b64encode(f.getvalue()).decode()
        return {"images_jpeg_base64":images,"panda_tcp_xyz_m":[round(x,3) for x in self.tcp()],"panda_joint_rad":self.joints()[:7],"work_order":{"finish":self.game.request,"trash_remaining":3-len(self.game.trash),"stains_remaining":3-len(self.game.stains),"paint_matching":sum(c==self.game.request for c in self.game.paint.values())},"elapsed_s":round(self.game.t,2),"job_complete":self.game.completed,"score":self.game.score}
    def frame(self,raw=None,held=None,final=False):
        if self.record is None and self.sink is None:return
        if raw is None:raw,held,_,_=self.scratch()
        def name(b):return "panda" if b==self.hand else self.parts.get(b,self.patches.get(b,(f"static:{b}",))[0])
        state={"t":round(self.steps*DT,4),"action":self.action,"joints":self.call("getJointStates",self.hand,list(ARM)+list(FINGERS)),"poses":{tag:self.call("getBasePositionAndOrientation",b) for b,tag in self.parts.items()},"velocities":{tag:self.call("getBaseVelocity",b) for b,tag in self.parts.items()},"held":[name(b) for b in sorted(held)],"contacts":[[name(c[1]),name(c[2]),c[3],c[4],c[5],c[7],c[9]] for c in raw if c[1] in self.parts or c[2] in self.parts or c[1]==self.hand or c[2]==self.hand],"coverage":{str(k):sorted(v) for k,v in self.stroke.coverage.items()},"trash":sorted(self.game.trash),"stains":sorted(self.game.stains),"paint":self.game.paint,"camera":{k:self.camera(k) for k in ("overview","wrist","shop")},"source_score":int(self.game.completed),"benchmark_score":self.game.score,"events":self.game.events[self.last_event:]}
        self.last_event=len(self.game.events)
        if self.record:self.record.write(json.dumps(state,separators=(",",":"))+"\n")
        if self.sink and (final or self.steps%60==0):self.sink(self,state)
