'''Exact pre-encode compositor audit at real grasp and just before it.''' 
import argparse, base64, contextlib, gzip, hashlib, io, json, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tools.media as media
from env.trial import run as original_run
from PIL import Image,ImageOps
import numpy as np
p=argparse.ArgumentParser();p.add_argument('recording',type=Path);args=p.parse_args()
rows={round(r['t'],4):r for r in (json.loads(s) for s in gzip.open(args.recording,'rt'))};first=next(t for t,r in rows.items() if r['held']==['lid']);held=math.ceil(first*2)/2;ticks=(held-.5,held)
assert not rows[ticks[0]]['held'] and rows[ticks[1]]['held']==['lid']
current=None;captures={};insets={};expected={};record_sha=hashlib.sha256(args.recording.read_bytes()).hexdigest()
def sha(data):return hashlib.sha256(data).hexdigest()
class CapturingEncoder:
    def __init__(self,*a,**k):self.stdin=self;self.frames=0
    def write(self,buf):
        global current
        if current in captures and 'composite' not in captures[current]:
            frame=Image.frombytes('RGB',(1280,720),buf);x,y=942,132
            # Include the entire inset canvas to validate preserved padding, not only content.
            crop=frame.crop((x,y,x+291,y+166));captures[current]['composite']=sha(crop.tobytes());insets[current]=crop
        self.frames+=1
    def close(self):pass
    def wait(self):return 0
# Actual existing media.video compositor is used, not a duplicative renderer.
def wrapped_run(plan,seed,recording=None,frame_sink=None):
    def selected(a,s):
        global current
        t=round(s['t'],4)
        if t not in ticks:return
        current=t;truth=rows[t]
        assert s['held']==truth['held'] and json.loads(json.dumps(s['joints']))==truth['joints'] and json.loads(json.dumps(s['camera']))==truth['camera']
        original=a.observe
        def observed():
            result=original();encoded=base64.b64decode(result['images_jpeg_base64']['wrist']);decoded=Image.open(io.BytesIO(encoded)).convert('RGB')
            # Independently call native renderer at the same actual unchanged sim state
            # and reproduce the API's JPEG encoding. This catches wrong camera/tick/lighting.
            native=Image.frombytes('RGBA',(512,320),a.rgb(512,320,'wrist')).convert('RGB');f=io.BytesIO();native.save(f,'JPEG',quality=84)
            assert f.getvalue()==encoded
            assert decoded.tobytes()==Image.open(io.BytesIO(f.getvalue())).convert('RGB').tobytes()
            scaled=ImageOps.contain(decoded,(291,166),Image.Resampling.LANCZOS); canvas=Image.new('RGB',(291,166),(17,23,29));canvas.paste(scaled,((291-scaled.width)//2,(166-scaled.height)//2));expected[t]=(canvas,decoded,scaled.size)
            captures[t]={'seed':seed,'plan':plan,'actual_tick_seconds':t,'held':list(s['held']),'actual_native_JPEG_sha256':sha(encoded),'native_decoded_RGB_sha256':sha(decoded.tobytes()),'expected_canvas_sha256':sha(canvas.tobytes()),'uniform_size':scaled.size,'recorded_pose_verified':True}
            return result
        a.observe=observed
        try:frame_sink(a,s)
        finally:a.observe=original;current=None
    return original_run(plan,seed,frame_sink=selected)
media.run=wrapped_run;media.subprocess.Popen=CapturingEncoder
with contextlib.redirect_stdout(sys.stderr):media.video(81,'win',None)
for t in ticks:
    canvas,raw,size=expected[t];actual=insets[t];assert actual.tobytes()==canvas.tobytes(),t
    swap=expected[ticks[1] if t==ticks[0] else ticks[0]][0];stretch=raw.resize((291,166),Image.Resampling.LANCZOS)
    assert actual.tobytes()!=swap.tobytes() and actual.tobytes()!=stretch.tobytes()
    for label,negative in [('swapped_actual_tick',swap),('nonuniform_stretch',stretch)]:
        captures[t][label+'_rejected']=True;captures[t][label+'_RGB_MAE']=float(np.abs(np.asarray(actual,dtype=float)-np.asarray(negative,dtype=float)).mean())
    captures[t]['exact_canvas_RGB_equal']=True
print(json.dumps({'source_recording_sha256':record_sha,'actual_compositor_at_pregrasp_and_grasp':captures},indent=2))
