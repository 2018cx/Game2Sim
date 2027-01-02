"""Read-only exact native replay with alternative actual source frames/cameras."""
import gzip,hashlib,json,pathlib,sys,numpy as np
from PIL import Image
from env.market import Market
from render_review import restore
raw=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
m=Market(0);proof=[]
try:
 items=[];first=None;scan=None;paid=None;pre=[];first_grip=None
 with gzip.open(raw,'rt') as f:
  for idx,line in enumerate(f):
   r=json.loads(line);h=hashlib.sha256(line.encode()).hexdigest()
   item=(idx,r,h)
   if first is None:first=item
   if first_grip is None and 0 in r.get('grip_skus',[]):first_grip=idx
   if first_grip is None and not r.get('grip_skus'):
    point=np.array(r['body_pos'][m.cartons[0]])
    for cam in ('head','nav','wrist'):
     cid=m.cam_ids[cam];cp=np.array(r['camera_pos'][cid]);axes=np.array(r['camera_axes'][cid]).reshape(3,3);local=axes.T@(point-cp);depth=-local[2]
     if .18<depth<1.2:
      fovy=np.radians(float(m.model.cam_fovy[cid]));extent=np.tan(fovy/2);u=local[0]/(depth*extent*4/3);v=local[1]/(depth*extent)
      if abs(u)<.82 and abs(v)<.82:
       relevance=float(abs(u)+abs(v)+.35*abs(depth-.5))
       pre.append((cam,relevance,item))

   if 0 in r.get('grip_skus',[]):
    coords=np.array(r['body_pos'][m.cartons[0]])
    # Actual carried product in open aisle, clear of receiving shelf/scan beam.
    if abs(coords[0])<.47 and .81<coords[2]<1.2:items.append(item)
   if scan is None and any(e['event']=='checkout_scanned' and e['sku']==0 for e in r['events']):scan=item
   if paid is None and any(e['event']=='checkout_paid' and e['sku']==0 for e in r['events']):paid=item
   if paid is not None:break
 assert first and scan and paid and items,len(items)
 # For close-up choose held aisle frame nearest scanner approach but avoid contact clipping.
 candidates=[x for x in items if -.8<x[1]['body_pos'][m.cartons[0]][1]<1.7]
 close=min(candidates or items,key=lambda x:abs(x[1]['body_pos'][m.cartons[0]][0])+.2*abs(x[1]['body_pos'][m.cartons[0]][1]-.8))
 def shot(name,item,camera,lookat=None,distance=None,azimuth=None,elevation=None):
  idx,row,h=item;restore(m,row);params=None
  if camera=='free':
   c=m.mj.MjvCamera();m.mj.mjv_defaultFreeCamera(m.model,c)
   c.lookat[:]=lookat;c.distance=distance;c.azimuth=azimuth;c.elevation=elevation
   if m.renderer:m.renderer.close()
   m.renderer=m.mj.Renderer(m.model,1280,720) if False else m.mj.Renderer(m.model,height=720,width=1280)
   m.renderer.update_scene(m.data,camera=c,scene_option=m.visual_option)
   rgb=m.renderer.render().copy();params=dict(lookat=[float(x) for x in lookat],distance=distance,azimuth=azimuth,elevation=elevation)
  elif camera=='overview':rgb=m.image('overview',1280,720)
  else:rgb=m.camera_rgb(camera)
  p=out/(name+'.png');Image.fromarray(rgb).save(p)
  proof.append(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),raw_line_sha256=h,frame_index=idx,t=row['t'],camera=camera,camera_parameters=params,events=row['events'],actual_held_skus=row.get('grip_skus',[]),sku0_position=row['body_pos'][m.cartons[0]]))
 shot('whole-scene',first,'overview')
 xyz=np.array(close[1]['body_pos'][m.cartons[0]])
 for az in (0,90,180,270):shot('handled-object-'+str(az),close,'free',xyz,.78,az,-10)
 xyz=np.array(scan[1]['body_pos'][m.cartons[0]])
 for az in (45,135,225,315):shot('robot-working-'+str(az),scan,'free',[float(xyz[0]),float(xyz[1])-.35,.88],2.0,az,-18)
 # Exact actual pre-grasp states, camera field coordinate and product-body
 # geometry, not altered camera or synthetic framing. Select several
 # temporal and view candidates for independent visual inspection.
 for cam in ('head','nav','wrist'):
  opts=sorted((v for v in pre if v[0]==cam),key=lambda v:v[1]);picked=[]
  for _,_,item in opts:
   if any(abs(item[1]['t']-x[1]['t'])<.5 for x in picked):continue
   picked.append(item)
   if len(picked)==3:break
  for n,item in enumerate(picked):shot('model-pregrasp-'+cam+'-'+str(n),item,cam)
 for st,item in [('aisle',close),('scan',scan),('pay',paid)]:
  for cam in ('head','nav','wrist'):shot('model-camera-'+st+'-'+cam,item,cam)
finally:m.close()
(out/'native-stills-proof.json').write_text(json.dumps(proof,indent=2))
