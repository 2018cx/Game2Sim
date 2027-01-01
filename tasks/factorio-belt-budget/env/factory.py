"""One Bullet world per trial, with friction-only prismatic parallel jaws.

Only material transformation creates or destroys objects after reset. Every
policy, including the shortcut, controls the same five force-limited joints.
"""
import base64
import gzip
import io
import json
import math
from pathlib import Path

import pybullet as p

from env.detect import SettledContacts
from env.layout import coordinates, PAD_HALF, PAD_TOP, TOKEN_Z, PORTS, OUTPUTS, START, SELECTOR, X_LIMIT, Y_LIMIT, Z_LIMIT
from env.rules import Game
from env.visuals import decorate_floor, part_shape, shape, box, SLATE, STEEL, LIGHT

HZ = 240
STEP = 1 / HZ
OPEN = 0.066
CLOSED = -0.017
PORT_COLORS = {
    "fuel": (.69,.45,.23,1), "ore": (.76,.39,.21,1), "plate_out": (.66,.73,.83,1),
    "gear_in": (.24,.52,.72,1), "gear_out": (.25,.60,.83,1),
    "belt_plate": (.60,.48,.20,1), "belt_gear": (.60,.48,.20,1),
    "belt_out0": (.87,.70,.26,1), "belt_out1": (.87,.70,.26,1),
}


