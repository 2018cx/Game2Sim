"""Alternate uncomposited native camera of the existing evaluated engine bay."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.workshop import Workshop
from env.layout import HOVER
from policies.plans import press
import pybullet as p
from PIL import Image

def render(a,eye,target,path,field=48):
    w,h=1280,800
    v=p.computeViewMatrix(eye,target,(0,0,1))
    pr=p.computeProjectionMatrixFOV(field,w/h,.035,8.)
    _,_,rgba,_,_=a.call("getCameraImage",w,h,v,pr,renderer=p.ER_TINY_RENDERER,
                          shadow=1,lightDirection=(-1,-1.6,2.8),lightAmbientCoeff=.35,
                          lightDiffuseCoeff=.80,lightSpecularCoeff=.24,flags=p.ER_NO_SEGMENTATION_MASK)
    Image.frombytes("RGBA",(w,h),rgba.tobytes()).convert("RGB").save(path)

if __name__=="__main__":
    a=Workshop(81)
    try:
        press(a,"left");press(a,"right")
        x,y,z=a.pos(a.lid)
        a.move(x,y,HOVER);a.move(x,y,z+.034);a.grip(True);a.move(x,y,HOVER)
        assert a.lid in a.scratch()[1]
        x,y=a.xy["box"]
        render(a,(-.55,-.55,.66),(x+.06,y-.03,.17),"evidence/engine-bay.png",48)
        render(a,(-1.25,.87,1.18),(0,-.25,.18),"evidence/vehicle-context.png",63)
    finally:a.close()
