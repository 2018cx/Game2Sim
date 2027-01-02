"""Four title-free role photos of the frozen native trajectory."""
import gzip,hashlib,json,os,sys
from pathlib import Path
from PIL import Image
root=Path(os.environ.get('GHOST_V4_SOURCE_ROOT','/tmp/game2sim-ghost-equal-budget-round'));sys.path.insert(0,str(root/'tidybot'))
from env.physics import FieldRobot
a=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
selected={};seed=int(sys.argv[3])
with gzip.open(a,'rt') as f:
 for i,l in enumerate(f):
  r=json.loads(l)
  if i==0:selected['01-whole-scene']=(i,r)
  es={e['event'] for e in r['events']}
  if 'grip_contact' in es and '02-equipment-close-up' not in selected:selected['02-equipment-close-up']=(i,r)
  if 'journal_selected' in es and '03-robot-at-work' not in selected:selected['03-robot-at-work']=(i,r)
  if 'survey_sample' in es and '04-model-camera' not in selected:selected['04-model-camera']=(i,r)
assert len(selected)==4,selected.keys()
m=FieldRobot(seed);receipt=[]
for role,(i,r) in selected.items():
 m.data.qpos[:]=r['qpos'];m.data.qvel[:]=r['qvel'];m.data.ctrl[:]=r['ctrl']
 m.update_displays(r['evidence']);m.mj.mj_forward(m.model,m.data)
 if role in ('02-equipment-close-up','04-model-camera'):
  # This is an unmodified public API camera, not an inspection camera.
  camera='wrist';rgb=m.image(camera,640,480)
 else:
  m.image('base',1024,768)
  cam=m.mj.MjvCamera();m.mj.mjv_defaultCamera(cam)
  if role=='01-whole-scene':
   cam.lookat[:]=(0,-1.10,.68);cam.azimuth=90;cam.elevation=-61;cam.distance=8.4
  else:
   x,y=m.base;cam.lookat[:]=(float(x)+.32,float(y),.88);cam.azimuth=143;cam.elevation=-25;cam.distance=1.55
  m.renderer.update_scene(m.data,camera=cam);rgb=m.renderer.render().copy();camera='external-native'
 dest=out/(role+'.png');Image.fromarray(rgb).save(dest)
 receipt.append(dict(role=role,file=dest.name,source_state=i,source_sim_s=r['t'],native_camera=camera,
                     image_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),native_score=r['score']))
m.close()
(out/'receipt.json').write_text(json.dumps(dict(seed=seed,raw_sha256=hashlib.file_digest(a.open('rb'),'sha256').hexdigest(),photos=receipt),indent=2)+'\n')
print(len(receipt),'verified source-state photos')
