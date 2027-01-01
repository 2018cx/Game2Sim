import gzip,json,base64,argparse
from pathlib import Path
from PIL import Image
from env.market import Market
from env.agent import call
p=argparse.ArgumentParser();p.add_argument('--record',required=True);p.add_argument('--out',required=True);p.add_argument('--seed',type=int,default=0);p.add_argument('--only-working',action='store_true');p.add_argument('--only-head',action='store_true');args=p.parse_args()
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
frames={}
n=0
try:
 with gzip.open(args.record,'rt') as f:
  for line in f:
   r=json.loads(line); n+=1
   for key,t in (("start",0.),("grip",18.),("working",18.),("camera",41.)):
    if key not in frames or abs(r["t"]-t)<abs(frames[key]["t"]-t): frames[key]=r
   if r["t"]>42.: break
except (EOFError, ValueError): pass
m=Market(args.seed)
def restore(row):
 m.data.qpos[:]=row['qpos']; m.data.qvel[:]=row['qvel']; m.data.ctrl[:]=row['ctrl']; m.mj.mj_forward(m.model,m.data)

def free(name,row,look,distance,azimuth,elevation):
 restore(row)
 cam=m.mj.MjvCamera(); cam.type=m.mj.mjtCamera.mjCAMERA_FREE;cam.lookat[:]=look;cam.distance=distance;cam.azimuth=azimuth;cam.elevation=elevation
 r=m.mj.Renderer(m.model,height=720,width=1280)
 r.update_scene(m.data,camera=cam,scene_option=m.visual_option)
 Image.fromarray(r.render()).save(out/name);r.close()
if not args.only_working and not args.only_head:
 restore(frames['start']); Image.fromarray(m.image('overview',1280,720)).save(out/'market-whole-scene.png');m.close()
 row=frames['grip'];assert 0 in row['grip_skus']
 restore(row); p=m.xyz(0)
 free('market-handled-object.png',row,p,.68,125,-18)
if not args.only_head:
 row=frames['working'];restore(row);p=m.xyz(0);b=m.base
 free('market-robot-working.png',row,((p[0]+b[0])/2,(p[1]+b[1])/2,.77),2.65,90,-12)
if not args.only_working and not args.only_head:
 row=frames['camera'];assert 0 in row['grip_skus']
 restore(row);result=call(m,{'tool':'observe','args':{'camera':'wrist'}})
 (out/'market-native-model-camera.png').write_bytes(base64.b64decode(result['png_b64']))
 print('capture times',frames['start']['t'],row['t'],'recorded frames scanned',n)
 m.close()

if not args.only_working:
 restore(frames['working']);result=call(m,{'tool':'observe','args':{'camera':'head'}})
 (out/'market-native-head-camera.png').write_bytes(base64.b64decode(result['png_b64']))
 m.close()
