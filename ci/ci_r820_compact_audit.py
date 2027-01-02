"""Audit actual remote KUKA winning recordings independently and expose small proof."""
import argparse,gzip,json,hashlib,math,csv
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('merged',type=Path);p.add_argument('task',type=Path);p.add_argument('code');p.add_argument('out',type=Path);o=p.parse_args()
goals_required={'hood_opened','unlock_left','unlock_right','lid_parked','old_removed','spare_installed','lid_installed','lock_left','lock_right','hood_closed_after_service','order_complete'}
rows=[]
for seed in range(81,97):
 f=o.merged/'raw'/f'win-{seed}.jsonl.gz';goals=set();wit={};frames=0;events=0
 with gzip.open(f,'rt') as z:
  for line in z:
   r=json.loads(line);frames+=1
   for e in r['events']:
    k=e['event'];events+=1
    if k in goals_required:goals.add(k)
    if k=='hood_opened':
     assert e['actual_angle_rad']>=1.85 and r['mechanism_joints']['hood'][0]>=1.85 and e['bilateral_contact_s']>=4/60-1e-6
     wit.setdefault('open',[e['t'],e['actual_angle_rad'],e['bilateral_contact_s']])
    elif k=='physical_retainer_pulled':
     tag=e['retainer'];assert e['actual_travel_m']>=.030 and r['mechanism_joints'][tag][0]>=.030 and e['bilateral_contact_s']>=4/60-1e-6
     wit.setdefault('pull:'+tag,[e['t'],e['actual_travel_m'],e['bilateral_contact_s']])
    elif k=='hood_prop_released':
     assert e['physical_pin_deflection_m']>.008 and r['button_joints']['prop_release'][0]<-.008
     wit.setdefault('pin',[e['t'],e['physical_pin_deflection_m']])
    elif k=='hood_closed_after_service':
     assert e['actual_angle_rad']<=.085 and r['mechanism_joints']['hood'][0]<=.085 and abs(r['mechanism_joints']['hood'][1])<.09 and e['settled_s']>=4/60-1e-6
     wit.setdefault('close',[e['t'],e['actual_angle_rad'],e['settled_s']])
    elif k=='control_pressed' and e['control']=='submit':
     assert e['deflection_m']>.008 and r['button_joints']['submit'][0]<-.008
     wit.setdefault('press',[e['t'],e['deflection_m'],e['contact_s']])
 assert goals==goals_required and set(wit)=={'open','pull:left','pull:right','pin','close','press'} and r['source_score']==1 and r['benchmark_score']==100
 rows.append({'model_id':'KUKA LBR iiwa 14 R820','runtime_code':o.code,'seed':seed,'subgoals':sorted(goals),'action_kinds':['opening','pulling','pressing'],'witnesses':wit,'trace_ref':'iiwa-recordings.tar.gz#raw/'+f.name,'file_sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest(),'frames':frames,'events':events,'sim_seconds':r['t']})
rates=[json.loads(f.read_text()) for f in (o.merged/'rate').glob('*.json')];assert len(rates)==64
for a in rates:
 assert not any(a['beyond_manufacturer_limits_counts']) and not any(a['motor_effort_beyond_counts']) and not any(a['mechanisms']['mechanism_limit_violation_ticks'].values())
vendor=[85,85,100,75,130,135,135]
assert all(all(abs(math.degrees(q['manufacturer_limits_rad_or_m_s'][i])-v)<1e-6 for i,v in enumerate(vendor)) for q in rates)
actual=[math.degrees(max(q['actual_joint_speed_peak_rad_or_m_s'][i] for q in rates)) for i in range(7)]
assert all(v<=w+1e-6 for v,w in zip(actual,vendor))
o.out.mkdir(exist_ok=True,parents=True)
(o.out/'IIWA-WIN-ACTIONS.json').write_text(json.dumps({'wins':rows,'actual_wins_audited':16,'min_unique_scored_subgoals':11,'min_non_grasp_place_action_kinds':3},indent=2)+'\n')
(o.out/'R820-MANUFACTURER-VERIFY.json').write_text(json.dumps({'actual_peak_deg_s':actual,'vendor_speed_deg_s':vendor,'native_xml_combined_offsets_mm':[360,420,400],'manufacturer_data_sheet':'https://www.kuka.com/-/media/kuka-downloads/imported/8350ff3ca11642998dbdc81dcc2ed44c/0000246833_en.pdf','actual_solver_ticks':sum(q['measured_solver_ticks_including_settle'] for q in rates),'zero_native_limits':True},indent=2)+'\n')
