"""Independent actual native probe: weight and contact physically compress and recover compliant surfaces."""
from env.workshop import Workshop
from env import compliance
import pybullet as p,json,math
# Paper in the actual full scene. Probe only touches a top pleat on spare.
a=Workshop(81)
def measurement(call,b,j):return float(call("getJointState",b,j)[0])
def compress(call,step,b,j,xyz,mass,extents,steps=160):
  pre=measurement(call,b,j);shape=call("createCollisionShape",p.GEOM_BOX,halfExtents=extents)
  probe=call("createMultiBody",mass,shape,-1,xyz);peak=pre;normal=0.;samples=0
  for _ in range(steps):
    step();peak=min(peak,measurement(call,b,j))
    for c in call("getContactPoints",bodyA=b,bodyB=probe):
      if c[3]==j and c[9]>.001:normal=max(normal,c[9]);samples+=1
  call("removeBody",probe)
  for _ in range(steps):step()
  post=measurement(call,b,j)
  return {"pre_m":pre,"largest_compression_m":pre-peak,"post_m":post,"return_error_m":abs(post-pre),"peak_actual_normal_force_N":normal,"native_contact_samples":samples}
try:
 q=a.compliant["spare0"];b=q["body"];x,y,z=a.pos(b)
 paper=compress(a.call,lambda:a.call("stepSimulation"),b,3,(x,y,z+.023+.004+.008),.026,(.006,.0017,.004))
finally:a.close()
class Fixture:
 def __init__(self):
  self.id=p.connect(p.DIRECT);self.compliant={};self.call("setGravity",0,0,-9.81);self.call("setTimeStep",1/240)
 def call(self,n,*a,**kw):return getattr(p,n)(*a,physicsClientId=self.id,**kw)
 def step(self):compliance.step(self.call,self.compliant);self.call("stepSimulation")
f=Fixture()
try:
 b=compliance.tire(f.call,(0,0,.35),1)
 for _ in range(120):f.step()
 tire=compress(f.call,f.step,b,4,(0,0,.35+.145+.007+.005),.16,(.009,.007,.005))
finally:f.call("disconnect")
result={"paper_slotted_filter_top":paper,"mounted_tire_radial_sector":tire}
print(json.dumps(result,indent=2))
assert paper["native_contact_samples"]>10 and paper["largest_compression_m"]>.001 and paper["return_error_m"]<.001
assert tire["native_contact_samples"]>10 and tire["largest_compression_m"]>.001 and tire["return_error_m"]<.001
