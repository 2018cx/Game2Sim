"""Evaluator-only, outside the player packet. Public camera/gauge+read-only location adapter."""
import math

def geometry(sim):
 def axis(tag,sign):
  x,y=sim.xy[tag];r=math.hypot(x,y);return [sign*x/r,sign*y/r,0.0]
 def mechanism(n,b,tag,sign):
  ji=sim.call('getJointInfo',b,0)
  return {'handle_xyz_m':[float(v) for v in sim.mechanism_handle(n)],'travel_axis_world':axis(tag,sign),'joint_travel_m':float(sim.call('getJointState',b,0)[0]),'joint_range_m':[float(ji[8]),float(ji[9])]}
 return {'pads_xyz_m':{k:[float(v[0]),float(v[1]),.038] for k,v in sim.xy.items()},
         'items':[{'id':a['name'],'kind':a['kind'],'center_xyz_m':[float(v) for v in sim.pos(b)]} for b,a in sorted(sim.items.items())],
         'mechanisms':{'hatch':mechanism('hatch',sim.hatch,'fuel',1),'drawer':mechanism('drawer',sim.drawer,'plate_out',-1),
                       'selector':{'center_xyz_m':[.4,0.,.072],'travel_axis_world':[0.,0.,-1.],'joint_travel_m':float(sim.call('getJointState',sim.selector,0)[0]),'joint_range_m':[float(sim.call('getJointInfo',sim.selector,0)[8]),float(sim.call('getJointInfo',sim.selector,0)[9])]}},
         'conveyor':{'pickup_xy_m':sim.xy['belt_out1'],'infeed_xy_m':[sim.xy['belt_out1'][i]+.15*sim.conveyor_direction[i] for i in range(2)],'running':sim.conveyor_running,'arrived_visible_ids':sorted(a['name'] for a in sim.items.values() if a['name'] in sim.conveyor_arrivals)},
         'tcp_xyz_m':[float(v) for v in sim.robot.position()]}

class PlayerAPI:
 def __init__(self,sim):self._sim=sim
 def observe(self):return self._sim.observe()
 def geometry(self):return geometry(self._sim)
 def move(self,x,y,z):self._sim.move(x,y,z)
 def grasp(self):self._sim.grip(True)
 def release(self):self._sim.grip(False)
 def wait(self,seconds):self._sim.wait(seconds)
