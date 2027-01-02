"""Separate benign simulation-only physical customer blocking diagnostic. No reset or state writes."""
import sys,os,math,json,pathlib,collections
role,task,code,out=sys.argv[1:];out=pathlib.Path(out);repo=pathlib.Path(__file__).resolve().parents[2];folder=repo/'tasks'/task;sys.path.insert(0,str(repo/'skills/game2sim/scripts'));import trials
assert trials.code_of(folder,trials.load_task(folder))==code
sys.path.insert(0,str(folder));os.chdir(folder)
from env.market import Market
from policies.plans import sign_press,stow
m=Market(0);M=m.model;d=m.data
result={'role':role,'code':code,'native_seed':0,'customers':[],'contacts':[],'native_motion':[]}
try:
 for i in range(2):
  b=M.body(f'customer_{i}');ids=[g for g in range(M.ngeom) if M.geom_bodyid[g]==b.id]
  result['customers'].append({'name':b.name,'actual_compiled_mass_kg':float(M.body_mass[b.id]),'actual_compiled_inertia':M.body_inertia[b.id].tolist(),'collidable_geoms':[{'name':M.geom(g).name,'contype':int(M.geom_contype[g]),'conaffinity':int(M.geom_conaffinity[g]),'shape':int(M.geom_type[g])} for g in ids],'actual_actuator_forcerange_N':[M.actuator(f'customer_{i}_{axis}_cmd').forcerange.tolist() for axis in ('x','y')]})
 # Identify real contact on current simulation steps by observing native frame
 # callback (no mutation of policy, state, detector, physics, or score).
 old=m.update_motor_audit
 counts=collections.Counter();maxforces={};positions=[]
 def observe():
  old()
  for i,c in enumerate(d.contact):
   a,b=int(c.geom1),int(c.geom2);ba=M.body(int(M.geom_bodyid[a])).name;bb=M.body(int(M.geom_bodyid[b])).name
   if not (ba.startswith('customer_') or bb.startswith('customer_')):continue
   other=bb if ba.startswith('customer_') else ba
   if other=='world' or other.startswith(('customer_','sku_','payment_','day_')):continue
   names=tuple(sorted((M.geom(a).name or f'geom#{a}',M.geom(b).name or f'geom#{b}')))
   f=m.np.zeros(6);m.mj.mj_contactForce(M,d,i,f);force=abs(float(f[0]))
   if force>1e-5:
    counts[names]+=1
    if force>maxforces.get(names,0):
      maxforces[names]=force
      positions.append({'t':float(m.steps*.008),'pair':names,'force_N':force,'customer0_xy':d.body('customer_0').xpos[:2].tolist(),'robot_xy':m.base.tolist(),'robot_target_xy':m.ctrl[:2].tolist(),'native_qpos':d.qpos[m.qpos_indices].tolist()})
 m.update_motor_audit=observe
 sign_press(m)
 for _ in range(10):
  if 0 in m.rule.customer_ready:break
  m.wait(4.)
 result['customer_arrival']={'arrived':0 in m.rule.customer_ready,'actual_xy':d.body('customer_0').xpos[:2].tolist(),'seconds':m.rule.seconds}
 # Reach the actual customer from the permitted central aisle only,
 # while all original physical barriers/hardware limits remain active.
 stow(m)
 for x,yaw in [(-.96,1.8),(-.96,2.0),(-.87,2.15)]:
  try:
   m.drive(x,1.95,yaw)
   before={'base':m.base.tolist(),'customer0':d.body('customer_0').xpos[:2].tolist()}
   m.arm_to(.42,.94,'reach');m.wait(.64)
   after={'base':m.base.tolist(),'customer0':d.body('customer_0').xpos[:2].tolist()}
   result['native_motion'].append({'requested_ext_m':.42,'requested_z_m':.94,'before':before,'after':after})
   m.arm_to(0.,1.20,'lift')
   if counts:break
  except (ValueError,RuntimeError) as e:
   result['native_motion'].append({'unreachable_or_error':str(e)})
 result['contacts']=[{'pair':k,'actual_ticks':v,'peak_normal_force_N':maxforces[k]} for k,v in counts.items()]
 result['actual_contact_snapshots']=positions[-20:]
 result['motor_audit']=m.motor_audit()
finally:m.close()
out.write_text(json.dumps(result,indent=2));print(json.dumps(result))
