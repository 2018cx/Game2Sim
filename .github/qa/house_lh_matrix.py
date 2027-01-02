"""Genuine House long-horizon native all-condition shards and independent aggregate."""
import argparse,csv,hashlib,json,os,pathlib,re,shutil,subprocess,sys,tarfile,tempfile
from house_lh_verify import verify_win,sha,seeds_of
P=pathlib.Path
BASE='house-flipper-2-utility-room'; LABELS={BASE:'first',BASE+'-iiwa':'third',BASE+'-xarm6':'second'}
PLAN={'win':(1,100,''),'lose':(0,63.636364,'wrong_finish_submission'),'lose_rule_off':(1,100,''),'shortcut':(0,0,'incomplete_submission')}
def call(*args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def source_files(root):
 return {p.relative_to(root).as_posix():sha(p) for d in ('env','policies') for p in (root/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts}|{'task.json':sha(root/'task.json')}
def exact(root, runner, code):
 sys.path[:0]=[str(root),str(runner)]
 import trials
 assert trials.code_of(root,trials.load_task(root))==code,(root,code)
 return trials
def validate_rows(root,rows,seeds,code,source_commit,rate,record,expected_proof=None):
 assert len(rows)==len(seeds)*4 and {(r['condition'],int(r['seed'])) for r in rows}=={(c,s) for c in PLAN for s in seeds}
 proof=[];starts={}
 for r in rows:
  c,s=r['condition'],int(r['seed']); expected=PLAN[c];a=json.loads((rate/f'{c}-{s}.json').read_text());trace=root/r['trace_ref'];assert r['task_id']==root.name and source_commit.startswith(r['commit']) and len(r['commit'])>=7
  assert r['code']==code and r['trial']=='0' and (int(r['completed']),int(r['timed_out']),float(r['benchmark_score']),r['prohibited_action'])==(expected[0],0,expected[1],expected[2]),r
  assert a['seed']==s and a['condition']==c and bool(a['completed'])==bool(expected[0]) and abs(a['score']-expected[1])<1e-6 and not any(a['raw_joint_tick_excess']),a
  assert trace.is_file() and r['trace_ref'].startswith('results/traces/') and '..' not in P(r['trace_ref']).parts
  starts.setdefault(s,r['start']);assert r['start']==starts[s]
  if c=='win':
   q=verify_win(root,r,record/f'win-{s}.jsonl.gz',trace,rate/f'win-{s}.json',code)
   q.update(model_id=root.name,trace_ref=r['trace_ref'],subgoals=q['scored_subgoals'])
   proof.append(q)
 assert len(proof)==len(seeds)
 if expected_proof is not None:assert proof==expected_proof,'independent native verification differs from CI source receipt'
 return proof,starts
def pack(paths,base,out):
 with tarfile.open(out,'w:gz',compresslevel=1) as t:
  for p in sorted(set(paths)):t.add(p,arcname=p.relative_to(base).as_posix(),recursive=False)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('shard','aggregate'));ap.add_argument('model');ap.add_argument('code');ap.add_argument('span');ap.add_argument('out',type=P);ap.add_argument('--staging-tag',required=True);ap.add_argument('--prefix',required=True);a=ap.parse_args()
 repo=P(__file__).resolve().parents[2];root=repo/'tasks'/a.model;runner=repo/'skills/game2sim/scripts';out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 trials=exact(root,runner,a.code);src=source_files(root);commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();rates=root/'results/rate-audit';record=root/'recordings';rates.mkdir(parents=True,exist_ok=True);record.mkdir(parents=True,exist_ok=True)
 common={'task':a.model,'runtime':a.code,'source_commit':commit,'github_run_id':os.environ.get('GITHUB_RUN_ID',''),'github_run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT',''),'official_runner_sha256':{k:sha(runner/k) for k in ('trials.py','run_trials.py','check_task.py')},'source_file_sha256':src}
 if a.mode=='shard':
  seeds=seeds_of(a.span);assert not (root/'results/trials.csv').exists()
  env={**os.environ,'GAME2SIM_CAPTURE_DIR':str(record),'GAME2SIM_SPEED_AUDIT_DIR':str(rates),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'};env.pop('GAME2SIM_VIDEO_CAPTURE_DIR',None);env.pop('GAME2SIM_CAPTURE_LOSS',None)
  if a.model==BASE and a.span=='101-102':env['GAME2SIM_CAPTURE_LOSS']='1'
  # Official disjoint part interface: each of four workers owns unique
  # condition/seed rows, native traces, rates and raw paths. No duplicated
  # physical trials; merge only after all exact child processes succeed.
  command=[sys.executable,'-u',str(runner/'run_trials.py'),str(root),'--only','win,lose,lose_rule_off,shortcut','--seeds',a.span,'--repeats','1']
  shares=min(4,max(1,os.cpu_count() or 1))
  procs=[subprocess.Popen([*command,'--part',f'{k}/{shares}'],env=env) for k in range(1,shares+1)]
  statuses=[p.wait() for p in procs]
  # Preserve actual partial rows even if a native subprocess crashed;
  # only a fully successful set can ever yield a passing shard.
  call(sys.executable,runner/'run_trials.py',root,'--merge',env=env)
  assert exact(root,runner,a.code) and source_files(root)==src
  rows=trials.read_rows(root/'results/trials.csv');prefix=f'{a.prefix}-{a.model}-{a.span}'
  try:
   assert statuses==[0]*shares,('native subprocess status',statuses)
   proof,starts=validate_rows(root,rows,seeds,a.code,commit,rates,record)
  except Exception as e:
   # Diagnose real failed source without falsely sealing any qualifying shard.
   # Preserve all actual row/trace/rate bytes and native win raw where
   # available. A separate diagnostic prefix cannot satisfy aggregate lookup.
   files=[root/'results/trials.csv']+[root/r['trace_ref'] for r in rows if r.get('trace_ref')]+[rates/f"{r['condition']}-{r['seed']}.json" for r in rows]
   files += list(record.glob('win-*.jsonl.gz'))
   files=[q for q in files if q.is_file()]
   diag={**common,'span':a.span,'qualified':False,'exception':type(e).__name__+': '+str(e),'actual_rows_saved':len(rows),'assets':{q.relative_to(root).as_posix():sha(q) for q in files}}
   r=root/'diagnostic-receipt.json';r.write_text(json.dumps(diag,indent=2,sort_keys=True));archive=out/(f'diagnostic-{prefix}.tar.gz');pack([*files,r],root,archive)
   (out/(f'diagnostic-{prefix}.sha256.json')).write_text(json.dumps({'qualified':False,'name':archive.name,'sha256':sha(archive),'bytes':archive.stat().st_size,'receipt_sha256':sha(r)},indent=2))
   print('HOUSE_LH_DIAGNOSTIC',json.dumps({'task':a.model,'span':a.span,'qualified':False,'actual_rows':len(rows),'sha256':sha(archive)},sort_keys=True),flush=True)
   raise
  files=[root/'results/trials.csv']+[root/r['trace_ref'] for r in rows]+[rates/f"{r['condition']}-{r['seed']}.json" for r in rows]+[record/f'win-{s}.jsonl.gz' for s in seeds]
  if a.model==BASE and a.span=='101-102':
   raw=record/'lose-101.jsonl.gz';assert raw.is_file();files.append(raw)
  receipt={**common,'span':a.span,'paired_starts':starts,'verified_wins':proof,'assets':{p.relative_to(root).as_posix():sha(p) for p in files}}
  r=root/'shard-receipt.json';r.write_text(json.dumps(receipt,indent=2,sort_keys=True));archive=out/(prefix+'.tar.gz');pack([*files,r],root,archive)
  (out/(prefix+'.sha256.json')).write_text(json.dumps({'name':archive.name,'sha256':sha(archive),'bytes':archive.stat().st_size,'receipt_sha256':sha(r)},indent=2))
  print('HOUSE_LH_SHARD',json.dumps({'task':a.model,'span':a.span,'runtime':a.code,'sha256':sha(archive),'actual_rows':len(rows),'actual_native_wins':len(proof)},sort_keys=True),flush=True)
 else:
  assert a.span=='101-116' and not (root/'results/trials.csv').exists()
  allrows=[];proof=[];receipts=[]
  for lo in range(101,117,2):
   span=f'{lo}-{lo+1}';prefix=f'{a.prefix}-{a.model}-{span}'
   with tempfile.TemporaryDirectory(prefix='house-independent-aggregate-') as td:
    stage=P(td);call('gh','release','download',a.staging_tag,'-R','2018cx/Game2Sim','-p',prefix+'.tar.gz','-p',prefix+'.sha256.json','-D',stage)
    archive=stage/(prefix+'.tar.gz');a_sha=json.loads((stage/(prefix+'.sha256.json')).read_text());assert a_sha['name']==archive.name and a_sha['sha256']==sha(archive) and a_sha['bytes']==archive.stat().st_size
    with tarfile.open(archive) as t:
     members=t.getmembers();assert len({m.name for m in members})==len(members) and all(m.isfile() and not P(m.name).is_absolute() and '..' not in P(m.name).parts for m in members)
     assert all(m.name=='shard-receipt.json' or m.name=='results/trials.csv' or m.name.startswith(('results/traces/','results/rate-audit/','recordings/win-','recordings/lose-')) for m in members)
     t.extractall(stage,filter='data')
    rr=stage/'shard-receipt.json';assert sha(rr)==a_sha['receipt_sha256'];v=json.loads(rr.read_text())
    assert {k:v[k] for k in common}==common and v['span']==span and all(sha(stage/k)==s for k,s in v['assets'].items())
    assert set(v['assets'])=={m.name for m in members}-{'shard-receipt.json'}
    rows=trials.read_rows(stage/'results/trials.csv')
    # Verify inside actual candidate source tree, with evidence only; no runtime edits.
    for k in v['assets']:
     if k=='results/trials.csv':continue
     target=root/k;target.parent.mkdir(parents=True,exist_ok=True);assert not target.exists();shutil.move(stage/k,target)
    pp,st=validate_rows(root,rows,seeds_of(span),a.code,commit,rates,record,v['verified_wins']);assert {str(k):q for k,q in st.items()}==v['paired_starts']
    receipts.append({'span':span,'source_receipt':v,'archive_sha256':a_sha['sha256']});allrows+=rows;proof+=pp
  assert len(allrows)==64 and len(proof)==16;trials.write_rows(root/'results/trials.csv',allrows)
  assert {(r["condition"],int(r["seed"])) for r in allrows}=={(c,s) for c in PLAN for s in seeds_of(a.span)}
  starts={}
  for r in allrows:
   seed=int(r["seed"]);starts.setdefault(seed,r["start"]);assert starts[seed]==r["start"]
  strict=out/f'{LABELS[a.model]}-strict.log'
  with strict.open('w') as f:call(sys.executable,runner/'check_task.py',root,'--write','--strict',stdout=f,stderr=subprocess.STDOUT)
  print(strict.read_text(),flush=True)
  label=LABELS[a.model]
  text=strict.read_text();m=re.search(r"tests\s+Ran (\d+) tests?.*?OK(?=\s|,|$)",text,re.S)
  assert m and "The folder is ready for a review." in text, text
  strict_receipt={'tests':int(m.group(1)),'log_sha256':sha(strict),'runtime':a.code,'csv_sha256':sha(root/'results/trials.csv'),'test_files':{x.relative_to(root).as_posix():sha(x) for x in sorted((root/'tests').rglob('*.py'))}}
  (out/f'{label}-strict-receipt.json').write_text(json.dumps(strict_receipt,indent=2))
  rawpack=out/f'{label}-recordings.tar.gz';pack(list(record.glob('win-*.jsonl.gz')),record,rawpack)
  rawindex={}
  with tarfile.open(rawpack) as t:
   for member in t.getmembers():
    assert member.isfile() and re.fullmatch(r'win-(10[1-9]|11[0-6])\.jsonl\.gz',member.name)
    f=t.extractfile(member);digest=hashlib.file_digest(f,'sha256').hexdigest()
    seed=int(member.name.split('-')[1].split('.')[0]);assert digest==next(q['native_raw_sha256'] for q in proof if q['seed']==seed)
    rawindex[member.name]={'sha256':digest,'bytes':member.size,'seed':seed,'runtime':a.code}
  assert len(rawindex)==16
  (out/f'{label}-archive-members.json').write_text(json.dumps(rawindex,indent=2,sort_keys=True))
  audit={**common,'official_actual_rows':64,'actual_physical_win_count':16,'wins':proof,'paired_starts':starts,'shard_receipts':receipts,'recordings_pack_sha256':sha(rawpack),'recordings_pack_bytes':rawpack.stat().st_size}
  auditfile=out/f'{LABELS[a.model]}-long-horizon-proof.json';auditfile.write_text(json.dumps(audit,indent=2,sort_keys=True))
  compact=out/f'{LABELS[a.model]}-long-horizon-results.tar.gz';pack([root/'README.md',root/'results/trials.csv',*[root/r['trace_ref'] for r in allrows],*rates.glob('*.json')],root,compact)
  manifest={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in out.iterdir() if p.is_file()}
  (out/f'{label}-long-horizon-manifest.json').write_text(json.dumps({**common,'assets':manifest},indent=2,sort_keys=True))
  print('HOUSE_LH_AGGREGATE',json.dumps({'task':a.model,'runtime':a.code,'actual_rows':len(allrows),'actual_native_wins':len(proof),'proof_sha256':sha(auditfile),'recordings_pack_sha256':sha(rawpack),'results_sha256':sha(compact),'strict_sha256':sha(strict),'manifest_sha256':sha(out/f'{label}-long-horizon-manifest.json')},sort_keys=True),flush=True)
if __name__=='__main__':main()
