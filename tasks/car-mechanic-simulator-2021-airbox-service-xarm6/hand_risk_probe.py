"""Actual native cross-type grip feasibility only; no full task claims."""
import json
from env.workshop import Workshop,FINGERS
from policies.plans import real_grip
from env.mechanisms import hood_handle_xyz,retainer_handle_xyz
a=Workshop(81)
def report(stage,body):
    raw=a.call('getContactPoints',bodyA=a.tool,bodyB=body)
    x={'stage':stage,'tool_xyz':a.ee(),'object_xyz':a.pos(body),'joints':a.joints(),
          'native_joint_info':[a.call('getJointInfo',a.tool,j)[1].decode() for j in FINGERS],
          'actual_contacts':[[c[3],c[4],c[7],c[8],c[9]] for c in raw],'physics_audit':a.speed_audit()}
    print(json.dumps(x),flush=True)
try:
    print('Native model started',a.tool,'actual hand names',a.finger_number,flush=True)
    item=a.stock[0];x,y,z=a.pos(item)
    a.move(x,y,.40);a.move(x,y,z);a.grip(True);report('spare-grasp',item)
    first=item in a.scratch()[1]
    a.move(x,y,.26);a.wait(.15);report('spare-lift',item)
    assert first and item in a.scratch()[1] and a.pos(item)[2]>z+.10,'actual opposed spare grasp/lift absent'
    a.move(x,y,z+.004);a.grip(False);a.wait(.15);a.move(x,y,.40);report('spare-release',item)
    assert item not in a.scratch()[1]
    good=False
    for dz,dy in ((.016,0.),(.010,0.),(.022,0.),(.016,.008),(.016,-.008),(.006,0.)):
        q=a.mech.q('hood');x,y,z=hood_handle_xyz(a.xy,q)
        a.grip(False);a.move(x,y+dy,z+.07);a.move(x,y+dy,z+dz);a.grip(True,'narrow');a.wait(.12)
        report('bonnet-native-grasp dz='+str(dz)+' dy='+str(dy),a.mech.ids['hood'])
        if real_grip(a,'hood'):good=True;break
    assert good,'actual opposed bonnet grasp absent'
    audit=a.speed_audit();assert not any(audit['beyond_manufacturer_limits_counts'])
    assert not any(audit['motor_effort_beyond_counts'])
    print('Native independent LEAP opposed physical grasp feasibility passed; not full task.',flush=True)
finally:a.close()
