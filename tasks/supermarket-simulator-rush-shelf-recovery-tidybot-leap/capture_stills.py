import gzip,json,base64,argparse
from pathlib import Path
from PIL import Image
from env.market import Market
from env.agent import call
p=argparse.ArgumentParser();p.add_argument('--record',required=True);p.add_argument('--out',required=True);p.add_argument('--seed',type=int,default=0);p.add_argument('--only-working',action='store_true');p.add_argument('--only-head',action='store_true');p.add_argument('--blind-only',action='store_true');args=p.parse_args()
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
frames={}
n=0
with gzip.open(args.record,'rt') as f:
 for line in f:
  r=json.loads(line);n+=1
  frames.setdefault("start",r)
  if r["act"]=="grasp" and not r["grip_skus"]:
   frames.setdefault("pregrasp",r)
  if 0 in r["grip_skus"]:
   if "grip" not in frames:
    frames["grip"]=r
   if "working" not in frames and r["act"]=="drive" and r["t"]>=frames["grip"]["t"]+.35:
    frames["working"]=r
   if "camera" not in frames and any(e["event"]=="checkout_scanned" and e.get("sku")==0 for e in r["events"]):
    frames["camera"]=r
  if "head" not in frames and any(e["event"]=="shelf_stocked" and e.get("sku")==0 for e in r["events"]):
   frames["head"]=r
  if "payment" not in frames and any(e["event"]=="card_terminal_pressed" for e in r["events"]):
   frames["payment"]=r
  if len(frames)==7:
   break
if set(frames)!={"start","grip","working","camera","head","pregrasp","payment"}:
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
if args.blind_only:
 free("blind-wide-native.png",frames["start"],(0,.26,1.10),4.35,90,-14)
 restore(frames["pregrasp"])
 Image.fromarray(m.camera_rgb("wrist")).save(out/"blind-pregrasp-native-wrist.png")
 m.close()
 restore(frames["pregrasp"])
 Image.fromarray(m.camera_rgb("head")).save(out/"blind-pregrasp-native-head.png")
 m.close()
 restore(frames["payment"])
 Image.fromarray(m.camera_rgb("wrist")).save(out/"card-confirm-native-wrist.png")
 m.close()
 import hashlib
 def sha(p):
  h=hashlib.sha256()
  with Path(p).open('rb') as f:
   for b in iter(lambda:f.read(1<<20),b''):h.update(b)
  return h.hexdigest()
 (out/"native-still-manifest.json").write_text(json.dumps({"recording_sha256":sha(args.record),"seed":args.seed,"sample_actual_times_s":{k:frames[k]["t"] for k in ("start","pregrasp","payment")},"image_sha256":{p.name:sha(p) for p in sorted(out.glob('*.png'))},"renderer":"MuJoCo exact runtime native live cameras (overview free view same renderer)"},indent=2)+"\n")
 raise SystemExit(0)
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

# Unlabeled native images for independent visual recognition; no HUD or text overlay.
if not args.only_head and not args.only_working:
 free("blind-wide-native.png",frames["start"],(0,.26,1.10),4.35,90,-14)
 restore(frames["pregrasp"])
 Image.fromarray(m.camera_rgb("wrist")).save(out/"blind-pregrasp-native-wrist.png")
 m.close()
 restore(frames["pregrasp"])
 Image.fromarray(m.camera_rgb("head")).save(out/"blind-pregrasp-native-head.png")
 m.close()
 print("blind pregrasp native time",frames["pregrasp"]["t"])

if not args.only_working and not args.only_head:
 restore(frames['payment'])
 Image.fromarray(m.camera_rgb('wrist')).save(out/'card-confirm-native-wrist.png')
 m.close()
 restore(frames['payment'])
 Image.fromarray(m.camera_rgb('nav')).save(out/'card-confirm-native-player.png')
 m.close()
