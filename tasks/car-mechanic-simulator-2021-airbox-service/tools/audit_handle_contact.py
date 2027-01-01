'''Check actual lid's two parallel gripped visual box faces using native collision rays.'''
import json,math,random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.workshop import Workshop
import pybullet as p
r=random.Random(81);a=Workshop(81);samples=[]
try:
 pos,ori=a.call('getBasePositionAndOrientation',a.lid)
 # Same analytic visual box as env.visuals.part_shape, lid handle center Z .034,
 # half extents (.030,.027,.023). Sample only interior of actual opposing
 # gripped Y faces, excluding silhouette and base-cover intersection.
 for side in (-1,1):
  for _ in range(500):
   x=r.uniform(-.025,.025);z=r.uniform(.020,.052)
   local0=(x,side*.090,z);local1=(x,side*(-.010),z)
   a0=p.multiplyTransforms(pos,ori,local0,(0,0,0,1))[0];a1=p.multiplyTransforms(pos,ori,local1,(0,0,0,1))[0];samples.append((a0,a1,.090-.027))
 hits=a.call('rayTestBatch',[s[0] for s in samples],[s[1] for s in samples],numThreads=1);errs=[];miss=0
 for s,h in zip(samples,hits):
  if h[0]!=a.lid:miss+=1;continue
  errs.append(abs(math.dist(s[0],s[1])*h[2]-s[2]))
 out={'seed':81,'actual_body':'lid','region':'interior of two parallel analytic visual handle faces (excluding silhouettes/base junction)','samples':len(samples),'same_body_hits':len(errs),'miss_or_other_body':miss,'max_absolute_difference_m':max(errs),'above_3mm':sum(x>.003 for x in errs),'note':'This is a targeted analytic face-to-native-collision check; the general rendered-depth ray audit retains silhouette outliers.'};print(json.dumps(out,indent=2))
finally:a.close()