class Factory:
    def __init__(self, seed, rules_off=(), recording=None, frame_sink=None):
        self.id = p.connect(p.DIRECT)
        self.seed = seed
        self.frame_sink = frame_sink
        self.record = gzip.open(recording, "wt", encoding="utf-8", compresslevel=4) if recording else None
        self.xy = coordinates(seed)
        self.game = Game(rules_off)
        self.detector = SettledContacts(minimum_steps=4)
        self.press_samples = 0
        self.pads = {}
        self.items = {}
        self.counter = 0
        self.steps = 0
        self.action = "reset"
        self._world()
        for _ in range(36):
            self.call("stepSimulation")
        self.start = {
            "seed": seed,
            "pads_m": self.xy,
            "selector_xyz_m": [*SELECTOR,.072],
            "products": {a["name"]: [round(x, 3) for x in self.pos(b)]
                         for b, a in sorted(self.items.items())},
            "joints_m": [round(x, 3) for x in self.joints()],
        }
        self._record_frame()

    def call(self, function, *args, **kw):
        return getattr(p, function)(*args, physicsClientId=self.id, **kw)

    def close(self):
        if self.record:
            self.record.close()
            self.record = None
        self.call("disconnect")

    def _box_shapes(self, half, color, shift=(0.,0.,0.)):
        c = self.call("createCollisionShape", p.GEOM_BOX, halfExtents=half, collisionFramePosition=shift)
        v = self.call("createVisualShape", p.GEOM_BOX, halfExtents=half, rgbaColor=color,
                      visualFramePosition=shift)
        return c,v

    def _box(self, xyz, half, color, mass=0):
        c,v = self._box_shapes(half,color)
        return self.call("createMultiBody", mass,c,v,xyz)

    def _world(self):
        self.call("setGravity",0,0,-9.81)
        self.call("setTimeStep",STEP)
        self.call("setPhysicsEngineParameter",numSolverIterations=80, deterministicOverlappingPairs=1)
        floor=self._box((0,0,-.035),(1.29,.79,.035),(.26,.29,.34,1))
        matpath=Path(__file__).resolve().parent/"materials"
        self.concrete=self.call("loadTexture",str(matpath/"concrete.png"))
        self.brushed=self.call("loadTexture",str(matpath/"brushed-steel.png"))
        self.call("changeVisualShape",floor,-1,textureUniqueId=self.concrete)
        # Original, inert plant framing, not copied scenery.
        for y in (-.75,.75):
            self._box((0,y,.019),(1.27,.021,.019),(.20,.22,.27,1))
            for x in (-1.24,1.24):
                self._box((x,y,.19),(.027,.027,.19),(.31,.40,.46,1))
        for tag,(x,y) in self.xy.items():
            rgb = PORT_COLORS.get(tag, (.31,.66,.46,1) if tag.startswith("ship") else (.49,.51,.56,1))
            self.pads[tag] = self._box((x,y,PAD_TOP/2),(PAD_HALF,PAD_HALF,PAD_TOP/2),rgb)
            self.call("changeDynamics",self.pads[tag],-1,lateralFriction=0.9)
        decorate_floor(self.call,self.xy,self.concrete,self.brushed)
        self._selector()
        self.part_looks = {kind:part_shape(self.call,kind) for kind in ("coal","ore","plate","gear","belt")}
        self.part_collision = self.call("createCollisionShape",p.GEOM_BOX,halfExtents=(.030,.027,TOKEN_Z))
        c,v = self._box_shapes((.072,.049,.021),(.15,.50,.60,1),shift=(0,0,.082))
        jc,jv = self._box_shapes((.008,.024,.017),(.12,.82,.78,1))
        bridge = shape(self.call,[box((0,0,.366),(.012,.734,.012),STEEL),
                                  box((0,-.727,.371),(.042,.025,.014),SLATE),
                                  box((0,.727,.371),(.042,.025,.014),SLATE),
                                  box((0,0,.379),(.009,.731,.0015),LIGHT)])
        carriage = shape(self.call,[box((0,0,.356),(.035,.027,.018),SLATE)])
        # Joints 0...2 are metric translation; 3 and 4 are independently
        # force-controlled claws. No weld or object pose reset in the task.
        self.tool = self.call("createMultiBody",
            baseMass=0,
            linkMasses=[2,1.7,1.2,.12,.12],
            linkCollisionShapeIndices=[-1,-1,c,jc,jc],
            linkVisualShapeIndices=[bridge,carriage,v,jv,jv],
            linkPositions=[(0,0,0)]*3+[(-.044,0,0),(.044,0,0)],
            linkOrientations=[(0,0,0,1)]*5,
            linkInertialFramePositions=[(0,0,0)]*5,
            linkInertialFrameOrientations=[(0,0,0,1)]*5,
            linkParentIndices=[0,1,2,3,3],
            linkJointTypes=[p.JOINT_PRISMATIC]*5,
            linkJointAxis=[(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(1,0,0)])
        for j,q in enumerate((*START,OPEN,OPEN)):
            self.call("resetJointState",self.tool,j,q,0)
        for finger in (3,4):
            self.call("changeDynamics",self.tool,finger,lateralFriction=1.9, spinningFriction=.03,
                      restitution=0, contactStiffness=8000,contactDamping=80)
        self._set_arm(START)
        self._set_jaws(OPEN)
        self._spawn("coal","coal")
        for i in range(6):
            self._spawn("ore",f"ore{i}")

    def _selector(self):
        x,y=SELECTOR
        self._box((x,y,.024),(.035,.033,.024),(.24,.31,.32,1))
        self._box((x,y-.004,.056),(.024,.023,.008),(.22,.25,.26,1))
        c=self.call("createCollisionShape",p.GEOM_CYLINDER,radius=.016,height=.012)
        v=self.call("createVisualShape",p.GEOM_CYLINDER,radius=.016,length=.012,rgbaColor=(.84,.55,.08,1))
        self.selector=self.call("createMultiBody",baseMass=0,basePosition=(x,y,.083),
                linkMasses=[.05],linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],
                linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],
                linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],
                linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1)])
        self.call("setJointMotorControl2",self.selector,0,p.POSITION_CONTROL,targetPosition=0.,
                  force=2.2, maxVelocity=.35, positionGain=.28,velocityGain=1.)

    def _press_sample(self, raw):
        if self.game.belt_configured:
            return
        q=self.call("getJointState",self.selector,0)[0]
        hit=any(c[9]>.12 and ((c[1]==self.tool and c[2]==self.selector and c[3] in (3,4) and c[4]==0)
                   or (c[2]==self.tool and c[1]==self.selector and c[4] in (3,4) and c[3]==0))
                for c in raw)
        self.press_samples=self.press_samples+1 if hit and q<-.009 else 0
        if self.press_samples>=4:
            self.game.emit("selector_pressed",deflection_m=round(-q,5),contact_s=round(4*4*STEP,4))
            self.game.configure_belt()
            self.call("changeVisualShape",self.selector,0,rgbaColor=(.22,.77,.38,1))

    def _spawn(self, kind, pad):
        self.counter += 1
        x,y = self.xy[pad]
        b = self.call("createMultiBody", .06,self.part_collision,self.part_looks[kind],
                      (x,y,PAD_TOP+TOKEN_Z+.0008))
        self.call("changeDynamics",b,-1,lateralFriction=1.45, spinningFriction=.04,
                  rollingFriction=.02, restitution=0, contactStiffness=8000,contactDamping=80)
        self.items[b] = {"name": f"{kind}-{self.counter:02}", "kind":kind, "origin":pad}
        return b

    def _set_arm(self, xyz):
        for j,q in enumerate(xyz):
            self.call("setJointMotorControl2",self.tool,j,p.POSITION_CONTROL,targetPosition=q,
                      force=220 if j==2 else 185, maxVelocity=1.75 if j<2 else .85,
                      positionGain=.25,velocityGain=1.)

    def _set_jaws(self,q):
        for j in (3,4):
            self.call("setJointMotorControl2",self.tool,j,p.POSITION_CONTROL,targetPosition=q,
                      force=12,maxVelocity=.3,positionGain=.35,velocityGain=1.)

    def pos(self,b):
        return self.call("getBasePositionAndOrientation",b)[0]

    def joints(self):
        return [s[0] for s in self.call("getJointStates",self.tool,range(5))]

    def _contacts(self):
        pad_names = {v:k for k,v in self.pads.items() if k in PORTS}
        raw = self.call("getContactPoints")
        grip = {}
        pairs = []
        for ct in raw:
            a,b,ja,jb,normal = ct[1],ct[2],ct[3],ct[4],ct[9]
            if normal <= .03:
                continue
            if b==self.tool:
                a,b,ja,jb=b,a,jb,ja
            if a==self.tool and ja in (3,4) and b in self.items:
                grip.setdefault(b,set()).add(ja)
                continue
            if a in pad_names:
                a,b=b,a
            if a in self.items and b in pad_names:
                pairs.append((a,pad_names[b]))
        held = {b for b,j in grip.items() if j=={3,4}}
        readings = [(b,s,math.sqrt(sum(x*x for x in self.call("getBaseVelocity",b)[0])), b in held,True)
                    for b,s in sorted(set(pairs))]
        return raw,held,readings

    def _output(self):
        for mat,ports in OUTPUTS.items():
            for port in ports:
                if not self.game.outputs[mat]:
                    break
                x,y = self.xy[port]
                any_item = any(abs(self.pos(b)[0]-x)<.074 and abs(self.pos(b)[1]-y)<.070
                               and self.pos(b)[2]<PAD_TOP+TOKEN_Z+.070 for b in self.items)
                if not any_item:
                    self._spawn(mat,port)
                    self.game.outputs[mat] -= 1

    def _step(self,n):
        event_n = len(self.game.events)
        for _ in range(n):
            if self.game.completed or self.game.timed_out:
                break
            self.steps += 1
            self.call("stepSimulation")
            self.game.advance(self.steps*STEP)
            if self.steps % 4 == 0:
                raw,held,reading = self._contacts()
                self._press_sample(raw)
                for b,port in list(self.detector.see(reading)):
                    obj = self.items.get(b)
                    if obj and self.game.accept(port,obj["kind"],obj["name"]):
                        self.call("removeBody",b)
                        del self.items[b]
                if any(self.game.outputs.values()):
                    self._output()
                if self.steps%12==0 or len(self.game.events)!=event_n:
                    self._record_frame(raw,held)
                    event_n = len(self.game.events)

    def move(self,x,y,z):
        xyz = [float(v) for v in (x,y,z)]
        if not all(math.isfinite(v) for v in xyz) or not (
                abs(xyz[0])<=X_LIMIT and abs(xyz[1])<=Y_LIMIT and .035<=xyz[2]<=Z_LIMIT):
            raise ValueError("out-of-workspace coordinates")
        if self.game.completed or self.game.timed_out:
            return
        current = self.joints()[:3]
        dt = max(abs(a-b)/(1.65 if j<2 else .82) for j,(a,b) in enumerate(zip(current,xyz)))
        self.action = {"tool":"move","target_m":xyz}
        self.game.emit("command", **self.action)
        self._set_arm(xyz)
        self._step(round((dt+.14)*HZ))

    def grip(self, closed):
        if self.game.completed or self.game.timed_out:
            return
        self.action = {"tool":"grasp" if closed else "release"}
        self.game.emit("command", **self.action)
        self._set_jaws(CLOSED if closed else OPEN)
        self._step(110)

    def wait(self, seconds):
        if self.game.completed or self.game.timed_out:
            return
        if not math.isfinite(seconds) or not 0<=seconds<=60:
            raise ValueError("wait in [0,60] s")
        self.action = {"tool":"wait","seconds":seconds}
        self.game.emit("command",**self.action)
        self._step(round(seconds*HZ))

    def _record_frame(self, raw=None, held=None, final=False):
        if self.record is None and self.frame_sink is None:
            return
        if raw is None or held is None:
            raw,held,_ = self._contacts()
        def label(b):
            if b==self.tool:
                return "gantry"
            if b==self.selector:
                return "recipe_selector"
            if b in self.items:
                return self.items[b]["name"]
            return next((f"pad:{n}" for n,k in self.pads.items() if k==b),f"static:{b}")
        xyz = self.call("getJointStates",self.tool,range(5))
        block = {"t":round(self.steps*STEP,4),"action":self.action,
                 "joints_m":[round(s[0],5) for s in xyz],
                 "joint_vel_m_s":[round(s[1],5) for s in xyz],
                 "joint_motor_N":[round(s[3],5) for s in xyz],
                 "held":[label(b) for b in sorted(held)],
                 "pieces":{a["name"]:{"kind":a["kind"],"pose":self.call("getBasePositionAndOrientation",b),
                             "velocity":self.call("getBaseVelocity",b)}
                           for b,a in sorted(self.items.items())},
                 "contacts":[[label(c[1]),label(c[2]),c[3],c[4],list(c[5]),list(c[7]),round(c[9],4)]
                             for c in raw if c[1] in self.items or c[2] in self.items or
                             c[1]==self.tool or c[2]==self.tool],
                 "selector_joint_m":round(self.call("getJointState",self.selector,0)[0],5),
                 "belt_recipe_configured":self.game.belt_configured,
                 "source_score":self.game.produced["belt"],
                 "benchmark_score":self.game.score,
                 "events": self.game.events[self.mask_n:] if hasattr(self,"mask_n") else self.game.events[:],
                 "camera": {view: {"eye_m": eye, "look_at_m": target, "fov_deg": fov}
                            for view in ("overview","wrist","shop")
                            for eye,target,fov in (self.camera(view),)}}
        self.mask_n = len(self.game.events)
        if self.record is not None:
            self.record.write(json.dumps(block,separators=(",",":"))+"\n")
        if self.frame_sink is not None and (final or self.steps%60==0):
            self.frame_sink(self,block)

    def camera(self, view):
        if view=="wrist":
            x,y,z=self.joints()[:3]
            # Rigid mount offset from the translating bridge; the oblique
            # axis points below the jaws, not through the carriage beam.
            eye=(x+.17,y-.23,z+.10)
            target=(x,y,max(.025,z-.08))
            fov=65
        elif view=="shop":
            eye=(1.49,-1.53,1.24)
            target=(-.16,.04,.095)
            fov=51
        else:
            eye=(0,-.14,2.7)
            target=(0,0,0)
            fov=37
        return eye,target,fov

    def rgb(self, w, h, view="overview"):
        eye,target,fov=self.camera(view)
        v=p.computeViewMatrix(eye,target,(0,1,0))
        proj=p.computeProjectionMatrixFOV(fov,w/h,.04,6.)
        _,_,rgba,_,_=self.call("getCameraImage",w,h,v,proj,renderer=p.ER_TINY_RENDERER,
                                shadow=1,lightDirection=(-1,-2,4),lightColor=(1,.97,.91),
                                lightAmbientCoeff=.62,lightDiffuseCoeff=.70,
                                flags=p.ER_NO_SEGMENTATION_MASK)
        return rgba.tobytes()

    def observe(self):
        from PIL import Image
        # Robot cameras, public gauge data and proprioception; no object IDs,
        # exact poses, hidden seed, contact state or privileged policy data.
        images={}
        for view in ("overview","wrist"):
            buf=io.BytesIO()
            Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(buf,"JPEG",quality=83)
            images[view]=base64.b64encode(buf.getvalue()).decode("ascii")
        return {"images_jpeg_base64":images,"gantry_xyz_m":[round(v,3) for v in self.joints()[:3]],
                "elapsed_s":round(self.game.t,2),"clock_limit_s":210,
                "produced":dict(self.game.produced), "delivered":self.game.delivered,
                "quota":4, "belt_recipe_configured":self.game.belt_configured,
                "done":self.game.completed or self.game.timed_out}
