"""Reproduce metric measurements in a separate empty Bullet cell."""
import json, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pybullet as p
from env.layout import PAD_TOP, TOKEN_Z, coordinates
from env.mobile import DingoPanda, DOCK_X, DRIVE_SPEED, DRIVE_FORCE, TURN_SPEED, TURN_TORQUE, OPEN, CLOSED, FINGERS, START_X

def main():
    cid=p.connect(p.DIRECT)
    def call(fn,*args,**kw): return getattr(p,fn)(*args,physicsClientId=cid,**kw)
    hz=240
    call("setGravity",0,0,-9.81); call("setTimeStep",1/hz)
    call("setPhysicsEngineParameter",numSolverIterations=80,deterministicOverlappingPairs=1)
    def box(mass,half,xyz):
        shape=call("createCollisionShape",p.GEOM_BOX,halfExtents=half)
        return call("createMultiBody",mass,shape,-1,xyz)
    floor=box(0,(1.29,.79,.035),(0,0,-.035))
    r=DingoPanda(call); r.reset((.16,0,.31))
    samples=[]
    def step(n):
        for _ in range(n):
            call("stepSimulation")
            samples.append(r.base_state())
    step(60)
    def stats():
        return {"v_m_s":max(abs(s[0][1]) for s in samples),"traction_N":max(abs(s[0][3]) for s in samples),
                "yaw_rad_s":max(abs(s[1][1]) for s in samples),"yaw_torque_Nm":max(abs(s[1][3]) for s in samples)}
    r.drive(DOCK_X,0); samples.clear(); step(440)
    dock={"s":440/hz,"x_m":r.base_state()[0][0],"dx_m":r.base_state()[0][0]-START_X,"tcp_m":r.position(),**stats()}
    r.drive(DOCK_X,.04); samples.clear(); step(220)
    steer={"s":220/hz,"yaw_rad":r.base_state()[1][0],**stats()}
    r.drive(DOCK_X,0); step(220)
    reaches={}
    for z in (.061,.235,.35):
        errors=[]
        for x,y in [*coordinates(41).values(),(.40,0)]:
            try:r.solve((x,y,z))
            except ValueError as e:errors.append(str(e))
        reaches[str(z)]={"reachable":21-len(errors),"targets":21,"errors":errors}
    def move(xyz, step_fn=step):
        q=r.solve(xyz); r.set(q); step_fn(300)
    # Same mass/diameter, source contact friction and physical support.
    x,y=.457,0.
    stand=box(0,(.055,.055,PAD_TOP/2),(x,y,PAD_TOP/2))
    cu=call("createCollisionShape",p.GEOM_CYLINDER,radius=.023,height=2*TOKEN_Z)
    part=call("createMultiBody",.06,cu,-1,(x,y,PAD_TOP+TOKEN_Z+.0008))
    call("changeDynamics",part,-1,lateralFriction=1.0,spinningFriction=.015,frictionAnchor=0,
         rollingFriction=.02,restitution=0,contactStiffness=8000,contactDamping=80)
    move((x,y,.235)); move((x,y,.061))
    r.jaws(CLOSED); step(216)
    contacts=call("getContactPoints",r.body,part)
    forces={str(j):sum(c[9] for c in contacts if c[3]==j) for j in FINGERS}
    span=sum(s[0] for s in r.joints()[-2:])
    p0=call("getBasePositionAndOrientation",part)[0]
    move((x,y,.235)); p1=call("getBasePositionAndOrientation",part)[0]
    r.jaws(OPEN); step(216)
    p2=call("getBasePositionAndOrientation",part)[0]
    opening=sum(s[0] for s in r.joints()[-2:])
    # Ramp an actual horizontal load on the same 60 g cylinder on bare floor.
    call("removeBody",stand)
    call("resetBasePositionAndOrientation",part,(.55,.45,TOKEN_Z+.0008),(0,0,0,1))
    call("resetBaseVelocity",part,(0,0,0),(0,0,0))
    step(200)
    force_breakaway=None
    for i in range(241):
        force=i*.005
        call("applyExternalForce",part,-1,[force,0,0],call("getBasePositionAndOrientation",part)[0],p.WORLD_FRAME)
        step(1)
        if call("getBaseVelocity",part)[0][0]>.005:
            force_breakaway=force; break
    # Measure dock motor speed with verified same-mass load in fingers too.
    out={"free_dock":dock,"steer":steer,"reaches":reaches,"grip_normal_N":forces,
         "full_opening_m":opening,"held_gap_m":span,"weight_N":.06*9.81,"part_height_grip_m":p0[2],
         "part_height_lifted_m":p1[2],"part_height_release_m":p2[2],"grasp_s":216/hz,
         "release_s":216/hz,"separate_floor_breakaway_N":force_breakaway,
         "command_caps":{"forward_m_s":DRIVE_SPEED,"forward_N":DRIVE_FORCE,"yaw_rad_s":TURN_SPEED,"yaw_Nm":TURN_TORQUE}}
    print(json.dumps(out,indent=2))
    r.close(); p.disconnect(cid)

if __name__=="__main__":main()
