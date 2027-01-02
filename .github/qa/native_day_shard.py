"""Exact standard-runner native full-day matrix shards. No old rows admitted."""
import argparse,csv,gzip,hashlib,json,os,pathlib,subprocess,sys,tarfile
p=argparse.ArgumentParser();p.add_argument('model');p.add_argument('span');p.add_argument('digest');p.add_argument('out',type=pathlib.Path);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[2];folder=root/'tasks'/a.model
sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
actual=trials.code_of(folder,trials.load_task(folder));assert actual==a.digest,(actual,a.digest)
seeds=list(range(int(a.span.split('-')[0]),int(a.span.split('-')[1])+1))
a.out.mkdir(parents=True,exist_ok=False)
raw=a.out/'recordings';raw.mkdir()
env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','MARKET_FULL_RECORDINGS':str(raw.resolve()),'PYTHONDONTWRITEBYTECODE':'1'}
subprocess.run([sys.executable,str(root/'skills/game2sim/scripts/run_trials.py'),str(folder),'--again','--seeds',a.span],env=env,check=True)
rows=list(csv.DictReader((folder/'results/trials.csv').open()))
expect={'win':(1,9.48,'day_complete'),'lose':(0,5.49,'day_closed_incomplete'),'lose_rule_off':(1,9.48,'day_complete'),'shortcut':(0,5.49,'day_closed_incomplete')}
assert len(rows)==4*len(seeds)
assert {(r['condition'],int(r['seed'])) for r in rows}=={(c,s) for c in expect for s in seeds}
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
receipts=[]
for r in rows:
 expected=expect[r['condition']]; assert r['code']==a.digest
 path=folder/r['trace_ref'];events=[json.loads(x) for x in path.read_text().splitlines()]
 actual=(int(r['completed']),float(r['source_score']),events[-1]['event']);assert actual==expected,(r,actual,expected)
 assert int(r['timed_out'])==0 and not r['prohibited_action'],r
 audit=json.loads(r['notes'].split('native per-tick motor audit=',1)[1])
 assert audit['native_physics_ticks']>0 and audit['peak_planar_base_speed_mps']<=.300001 and max(audit['max_abs_joint_limit_excursion'])<=1e-6,audit
 opens=[e for e in events if e['event']=='store_opened'];closes=[e for e in events if e['event']=='store_closed'];ledger=[e for e in events if e['event']=='day_ledger'];press=[e for e in events if e['event']=='day_sign_physically_pressed']
 assert len(opens)==len(closes)==len(ledger)==1 and len(press)>=2
 assert opens[0]['day_clock']=='08:00' and closes[0]['day_clock']=='21:00' and ledger[0]['gross_cents']==round(100*expected[1])
 assert all(.010<=e['travel_m']<=.0181 and e['contact_n']>=.35 and e['dwell_s']>=.064 for e in press),press
 assert all(e['event'] not in ('checkout_credit_without_shelf',) for e in events)
 rawmeta=None
 if r['condition']=='win':
  arrived={e['sku'] for e in events if e['event']=='customer_arrived'};exited={e['sku'] for e in events if e['event']=='customer_exited'}
  assert arrived==exited=={0,5}
  subgoals=[e for e in events if e.get('scored_subgoal')];assert len(subgoals)>=11
  assert len([e for e in events if e['event']=='checkout_paid'])==2
  rp=raw/f'win-{int(r["seed"]):02}.jsonl.gz';assert rp.exists()
  n=0;peak=0.;excursion=0.;last=None;paid_proof={};scan_proof={};traversal_proof=[]
  with gzip.open(rp,'rt') as f:
   for line in f:
    last=json.loads(line);n+=1;day=last['day_state'];peak=max(peak,day['day_sign_peak_m']);excursion=max(excursion,day['day_sign_range_excursion_m'])
    assert 'qpos' in last and 'contacts' in last and 'body_pos' in last and 'camera_pos' in last
    for event in last['events']:
     if event['event']=='checkout_paid':
      sku=event['sku']; pair={f'carton_{sku}',f'pack_table_{sku}'}
      actual=[c for c in last['contacts'] if set(c[:2])==pair]
      assert actual,(r,event,'no real matching tray support in paid raw frame')
      paid_proof[sku]={'actual_t':last['t'],'actual_contacts':actual}
     if event['event']=='checkout_scanned':
      sku=event['sku'];assert sku in last['grip_skus'],(r,event,'raw held contact absent')
      scan_proof[sku]={'actual_t':last['t'],'held_sku':sku}
     if event['event'] in ('customer_arrived','customer_exited'):
      x,y=event['native_xy']
      nearest=min(((q[0]-x)**2+(q[1]-y)**2)**.5 for q in last['body_pos'] if abs(q[2])<.01)
      assert nearest<.16,(event,nearest)
      traversal_proof.append({'event':event,'actual_t':last['t'],'nearest_raw_body_position_m':nearest})
  assert n>100 and last['day_state']['closed'] and last['score_cents']==948 and peak<=.0182 and excursion<=.0002,(peak,excursion)
  assert set(paid_proof)==set(scan_proof)=={0,5} and len(traversal_proof)==4
  rawmeta={'file':rp.name,'sha256':digest(rp),'bytes':rp.stat().st_size,'n_states':n,'sign_peak':peak,'sign_excursion':excursion,'actual_paid_support':paid_proof,'actual_held_scan':scan_proof,'actual_customer_traversal':traversal_proof}
 receipts.append({'condition':r['condition'],'seed':int(r['seed']),'trace':r['trace_ref'],'trace_sha256':digest(path),'raw':rawmeta,'terminal':events[-1],'ledger':ledger[0]})
for seed in seeds:assert len({r['start'] for r in rows if int(r['seed'])==seed})==1
import shutil
shutil.copytree(folder/'results',a.out/'results')
manifest=dict(code=a.digest,model=a.model,span=a.span,github_sha=os.environ.get('GITHUB_SHA'),github_run_id=os.environ.get('GITHUB_RUN_ID'),rows=len(rows),records=receipts,seed_count=len(seeds))
(a.out/'receipt.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({"market_day_native_shard":manifest},separators=(',',':')))
