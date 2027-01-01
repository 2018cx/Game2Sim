"""Actuated manipulator, open-loop tool primitives and camera-only model surface."""
from contextlib import nullcontext
import gzip
import json
import math
from pathlib import Path

from env.graphics import scene_assets
from env.detect import in_scan_zone, shelf_contact
from env.rules import MarketRules
from env.scene import build_layout, world

DT=.004
N_JOINTS=("base_x","base_y","arm_x","arm_y","lift","finger_l","finger_r")
N_CTRL=len(N_JOINTS)
SAFE_Z=1.12
GRIP_Z=.801
STOW=(0.,0.,SAFE_Z)
FRAME_STRIDE=12  # 20.8 snapshots/s


class Market:
    def __init__(self, seed, rules_off=(), recording=None):
        import mujoco
        import numpy as np

        self.mj,self.np=mujoco,np
        self.layout=build_layout(seed)
        self.seed=seed
        self.manifest=tuple(self.layout["manifest"])
        self.model=mujoco.MjModel.from_xml_string(world(seed),assets=scene_assets()[1])
        self.data=mujoco.MjData(self.model)
        self.geoms={i:mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) for i in range(self.model.ngeom)}
        self.rule=MarketRules(tuple(rules_off))
        self.ctrl=np.array([*self.layout["base"],0,0,SAFE_Z,0,0],dtype=float)
        self.ctrl_indices=[self.model.actuator(f"{n}_cmd").id for n in N_JOINTS]
        self.qpos_indices=[self.model.jnt_qposadr[self.model.joint(n).id] for n in N_JOINTS]
        self.cartons=[self.model.body(f"sku_{i}").id for i in range(6)]
        self.carton_qadr=[self.model.jnt_qposadr[self.model.joint(f"free_{i}").id] for i in range(6)]
        self.carton_vadr=[self.model.jnt_dofadr[self.model.joint(f"free_{i}").id] for i in range(6)]
        self.data.qpos[self.qpos_indices]=self.ctrl
        self.data.ctrl[self.ctrl_indices]=self.ctrl
        for _ in range(125):
            mujoco.mj_step(self.model,self.data)
        self.epoch=float(self.data.time)
        self.steps=0
        self.start={"qpos":np.round(self.data.qpos,6).tolist(),"layout":self.layout}
        self.recording=recording
        self.action="reset"
        self.arg=[]
        self.camera_choice="N"
        self.cam_ids={n:self.model.camera(n).id for n in ("N","S","E","W","DOWN","wrist","overview")}
        self.event_cursor=0
        self.shelf_dwell={}
        self.scan_dwell={}
        self.scan_latched=set()
        self.last_hold=set()
        self.renderer=None
        self.write_frame()

    def xyz(self, sku):
        return self.data.xpos[self.cartons[sku]].copy()

    @property
    def base(self):
        return self.data.qpos[self.qpos_indices[:2]].copy()

    @property
    def arm(self):
        return self.data.qpos[self.qpos_indices[2:5]].copy()

    def contacts(self):
        pairs=set()
        for c in self.data.contact:
            a,b=(self.geoms[k] for k in c.geom)
            if a and b:
                pairs.add((a,b))
                pairs.add((b,a))
        return pairs

    def monitor(self):
        pairs=self.contacts()
        holding=set()
        for i in range(6):
            cart=f"carton_{i}"
            if (cart,"finger_left") in pairs and (cart,"finger_right") in pairs:
                holding.add(i)
            p=self.xyz(i)
            v=self.data.qvel[self.carton_vadr[i]:self.carton_vadr[i]+3]
            slot=shelf_contact(i,p,self.layout["slots"],pairs,float(self.np.linalg.norm(v)),i in holding)
            key=(i,slot)
            if slot==i and i not in self.rule.stocked:
                self.shelf_dwell[key]=self.shelf_dwell.get(key,0)+1
                if self.shelf_dwell[key]>=10:
                    self.rule.stock(i,slot)
            else:
                self.shelf_dwell[(i,i)]=0
            if self.action=="scan" and in_scan_zone(p,i in holding):
                self.scan_dwell[i]=self.scan_dwell.get(i,0)+1
                if self.scan_dwell[i]>=5 and i not in self.scan_latched:
                    self.scan_latched.add(i)
                    self.rule.scan(i)
            else:
                self.scan_dwell[i]=0
                self.scan_latched.discard(i)
        if holding != self.last_hold:
            for sku in sorted(holding-self.last_hold):
                self.rule.record("grip_contact",sku=sku)
            for sku in sorted(self.last_hold-holding):
                self.rule.record("grip_contact_lost",sku=sku)
            self.last_hold=holding

    def write_frame(self):
        if self.recording is None:
            return
        n=self.np
        contacts=[]
        force=n.zeros(6)
        for i,c in enumerate(self.data.contact):
            self.mj.mj_contactForce(self.model,self.data,i,force)
            contacts.append([self.geoms[c.geom1],self.geoms[c.geom2],round(float(c.dist),6),
                             n.round(c.pos,5).tolist(),n.round(force,5).tolist()])
        row={"t":round(float(self.data.time)-self.epoch,5),"camera":self.camera_choice,
             "act":self.action,"args":self.arg,"qpos":n.round(self.data.qpos,7).tolist(),
             "qvel":n.round(self.data.qvel,7).tolist(),"ctrl":n.round(self.data.ctrl,6).tolist(),
             "camera_pos":n.round(self.data.cam_xpos,6).tolist(),"camera_axes":n.round(self.data.cam_xmat,6).tolist(),
             "body_pos":n.round(self.data.xpos,6).tolist(),"body_quat":n.round(self.data.xquat,7).tolist(),
             "grip_skus":sorted(self.last_hold),"contacts":contacts,"stocked":sorted(self.rule.stocked),
             "paid":sorted(self.rule.paid),"score_cents":self.rule.receipts_cents,
             "events":self.rule.events[self.event_cursor:]}
        self.event_cursor=len(self.rule.events)
        self.recording.write(json.dumps(row,separators=(",",":"))+"\n")

    def advance(self,target, seconds, action, args=(), direction=None):
        if self.rule.over:
            return
        self.action=action
        self.arg=list(args)
        if direction:
            self.camera_choice=direction
        start=self.ctrl.copy()
        target=self.np.array(target,dtype=float)
        if not self.np.all(self.np.isfinite(target)) or not math.isfinite(seconds):
            raise ValueError("actuator commands must be finite")
        count=max(1,math.ceil(seconds/DT))
        if action!="wait":
            self.rule.record("action",action=action)
        for step in range(1,count+1):
            self.ctrl[:]=start+(target-start)*min(1,step/count)
            self.data.ctrl[self.ctrl_indices]=self.ctrl
            self.mj.mj_step(self.model,self.data)
            self.steps+=1
            self.rule.tick(self.steps*DT)
            if not self.rule.over and self.steps%2==0:
                self.monitor()
            if self.steps%FRAME_STRIDE==0 or self.rule.over:
                self.write_frame()
            if self.rule.over:
                break

    def drive(self,x,y):
        limited=(-1.01<=x<=1.01 and -2.30<=y<=1.98)
        if not limited:
            raise ValueError("drive target is outside the shop's actuated aisle")
        dx,dy=x-self.ctrl[0],y-self.ctrl[1]
        cam=("E" if dx>0 else "W") if abs(dx)>abs(dy) else ("N" if dy>0 else "S")
        t=max(abs(dx),abs(dy))/.96+.16
        self.advance([x,y,*self.ctrl[2:]],t,"drive",(x,y),cam)

    def arm_to(self,x,y,z,action="reach"):
        if not(-.80<=x<=.80 and -.63<=y<=.63 and .765<=z<=1.30):
            raise ValueError("mast target outside the reachable volume")
        if action not in ("reach","lift","place","scan"):
            raise ValueError("unknown mast action")
        delta=max(abs(a-b) for a,b in zip((x,y,z),self.ctrl[2:5]))
        cam=("E" if x>0 else "W") if abs(x)>.32 else ("N" if y>=0 else "S")
        self.advance([*self.ctrl[:2],x,y,z,*self.ctrl[5:]],delta/.64+.20,action,(x,y,z),cam)

    def grip(self,closed):
        state=.075 if closed else 0.
        self.advance([*self.ctrl[:5],state,state],.36,"grasp" if closed else "release")

    def wait(self,seconds):
        if not .02<=seconds<=6.0:
            raise ValueError("wait must be .02–6 seconds")
        self.advance(self.ctrl,seconds,"wait")

    def image(self,camera="N", width=640, height=480):
        if camera not in self.cam_ids:
            raise ValueError("use a documented camera")
        if self.renderer is None or (self.renderer.width,self.renderer.height)!=(width,height):
            if self.renderer:
                self.renderer.close()
            self.renderer=self.mj.Renderer(self.model,height=height,width=width)
        self.renderer.update_scene(self.data,camera=camera)
        return self.renderer.render().copy()

    def observe(self,camera="N"):
        from io import BytesIO
        import base64
        from PIL import Image
        from env.rules import URGENT_DEADLINE
        from env.scene import COLOR_NAMES
        if camera not in {"N","E","S","W","DOWN","wrist"}:
            raise ValueError("overview is not available to the agent")
        encoded=BytesIO()
        Image.fromarray(self.image(camera)).save(encoded,format="PNG")
        return {"camera":camera,"png_b64":base64.b64encode(encoded.getvalue()).decode("ascii"),
                "proprioception":{"base_xy_m":self.base.round(4).tolist(),"mast_xyz_m":self.arm.round(4).tolist(),
                                  "jaw_commands_m":self.ctrl[5:].round(4).tolist()},
                "receiving_manifest":[COLOR_NAMES[i] for i in self.manifest],
                "register":{"clock_s":round(self.rule.seconds,3),"urgent_deadline_s":URGENT_DEADLINE,
                            "urgent_ticket":"red","standard_ticket":"purple","stock_placements":len(self.rule.stocked),
                            "paid_tickets":["red" if x==0 else "purple" for x in sorted(self.rule.paid)],
                            "receipts_cents":self.rule.receipts_cents,"complete":self.rule.completed,"ended":self.rule.over}}

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer=None


def output(path):
    if path is None:
        return nullcontext(None)
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    return gzip.open(path,"wt",encoding="utf-8",compresslevel=3)
