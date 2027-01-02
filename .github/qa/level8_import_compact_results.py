import json,shutil,sys
from pathlib import Path
repo=Path(sys.argv[1]).resolve();model=sys.argv[2];art=Path(sys.argv[3]);prefix=sys.argv[4] if len(sys.argv)>4 else 'factorio-level8';sys.path.insert(0,str(repo/'skills/game2sim/scripts'));import trials
folder=repo/'tasks'/model;spec=trials.load_task(folder);code=trials.code_of(folder,spec);rows={}
(folder/'results/traces').mkdir(parents=True,exist_ok=True)
for begin in range(41,57,2):
 d=art/f'{prefix}-{model}-{begin},{begin+1}-compact';s=json.loads((d/'summary.json').read_text());assert s['source']['code']==code and not s['errors']
 for row in trials.read_rows(d/'results/trials.csv'):
  assert row['code']==code
  k=(row['condition'],int(row['seed']));assert k not in rows;rows[k]=row;shutil.copyfile(d/row['trace_ref'],folder/row['trace_ref'])
assert len(rows)==64;trials.write_rows(folder/'results/trials.csv',rows.values());print('imported exact runtime',model,code,len(rows))
