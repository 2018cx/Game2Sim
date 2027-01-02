"""Player-only bounded native target interface; does not change benchmark scoring.

A player sees only observe(), move(), grip(), wait(). The optional roll target
is a physical end-effector orientation affordance, not a symbolic game action.
The runner validates generated scripts separately to prohibit private attributes.
"""
import math
class Player:
    def __init__(self,native):
        self._native=native
        self._nominal=tuple(native.orientation)
    def observe(self):
        from env.workshop import EE
        obs=self._native.observe()
        measured=self._native.call('getLinkState',self._native.tool,EE,computeForwardKinematics=True)[5]
        obs['actual_wrist_orientation_xyzw']=list(measured)
        obs['public_cartesian_roll_offset_limits_rad']=[-.35,.35]
        return obs
    def move(self,x,y,z,roll_offset_rad=0.):
        import pybullet as p
        vals=[float(x),float(y),float(z),float(roll_offset_rad)]
        if not all(math.isfinite(v) for v in vals) or abs(vals[3])>.35:
            raise ValueError('Non-finite Cartesian target or wrist-roll offset outside ±0.35 rad')
        n=self._native
        r,q,yaw=p.getEulerFromQuaternion(self._nominal)
        # Only the native IK orientation target is set. No joint/body pose,
        # velocity, clock, reward, or object state is written here.
        n.orientation=p.getQuaternionFromEuler((r+vals[3],q,yaw))
        try:return n.move(*vals[:3])
        finally:n.orientation=self._nominal
    def grip(self,closed,effort_N=None):
        if not isinstance(closed,bool):raise ValueError('closed must be bool')
        return self._native.grip(closed,effort_N)
    def wait(self,seconds):return self._native.wait(seconds)
