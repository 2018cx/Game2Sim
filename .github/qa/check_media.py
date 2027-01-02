#!/usr/bin/env python3
"""Cross-bind four native media roles to independently verified matrix and downloaded bytes.
Run on extracted media directories; never conform the manifest to the expected result."""
import argparse,json,hashlib,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--aggregate',required=True,type=Path);p.add_argument('dirs',nargs='+',type=Path);a=p.parse_args()
m=json.loads(a.aggregate.read_text());assert m['pass']
cases={(x['model'],x['seed'],x['condition']):x for x in m['cases']};seen=set();output=[]
for d in a.dirs:
 q=json.loads((d/'media-receipt.json').read_text());key=(q['robot'],q['seed'],q['condition']);role=(key[0],key[2]);assert role not in seen;seen.add(role)
 x=cases[key]
 assert q['ledger_schema']==m['ledger_schema']
 assert q['source_sha256']==m['exact_original_source_sha256'] and q['github_sha']==m['exact_commit']
 assert q['physical_sha256']==x['physical_sha256'],f'{role}: media physics differs from the matrix'
 assert q['native_steps']==x['native_steps'] and q['completed']==x['completed'] and q['benchmark_score']==x['score'] and q['earned_stars']==x['source_stars'] and q['adapted_payout']==x['payout']
 drivers=[z['portable_driver_sha256'] for z in m['manifests'] if z['model']==key[0]];assert drivers and set(drivers)=={q['portable_driver_sha256']}
 for name,info in q['files'].items():
  f=d/name
  assert f.stat().st_size==info['bytes'],name
  with f.open('rb') as h:assert hashlib.file_digest(h,'sha256').hexdigest()==info['sha256'],name
 output.append(q)
assert seen=={('panda','win'),('panda','lose'),('iiwa','win'),('xarm6','win')}
print(json.dumps({'pass':True,'roles':output,'note':'Exact source and physics verified; visual quality and human viewing are separate observations.'},indent=2))
