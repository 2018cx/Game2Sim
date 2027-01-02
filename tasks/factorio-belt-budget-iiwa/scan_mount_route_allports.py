"""Native KUKA exact paired workspace screening, *not* trial results."""
from env.factory import Factory
from env.layout import HOVER
import pybullet as p,math,json,resource
w=Factory(41)
try:
 R=w.robot
 # Material and actual mechanical stroke endpoints, including coal previously omitted.
 goals={k:[(*xy,HOVER),(*xy,(HOVER+.071)/2),(*xy,.071)] for k,xy in w.xy.items()}
 fx,fy=w.xy['fuel'];n=math.hypot(fx,fy);ux,uy=fx/n,fy/n;hx,hy,hz=w.mechanism_handle('hatch')
 goals['hatch']=[(hx-.055*ux,hy-.055*uy,.16),(hx-.055*ux,hy-.055*uy,hz),
                 (hx+.137*ux,hy+.137*uy,hz),(hx+.137*ux,hy+.137*uy,.16)]
 px,py=w.xy['plate_out'];n=math.hypot(px,py);ux,uy=px/n,py/n;dx,dy,dz=w.mechanism_handle('drawer')
 goals['drawer']=[(dx,dy,.16),(dx,dy,dz),*((dx-.123*j/4*ux,dy-.123*j/4*uy,dz) for j in range(1,5)),(dx-.123*ux,dy-.123*uy,.16)]
 goals['selector']=[(.4,0,HOVER),(.4,0,.10),(.4,0,.08)]
 mounts=[(-.04,.43,0),(-.02,.43,0),(-.02,.46,0),(-.04,.46,0),(-.01,.445,0),(-.03,.445,0),
         (0,.46,0),(0,.49,0)]
 mounts += [(x,z,yaw) for x,z in [(-.04,.43),(-.02,.46),(-.03,.445),(0,.46)] for yaw in (-math.pi/6, math.pi/6)]
 mounts += [(x,z,yaw) for x,z in [(-.04,.43),(-.02,.46)] for yaw in (-math.pi/2, math.pi/2)]
 for x,z,base_yaw in mounts:
  p.resetBasePositionAndOrientation(R.ik,(x,0,z),p.getQuaternionFromEuler((0,0,base_yaw)),physicsClientId=R.scratch)
  results={}
  # Most difficult material plus coal first, so incomplete candidates are transparent.
  order=['coal','ore4','ore5','selector','hatch','drawer']+[k for k in goals if k not in ('coal','ore4','ore5','selector','hatch','drawer')]
  for name in order:
   points=goals[name]; a,b,_=points[0];rad=math.atan2(b,a)
   yaws=[math.pi/2,rad,rad+math.pi/2,rad-math.pi/2,rad+math.pi,0,-math.pi/2,math.pi]
   if name in ('selector','hatch','drawer'):
    # Current working physical controls use default yaw atan2(target), 
    # not a fixed global orientation. This check accepts same source policy.
    yaws=[None,*yaws]
   best=None
   for yaw in yaws:
    R.fixed_yaw=yaw;R.last_q=None;prior=None;maxstep=0.;margin=math.inf;errmax=0.
    try:
      for xyz in points:
       q=R.solve(xyz)
       if prior:maxstep=max(maxstep,max(abs(a-b) for a,b in zip(q,prior)))
       prior=q
       margin=min(margin,min(min(v-lo,hi-v) for v,lo,hi in zip(q,R.ll,R.ul)))
       actual=p.getLinkState(R.ik,11,physicsClientId=R.scratch)[4]
       errmax=max(errmax,math.dist(actual,xyz))
      candidate={'yaw':None if yaw is None else round(yaw,5),'max_joint_step_rad':round(maxstep,4),'joint_margin_rad':round(margin,4),'max_position_error_m':round(errmax,6)}
      if best is None or (candidate['max_joint_step_rad'],-candidate['joint_margin_rad'])<(best['max_joint_step_rad'],-best['joint_margin_rad']):best=candidate
      if maxstep<.45 and margin>.12:break
    except ValueError:continue
   results[name]=best
  print(json.dumps({'x':x,'z':z,'base_yaw':round(base_yaw,6),'n_pass':sum(v is not None for v in results.values()),'n_total':len(goals),'results':results}),flush=True)
finally:
 w.close();print('peak_kib',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
