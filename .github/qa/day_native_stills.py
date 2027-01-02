"""Exact native screenshots from immutable official full-day recording."""
import base64,gzip,hashlib,json,pathlib,sys
from env.market import Market
from render_review import restore
raw=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
m=Market(0);frames=[]
try:
 with gzip.open(raw,'rt') as f:
  first=None;held=None;checkout=None;pre=None
  for index,line in enumerate(f):
   r=json.loads(line);h=hashlib.sha256(line.encode()).hexdigest()
   if first is None:first=(index,r,h)
   if held is None and r.get('grip_skus'):held=(index,r,h)
   if checkout is None and any(e['event']=='checkout_paid' for e in r['events']):checkout=(index,r,h)
   if pre is None and r.get('act')=='reach' and 15<r['t']<55:pre=(index,r,h)
   if all(x is not None for x in (first,held,checkout,pre)):break
 for label,item,camera,width,height in [('whole-scene',first,'overview',1280,720),('handled-object',held,'wrist',640,480),('robot-working',checkout,'overview',1280,720),('model-camera',pre,'head',640,480)]:
  idx,row,h=item;restore(m,row)
  if camera in ('head','wrist'):
   rgb=m.camera_rgb(camera)
  else:rgb=m.image(camera,width,height)
  from PIL import Image
  path=out/(label+'.png');Image.fromarray(rgb).save(path)
  frames.append(dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),raw_line_sha256=h,frame_index=idx,t=row['t'],camera=camera,events=row['events'],actual_held_skus=row.get('grip_skus',[])))
finally:m.close()
(out/'native-stills-proof.json').write_text(json.dumps(frames,indent=2))
