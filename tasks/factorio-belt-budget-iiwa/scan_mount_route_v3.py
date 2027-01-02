from env.factory import Factory
from env.layout import HOVER
import pybullet as p,math,json,resource
w=Factory(41)
try:
 R=w.robot; fx,fy=w.xy['fuel'];n=math.hypot(fx,fy);u=(fx/n,fy/n)
 # Four risky far ports plus actuator approach; exact task coordinates.
 goals={k:[(*w.xy[k], HOVER),(*w.xy[k],.060954623345708+.010)] for k in ['ore0','ore1','ore2','ore3','ore4','ore5','ship0','ship1','ship2','ship3']}
 goals['hatch']=[(fx-.125*u[0],fy-.125*u[1],.16),(fx-.125*u[0],fy-.125*u[1],.11)]
 goals['drawer']=[(.235,-.214,.16),(.235,-.214,.062)]
 goals['selector']=[(.4,0,HOVER),(.4,0,.08)]
 for x,z in [(0,.46),(.02,.46),(.04,.46),(0,.49),(.02,.49),(.04,.49),(.04,.52)]:
  p.resetBasePositionAndOrientation(R.ik,(x,0,z),(0,0,0,1),physicsClientId=R.scratch); results={}
  for name,points in goals.items():
   a,b,_=points[0];rad=math.atan2(b,a)
   candidates=[math.pi/2,rad,rad+math.pi/2,rad-math.pi/2,rad+math.pi,0,-math.pi/2,math.pi]
   # hatch initial yaw may be benchmark-specific: broad candidate search avoids false negatives.
   for yaw in candidates:
    R.fixed_yaw=yaw;R.last_q=[0.05762,1.36805,-0.31686,-1.67289,1.23812,0.3288,0.34174]
    try:
      for q in points:R.solve(q)
      results[name]=round(yaw,5);break
    except ValueError:continue
   else:results[name]=None
  print(json.dumps({'x':x,'z':z,'n_pass':sum(v is not None for v in results.values()),'results':results}),flush=True)
  if all(v is not None for v in results.values()) and x>=.02:
   break
finally:
 w.close()
 print('peak_kib',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
