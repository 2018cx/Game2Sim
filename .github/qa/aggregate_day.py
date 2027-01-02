"""Independently verify actual exact-source shard archives on standard runner.
No raw download to local author host, no public publication."""
import argparse,csv,gzip,hashlib,json,os,pathlib,shutil,subprocess,sys,tarfile
p=argparse.ArgumentParser();p.add_argument('role');p.add_argument('model');p.add_argument('code');p.add_argument('out',type=pathlib.Path);p.add_argument('--run',default='53309586623');a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[2];folder=root/'tasks'/a.model
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
assert trials.code_of(folder,trials.load_task(folder))==a.code
repo='2018cx/Game2Sim';tag='game2sim-market-day-native-staging-20270102';head='ba05ba254104fecaa6d1996e598a54d5b212b81f'
def gh(*argv):return subprocess.check_output(['gh',*argv],text=True)
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
r=json.loads(gh('api',f'repos/{repo}/actions/runs/{a.run}'));assert r['head_sha']==head and r['status']=='completed',r['status']
broad_jobs=json.loads(gh('api',f'repos/{repo}/actions/runs/{a.run}/jobs?per_page=100'))['jobs']
native_jobs=[x for x in broad_jobs if x['name'].startswith('native')]
assert len(native_jobs)==24 and all(x['conclusion']=='success' for x in native_jobs)
# Separate test-only retry has identical runtime; original old fixture
# errors are preserved, not treated as passing native units.
unit_runs=json.loads(gh('run','list','-R',repo,'--branch','validation/game2sim-market-day-unit-retry-20270102','--limit','5','--json','databaseId,status,conclusion,headSha'))
unit=next(x for x in unit_runs if x['headSha']=='d63740cc708b1aba3359a75a3241a7e7f172b38f')
assert unit['status']=='completed' and unit['conclusion']=='success'
unit_jobs=json.loads(gh('api',f'repos/{repo}/actions/runs/{unit["databaseId"]}/jobs?per_page=100'))['jobs']
assert len(unit_jobs)==3 and all(x['conclusion']=='success' for x in unit_jobs)
rids=gh('api',f'repos/{repo}/releases?per_page=100','--paginate','--jq',f'.[] | select(.tag_name=="{tag}" and .draft==true) | .id').split();assert len(rids)==1
rid=rids[0]
asset_lines=gh('api',f'repos/{repo}/releases/{rid}/assets?per_page=100','--paginate','--jq','.[] | [(.id|tostring),.name,(.size|tostring),.digest] | @tsv').splitlines()
assets={x[1]:dict(id=int(x[0]),bytes=int(x[2]),digest=x[3]) for x in (l.split('\t') for l in asset_lines) if len(x)==4}
a.out.mkdir(parents=True,exist_ok=False);merged=a.out/'merged';merged.mkdir();traces=merged/'traces';traces.mkdir();raw=a.out/'recordings';raw.mkdir()
rows=[];reports=[];archives=[]
for first in range(0,16,2):
 span=f'{first}-{first+1}';name=f'market-day-{a.role}-{span}-{a.run}.tar.gz';meta=assets[name]
 sub=a.out/('shard-'+span);sub.mkdir();archive=sub/name
 subprocess.run(['gh','release','download',tag,'-R',repo,'-p',name,'--dir',str(sub)],check=True)
 assert archive.stat().st_size==meta['bytes'] and 'sha256:'+digest(archive)==meta['digest'],(name,meta)
 with tarfile.open(archive,'r:gz') as t:
  for member in t.getmembers():
   q=pathlib.PurePosixPath(member.name);parts=q.parts
   assert not q.is_absolute() and '..' not in parts and not(member.issym() or member.islnk()),member.name
   if not member.isdir():assert q.name=='receipt.json' or parts[0] in ('results','recordings'),member.name
  t.extractall(sub,filter='data')
 m=json.load(open(sub/'receipt.json'));assert m['code']==a.code and m['model']==a.model and m['span']==span and m['github_sha']==head and m['github_run_id']==a.run and m['rows']==8,m
 rr=list(csv.DictReader((sub/'results/trials.csv').open()));assert len(rr)==8
 for row in rr:
  record=next(x for x in m['records'] if x['condition']==row['condition'] and x['seed']==int(row['seed']))
  tr=sub/row['trace_ref'];assert digest(tr)==record['trace_sha256']
  shutil.copyfile(tr,traces/tr.name);rows.append(row)
  if record['raw']:
   f=sub/'recordings'/record['raw']['file'];assert digest(f)==record['raw']['sha256'] and f.stat().st_size==record['raw']['bytes']
   shutil.copyfile(f,raw/f.name)
  reports.append(record)
 if (sub/'recordings/lose-00.jsonl.gz').exists():shutil.copyfile(sub/'recordings/lose-00.jsonl.gz',raw/'lose-00.jsonl.gz')
 archives.append(dict(name=name,**meta))
 # Remove only local ephemeral shard copies in the disposable CI runner,
 # after verified byte-identical copies exist in aggregate output.
 shutil.rmtree(sub)
