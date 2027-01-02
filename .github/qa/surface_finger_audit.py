"""Bounded actual native pickup and visual surface ray at observed contact points."""
import json,pathlib,sys,math
import numpy as np
from env.market import Market
from policies import plans
m=Market(0);M=m.model;d=m.data;mj=m.mj
role=sys.argv[1];out=[]
try:
 plans.sign_press(m)
 pickup=plans.pickup(m,plans.receiving_hint(m,0))
 m.mj.mj_forward(M,d)
 def geomname(i):return M.geom(i).name or f'g{i}'
 def visual(i):return M.geom_rgba[i,3]>0 and m.visual_option.geomgroup[M.geom_group[i]]
 def ray(i,p,v):
  if M.geom_type[i]==mj.mjtGeom.mjGEOM_MESH:return mj.mj_rayMesh(M,d,i,p,v)
  return mj.mju_rayGeom(d.geom_xpos[i],d.geom_xmat[i],M.geom_size[i],p,v,int(M.geom_type[i]))
 def mesh_dist(i,p):
  mid=int(M.geom_dataid[i]);va=int(M.mesh_vertadr[mid]);nv=int(M.mesh_vertnum[mid]);fa=int(M.mesh_faceadr[mid]);nf=int(M.mesh_facenum[mid])
  v=np.asarray(M.mesh_vert[va:va+nv],dtype=float)@d.geom_xmat[i].reshape(3,3).T+d.geom_xpos[i]
  f=np.asarray(M.mesh_face[fa:fa+nf],dtype=int)
  assert f.min()>=0 and f.max()<nv,(f.min(),f.max(),nv)
  a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];u=b-a;w=c-a;z=p-a
  aa=np.sum(u*u,axis=1);bb=np.sum(u*w,axis=1);cc=np.sum(w*w,axis=1);du=np.sum(z*u,axis=1);dw=np.sum(z*w,axis=1);den=aa*cc-bb*bb
  good=den>1e-20;alpha=np.divide(du*cc-dw*bb,den,out=np.zeros_like(den),where=good);beta=np.divide(dw*aa-du*bb,den,out=np.zeros_like(den),where=good)
  h=a+alpha[:,None]*u+beta[:,None]*w;inside=good&(alpha>=0)&(beta>=0)&(alpha+beta<=1)
  best=np.min(np.linalg.norm(h[inside]-p,axis=1),initial=np.inf)
  for x,y in ((a,b),(b,c),(c,a)):
   q=y-x;den=np.sum(q*q,axis=1);t=np.clip(np.divide(np.sum((p-x)*q,axis=1),den,out=np.zeros_like(den),where=den>1e-20),0,1)
   best=min(best,np.min(np.linalg.norm(x+t[:,None]*q-p,axis=1),initial=np.inf))
  return best
 for c in d.contact:
  a,b=int(c.geom1),int(c.geom2);an,bn=geomname(a),geomname(b)
  if 'carton_0' not in (an,bn):continue
  g=a if bn=='carton_0' else b
  gn=geomname(g)
  if not any(q in gn for q in ('finger_','tiago_left_finger','tiago_right_finger','h_if_tip','h_mf_tip','h_rf_tip','h_th_tip','h_pf_tip')):continue
  bid=int(M.geom_bodyid[g]);bs={bid}
  # Stretch vendor rubber-tip proxy is a child of visible finger link.
  if M.body(bid).name.startswith('rubber_tip_'):bs.add(int(M.body_parentid[bid]))
  vis=[i for i in range(M.ngeom) if int(M.geom_bodyid[i]) in bs and visual(i)]
  outward=np.array(c.frame[:3],dtype=float) if g==a else -np.array(c.frame[:3],dtype=float)
  pos=np.array(c.pos,dtype=float);surface=pos-.5*float(c.dist)*outward
  hits=[]
  # Bidirectional line through the observed actual contact point, within 30mm.
  for sign in (-1,1):
   v=outward*sign;p=surface-v*.03
   for i in vis:
    t=ray(i,p,v)
    if t>=0 and t<=.06:hits.append((abs(float(t)-.03),geomname(i)))
  best=min(hits) if hits else None
  eu=[(float(mesh_dist(i,surface)*1000),geomname(i)) for i in vis if M.geom_type[i]==mj.mjtGeom.mjGEOM_MESH]
  eu=min(eu) if eu else None
  bx=None
  if visible(g) and M.geom_type[g]==mj.mjtGeom.mjGEOM_BOX:
   loc=d.geom_xmat[g].reshape(3,3).T@(surface-d.geom_xpos[g]);q=np.abs(loc)-M.geom_size[g]
   bx=float((np.linalg.norm(np.maximum(q,0)) if np.any(q>0) else -np.max(q))*1000)
  force=np.zeros(6);idx=next(i for i,cc in enumerate(d.contact) if np.array_equal(cc.pos,c.pos) and cc.geom1==c.geom1 and cc.geom2==c.geom2)
  mj.mj_contactForce(M,d,idx,force)
  out.append(dict(contact_geoms=[an,bn],finger_geom=gn,finger_body=M.body(bid).name,native_contact_dist_mm=float(c.dist)*1000,contact_xyz=pos.tolist(),normal_vector=outward.tolist(),normal_force_N=float(force[0]),nearest_visible_surface_along_normal_mm=None if best is None else best[0]*1000,nearest_visual=None if best is None else best[1],nearest_visual_triangle_euclidean_mm=None if eu is None else eu[0],nearest_visual_triangle_geom=None if eu is None else eu[1],same_visible_native_box_surface_distance_mm=bx))
 result={'role':role,'actual_seed':0,'native_time':float(d.time)-m.epoch,'actual_held':list(m.last_hold),'native_contact_measurements':out,'pickup_return':pickup,'method':'genuine current native short physical pickup, current paused post-stow native scene; native contact point and normal cast to actual visible triangles of same finger body or vendor rubber-tip parent. No score claim or runtime edits.'}
 pathlib.Path(sys.argv[2]).write_text(json.dumps(result,indent=2));print(role,len(out),result['actual_held'],[x['nearest_visible_surface_along_normal_mm'] for x in out])
finally:m.close()
