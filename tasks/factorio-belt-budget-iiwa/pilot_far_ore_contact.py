"""Actual physical far-carrier approach from source gear-input hover; diagnostic only.
No resets or object repositioning during trials. Run 41 and held-out risk seeds.
"""
import argparse, json, resource, math
from pathlib import Path
from env.factory import Factory
from env.layout import HOVER
from policies.plans import open_furnace,pull_output_drawer,configure,transfer,find
p=argparse.ArgumentParser();p.add_argument('--seeds',default='41');a=p.parse_args()
receipts=[]
for seed in map(int,a.seeds.split(',')):
 env=Factory(seed,recording=f'pilot-far-ore-contact-{seed}.jsonl.gz')
 try:
  for fn in (open_furnace,pull_output_drawer,configure):fn(env)
  transfer(env,find(env,'coal','coal',False),'fuel')
  # Reproduce the exact physical high pose immediately before difficult
  # source ore4 pickup; no prior object states are authored.
  x,y=env.xy['belt_gear'];env.move(x,y,HOVER)
  ore=find(env,'ore','ore4',False);initial=env.pos(ore)
  transfer(env,ore,'ore')
  plate=find(env,'plate','plate_out');assert env.game.produced['plate']==1
  receipt={'seed':seed,'passed':True,'physical_seconds':env.game.t,'ore_original_m':initial,
    'plate_pose_m':env.pos(plate),'native_mechanisms':[e for e in env.game.events if e['event'] in {'furnace_access_opened','output_drawer_pulled','selector_pressed'}],
    'approach_retargets':[e for e in env.game.events if e['event']=='grasp_approach_retarget'],
    'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
  print(json.dumps(receipt),flush=True);receipts.append(receipt)
 finally:env.close()
Path('pilot-far-ore-contact-result.json').write_text(json.dumps(receipts,indent=2))