assert len(rows)==64
expected={'win':(1,9.48),'lose':(0,5.49),'lose_rule_off':(1,9.48),'shortcut':(0,5.49)}
assert {(x['condition'],int(x['seed'])) for x in rows}=={(k,i) for k in expected for i in range(16)}
for row in rows:
 assert row['code']==a.code and (int(row['completed']),float(row['source_score']))==expected[row['condition']] and not row['prohibited_action'] and int(row['timed_out'])==0
for i in range(16):assert len({r['start'] for r in rows if int(r['seed'])==i})==1
trials.write_rows(merged/'trials.csv',rows)
# Every winning full recording independently opened and bound to the exact
# raw proof, ledger, physical sign and 12 actual scored events.
wins=[x for x in reports if x['condition']=='win']; assert len(wins)==16
for w in wins:
 path=raw/w['raw']['file'];assert digest(path)==w['raw']['sha256']
 count=0;subgoals=[];ledger=None;last=None
 with gzip.open(path,'rt') as f:
  for line in f:
   last=json.loads(line);count+=1
   for e in last['events']:
    if e.get('scored_subgoal'):subgoals.append(e['event'])
    if e['event']=='day_ledger':ledger=e
 assert count==w['raw']['n_states'] and len(subgoals)>=12 and ledger['gross_cents']==948 and last['day_state']['closed'] and last['score_cents']==948
 w['independent_full_raw_subgoals']=len(subgoals)
# Populate official exact table in the CI copy and independently validate
# all structural/causal rules. Actual exact native unit result is separately
# verified by the unit retry jobs above (test-only change).
results=folder/'results';assert not results.exists();shutil.copytree(merged,results)
subprocess.run(['git','add','-f',str(results)],cwd=root,check=True)
subprocess.run(['git','-c','user.name=Native validation','-c','user.email=validation@example.invalid','commit','-qm','Import exact native 64 rows for independent strict check'],cwd=root,check=True)
strict=subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/check_task.py'),str(folder),'--strict','--no-tests','--write'],capture_output=True,text=True,check=False)
(a.out/'strict-check.log').write_text(strict.stdout+strict.stderr)
print(strict.stdout,strict.stderr,flush=True);assert strict.returncode==0,strict.returncode
manifest=dict(role=a.role,model=a.model,code=a.code,source_commit=head,source_run=a.run,rows=64,win_raw_count=16,actual_wins=wins,all_reports=reports,remote_shard_assets=archives,actual_unit_retry=unit,unit_job_ids=[x['id'] for x in unit_jobs],strict_check_sha256=digest(a.out/'strict-check.log'))
(a.out/'aggregate-receipt.json').write_text(json.dumps(manifest,indent=2))
# Compact tables+event evidence plus immutable original compressed raw members.
for name,paths in [('compact-results.tar.gz',[merged,a.out/'aggregate-receipt.json',a.out/'strict-check.log']),('recordings.tar',[raw,a.out/'aggregate-receipt.json'])]:
 with tarfile.open(a.out/name,'w:gz' if name.endswith('.gz') else 'w') as f:
  for path in paths:f.add(path,arcname=path.name)
 print(name,digest(a.out/name),(a.out/name).stat().st_size,flush=True)
print("ACTUAL_MARKET_DAY_AGGREGATE_OK",a.role,a.code,64,16,flush=True)
