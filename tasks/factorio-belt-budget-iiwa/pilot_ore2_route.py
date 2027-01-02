"""Actual identical winning prefix through third ore; real routed transport."""
from pathlib import Path
import json,resource
from env.factory import Factory
from policies.plans import open_furnace,pull_output_drawer,configure,transfer,find
a=Factory(41,recording='pilot-ore2-split-yaw.jsonl.gz')
try:
 for fn in (open_furnace,pull_output_drawer,configure):fn(a)
 transfer(a,find(a,'coal','coal',False),'fuel')
 for i in range(6):
  ore=find(a,'ore',f'ore{i}',False);print('ore',i,'start',a.pos(ore),flush=True)
  transfer(a,ore,'ore');transfer(a,find(a,'plate','plate_out'),'gear_in' if i<4 else 'belt_plate')
  if i in (1,3):transfer(a,find(a,'gear','gear_out'),'belt_gear')
 assert a.game.produced['plate']==6 and a.game.produced['gear']==2 and a.game.store['gear_in']==0
 evidence={'passed':True,'seconds':a.game.t,'produced':dict(a.game.produced),'gear_in_belt':a.game.store['belt_gear'],'plate_in_gear':a.game.store['gear_in'],'belt_crafted':a.game.produced['belt'],'events':a.game.events}
 Path('pilot-ore2-split-yaw.json').write_text(json.dumps(evidence,indent=2))
 print(json.dumps({k:v for k,v in evidence.items() if k!='events'}),flush=True)
finally:
 a.close()
 Path('pilot-ore2-split-yaw.rusage.json').write_text(json.dumps({'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'scope':'actual native KUKA Python process peak RSS; not a global memory reading'},indent=2))
