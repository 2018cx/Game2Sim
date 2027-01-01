"""Original utility-room geometry and dynamic object/hand contacts."""
import base64,gzip,io,json,math
from pathlib import Path
import pybullet as p
from env.layout import *
from env.rules import Game
from env.detect import Dwell,Stroke
HZ=240;DT=1/HZ
OPEN=.065;CLOSED=-.014
SAGE=(.37,.58,.43,1);OCHRE=(.82,.60,.29,1);CLOTH=(.28,.65,.77,1);WALL=(.83,.80,.72,1);FLOOR=(.48,.41,.35,1);DARK=(.15,.20,.22,1)
PALETTE={"sage":SAGE,"ochre":OCHRE,"cloth":CLOTH}
class Room:
    def __init__(self,seed,rules_off=(),recording=None,frame_sink=None):
        self.id=p.connect(p.DIRECT);self.seed=seed;self.layout=layout(seed)
        self.game=Game(self.layout["request"],rules_off);self.steps=0;self.action={"tool":"reset"}
        self.record=gzip.open(recording,"wt",encoding="utf-8") if recording else None
        self.sink=frame_sink;self.last_event=0;self.stable=Dwell(8);self.press=Dwell(8);self.stroke=Stroke()
        self.parts={};self.patches={};self.pad_cells={};self.trash={};self.tools={}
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
    def joints(self):return [s[0] for s in self.call("getJointStates",self.hand,range(5))]
    def arm(self,q):
        for j,v in enumerate(q):self.call("setJointMotorControl2",self.hand,j,p.POSITION_CONTROL,targetPosition=v,force=180,maxVelocity=1.45 if j<2 else .75,positionGain=.25)
    def jaws(self,q):
        for j in (3,4):self.call("setJointMotorControl2",self.hand,j,p.POSITION_CONTROL,targetPosition=q,force=15,maxVelocity=.3,positionGain=.35)
    def store(self,tag,xyz,half,color,mass=.06):
        b=self.solid(xyz,half,color,mass)
        self.call("changeDynamics",b,-1,lateralFriction=1.65,spinningFriction=.03,restitution=0,contactStiffness=8000,contactDamping=80)
        tex=self.call("loadTexture",str(Path(__file__).resolve().parent/"materials"/(tag+".png")))
        self.call("changeVisualShape",b,-1,rgbaColor=(1,1,1,1),textureUniqueId=tex)
        self.parts[b]=tag;return b
    def world(self):
        self.call("setGravity",0,0,-9.81);self.call("setTimeStep",DT);self.call("setPhysicsEngineParameter",numSolverIterations=65,deterministicOverlappingPairs=1)
        self.floor=self.solid((0,0,-.025),(.75,.49,.025),FLOOR)
        mt=Path(__file__).resolve().parent/"materials"
        tile=self.call("loadTexture",str(mt/"tile.png"));plaster=self.call("loadTexture",str(mt/"plaster.png"))
        self.call("changeVisualShape",self.floor,-1,rgbaColor=(1,1,1,1),textureUniqueId=tile)
        # Plaster back wall (front face y=.35), baseboard, two side walls and timber ceiling beam.
        back=self.solid((0,.382,.285),(.75,.032,.285),WALL)
        self.call("changeVisualShape",back,-1,rgbaColor=(1,1,1,1),textureUniqueId=plaster)
        self.solid((0,.342,.025),(.74,.009,.025),(.68,.65,.57,1))
        self.solid((-.755,.06,.29),(.015,.42,.29),(.74,.77,.74,1))
        self.solid((.755,.06,.29),(.015,.42,.29),(.74,.77,.74,1))
        self.solid((0,.45,.58),(.75,.03,.035),(.37,.30,.24,1),collide=False)
        # Floor tile seams, tile baseboard, utility sink/cabinet and window trim are original decorative geometry.
        for ix in range(-7,8):self.solid((ix*.10,0,.0005),(.001,.48,.0005),(.27,.25,.24,1),collide=False)
        for iy in range(-4,5):self.solid((0,iy*.10,.0005),(.75,.001,.0005),(.27,.25,.24,1),collide=False)
        # Overhead utility shelving and folded laundry, visually distinct from work items.
        self.solid((.0,.29,.51),(.27,.06,.009),(.51,.39,.26,1),collide=False)
        for x in (-.24,.24):self.solid((x,.327,.48),(.01,.02,.035),(.36,.31,.24,1),collide=False)
        for j in range(3):
            self.solid((-.12,.30,.525+j*.014),(.045,.035,.007),(.77,.78,.72,1),collide=False)
        for x,col in [(0.08,(.64,.75,.79,1)),(.15,(.82,.74,.45,1))]:
            self.solid((x,.30,.55),(.018,.019,.03),col,collide=False)
            self.solid((x,.30,.584),(.013,.013,.005),(.28,.30,.30,1),collide=False)
        for x in (-.62,.60):
            self.solid((x,.19,.085),(.065,.09,.085),(.47,.55,.55,1),collide=False)
            self.solid((x,.19,.178),(.08,.10,.01),(.81,.81,.77,1),collide=False)
            self.solid((x,.093,.103),(.050,.002,.060),(.30,.39,.39,1),collide=False)
            self.solid((x,.088,.105),(.018,.005,.005),DARK,collide=False)
            self.solid((x,.20,.20),(.055,.065,.012),(.60,.68,.66,1),collide=False)
            self.solid((x,.268,.223),(.008,.010,.024),(.71,.73,.70,1),collide=False)
            self.solid((x,.246,.244),(.008,.029,.008),(.71,.73,.70,1),collide=False)
            self.solid((x,.22,.236),(.009,.009,.012),(.71,.73,.70,1),collide=False)
            self.solid((x-.025,.31,.254),(.019,.014,.020),(.50,.65,.70,1),collide=False)
            self.solid((x-.025,.31,.278),(.010,.010,.004),(.25,.31,.34,1),collide=False)
            self.solid((x,.340,.47),(.10,.008,.075),(.28,.32,.34,1),collide=False)
            self.solid((x,.331,.47),(.084,.003,.06),(.63,.78,.83,1),collide=False)
            self.solid((x,.327,.47),(.004,.004,.06),(.82,.8,.72,1),collide=False)
        for tag,(x,z) in self.layout["patches"].items():
            # Seven real contact surfaces. Each patch is divided visually into three strips.
            b=self.solid((x,.343,z),(.065,.007,.050),WALL)
            self.patches[b]=(tag,x,z)
            self.call("changeDynamics",b,-1,lateralFriction=.08,contactStiffness=2600,contactDamping=35)
            self.pad_cells[tag]=[]
            for strip in (-1,0,1):
                col=(.79,.75,.66,1) if tag.startswith("stain") else (.65,.66,.61,1)
                v=self.solid((x+strip*.035,.3354,z),(.0175,.0006,.044),col,collide=False)
                self.pad_cells[tag].append(v)
            # Irregular marks laid on the surface, with no collision body.
            if tag.startswith("stain"):
                import random
                r=random.Random(int(tag[-1])+43)
                for j in range(22):
                    dx=r.uniform(-.042,.042);dz=r.uniform(-.035,.035)
                    dark=(.36+r.random()*.14,.24+r.random()*.10,.13+r.random()*.10,1)
                    v=self.solid((x+dx,.334,z+dz),(r.uniform(.003,.012),.0005,r.uniform(.003,.011)),dark,collide=False)
                    self.pad_cells[tag].append(v)
        for i,(x,y) in enumerate(self.layout["trash"]):
            self.trash[i]=self.store("trash"+str(i),(x,y,.025),(.030,.022,.023),[(.66,.25,.19,1),(.34,.49,.66,1),(.78,.68,.45,1)][i])
            # Decorative stripe on actual asset isn't a separate collision body.
        for name,(x,y) in self.layout["tools"].items():
            self.tools[name]=self.store(name,(x,y,.025),(.030,.044,.023),PALETTE[name])
            self.solid((x,y,-.0005),(.052,.062,.001),(.22,.25,.28,1),collide=False)
        # Receptacle has three deliberately separated pockets and a real bottom.
        self.bin=self.solid((.55,-.14,.019),(.075,.235,.019),(.24,.34,.35,1))
        for y in (-.375,.095):self.solid((.55,y,.055),(.075,.009,.04),(.23,.32,.33,1))
        for x in (.477,.623):self.solid((x,-.14,.055),(.008,.226,.04),(.23,.32,.33,1))
        x,y=self.layout["submit"]
        self.solid((x,y,.027),(.04,.04,.027),DARK)
        c,v=self.geom((.019,.019,.009),(.13,.65,.32,1))
        self.button=self.call("createMultiBody",baseMass=0,basePosition=(x,y,.083),linkMasses=[.05],linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1)])
        self.call("setJointMotorControl2",self.button,0,p.POSITION_CONTROL,targetPosition=0,force=2.2,maxVelocity=.35,positionGain=.28)
        c,v=self.geom((.06,.035,.018),(.72,.74,.75,1),(0,0,.075))
        jc,jv=self.geom((.008,.024,.017),(.15,.43,.49,1))
        _,bv=self.geom((.012,.42,.012),(.41,.44,.47,1),(0,0,.59))
        _,cv=self.geom((.032,.025,.018),(.65,.68,.71,1),(0,0,.57))
        self.hand=self.call("createMultiBody",baseMass=0,linkMasses=[2,1.7,1.2,.12,.12],linkCollisionShapeIndices=[-1,-1,c,jc,jc],linkVisualShapeIndices=[bv,cv,v,jv,jv],linkPositions=[(0,0,0)]*3+[(-.044,0,0),(.044,0,0)],linkOrientations=[(0,0,0,1)]*5,linkInertialFramePositions=[(0,0,0)]*5,linkInertialFrameOrientations=[(0,0,0,1)]*5,linkParentIndices=[0,1,2,3,3],linkJointTypes=[p.JOINT_PRISMATIC]*5,linkJointAxis=[(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(1,0,0)])
        for j,q in enumerate((*START,OPEN,OPEN)):self.call("resetJointState",self.hand,j,q)
        for j in (3,4):self.call("changeDynamics",self.hand,j,lateralFriction=2.2,spinningFriction=.04,contactStiffness=8000,contactDamping=80)
        self.arm(START);self.jaws(OPEN)
    def scratch(self):
        raw=self.call("getContactPoints");grip={};supports=set();button=False
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if n<=.035:continue
            if b==self.hand:a,b,ja,jb=b,a,jb,ja
            if a==self.hand and ja in (3,4):
                if b in self.parts:grip.setdefault(b,set()).add(ja)
                if b==self.button and jb==0 and self.call("getJointState",b,0)[0]<-.007:button=True
            if a==self.bin:a,b=b,a
            if b==self.bin and a in self.trash.values():supports.add(a)
        held={b for b,j in grip.items() if j=={3,4}}
        return raw,held,supports,button
    def process(self):
        raw,held,supports,pressed=self.scratch()
        valid=set()
        for i,b in self.trash.items():
            x,y,z=self.pos(b)
            if b in supports and b not in held and .48<x<.62 and -.36<y<.08 and .04<z<.08 and math.sqrt(sum(v*v for v in self.call("getBaseVelocity",b)[0]))<.05:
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
            elif done:
                self.game.clear(int(tag[5:]))
                for cell in self.pad_cells[tag]:self.call("changeVisualShape",cell,-1,rgbaColor=WALL)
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
        if not all(math.isfinite(v) for v in q) or not(abs(q[0])<=.71 and -.45<=q[1]<=.33 and .022<=q[2]<=.52):raise ValueError("outside workspace")
        self.action={"tool":"move","target_m":q};self.game.emit("command",**self.action)
        d=max(abs(a-b)/(1.3 if j<2 else .65) for j,(a,b) in enumerate(zip(self.joints(),q)))
        self.arm(q);self.step(round((d+.22)*HZ))
    def grip(self,closed):
        if self.game.ended:return
        self.action={"tool":"grasp" if closed else "release"};self.game.emit("command",**self.action);self.jaws(CLOSED if closed else OPEN);self.step(125)
    def wait(self,s):
        if self.game.ended:return
        if not math.isfinite(s) or not 0<=s<=100:raise ValueError("wait")
        self.action={"tool":"wait","seconds":s};self.game.emit("command",**self.action);self.step(round(s*HZ))
    def camera(self,kind):
        if kind=="wrist":
            x,y,z=self.joints()[:3];return (x+.14,y-.18,z+.14),(x,y+.13,max(.035,z-.035)),66,(0,0,1)
        if kind=="overview":return (0,-.94,1.48),(0,.05,.22),49,(0,0,1)
        return (.92,-.85,.93),(0,.04,.20),53,(0,0,1)
    def rgb(self,w,h,view="overview",shadow=1):
        eye,target,fov,up=self.camera(view);v=p.computeViewMatrix(eye,target,up);proj=p.computeProjectionMatrixFOV(fov,w/h,.02,5)
        _,_,rgba,_,_=self.call("getCameraImage",w,h,v,proj,renderer=p.ER_TINY_RENDERER,shadow=shadow,lightDirection=(-1,-2,4),lightAmbientCoeff=.67,lightDiffuseCoeff=.68,flags=p.ER_NO_SEGMENTATION_MASK);return rgba.tobytes()
    def observe(self):
        from PIL import Image
        images={}
        for view in ("overview","wrist"):
            f=io.BytesIO();Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(f,"JPEG",quality=85);images[view]=base64.b64encode(f.getvalue()).decode()
        return {"images_jpeg_base64":images,"gantry_xyz_m":[round(x,3) for x in self.joints()[:3]],"work_order":{"finish":self.game.request,"trash_remaining":3-len(self.game.trash),"stains_remaining":3-len(self.game.stains),"paint_matching":sum(c==self.game.request for c in self.game.paint.values())},"elapsed_s":round(self.game.t,2),"job_complete":self.game.completed,"score":self.game.score}
    def frame(self,raw=None,held=None,final=False):
        if self.record is None and self.sink is None:return
        if raw is None:raw,held,_,_=self.scratch()
        def name(b):return "gantry" if b==self.hand else self.parts.get(b,self.patches.get(b,(f"static:{b}",))[0])
        state={"t":round(self.steps*DT,4),"action":self.action,"joints":self.call("getJointStates",self.hand,range(5)),"poses":{tag:self.call("getBasePositionAndOrientation",b) for b,tag in self.parts.items()},"velocities":{tag:self.call("getBaseVelocity",b) for b,tag in self.parts.items()},"held":[name(b) for b in sorted(held)],"contacts":[[name(c[1]),name(c[2]),c[3],c[4],c[5],c[7],c[9]] for c in raw if c[1] in self.parts or c[2] in self.parts or c[1]==self.hand or c[2]==self.hand],"coverage":{str(k):sorted(v) for k,v in self.stroke.coverage.items()},"trash":sorted(self.game.trash),"stains":sorted(self.game.stains),"paint":self.game.paint,"camera":{k:self.camera(k) for k in ("overview","wrist","shop")},"source_score":int(self.game.completed),"benchmark_score":self.game.score,"events":self.game.events[self.last_event:]}
        self.last_event=len(self.game.events)
        if self.record:self.record.write(json.dumps(state,separators=(",",":"))+"\n")
        if self.sink and (final or self.steps%60==0):self.sink(self,state)
