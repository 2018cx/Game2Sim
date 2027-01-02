"""Published Dingo-D chassis carries the native Panda in a live Bullet multibody."""
import math
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

import pybullet as p
import pybullet_data

from env.panda import FINGERS as NATIVE_FINGERS, MOVABLE as NATIVE_MOVABLE, TCP as NATIVE_TCP
from env.panda import OPEN, CLOSED, MAX_FINGER_SPEED, FINGER_FORCE

START_X = -.24
DOCK_X = -.095
X_RANGE = (-.26, -.079)
YAW_RANGE = (-.06, .06)
BASE_Z = .016
MOUNT_Z = .097
DRIVE_SPEED = .16
DRIVE_FORCE = 115.
TURN_SPEED = .25
TURN_TORQUE = 30.
FINGERS = (11, 12)
TCP = 13
ARM = tuple(range(2, 9))
MOVABLE = ARM + FINGERS
SELF_LINKS_6_8 = (8, 10)

def deck_urdf(path):
    panda = Path(pybullet_data.getDataPath()) / "franka_panda"
    assets = Path(__file__).resolve().with_name("dingo")
    factory = ET.fromstring(f"""<robot name="clearpath_dingo_d_franka_panda">
    <link name="floor_drive_reference"><inertial><mass value="0"/><inertia ixx="1" ixy="0" ixz="0" iyy="1" iyz="0" izz="1"/></inertial></link>
    <link name="forward_frame"><inertial><mass value=".01"/><inertia ixx=".001" ixy="0" ixz="0" iyy=".001" iyz="0" izz=".001"/></inertial></link>
    <joint name="longitudinal_differential_drive" type="prismatic"><parent link="floor_drive_reference"/><child link="forward_frame"/><axis xyz="1 0 0"/><origin xyz="0 0 {BASE_Z}"/><limit lower="{X_RANGE[0]}" upper="{X_RANGE[1]}" velocity="{DRIVE_SPEED}" effort="{DRIVE_FORCE}"/><dynamics damping=".15"/></joint>
    <link name="clearpath_dingo_d">
      <inertial><origin xyz="0 0 .034"/><mass value="10.222"/><inertia ixx=".2216" ixy="0" ixz="0" iyy=".2458" iyz="0" izz=".4474"/></inertial>
      <visual><geometry><mesh filename="{assets/'diff_chassis.obj'}"/></geometry></visual>
      <collision><geometry><mesh filename="{assets/'diff_chassis_collision.stl'}"/></geometry></collision>
    </link>
    <joint name="differential_drive_heading" type="revolute"><parent link="forward_frame"/><child link="clearpath_dingo_d"/><axis xyz="0 0 1"/><limit lower="{YAW_RANGE[0]}" upper="{YAW_RANGE[1]}" velocity="{TURN_SPEED}" effort="{TURN_TORQUE}"/><dynamics damping=".12"/></joint>
    </robot>""")
    deck = factory.find("link[@name='clearpath_dingo_d']")
    # Wheel positions/radii and caster follow the pinned Dingo-D xacro.
    # Contacts are live; longitudinal motor models bounded traction, not wheel spin.
    for y in (.2261616, -.2261616):
        deck.append(ET.fromstring(f'<visual><origin xyz=".0989838 {y} .0345"/><geometry><mesh filename="{assets/"wheel.stl"}"/></geometry><material name="dingo_black"><color rgba=".10 .10 .11 1"/></material></visual>'))
        deck.append(ET.fromstring(f'<collision><origin xyz=".0989838 {y} .0345" rpy="{math.pi/2} 0 0"/><geometry><cylinder radius=".049" length=".02032"/></geometry></collision>'))
    deck.append(ET.fromstring('<collision><origin xyz="-.244 0 -.006"/><geometry><sphere radius=".009"/></geometry></collision>'))
    native = ET.parse(panda/"panda.urdf").getroot()
    for geom in native.iter("mesh"):
        geom.set("filename", str(panda/geom.get("filename").removeprefix("package://")))
    # Merge Panda link0 rigidly into the chassis link; changes neither arm
    # topology nor its geometry. Rebase the linked native mounts at tabletop z.
    donor = native.find("link[@name='panda_link0']")
    for element in donor:
        if element.tag not in ("visual","collision"): continue
        origin=element.find("origin")
        if origin is None: origin=ET.SubElement(element,"origin")
        x,y,z=map(float,origin.get("xyz","0 0 0").split())
        origin.set("xyz", f"{x} {y} {z+MOUNT_Z}")
        deck.append(element)
    native.remove(donor)
    for j in native.findall("joint"):
        parent=j.find("parent")
        if parent is not None and parent.get("link")=="panda_link0":
            parent.set("link","clearpath_dingo_d")
            origin=j.find("origin")
            if origin is None: origin=ET.SubElement(j,"origin")
            x,y,z=map(float,origin.get("xyz","0 0 0").split())
            origin.set("xyz", f"{x} {y} {z+MOUNT_Z}")
    factory.extend(native)
    ET.ElementTree(factory).write(path, encoding="utf-8", xml_declaration=True)
    return panda/"panda.urdf"

