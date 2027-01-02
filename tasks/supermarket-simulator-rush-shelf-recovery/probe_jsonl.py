"""Verify the public model interface against a real native process."""
import base64, hashlib, io, json, subprocess,sys,time
from pathlib import Path
from PIL import Image

obs=lambda c:{"tool":"observe","args":{"camera":c}}
tests=[obs("head"),obs("head"),obs("nav"),obs("wrist"),
       {"tool":"drive","args":{"x_m":.1,"y_m":-1.4,"camera":"nav"}},
       {"tool":"arm","args":{"extension_m":.12,"z_m":.785,"mode":"reach","camera":"wrist"}},
       {"tool":"gripper","args":{"closed":True,"camera":"wrist"}}]
clock=[]
results=[]
p=subprocess.Popen([sys.executable,"-m","env.agent","--seed","0"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
start_gap=None
try:
 for i,q in enumerate(tests):
  if i==1:
   start_gap=time.monotonic()
   time.sleep(.50)
   gap=time.monotonic()-start_gap
  p.stdin.write(json.dumps(q)+"\n");p.stdin.flush()
  a=json.loads(p.stdout.readline());assert "error" not in a,a
  assert "qpos" not in a and "body_pos" not in a and "contacts" not in a
  assert a["register"]["receipts_cents"]==0 and not a["register"]["complete"]
  by=base64.b64decode(a["png_b64"],validate=True)
  im=Image.open(io.BytesIO(by));im.load()
  assert (im.mode,im.size)==("RGB",(480,640) if a["camera"]=="head" else (640,480))
  clock.append(a["register"]["clock_s"])
  results.append({"operation":q["tool"],"camera":a["camera"],"size":im.size,"clock_s":clock[-1],
                  "png_sha256":hashlib.sha256(by).hexdigest()})
 assert clock[:4]==[0.0]*4 and clock[4]<clock[5]<clock[6] and clock[4]>0
 assert results[0]["png_sha256"]==results[1]["png_sha256"]
 assert gap>=.5
 Path(sys.argv[1]).write_text(json.dumps({"idle_wall_seconds":round(gap,3),"model_clock_unchanged":True,
    "responses":results},indent=2)+"\n")
finally:
 p.stdin.close();p.wait(timeout=30)
