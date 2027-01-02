"""Differential-drive base for the named Panda arm, with actual Bullet tire contact."""
import math
import pybullet as p
R=.033
TRACK=.287
MAX_V=.13
MAX_W=.8
TORQUE=2.0
Y_START=-.735
Y_DOCK=-.637
PLATFORM_Z=-.053
Y_MOUNT=.192
Z_MOUNT=.095
YAW=math.pi/2
CARRIER_MASS=25.5

def chassis(a):
    call=a.call
    c,v=a.geom((.1405,.116,.035),(.09,.13,.17,1),(.0,.0,.085))
    wc=call('createCollisionShape',p.GEOM_CYLINDER,radius=R,height=.032,
            collisionFrameOrientation=p.getQuaternionFromEuler((math.pi/2,0,0)))
    wv=call('createVisualShape',p.GEOM_CYLINDER,radius=R,length=.032,
            visualFrameOrientation=p.getQuaternionFromEuler((math.pi/2,0,0)),rgbaColor=(.035,.035,.035,1))
    sc=call('createCollisionShape',p.GEOM_SPHERE,radius=.017)
    sv=call('createVisualShape',p.GEOM_SPHERE,radius=.017,rgbaColor=(.20,.22,.23,1))
    car=call('createMultiBody',baseMass=CARRIER_MASS,baseCollisionShapeIndex=c,baseVisualShapeIndex=v,
             basePosition=(0,Y_START,PLATFORM_Z+.001),
             baseOrientation=p.getQuaternionFromEuler((0,0,YAW)),
             baseInertialFramePosition=(-.085,0,.055),
             linkMasses=[.11,.11,.018,.018],linkCollisionShapeIndices=[wc,wc,sc,sc],
             linkVisualShapeIndices=[wv,wv,sv,sv],
             linkPositions=[(0,TRACK/2,R),(0,-TRACK/2,R),(.105,0,.018),(-.115,0,.018)],
             linkOrientations=[(0,0,0,1)]*4,linkInertialFramePositions=[(0,0,0)]*4,
             linkInertialFrameOrientations=[(0,0,0,1)]*4,linkParentIndices=[0]*4,
             linkJointTypes=[p.JOINT_REVOLUTE,p.JOINT_REVOLUTE,p.JOINT_FIXED,p.JOINT_FIXED],
             linkJointAxis=[(0,1,0),(0,1,0),(0,0,0),(0,0,0)])
    for i in range(2):
        call('changeDynamics',car,i,lateralFriction=1.3,rollingFriction=.002,
             spinningFriction=.002,maxJointVelocity=7.8)
    for i in (2,3):call('changeDynamics',car,i,lateralFriction=.025,rollingFriction=.001)
    return car

def command(a,v,w):
    for i,sgn in enumerate((-1,1)):
        q=(v+sgn*w*TRACK/2)/R
        a.call('setJointMotorControl2',a.chassis,i,p.VELOCITY_CONTROL,targetVelocity=q,force=TORQUE)

def base_pose(a):
    com,orn=a.call('getBasePositionAndOrientation',a.chassis)
    pos=p.multiplyTransforms(com,orn,(.085,0,-.055),(0,0,0,1))[0]
    return pos,orn

def mount_pose(a):
    pos,orn=base_pose(a)
    return p.multiplyTransforms(pos,orn,(Y_MOUNT,0,Z_MOUNT),p.getQuaternionFromEuler((0,0,-YAW)))

def base_state(a):
    pos,orn=base_pose(a); vel,omega=a.call('getBaseVelocity',a.chassis)
    return {'position_m':pos,'quaternion':orn,'velocity_m_s':vel,'angular_velocity_rad_s':omega,
            'wheels':a.call('getJointStates',a.chassis,[0,1])}
