"""Observer-only native shape/joint inventory, independently loaded from exact runtime."""
import sys,json,collections,math
from pathlib import Path
folder=Path(sys.argv[1]);out=Path(sys.argv[2]);sys.path.insert(0,str(folder))
from env.factory import Factory
import pybullet as p
s=Factory(42)
try:
 known={s.tool:'named_robot',s.robot.pedestal:'arm_mount',s.hatch:'furnace_hatch',s.drawer:'drawer',s.selector:'spring_selector',s.conveyor:'powered_roller_conveyor'} if hasattr(s.robot,'pedestal') else {s.tool:'named_robot',s.hatch:'furnace_hatch',s.drawer:'drawer',s.selector:'spring_selector',s.conveyor:'powered_roller_conveyor'}
 known.update({bid:'pad:'+tag for tag,bid in s.pads.items() if bid not in known});known.update({bid:'carrier:'+a['kind'] for bid,a in s.items.items()});known.update({b:'rigid_supply_chest_wall' for b in s.chest_walls})
 rows=[];na=set([p.GEOM_PLANE]);geom={p.GEOM_BOX:'box',p.GEOM_SPHERE:'sphere',p.GEOM_CYLINDER:'cylinder',p.GEOM_MESH:'mesh',p.GEOM_CAPSULE:'capsule',p.GEOM_PLANE:'plane'}
 for i in range(s.call('getNumBodies')):
  bid=s.call('getBodyUniqueId',i);vs=s.call('getVisualShapeData',bid);vlinks=collections.defaultdict(list)
  for v in vs:vlinks[v[1]].append({'kind':geom.get(v[2],str(v[2])),'dimensions':list(v[3]),'local_xyz_m':list(v[5]),'color':list(v[7])})
  links=[]
  for link in range(-1,s.call('getNumJoints',bid)):
   c=s.call('getCollisionShapeData',bid,link);dyn=s.call('getDynamicsInfo',bid,link);joint=None
   if link>=0:
    j=s.call('getJointInfo',bid,link);joint={'name':j[1].decode(),'kind':j[2],'range':[j[8],j[9]],'effort':j[10],'velocity':j[11],'damping':j[6],'friction':j[7]}
   cols=[{'kind':geom.get(q[2],str(q[2])),'dimensions':list(q[3]),'local_xyz_m':list(q[5])} for q in c]
   if vlinks[link] or cols or joint:links.append({'link':link,'mass_kg':dyn[0],'surface_friction':dyn[1],'visible_shapes':vlinks[link],'native_collision_shapes':cols,'joint':joint})
  label=known.get(bid,'native_fixed_scene')
  if not any(a['native_collision_shapes'] for a in links) and any(a['visible_shapes'] for a in links):label='flat_mark_on_existing_surface' if all(v['kind']=='box' and min(v['dimensions'])<=.00800001 for l in links for v in l['visible_shapes']) else 'unclassified_visible_contactless'
  rows.append({'body':bid,'label':label,'base_pose_m':s.call('getBasePositionAndOrientation',bid),'links':links})
 summary=collections.Counter(row['label'] for row in rows);bad=[r for r in rows if r['label']=='unclassified_visible_contactless'];out.write_text(json.dumps({'model':folder.name,'seed':42,'counts':summary,'rows':rows,'unclassified_visible_contactless':bad},separators=(',',':'))+'\n');print('native body inventory',folder.name,len(rows),dict(summary),'unclassified',len(bad),flush=True)
 # actual fixture clearance scan: overlap of conveyor with nonpickup pads
 violations=[]
 for name,b in s.pads.items():
  if name=='belt_out1':continue
  for c in s.call('getClosestPoints',s.conveyor,b,0.):
   if c[8]<-.001:violations.append((name,c[3],c[8]))
 print('conveyor nonpickup fixture penetrating >1mm',violations,flush=True)
finally:s.close()
