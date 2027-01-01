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

def check_pair(a,plan,kind,action,contact):
 before_tick=a.steps;before=capture_views(a,plan)
 for cam in CAPTURE_SIZES:assert acceptable(before[cam],a.seed,plan,before_tick,cam,native_api(a,cam))
 a.step(1)
 assert a.steps==before_tick+1
 now=capture_views(a,plan)
 hits=[{"force_n":round(c[9],5),"links":[c[3],c[4]]} for c in contact()]
 assert hits, f"{kind} physical contact vanished"
 rows=[]
 for cam,size in CAPTURE_SIZES.items():
  packet=native_api(a,cam)
  assert acceptable(now[cam],a.seed,plan,a.steps,cam,packet)
  miscam=now["wrist" if cam=="overview" else "overview"]
  swapped={**miscam,"key":now[cam]["key"]}
  assert not acceptable(swapped,a.seed,plan,a.steps,cam,packet)
  assert not acceptable(before[cam],a.seed,plan,a.steps,cam,packet)
  im,_=expected_panel(packet,size)
  stretched={**now[cam],"image":im.resize(size,Image.Resampling.LANCZOS)}
  assert not acceptable(stretched,a.seed,plan,a.steps,cam,packet)
  rows.append({"camera":cam,"tick":a.steps,"previous_tick":before_tick,"native_dimensions":[512,320],
               "panel_dimensions":list(size),"frame_jpeg_sha256":sha(packet),"prior_jpeg_sha256":sha(before[cam]["jpeg"]),
               "raw_pixel_adjacent_mismatch":before[cam]["jpeg"]!=packet,
               "preencode_rgb_sha256":sha(now[cam]["image"].tobytes()),
               "swapped_camera_rejected":True,"previous_tick_rejected":True,"stretched_panel_rejected":True})
 return {"kind":kind,"actuator_context":action,"physical_contacts":hits,"cameras":rows}

def run():
 a=Room(101)
 try:
  o=a.trash[0];assert pickup(a,o)
  def grasp_contacts():
   raw,held,_,_=a.scratch()
   return [c for c in raw if c[9]>.035 and {c[1],c[2]}=={a.hand,o}] if o in held else []
  assert grasp_contacts()
  # Maintain real grip while moving into the contact review view; no object resets.
  x,y,z=a.tcp();a.arm((x+.025,y,z));a.step(15)
  grasp=check_pair(a,"win","bilateral carton grasp","official win pickup / lifted carton",grasp_contacts)
  put(a,*a.layout['slots'][0],.065)
  cloth=a.tools['cloth'];assert pickup(a,cloth)
  x,z=a.layout["patches"]["stain0"];b=next(k for k,v in a.patches.items() if v[0]=="stain0")
  a.move(x-.045,.125,HOVER);a.move(x-.045,.125,z);a.move(x-.045,.197,z)
  def wipe_contacts():
   raw,held,_,_=a.scratch()
   return [c for c in raw if c[9]>.1 and {c[1],c[2]}=={cloth,b}] if cloth in held else []
  a.arm((x-.025,.197,z))
  for _ in range(22):
   a.step(1)
   if wipe_contacts():break
  wipe=check_pair(a,"win","cloth on physical wall coupon","settled wall contact during first stain sweep",wipe_contacts)
  return {"seed":a.seed,"plan":"win","cases":[grasp,wipe],
          "note":"Both video inputs are raw public-tool JPEG captured at the same physical integration tick. Adjacent tick is always disallowed by provenance even when compression yields identical bytes. Lossless letterboxed panes, not decoded H.264, are tested for exact pixels."}
 finally:a.close()

if __name__=="__main__":print(json.dumps(run(),indent=2))
