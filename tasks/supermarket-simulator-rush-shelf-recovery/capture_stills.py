import gzip,json,base64,argparse
from pathlib import Path
from PIL import Image
from env.market import Market
from env.agent import call
p=argparse.ArgumentParser();p.add_argument('--record',required=True);p.add_argument('--out',required=True);p.add_argument('--seed',type=int,default=0);p.add_argument('--only-working',action='store_true');p.add_argument('--only-head',action='store_true');args=p.parse_args()
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
frames={}
n=0
with gzip.open(args.record,'rt') as f:
 for line in f:
  r=json.loads(line);n+=1
  frames.setdefault("start",r)
  if 0 in r["grip_skus"]:
   if "grip" not in frames:
    frames["grip"]=r
   if "working" not in frames and r["act"]=="drive" and r["t"]>=frames["grip"]["t"]+.35:
    frames["working"]=r
   if "camera" not in frames and any(e["event"]=="checkout_paid" and e.get("sku")==0 for e in r["events"]):
    frames["camera"]=r
  if "head" not in frames and any(e["event"]=="shelf_stocked" and e.get("sku")==0 for e in r["events"]):
   frames["head"]=r
  if len(frames)==5:
   break
if set(frames)!={"start","grip","working","camera","head"}:
 raise RuntimeError("need a complete native urgent-first recording with grasp, carry and paid scan states")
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
 restore(frames['head']);result=call(m,{'tool':'observe','args':{'camera':'head'}})
 (out/'market-native-head-camera.png').write_bytes(base64.b64decode(result['png_b64']))
 m.close()
