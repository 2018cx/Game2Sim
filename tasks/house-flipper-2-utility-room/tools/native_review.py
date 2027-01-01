"""Six native simulator frames, capturing actual physical work."""
import sys,base64,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.room import Room,LIGHT
from policies.plans import pickup,put,sweep
from PIL import Image
import pybullet as p

def save(a,name,view,quality=(1280,800)):
    w,h=quality
    Image.frombytes('RGBA',(w,h),a.rgb(w,h,view)).convert('RGB').save(Path('evidence')/name)

def save_object(a,name,body):
    w,h=1280,800
    x,y,z=a.pos(body)
    eye=(x+.21,y-.24,z+.16)
    v=p.computeViewMatrix(eye,(x,y,z),(0,0,1))
    proj=p.computeProjectionMatrixFOV(38,w/h,.01,2)
    _,_,rgba,_,_=a.call('getCameraImage',w,h,v,proj,renderer=p.ER_TINY_RENDERER,shadow=1,**LIGHT,flags=p.ER_NO_SEGMENTATION_MASK)
    Image.frombytes('RGBA',(w,h),rgba.tobytes()).convert('RGB').save(Path('evidence')/name)

def main():
    a=Room(101)
    try:
        save(a,'overview.png','overview')
        pickup(a,a.trash[0])
        assert a.trash[0] in a.scratch()[1], 'trash not physically held'
        save_object(a,'handled-object.png',a.trash[0])
        put(a,*a.layout['slots'][0],.063)
        pickup(a,a.tools['cloth'])
        assert a.tools['cloth'] in a.scratch()[1], 'cloth not physically held'
        x,z=a.layout['patches']['stain0']
        a.move(x-.034,.125,.41);a.move(x-.034,.125,z);a.move(x-.034,.1955,z)
        a.move(x-.035,.1955,z)
        raw,held,_,_=a.scratch()
        assert a.tools['cloth'] in held, 'cloth dropped'
        assert any(c[9]>.1 and {c[1],c[2]}=={a.tools['cloth'],next(k for k,v in a.patches.items() if v[0]=='stain0')} for c in raw), 'no physical wall contact'
        save(a,'stroke.png','shop')
        Image.open(io.BytesIO(base64.b64decode(a.observe()['images_jpeg_base64']['wrist']))).convert('RGB').save('evidence/wrist.png')
        save(a,'shop.png','overview')
        Image.open(io.BytesIO(base64.b64decode(a.observe()['images_jpeg_base64']['overview']))).convert('RGB').save('evidence/model-overview.png')
        print('native six views: actual bilateral grasp and cloth/wall force contact verified')
    finally:a.close()
if __name__=='__main__':main()
