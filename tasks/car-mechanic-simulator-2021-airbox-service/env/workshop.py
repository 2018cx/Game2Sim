"""Physical gantry, grippable lid and filters, mechanically locked cover."""
import base64,gzip,io,json,math
from pathlib import Path
import pybullet as p
from env.layout import *
from env.rules import Game
from env.detect import Stable
from env.visuals import *

HZ=240
STEP=1/HZ
OPEN=.066
CLOSED=-.017

class Workshop:
    def __init__(self,seed,rules_off=(),recording=None,frame_sink=None):
        self.id=p.connect(p.DIRECT);self.xy,self.conditions=coordinates(seed)
        self.seed=seed;self.game=Game(rules_off)
        self.steps=0;self.action="reset";self.record=gzip.open(recording,"wt",encoding="utf-8") if recording else None
        self.sink=frame_sink;self.last_event=0;self.stable=Stable();self.press=Stable()
        self.parts={};self.buttons={};self.pads={};self.lid_constraint=None
        self.stock={};self.parked=False;self.old_removed=False;self.fitted=None;self.reinstalled=False
        self.world()
        for _ in range(36):self.call("stepSimulation")
        self.start={"seed":seed,"layout":self.xy,"stock_conditions":self.conditions,
                    "poses":{a["name"]:[round(x,3) for x in self.pos(b)] for b,a in self.parts.items()}}
        self.frame()

    def call(self,n,*a,**k):return getattr(p,n)(*a,physicsClientId=self.id,**k)
    def close(self):
        if self.record:self.record.close()
        self.call("disconnect")
    def geom(self,half,rgba,offset=(0,0,0)):
        return (self.call("createCollisionShape",p.GEOM_BOX,halfExtents=half,collisionFramePosition=offset),
                self.call("createVisualShape",p.GEOM_BOX,halfExtents=half,rgbaColor=rgba,visualFramePosition=offset))
    def solid(self,xyz,half,color,mass=0):
        c,v=self.geom(half,color)
        return self.call("createMultiBody",mass,c,v,xyz)
    def pos(self,b):return self.call("getBasePositionAndOrientation",b)[0]
    def joints(self):return [s[0] for s in self.call("getJointStates",self.tool,range(5))]
    def arm(self,xyz):
        for j,q in enumerate(xyz):self.call("setJointMotorControl2",self.tool,j,p.POSITION_CONTROL,targetPosition=q,force=220,maxVelocity=1.65 if j<2 else .8,positionGain=.25)
    def jaws(self,q):
        for j in (3,4):self.call("setJointMotorControl2",self.tool,j,p.POSITION_CONTROL,targetPosition=q,force=12,maxVelocity=.3,positionGain=.35)
    def button(self,name,x,y):
        self.solid((x,y,.028),(.035,.035,.028),(.17,.20,.22,1))
        self.solid((x,y,.066),(.023,.023,.010),BLACK)
        c=self.call("createCollisionShape",p.GEOM_CYLINDER,radius=.016,height=.012)
        v=self.call("createVisualShape",p.GEOM_CYLINDER,radius=.016,length=.012,rgbaColor=BRASS)
        b=self.call("createMultiBody",baseMass=0,basePosition=(x,y,.096),linkMasses=[.05],
            linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],linkPositions=[(0,0,0)],
            linkOrientations=[(0,0,0,1)],linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],
            linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1)])
        self.call("setJointMotorControl2",b,0,p.POSITION_CONTROL,targetPosition=0,force=2.2,maxVelocity=.35,positionGain=.28)
        self.buttons[name]=b
    def spawn(self,name,kind,condition,xyz):
        half=(.047,.061,.016) if kind=="lid" else (.030,.027,.023)
        if kind=="lid":
            c=self.call("createCollisionShapeArray",shapeTypes=[p.GEOM_BOX,p.GEOM_BOX],
                        halfExtents=[half,(.030,.027,.023)],
                        collisionFramePositions=[(0,0,0),(0,0,.034)])
        else:
            c=self.call("createCollisionShape",p.GEOM_BOX,halfExtents=half)
        b=self.call("createMultiBody",.09 if kind=="lid" else .06,c,part_shape(self.call,kind,condition),xyz)
        self.call("changeDynamics",b,-1,lateralFriction=1.5,spinningFriction=.04,contactStiffness=8000,contactDamping=80,restitution=0)
        self.parts[b]={"name":name,"kind":kind,"condition":condition}
        return b
    def world(self):
        self.call("setGravity",0,0,-9.81);self.call("setTimeStep",STEP)
        self.call("setPhysicsEngineParameter",numSolverIterations=65,deterministicOverlappingPairs=1)
        mt=Path(__file__).resolve().parent/"materials"
        concrete=self.call("loadTexture",str(mt/"concrete.png"));brushed=self.call("loadTexture",str(mt/"brushed-steel.png"))
        floor=self.solid((0,0,-.035),(.86,.64,.035),(.30,.33,.35,1))
        self.call("changeVisualShape",floor,-1,textureUniqueId=concrete)
        shop(self.call,self.xy,self.conditions,concrete,brushed)
        for tag in ("park","scrap","spare0","spare1","box"):
            x,y=self.xy[tag]
            self.pads[tag]=self.solid((x,y,PAD_TOP/2),(.085,.081,PAD_TOP/2),(.37,.47,.49,1))
        x,y=self.xy["box"]
        self.rims=[]
        for dy in (-.054,.054):
            self.rims.append(self.solid((x,y+dy,.078),(.053,.012,.026),(.12,.16,.17,1)))
        # Lid rests on real raised rims and encloses the filter below.
        self.lid=self.spawn("lid","lid",100,(x,y,.1205))
        self.old=self.spawn("old","filter",12,(x,y,PAD_TOP+.0235))
        for i,quality in enumerate(self.conditions):
            a,b=self.xy["spare"+str(i)]
            self.stock[i]=self.spawn("spare"+str(i),"filter",quality,(a,b,PAD_TOP+.0235))
        self.fix_lid()
        for name in ("left","right","submit"):self.button(name,*self.xy[name])
        c,v=self.geom((.07,.048,.020),STEEL,(0,0,.082))
        jc,jv=self.geom((.008,.024,.017),(.13,.69,.65,1))
        bridge=shape(self.call,[box((0,0,.39),(.012,.60,.012),LIGHT)])
        carriage=shape(self.call,[box((0,0,.38),(.032,.026,.018),STEEL)])
        self.tool=self.call("createMultiBody",baseMass=0,linkMasses=[2,1.7,1.2,.12,.12],
            linkCollisionShapeIndices=[-1,-1,c,jc,jc],linkVisualShapeIndices=[bridge,carriage,v,jv,jv],
            linkPositions=[(0,0,0)]*3+[(-.044,0,0),(.044,0,0)],linkOrientations=[(0,0,0,1)]*5,
            linkInertialFramePositions=[(0,0,0)]*5,linkInertialFrameOrientations=[(0,0,0,1)]*5,
            linkParentIndices=[0,1,2,3,3],linkJointTypes=[p.JOINT_PRISMATIC]*5,
            linkJointAxis=[(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(1,0,0)])
        for j,q in enumerate((*START,OPEN,OPEN)):self.call("resetJointState",self.tool,j,q)
        for j in (3,4):self.call("changeDynamics",self.tool,j,lateralFriction=1.9,spinningFriction=.03,contactStiffness=8000,contactDamping=80)
        self.arm(START);self.jaws(OPEN)
    def fix_lid(self):
        if self.lid_constraint is None:
            a,q=self.call("getBasePositionAndOrientation",self.lid)
            self.lid_constraint=self.call("createConstraint",self.lid,-1,-1,-1,p.JOINT_FIXED,(0,0,0),(0,0,0),a,
                                       childFrameOrientation=q)
            self.call("changeConstraint",self.lid_constraint,maxForce=3000)
    def free_lid(self):
        if self.lid_constraint is not None:self.call("removeConstraint",self.lid_constraint);self.lid_constraint=None
    def near(self,b,tag,tol=.024):
        x,y=self.xy[tag];q=self.pos(b);return abs(q[0]-x)<tol and abs(q[1]-y)<tol
    def lid_seated(self):
        return self.near(self.lid,"box") and abs(self.pos(self.lid)[2]-.120)<.009
    def filter_seated(self,b):
        return self.near(b,"box") and abs(self.pos(b)[2]-(PAD_TOP+.023))<.008
    def scratch(self):
        raw=self.call("getContactPoints")
        grips={};supports=set();pressed=set()
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if n<=.03:continue
            if b==self.tool:a,b,ja,jb=b,a,jb,ja
            if a==self.tool and ja in (3,4):
                if b in self.parts:grips.setdefault(b,set()).add(ja)
                for tag,v in self.buttons.items():
                    if b==v and jb==0 and n>.12 and self.call("getJointState",v,0)[0]<-.008:
                        pressed.add(tag)
            if b in self.parts:a,b=b,a
            if a in self.parts and b in list(self.pads.values())+self.rims:supports.add((a,b))
        held={b for b,j in grips.items() if j=={3,4}}
        # Stable supports require slow motion, physical normal load, and no bilateral grip.
        clean={(b,s) for b,s in supports if b not in held and
              math.sqrt(sum(x*x for x in self.call("getBaseVelocity",b)[0]))<.06}
        return raw,held,clean,pressed
    def process(self):
        raw,held,supports,buttons=self.scratch()
        for tag in self.press.update(buttons):
            q=self.call("getJointState",self.buttons[tag],0)[0]
            self.game.emit("control_pressed",control=tag,deflection_m=round(-q,5),contact_s=round(16*STEP,4))
            if tag=="submit":
                seated=[b for b,a in self.parts.items() if a["kind"]=="filter" and self.filter_seated(b)]
                cond=self.parts[seated[0]]["condition"] if len(seated)==1 else None
                self.game.submit(cond,self.lid_seated() and self.lid_constraint is not None)
            else:
                if self.game.latch(tag,self.lid_seated()):
                    if not any(self.game.locked.values()):self.free_lid()
                    if any(self.game.locked.values()):self.fix_lid()
                    self.call("changeVisualShape",self.buttons[tag],0,rgbaColor=LIME if not self.game.locked[tag] else BRASS)
        for b,s in self.stable.update(supports):
            if b==self.lid and s==self.pads["park"] and not self.parked and self.near(b,"park"):
                self.parked=True;self.game.emit("lid_parked")
            if b==self.old and s==self.pads["scrap"] and not self.old_removed and self.near(b,"scrap"):
                self.old_removed=True;self.game.emit("old_removed")
            if b in self.stock.values() and s==self.pads["box"] and self.old_removed and self.filter_seated(b):
                self.fitted=b;self.game.emit("spare_installed",condition=self.parts[b]["condition"])
            if b==self.lid and s in self.rims and self.parked and self.fitted is not None and self.lid_seated() and not self.reinstalled:
                self.reinstalled=True;self.game.emit("lid_installed")
        return raw,held
    def step(self,n):
        before=len(self.game.events)
        for _ in range(n):
            if self.game.completed or self.game.timed_out:break
            self.steps+=1;self.call("stepSimulation");self.game.tick(self.steps*STEP)
            if self.steps%4==0:
                raw,held=self.process()
                if self.steps%12==0 or len(self.game.events)!=before:self.frame(raw,held);before=len(self.game.events)
    def move(self,x,y,z):
        if self.game.completed or self.game.timed_out:return
        q=[float(v) for v in (x,y,z)]
        if not all(math.isfinite(v) for v in q) or not(abs(q[0])<=X_LIMIT and abs(q[1])<=Y_LIMIT and .035<=q[2]<=Z_LIMIT):raise ValueError("outside workspace")
        self.action={"tool":"move","target_m":q};self.game.emit("command",**self.action)
        d=max(abs(a-b)/(1.55 if j<2 else .76) for j,(a,b) in enumerate(zip(self.joints(),q)))
        self.arm(q);self.step(round((d+.14)*HZ))
    def grip(self,closed):
        if self.game.completed or self.game.timed_out:return
        self.action={"tool":"grasp" if closed else "release"};self.game.emit("command",**self.action)
        self.jaws(CLOSED if closed else OPEN);self.step(110)
    def wait(self,s):
        if self.game.completed or self.game.timed_out:return
        if not math.isfinite(s) or not 0<=s<=60:raise ValueError("wait")
        self.action={"tool":"wait","seconds":s};self.game.emit("command",**self.action);self.step(round(s*HZ))
    def camera(self,kind):
        if kind=="wrist":
            x,y,z=self.joints()[:3];return (x+.16,y-.21,z+.11),(x,y,max(.025,z-.09)),65
        if kind=="shop":return (.98,.9,1.44),(0,-.04,.08),53
        return (0,-.12,1.95),(0,0,0),40
    def rgb(self,w,h,view="overview",shadow=1):
        eye,target,fov=self.camera(view);v=p.computeViewMatrix(eye,target,(0,0,1) if view=="shop" else (0,1,0))
        proj=p.computeProjectionMatrixFOV(fov,w/h,.04,6)
        _,_,rgba,_,_=self.call("getCameraImage",w,h,v,proj,renderer=p.ER_TINY_RENDERER,shadow=shadow,lightDirection=(-1,-2,4),lightAmbientCoeff=.62,lightDiffuseCoeff=.7,flags=p.ER_NO_SEGMENTATION_MASK)
        return rgba.tobytes()
    def observe(self):
        from PIL import Image
        images={}
        for view in ("overview","wrist"):
            f=io.BytesIO();Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(f,"JPEG",quality=84)
            images[view]=base64.b64encode(f.getvalue()).decode()
        return {"images_jpeg_base64":images,"gantry_xyz_m":[round(x,3) for x in self.joints()[:3]],
                "inventory_condition_pct":{"left_spare":self.conditions[0],"right_spare":self.conditions[1]},
                "minimum_pct":80,"clips_locked":self.game.locked,"elapsed_s":round(self.game.t,2),"job_complete":self.game.completed,"score":self.game.score}
    def frame(self,raw=None,held=None,final=False):
        if self.record is None and self.sink is None:return
        if raw is None:raw,held,_,_=self.scratch()
        def name(b):
            if b==self.tool:return "gantry"
            if b in self.parts:return self.parts[b]["name"]
            return next((k for k,v in self.buttons.items() if b==v),f"static:{b}")
        state={"t":round(self.steps*STEP,4),"action":self.action,"joints":self.call("getJointStates",self.tool,range(5)),
               "poses":{a["name"]:self.call("getBasePositionAndOrientation",b) for b,a in self.parts.items()},
               "velocities":{a["name"]:self.call("getBaseVelocity",b) for b,a in self.parts.items()},
               "held":[name(b) for b in sorted(held)],"contacts":[[name(c[1]),name(c[2]),c[3],c[4],c[5],c[7],c[9]] for c in raw if c[1] in self.parts or c[2] in self.parts or c[1]==self.tool or c[2]==self.tool],
               "button_joints":{k:self.call("getJointState",v,0) for k,v in self.buttons.items()},
               "locked":dict(self.game.locked),"camera":{k:self.camera(k) for k in ("overview","wrist","shop")},
               "source_score":int(self.game.completed),"benchmark_score":self.game.score,
               "events":self.game.events[self.last_event:]}
        self.last_event=len(self.game.events)
        if self.record:self.record.write(json.dumps(state,separators=(",",":"))+"\n")
        if self.sink and (final or self.steps%60==0):self.sink(self,state)
