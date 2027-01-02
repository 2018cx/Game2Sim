"""Exact independent native risk checks; no public release writes."""
import json,os,pathlib,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[2];model,code,check=sys.argv[1:]
folder=root/'tasks'/model; sys.path.insert(0,str(root/'skills/game2sim/scripts'));import trials
assert trials.code_of(folder,trials.load_task(folder))==code
env={**os.environ,'PYTHONPATH':str(folder),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
if check in ('exploit','legit'):
 cmd=[sys.executable,str(root/'.github/qa/day_pack_contrast.py'),check]
else:
 names={'win':'urgent_first','lose':'bulk_first','ruleoff':'bulk_first','shortcut':'direct_scan','nothing':'nothing'}
 cmd=[sys.executable,str(root/'.github/qa/run_full_day.py'),names[check],'0']
 if check=='ruleoff':cmd+=['off']
x=subprocess.run(cmd,cwd=folder,env=env,capture_output=True,text=True,check=False)
print(x.stdout);print(x.stderr,file=sys.stderr)
if x.returncode:raise SystemExit(x.returncode)
r=json.loads(x.stdout)
def events(n):return [e for e in r['events'] if e['event']==n]
assert r['sign_peak']<=.0182 and r['sign_excursion']<=.0002,(r['sign_peak'],r['sign_excursion'])
if check in ('exploit','legit'):
 assert events('checkout_scanned') and events('card_terminal_pressed'),r
 if check=='exploit':
  assert r['gross']==0 and not r['paid'] and events('payment_blocked_without_packed_support'),r
  assert ['floor','carton_0'] in r['actual_contact_pairs'] or ['carton_0','floor'] in r['actual_contact_pairs'],r
 else:
  assert r['gross']==399 and r['paid']==[0] and (['pack_table_0','carton_0'] in r['actual_contact_pairs'] or ['carton_0','pack_table_0'] in r['actual_contact_pairs']),r
elif check=='nothing':
 assert not r['completed'] and r['gross']==0 and r['timed_out'] and r['events'][-1]['event']=='harness_time_limit',r
 assert not events('store_opened') and not events('checkout_paid'),r
else:
 expected={'win':(True,948),'lose':(False,549),'ruleoff':(True,948),'shortcut':(False,549)}[check]
 assert (r['completed'],r['gross'])==expected and not r['timed_out'],r
 assert events('store_opened') and events('store_closed') and events('day_ledger'),r
 assert events('store_opened')[0]['day_clock']=='08:00' and events('store_closed')[0]['day_clock']=='21:00'
 assert r['events'][-1]['event']==('day_complete' if expected[0] else 'day_closed_incomplete')
 assert max(r['motor_audit']['max_abs_joint_limit_excursion'])<=1e-6,r['motor_audit']
print("ACTUAL_MARKET_PILOT_OK",model,code,check,os.environ.get('GITHUB_SHA'),flush=True)
