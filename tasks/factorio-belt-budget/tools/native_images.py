"""Capture actual unannotated native camera screenshots from a single trial."""
import argparse,base64,io,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from env.factory import Factory
from env.layout import HOVER
from policies.plans import configure,find
import pybullet as p
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("output",type=Path);a=ap.parse_args()
    a.output.mkdir(exist_ok=True,parents=True);s=Factory(41)
    def snap(name,view,w=1280,h=720):
        Image.frombytes("RGBA",(w,h),s.rgb(w,h,view)).convert("RGB").save(a.output/name)
    def custom(name,eye,target,fov):
        w,h=1280,720
        _,_,rgba,_,_=s.call("getCameraImage",w,h,p.computeViewMatrix(eye,target,(0,0,1)),
           p.computeProjectionMatrixFOV(fov,w/h,.04,6.),renderer=p.ER_TINY_RENDERER,shadow=1,
           lightDirection=(-1,-2,4),lightColor=(1,.97,.91),lightAmbientCoeff=.62,
           lightDiffuseCoeff=.70,flags=p.ER_NO_SEGMENTATION_MASK)
        Image.frombytes("RGBA",(w,h),rgba.tobytes()).convert("RGB").save(a.output/name)
    try:
        custom("whole-scene.png",(1.25,-1.42,1.62),(.25,0,.06),48)
        snap("overview.png","overview")
        configure(s)
        b=find(s,"ore","ore3",False);x,y,z=s.pos(b)
        s.move(x,y,HOVER);s.move(x,y,z);s.grip(True);s.move(x,y,HOVER)
        assert b in s._contacts()[1], "capture must actually hold ore"
        custom("robot-working.png",(1.17,-1.36,1.42),(.28,0,.14),46)
        custom("objects-closeup.png",(x+.31,y-.29,.39),(x,y,.15),45)
        frame=s.observe()
        # This is the exact JPEG returned by the model-facing API.
        Image.open(io.BytesIO(base64.b64decode(frame["images_jpeg_base64"]["wrist"]))).save(a.output/"robot-camera.png")
    finally:s.close()
if __name__=="__main__":main()
