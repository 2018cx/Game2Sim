'''Cross-check actual live physics/API bytes at the movie's recorded anchor ticks.'''
import argparse,base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.workshop import Workshop
from env.trial import run
p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);args=p.parse_args();m=json.loads(args.manifest.read_text());targets={round(v['t'],4):v for v in m['parity']};found={};old=Workshop.frame
class Done(Exception):pass
def wrapped(a,*x,**kw):
 old(a,*x,**kw);t=round(a.game.t,4)
 if t in targets and t not in found:
  encoded=base64.b64decode(a.observe()['images_jpeg_base64']['wrist']);h=hashlib.sha256(encoded).hexdigest();assert h==targets[t]['native_jpeg_sha256'],(t,h,targets[t]['native_jpeg_sha256']);found[t]={'tick':t,'actual_live_API_sha256':h,'recorded_video_API_sha256':targets[t]['native_jpeg_sha256'],'exact_bytes_equal':True}
  if set(found)==set(targets):raise Done
Workshop.frame=wrapped
try:
 try:run('qualifying_spare' if m['mode']=='win' else 'under_condition_spare',81,frame_sink=lambda a,s:None)
 except Done:pass
 assert set(found)==set(targets);print(json.dumps({'mode':m['mode'],'live_actual_physics_vs_recorded_render':list(found.values())},indent=2))
finally:Workshop.frame=old
