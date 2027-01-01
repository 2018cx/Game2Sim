"""Check actual model JPEG vs lossless pre-encode video panes at contact and one tick before."""
import base64,hashlib,io,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.room import Room
from policies.plans import pickup,put
from PIL import Image
from media import CAPTURE_SIZES,capture_views
from env.layout import HOVER

def sha(data):return hashlib.sha256(data).hexdigest()

def native_api(a,key):
 packet=base64.b64decode(a.observe()["images_jpeg_base64"][key])
 # Reproduce the controlled raw decode from the renderer at the same integration tick.
 frame=Image.frombytes("RGBA",(512,320),a.rgb(512,320,key)).convert("RGB")
 out=io.BytesIO();frame.save(out,"JPEG",quality=85)
 assert out.getvalue()==packet,"public API raw bytes changed"
 return packet

def expected_panel(packet,size):
 im=Image.open(io.BytesIO(packet)).convert("RGB");assert im.size==(512,320)
 q=min(size[0]/im.width,size[1]/im.height)
 fitted=im.resize((round(im.width*q),round(im.height*q)),Image.Resampling.LANCZOS)
 frame=Image.new("RGB",size,(17,23,29));frame.paste(fitted,((size[0]-fitted.width)//2,(size[1]-fitted.height)//2))
 return im,frame

def acceptable(cap,seed,plan,tick,key,packet):
 return cap["key"]==(seed,plan,tick,key) and cap["jpeg"]==packet and cap["image"].tobytes()==expected_panel(packet,CAPTURE_SIZES[key])[1].tobytes()

def verify_pair(a,plan,kind,action,before,before_tick,hits):
 now=capture_views(a,plan)
 assert a.steps==before_tick+1 and hits
 rows=[]
 for cam,size in CAPTURE_SIZES.items():
  packet=native_api(a,cam)
  assert acceptable(now[cam],a.seed,plan,a.steps,cam,packet)
  miscam=now["wrist" if cam=="overview" else "overview"]
  assert not acceptable({**miscam,"key":now[cam]["key"]},a.seed,plan,a.steps,cam,packet)
  assert not acceptable(before[cam],a.seed,plan,a.steps,cam,packet)
  im,_=expected_panel(packet,size)
  stretched={**now[cam],"image":im.resize(size,Image.Resampling.LANCZOS)}
  assert not acceptable(stretched,a.seed,plan,a.steps,cam,packet)
  rows.append({"camera":cam,"tick":a.steps,"previous_tick":before_tick,"native_dimensions":[512,320],
               "panel_dimensions":list(size),"frame_jpeg_sha256":sha(packet),"prior_jpeg_sha256":sha(before[cam]["jpeg"]),
               "raw_pixel_adjacent_mismatch":before[cam]["jpeg"]!=packet,
               "preencode_rgb_sha256":sha(now[cam]["image"].tobytes()),
               "swapped_camera_rejected":True,"previous_tick_rejected":True,"stretched_panel_rejected":True})
 return {"kind":kind,"actuator_context":action,
         "physical_contacts":[{"force_n":round(c[9],5),"links":[c[3],c[4]]} for c in hits],"cameras":rows}

def snapshot(a,plan,tick):
 view=capture_views(a,plan)
 for cam in CAPTURE_SIZES:
  # Room.step increments the action clock before calling the solver. If
  # observed at solver entry the actual physical pose is the preceding tick.
  view[cam]["key"]=(a.seed,plan,tick,cam)
  assert acceptable(view[cam],a.seed,plan,tick,cam,native_api(a,cam))
 return view

def wall(a):
 o=a.trash[0];assert pickup(a,o);put(a,*a.layout["slots"][0],.063)
 cloth=a.tools['cloth'];assert pickup(a,cloth)
 x,z=a.layout["patches"]["stain0"];b=next(k for k,v in a.patches.items() if v[0]=="stain0")
 a.move(x-.034,.125,HOVER);a.move(x-.034,.125,z);a.move(x-.034,.1955,z);a.move(x-.035,.1955,z)
 raw,held,_,_=a.scratch()
 return [c for c in raw if c[9]>.10 and {c[1],c[2]}=={cloth,b}] if cloth in held else []

def run():
 a=Room(101)
 try:
  o=a.trash[0];assert pickup(a,o)
  x,y,z=a.tcp();a.arm((x+.025,y,z));a.step(15)
  old=a.steps;before=snapshot(a,"win",old);a.step(1)
  raw,held,_,_=a.scratch()
  assert o in held
  hits=[c for c in raw if c[9]>.035 and {c[1],c[2]}=={a.hand,o}]
  assert len({c[3] if c[1]==a.hand else c[4] for c in hits})==2
  grasp=verify_pair(a,"win","bilateral carton grasp","official win pickup / lifted carton",before,old,hits)
 finally:a.close()
 a=Room(101)
 try:
  assert wall(a),"native wall pose has no physical wipe contact"
  contact_tick=a.steps
  exact={k:v["jpeg"] for k,v in capture_views(a,"win").items()}
 finally:a.close()
 a=Room(101)
 try:
  before={};native_call=a.call
  def observe_previous(n,*args,**kwargs):
   if n=="stepSimulation" and a.steps==contact_tick:
    before.update(snapshot(a,"win",contact_tick-1))
   return native_call(n,*args,**kwargs)
  a.call=observe_previous
  hits=wall(a)
  assert before and hits and a.steps==contact_tick
  assert all(v["jpeg"]==exact[k] for k,v in capture_views(a,"win").items()),"same-tick real replay is not camera-deterministic"
  wipe=verify_pair(a,"win","cloth on physical wall coupon","exact repeat of verified normal-force wipe snapshot",before,contact_tick-1,hits)
 finally:a.close()
 return {"seed":101,"plan":"win","cases":[grasp,wipe],
         "note":"Exact public camera JPEGs and lossless uniformly letterboxed panes at genuine force contact and the preceding physical tick. An independent repeated wipe reaches bit-identical camera pixels. Encoded H.264 is not claimed pixel-exact."}

if __name__=="__main__":print(json.dumps(run(),indent=2))