class DingoPanda:
    def __init__(self, call):
        self.call = call
        with tempfile.TemporaryDirectory(prefix="factorio-dingo-") as tmp:
            path = str(Path(tmp)/"mobile.urdf")
            scratch_urdf = deck_urdf(path)
            self.body = call("loadURDF", path, useFixedBase=True,
                flags=p.URDF_USE_INERTIA_FROM_FILE | p.URDF_USE_SELF_COLLISION | p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT)
        assert call("getJointInfo",self.body,TCP)[1] == b"panda_grasptarget_hand"
        call("setCollisionFilterPair",self.body,self.body,*SELF_LINKS_6_8,0)
        call("changeDynamics",self.body,-1,maxJointVelocity=2.10)
        call("changeDynamics",self.body,1,lateralFriction=.201,spinningFriction=.005,
             rollingFriction=.001,restitution=0.)
        sync=call("createConstraint",self.body,FINGERS[0],self.body,FINGERS[1],
                  p.JOINT_GEAR,(1,0,0),(0,0,0),(0,0,0))
        call("changeConstraint",sync,gearRatio=-1,erp=.1,maxForce=20)
        self.scratch=p.connect(p.DIRECT)
        self.ik=p.loadURDF(str(scratch_urdf),useFixedBase=True,
            flags=p.URDF_IGNORE_VISUAL_SHAPES|p.URDF_IGNORE_COLLISION_SHAPES,physicsClientId=self.scratch)
        self.ll=[call("getJointInfo",self.body,j)[8] for j in MOVABLE]
        self.ul=[call("getJointInfo",self.body,j)[9] for j in MOVABLE]
        for finger in FINGERS:
            call("changeDynamics",self.body,finger,lateralFriction=1.0,spinningFriction=.015,frictionAnchor=0,
                 restitution=0.,contactStiffness=8000,contactDamping=80)
        call("resetJointState",self.body,0,START_X)
        self.drive(START_X,0.)
    def close(self):
        p.disconnect(self.scratch)
    def base_state(self):
        return self.call("getJointStates",self.body,[0,1])
    def drive(self,x,yaw):
        for j,t,force,speed in ((0,x,DRIVE_FORCE,DRIVE_SPEED),(1,yaw,TURN_TORQUE,TURN_SPEED)):
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,
                      targetPosition=t,force=force,maxVelocity=speed,positionGain=.20,velocityGain=1.)
    def solve(self, xyz, yaw=None):
        a = math.atan2(xyz[1],xyz[0]) if yaw is None else yaw
        (bx,_,_,_),(btheta,_,_,_)=self.base_state()
        c,s=math.cos(btheta),math.sin(btheta)
        dx=xyz[0]-bx
        v=(c*dx+s*xyz[1],-s*dx+c*xyz[1],xyz[2]-BASE_Z-MOUNT_Z)
        aq=math.atan2(v[1],v[0])
        q0=[aq,-.4,0,-2.4,0,2.1,.785]+[OPEN,OPEN]
        for j,w in zip(NATIVE_MOVABLE,q0): p.resetJointState(self.ik,j,w,physicsClientId=self.scratch)
        orient=p.getQuaternionFromEuler((math.pi,0,a-btheta))
        for _ in range(3):
            q=p.calculateInverseKinematics(self.ik,NATIVE_TCP,v,orient,lowerLimits=self.ll,
                upperLimits=self.ul,jointRanges=[u-l for u,l in zip(self.ul,self.ll)],
                restPoses=q0,maxNumIterations=140,residualThreshold=.00001,physicsClientId=self.scratch)
            for j,w in zip(NATIVE_MOVABLE,q): p.resetJointState(self.ik,j,w,physicsClientId=self.scratch)
        error = math.dist(p.getLinkState(self.ik,NATIVE_TCP,physicsClientId=self.scratch)[4],v)
        if error>.008: raise ValueError(f"unreachable Cartesian target: {xyz}, error {error:.3f}")
        return q[:7]
    def reset(self,xyz):
        q=self.solve(xyz)
        for j,v in zip(MOVABLE,[*q,OPEN,OPEN]): self.call("resetJointState",self.body,j,v)
        self.set(q)
        self.jaws(OPEN)
    def set(self,q):
        for i,(j,desired) in enumerate(zip(ARM,q)):
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,targetPosition=desired,
                      force=87. if i<4 else 12.,maxVelocity=1.9,positionGain=.25,velocityGain=1.)
    def jaws(self,q):
        for j in FINGERS:
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,targetPosition=q,
                      force=FINGER_FORCE,maxVelocity=MAX_FINGER_SPEED,positionGain=.4,velocityGain=1.)
    def position(self):
        return self.call("getLinkState",self.body,TCP,computeForwardKinematics=1)[4]
    def joints(self):
        return self.call("getJointStates",self.body,MOVABLE)
