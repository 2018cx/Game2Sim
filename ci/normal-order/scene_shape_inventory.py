import collections,inspect,json,sys
from pathlib import Path
from env.workshop import Workshop
class Inventory(Workshop):
 def __init__(self):
  self.sources={}
  super().__init__(81)
 def call(self,n,*args,**kw):
  result=super().call(n,*args,**kw)
  if n in ("createMultiBody","loadURDF"):
   frames=inspect.stack()
   source=[]
   for f in frames[1:]:
    if Path(f.filename).name in ("visuals.py","workshop.py","mechanisms.py","compliance.py","arm_mount.py"):
     source.append(f"env/{Path(f.filename).name}:{f.lineno}:{f.function}")
   self.sources[result]=source[:4]
  return result
a=Inventory()
def normalize(v):
 if isinstance(v,bytes):return v.decode(errors='replace')
 if isinstance(v,(list,tuple)):return [normalize(x) for x in v]
 return v
rows=[];counts=collections.Counter()
try:
 for ordinal in range(a.call("getNumBodies")):
  b=a.call("getBodyUniqueId",ordinal)
  name=normalize(a.call("getBodyInfo",b));links=[];vis=a.call("getVisualShapeData",b)
  for link in range(-1,a.call("getNumJoints",b)):
   v=[normalize(x) for x in vis if x[1]==link];c=[normalize(x) for x in a.call("getCollisionShapeData",b,link)]
   j=normalize(a.call("getJointInfo",b,link)) if link>=0 else None
   d=normalize(a.call("getDynamicsInfo",b,link))
   counts["visual_shapes"]+=len(v);counts["collision_shapes"]+=len(c)
   if v and not c:
    if any(x[7][3]>.001 for x in v):counts['visible_without_collision_links']+=1
    else:counts['transparent_marks_without_collision_links']+=1
   links.append({"link":link,"visual_shapes":v,"collision_shapes":c,"mass_kg":d[0],"lateral_friction":d[1],"joint":j})
  rows.append({"body_id":b,"body_info":name,"source":a.sources.get(b),"links":links})
 counts['bodies']=len(rows)
 print(json.dumps(dict(counts),indent=2))
 for r in rows:
  if any(l['visual_shapes'] and not l['collision_shapes'] and any(v[7][3]>.001 for v in l['visual_shapes']) for l in r['links']):
   print('visible no collision',r['body_id'],r['body_info'],r['source'])
 Path(sys.argv[1]).write_text(json.dumps({"seed":81,"counts":dict(counts),"bodies":rows},separators=(',',':'))+'\n')
finally:a.close()
