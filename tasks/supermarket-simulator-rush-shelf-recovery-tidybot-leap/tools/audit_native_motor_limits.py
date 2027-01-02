import argparse,csv,json,math
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--table',required=True);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',required=True);a=p.parse_args();out=[]
for r in csv.DictReader(open(a.table)):
 if int(r['seed'])!=a.seed:continue
 q=json.loads(r['notes'].split('native per-tick motor audit=',1)[1]);v=dict(zip(q['controlled_joint_names'],q['max_abs_joint_velocity']));lo=dict(zip(q['controlled_joint_names'],q['min_joint_pos']));hi=dict(zip(q['controlled_joint_names'],q['max_joint_pos']));exc=dict(zip(q['controlled_joint_names'],q['max_abs_joint_limit_excursion']));force=dict(zip(q['controlled_actuator_names'],q['max_abs_actuator_force']));
 assert q['native_physics_ticks']>0 and q['peak_planar_base_speed_mps']<=.30+1e-6
 if a.model=='tiago':
  vlimit=dict(zip([f'arm_{j}_joint' for j in range(1,8)],[1.95,1.95,2.35,2.35,1.95,1.76,1.76]));vlimit.update({'torso_lift_joint':.05,'gripper_left_finger_joint':.05,'gripper_right_finger_joint':.05})
  for n,limit in vlimit.items():assert v[n]<=limit+1e-6,(r['condition'],n,v[n],limit)
  for n in ('gripper_left_finger_joint','gripper_right_finger_joint'):assert lo[n]>=-1e-6 and hi[n]<=.04+1e-6,(r['condition'],n,lo[n],hi[n])
  assert not any(x>1e-6 for x in exc.values()),(r['condition'],exc)
  for j,limit in enumerate([43,43,26,26,3,6.6,6.6],1):assert force[f'arm_position_{j}_position']<=limit+1e-6
  for key,limit in {'base_x_cmd':175,'base_y_cmd':175,'base_yaw_cmd':18,'torso_lift_joint_position':500,'gripper_left_finger_position':5.197,'gripper_right_finger_position':5.197,'head_1_joint_position':5.197,'head_2_joint_position':5.197}.items():assert force[key]<=limit+1e-6
 elif a.model=='leap':
  for j in range(1,8):assert v[f'joint_{j}']<=(1.3963 if j<=4 else 1.2218)+1e-6,(r['condition'],j,v[f'joint_{j}'])
  for j in range(1,8):assert force[f'joint_{j}']<=(38. if j<=4 else 9.)+1e-6
  # LEAP primary motor vendor at 5V: 81rpm no load, .93Nm stall.
  # The simulation intentionally uses the lower .42Nm per-motor force cap.
  # This is peak envelope only, not a claim about continuous torque.
  for n,x in v.items():
   if n.startswith('h_'):assert x<=81*2*math.pi/60+1e-6,(r['condition'],n,x)
  for n,x in force.items():
   if n.startswith('h_'):assert x<=.42+1e-6,(r['condition'],n,x)
  assert not any(x>1e-6 for x in exc.values()),(r['condition'],exc)
 elif a.model=='stretch':
  assert v['joint_lift']<=.15+1e-6 and sum(v[f'joint_arm_l{i}'] for i in range(4))<=.195+1e-6
  assert not any(x>1e-6 for x in exc.values()),(r['condition'],exc)
  signed=dict(zip(q['controlled_actuator_names'],zip(q['min_actuator_force'],q['max_actuator_force'])))
  for k,(l,h) in {'base_x_cmd':(-58,58),'base_y_cmd':(-58,58),'base_yaw_cmd':(-6.5,6.5),'lift':(-55.8,38.1),'arm':(-39.5,56.3),'wrist_yaw':(-4.5,4.5),'wrist_pitch':(-5,5),'wrist_roll':(-5,5),'gripper':(-35,35),'head_pan':(-4,4),'head_tilt':(-4,4)}.items():assert signed[k][0]>=l-1e-6 and signed[k][1]<=h+1e-6,(r['condition'],k,signed[k],(l,h))
 else: raise ValueError(a.model)
 out.append({'condition':r['condition'],'seed':a.seed,'exact_runtime_digest':r['code'],'native_motor_audit':q,'documented_primary_limits_checked':True})
assert len(out)==4
Path(a.out).write_text(json.dumps(out,indent=2)+'\n')
