'''Uncomposited stills from exact recorded V3 states, plus API JPEG proof.'''
import base64,gzip,hashlib,io,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from env.workshop import Workshop
from env.rules import GOALS
from tools.media_timeline import restore
from tools.detail import render
rows=[json.loads(s) for s in gzip.open(sys.argv[1],'rt')];e=Path('evidence');a=Workshop(81)
def show(i):
 s=rows[i];goals={v['event'] for r in rows[:i+1] for v in r['events'] if v['event'] in GOALS};restore(a,s,goals);return s
def capture(v,f):Image.frombytes('RGBA',(1024,620),a.rgb(1024,620,v)).convert('RGB').save(e/f'{f}.png')
try:
 show(0)
 capture('shop','shop')
 if '--quick' not in sys.argv:
  for v in ('overview','wrist','object'):capture(v,v)
 if '--quick' not in sys.argv:
  i=next(i for i,s in enumerate(rows) if any(x['event']=='unlock_left' for x in s['events']));show(i);capture('work','working');capture('wrist','latch')
 i=next(i for i,s in enumerate(rows) if s['held']==['lid'] and s['poses']['lid'][0][2]>.25);s=show(i);capture('work','handling');capture('wrist','handled-object')
 m={'seed':81,'sim_s':s['t'],'held':'lid','source_recording_sha256':hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),'api_images':{}};obs=a.observe()
 for v,tag in (('wrist','model-facing'),('overview','model-overview')):
  raw=base64.b64decode(obs['images_jpeg_base64'][v]);im=Image.open(io.BytesIO(raw)).convert('RGB');(e/f'{tag}.jpg').write_bytes(raw);im.save(e/f'{tag}.png');m['api_images'][v]={'jpg_sha256':hashlib.sha256(raw).hexdigest(),'decoded_rgb_sha256':hashlib.sha256(im.tobytes()).hexdigest(),'size':im.size}
 (e/'model-camera-manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 if '--quick' not in sys.argv:
  x,y=a.xy['box'];render(a,(-.55,-.55,.66),(x+.06,y-.03,.17),str(e/'engine-bay.png'),48);render(a,(-1.25,.87,1.18),(0,-.25,.18),str(e/'vehicle-context.png'),63)
finally:a.close()
