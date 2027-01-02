"""Author-side isolated tool bridge; the model never receives this module or task source."""
import argparse,sys,json,base64,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--robot',choices=['tidybot','stretch3','tiago'],required=True);p.add_argument('--seed',type=int,required=True)
p.add_argument('--record',type=Path,required=True);p.add_argument('--requests',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/a.robot))
from env.physics import FieldRobot,output
from env.agent import call
with output(a.record) as trace,a.requests.open('x',encoding='utf-8') as inputs:
 m=FieldRobot(a.seed,recording=trace)
 try:
  for line in sys.stdin:
   try:
    req=json.loads(line)
    res=call(m,req)
    seq={"request":req,"seen":{k:v for k,v in res.items() if k!="png_b64"}}
    if "png_b64" in res:seq["camera_sha256"]=hashlib.sha256(base64.b64decode(res["png_b64"])).hexdigest()
   except (TypeError,ValueError,KeyError) as err:
    res={"error":str(err)}
    seq={"request_line":line.rstrip(),"seen":res}
   inputs.write(json.dumps(seq,ensure_ascii=False,separators=(',',':'))+'\n');inputs.flush()
   print(json.dumps(res,separators=(',',':')),flush=True)
 finally:
  m.rule.stop()
  m.write_frame()
  m.close()
