#!/usr/bin/env python3
"""Streaming independently derived verification. No extraction, no simulation.
Provide each archive's expected release SHA256 separately. JSON goes to stdout."""
import argparse,csv,gzip,hashlib,io,json,math,re,sys,tarfile
from pathlib import Path
P=argparse.ArgumentParser()
P.add_argument("--source-sha",required=True); P.add_argument("--commit",required=True);P.add_argument("--run-id",required=True)
P.add_argument("--archive-shas",required=True,help="JSON object mapping archive basename to trusted SHA256 (release downloads)")
P.add_argument("--ledger",choices=("benchmark-v1","renovation-v2"),required=True,help="Explicit source scoring/raw schema version")
P.add_argument("archives",nargs="+")
a=P.parse_args()
MODELS=['panda','iiwa','xarm6']; CONDITIONS=['win','lose','lose_rule_off','shortcut']; ITEMS={'poster','dresser','storage-box'}
EXP={'win':(18,3,1000,True),'lose':(15,2,812,False),'lose_rule_off':(18,3,1000,True),'shortcut':(2,0,0,False)}
if a.ledger=='benchmark-v1':
 EXP['lose']=(15,2,833,False); EXP['shortcut']=(2,0,111,False)
TORQUE={'panda':[87,87,87,87,12,12,12,20,20],'iiwa':[140,140,120,110,70,32,32,20,20],'xarm6':[50,50,32,32,32,20,20,20]}
RATE={'panda':[2.175]*4+[2.610]*3+[.05]*2,'iiwa':[math.radians(x) for x in (85,85,100,75,130,135,135)]+[.05]*2,'xarm6':[math.pi]*6+[.05]*2}
PHYS=['tick','time_s','poses','joint_position_rad_or_m','joint_velocity_rad_or_m_s','joint_motor_torque_or_force','door_joint','button_joint','contacts','soft_bedding_nodes','tool_joints','commerce_item_poses','commerce_budget','checkout_switch_joints','purchased','furnished','object_goals','portal_state']
if a.ledger=='benchmark-v1':PHYS=[x for x in PHYS if x not in ('commerce_item_poses','checkout_switch_joints')]
fail=[]; overall={}; manifests=[]; expected_archive=json.loads(Path(a.archive_shas).read_text())
def req(ok,msg):
 if not ok:fail.append(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def filehash(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class HashReader:
 def __init__(self,x):self.x=x;self.h=hashlib.sha256()
 def read(self,n=-1):
  b=self.x.read(n);self.h.update(b);return b
def finite(v):
 if isinstance(v,(list,tuple)):return all(finite(x) for x in v)
 if isinstance(v,dict):return all(finite(x) for x in v.values())
 return not isinstance(v,float) or math.isfinite(v)
def scan_trace(raw,tag,m):
 h=HashReader(raw);phys=hashlib.sha256();first=last=None;n=0;contacts=0;seen=set();lasttick=-1;observed={'mattress':0.,'quilt':0.,'pillow':0.};peaks=[0.]*len(RATE[m]);forces=[0.]*len(RATE[m]); switches={}
 with gzip.GzipFile(fileobj=h) as z:
  for lines in z:
   q=json.loads(lines); n+=1
   if first is None:first=q
   if not all(k in q for k in PHYS):raise ValueError(tag+' missing raw physical fields')
   t=q['tick']; req(t>=lasttick and (t-lasttick<=8 or lasttick<0),tag+' trace tick discontinuity');lasttick=t
   req(abs(q['time_s']-t/240)<1e-7,tag+' clock mismatch')
   req(finite(q),tag+' nonfinite raw trace')
   phys.update(canon({k:q[k] for k in PHYS}));phys.update(b'\n')
   req(len(q['joint_velocity_rad_or_m_s'])==len(peaks) and len(q['joint_motor_torque_or_force'])==len(peaks),tag+' joint vector length')
   for i,(v,j) in enumerate(zip(q['joint_velocity_rad_or_m_s'],q['joint_motor_torque_or_force'])):
    peaks[i]=max(peaks[i],abs(v));forces[i]=max(forces[i],abs(j))
   for k,v in q['soft_bedding_nodes'].items():
    if k not in observed or k not in first['soft_bedding_nodes']: raise ValueError(tag+' unexpected bedding')
    v0=first['soft_bedding_nodes'][k]
    req(len(v)==len(v0),tag+' FEM node count changed')
    observed[k]=max(observed[k],max((math.dist(a,b) for a,b in zip(v,v0)),default=0))
   if q['contacts']:contacts+=1
   seen.update(tuple(x) for x in q['score_goals'])
   for k,v in q.get('checkout_switch_joints',{}).items():switches[k]=max(switches.get(k,0),-v)
   last=q
 while h.read(65536):pass
 req(n>20 and first is not None and last is not None,tag+' too few raw frames')
 req(last['action'].get('tool')=='terminal',tag+' missing terminal frame')
 return {'sha256':h.h.hexdigest(),'physical_sha256':phys.hexdigest(),'n':n,'first':first,'last':last,'contact_frames':contacts,'score_goals_seen':sorted(seen),'sampled_soft_peak_displacement_m':observed,'sampled_arm_rate_peak':peaks,'sampled_arm_motor_peak':forces,'sampled_checkout_travel':switches}

def audit(c,m,s,d,t,row,tag):
 n,stars,payout,complete=EXP[c]
 req(d['robot']==m and d['seed']==s,tag+' raw identity mismatch')
 req(d['source_objectives_total']==18 and d['completed'] is complete,tag+' completion')
 req(abs(d['score']-100*n/18)<1e-6 and d['earned_stars']==stars and d['adapted_game_payout']==payout,tag+' score/stars/payout mismatch')
 req(str(row['completed']).lower()==str(complete).lower() and str(row['timed_out']).lower()=='false',tag+' official row completion')
 req(abs(float(row['benchmark_score'])-d['score'])<1e-5 and float(row['source_score'])==stars,tag+' official row score/stars mismatch')
 req(abs(float(row['seconds'])-d['native_steps']/240)<1e-5,tag+' official timing')
 l=t['last']; first=t['first']; q=d['commerce']
 req(l['tick']==d['native_steps'] and l['action']['submitted']==d['submitted'],tag+' raw terminal/receipt mismatch')
 if a.ledger=='renovation-v2':
  req(abs(l['benchmark_score']-d['score'])<1e-8 and l['source_stars']==stars,tag+' native recorded HUD values mismatch')
 # Older schema logs native goal state, and the HUD is computed from that state.
 # Check exact known formula rather than making up unrecorded HUD fields.
 else:
  raw_count=sum(len(l[k]) for k in ('score_goals','object_goals','portal_state','purchased','furnished'))
  req(abs(100*raw_count/18-d['score'])<1e-8 and min(3,raw_count*3//18)==stars and (round(1000*raw_count/18) if d['submitted'] else 0)==payout,tag+' raw goal-derived ledger mismatch')
 req(l['commerce_budget']==q['budget'] and set(l['purchased'])==set(q['purchases']) and set(l['furnished'])==set(q['furnished']),tag+' native commerce mismatch')
 req(len(l['score_goals'])+len(l['object_goals'])+len(l['portal_state'])+len(l['purchased'])+len(l['furnished'])==n,tag+' native count mismatch')
 req(d['submitted'] and d['button_contact_ticks']>0 and d['max_button_displacement']>0 and len(d['portal_crossings'])==2,tag+' no physical completion/doors')
 req(len(d['native_joint_rate_limits'])==len(RATE[m]) and all(abs(x-y)<1e-8 for x,y in zip(d['native_joint_rate_limits'],RATE[m])),tag+' arm cap mismatch')
 req(len(d['native_joint_rate_peaks'])==len(RATE[m]) and not any(d['native_joint_rate_excess']) and all(x<=y+.0001 for x,y in zip(d['native_joint_rate_peaks'],RATE[m])),tag+' arm rate violation')
 req(len(d['native_motor_torque_peaks'])==len(TORQUE[m]) and all(x<=y+1e-6 for x,y in zip(d['native_motor_torque_peaks'],TORQUE[m])),tag+' arm motor violation')
 req(all(x<=y+.0001 for x,y in zip(t['sampled_arm_rate_peak'],d['native_joint_rate_peaks'])) and all(x<=y+1e-6 for x,y in zip(t['sampled_arm_motor_peak'],d['native_motor_torque_peaks'])),tag+' receipt peak below sampled trace')
 req(d['all_wheel_motor_torque_peak']<=2.000001 and d['all_wheel_rate_peak']<=7.8001 and d['all_base_linear_speed_peak']<=.1301 and d['all_base_yaw_rate_peak']<=.8001,tag+' chassis hard-limit violation')
 req(d['articulated_tool_native_stroke_min'][0]>=-.006 and d['articulated_tool_native_stroke_min'][2]>=-.006 and d['articulated_tool_native_stroke_max'][0]<=.040 and d['articulated_tool_native_stroke_max'][2]<=.076 and all(d['articulated_tool_motor_force_peak'][i]<=10.00001 for i in (0,2)),tag+' tool stop or motor violation')
 req(set(d['soft_bedding_audit'])==set(t['sampled_soft_peak_displacement_m']),tag+' bedding mismatch')
 for k,v in d['soft_bedding_audit'].items():
  req(v['contact_samples_at_30hz']>=10 and v['peak_normal_contact_N']>.005 and v['peak_relative_spring_deflection_m']>0 and t['sampled_soft_peak_displacement_m'][k]>0,tag+' no actual bedding deformation/support '+k)
  req(all(-.35<=pt[0]<=.55 and .50<=pt[1]<=1.2 and .02<=pt[2]<=.65 for pt in v['terminal_xyz']),tag+' unstable bedding '+k)
  req(v['terminal_xyz']==l['soft_bedding_nodes'][k],tag+' terminal bedding differs '+k)
  if k!='quilt':req(v['native_tetrahedra']>0 and max(x[2] for x in v['terminal_xyz'])-min(x[2] for x in v['terminal_xyz'])>.018,tag+' collapsed/absent FEM '+k)
 if c!='shortcut':
  req(len(d['physical_covered_cells'])==8 and len(d['prop_goals'])==2 and set(q['purchases'])==ITEMS and set(q['furnished'])==ITEMS and q['budget']==60,tag+' incomplete native work')
  req(len(d['cell_audit'])==8 and all(x['positive_contact_ticks']>=8 for x in d['cell_audit']),tag+' native surface contact missing')
  for cell in d['cell_audit']:
   if cell['kind']=='paint':req(cell['roller_contact_ticks']>=8 and cell['roller_rotation_span_rad']>0,tag+' no paint rolling motion')
   if cell['kind']=='window':req(cell['squeegee_contact_ticks']>=8 and cell['squeegee_x_span_m']>.008,tag+' no window scraping motion')
  for k in ITEMS:
   req(q['actual_button_contact_ticks'][k]>=10 and q['actual_switch_peak_travel_m'][k]>.003 and q['actual_item_contact_ticks'][k]>2,tag+' no physical checkout or item contact '+k)
 else:
  req(not d['physical_covered_cells'] and not d['prop_goals'] and not q['purchases'] and not q['furnished'] and q['budget']==250,tag+' shortcut received work credit')
 req(c!='lose' or (d['requested_pigment']!=d['applied_pigment'] and not d['rule_off']),tag+' loss not wrong pigment')
 req(c!='lose_rule_off' or d['rule_off'],tag+' diagnostic rule not off')
 actual_layout={k:v for k,v in d['actual_seed_layout'].items() if k!='seed'}
 upright={}
 for item in actual_layout.get('native_checkout_items',[]):
  nm=item['name']; xyz=item['initial_item_center']; matches=[body for body,pose in first['poses'].items() if math.dist(xyz,pose[0])<1e-7]
  if len(matches)==1 and matches[0] in l['poses']:
   pos,quat=l['poses'][matches[0]];qx,qy,qz,qw=quat
   upright[nm]={'native_body':matches[0],'world_up_dot':1-2*(qx*qx+qy*qy),'final_xyz':pos,'receipt_xyz_delta_m':math.dist(pos,q['item_positions'][nm])}
   req(upright[nm]['receipt_xyz_delta_m']<1e-7,tag+' commerce pose does not match receipt '+nm)
  else:upright[nm]={'unmatched_native_body_count':len(matches)}
 return {'seed':s,'condition':c,'model':m,'completed':complete,'score':d['score'],'source_stars':stars,'payout':payout,'receipt_sha256':digest(d),'actual_trace_sha256':t['sha256'],'physical_sha256':t['physical_sha256'],'layout_sha256':digest(actual_layout),'layout':actual_layout,'commerce_item_orientation':upright,'native_steps':d['native_steps'],'frames':t['n'],'physical_receipt_sha256':digest({k:d[k] for k in ('native_steps','physical_covered_cells','prop_positions','commerce','native_workspace_history','native_joint_rate_peaks','native_motor_torque_peaks','portal_crossings','button_contact_ticks','max_button_displacement','soft_bedding_audit')}),'observed_deformation_m':t['sampled_soft_peak_displacement_m'],'arm_rate_peak':d['native_joint_rate_peaks'],'arm_torque_peak':d['native_motor_torque_peaks']}

for path in map(Path,a.archives):
 tag=path.name; print('verify '+tag,file=sys.stderr)
 req(expected_archive.get(tag)==filehash(path),tag+' archive hash mismatch/missing')
 receipts={}; traces={}; table=None; manifest=None
 with tarfile.open(path,'r|*') as tf:
  for item in tf:
   if not item.isfile():continue
   name=item.name.lstrip('./'); f=tf.extractfile(item)
   if name=='receipt.json':manifest=json.load(f)
   elif name=='results/trials.csv':table=list(csv.DictReader(io.TextIOWrapper(f)))
   elif re.fullmatch(r'recordings/(win|lose|lose_rule_off|shortcut)-\d\d\.native\.json',name):
    k=name.split('/')[1].split('.')[0];req(k not in receipts,tag+' duplicate '+k);receipts[k]=json.load(f)
   elif re.fullmatch(r'recordings/(win|lose|lose_rule_off|shortcut)-\d\d\.jsonl\.gz',name):
    # infer from archive naming, then check against receipt
    m=next((x for x in MODELS if '-'+x+'-' in tag),None)
    if not m:raise ValueError('archive basename must name model: '+tag)
    k=name.split('/')[1].split('.')[0];req(k not in traces,tag+' duplicate '+k);traces[k]=scan_trace(f,tag+'/'+k,m)
 if not manifest or table is None:fail.append(tag+' missing manifest or trials table');continue
 m=manifest['model'];lo,hi=map(int,manifest['span'].split('-')); span=list(range(lo,hi+1))
 req(manifest['original_source_sha256']==a.source_sha and manifest['github_sha']==a.commit and str(manifest['github_run_id'])==a.run_id,tag+' exact version mismatch')
 req(manifest['passed'] and not manifest['failures'] and manifest['rows']==manifest['expected_rows']==4*len(span),tag+' shard failure')
 manifests.append({k:manifest[k] for k in ('model','span','official_code','portable_driver_sha256','github_sha','github_run_id')})
 expected={f'{c}-{s:02}' for s in span for c in CONDITIONS}
 rows={f"{r['condition']}-{int(r['seed']):02}":r for r in table}
 req(set(rows)==set(receipts)==set(traces)==expected and len(rows)==len(table),tag+' incomplete or duplicate matrix keys')
 for key in sorted(expected&set(rows)&set(receipts)&set(traces)):
  c,s=key.rsplit('-',1);s=int(s);d=receipts[key];t=traces[key]
  try:
   case=audit(c,m,s,d,t,rows[key],tag+'/'+key)
   # actual source archives may still store legacy misleading trace_sha256; report only independent compressed trace digest
   overallkey=(m,s,c);req(overallkey not in overall,tag+' duplicated global case');overall[overallkey]=case
  except Exception as exc:fail.append(tag+'/'+key+' audit error '+repr(exc))
allkeys={(m,s,c) for m in MODELS for s in range(16) for c in CONDITIONS}
req(set(overall)==allkeys,'global 192-case coverage missing')
for m in MODELS:
 layouts=[]
 for s in range(16):
  if not all((m,s,c) in overall for c in CONDITIONS):continue
  q=[overall[m,s,c] for c in CONDITIONS];req(len({x['layout_sha256'] for x in q})==1,f'{m}/{s}: treatments differ in layout');layouts.append(q[0]['layout_sha256'])
  q1,q2=overall[m,s,'lose'],overall[m,s,'lose_rule_off']
  req(q1['physical_sha256']==q2['physical_sha256'] and q1['physical_receipt_sha256']==q2['physical_receipt_sha256'],f'{m}/{s}: rule-off changed native physics')
 req(len(layouts)==len(set(layouts))==16,f'{m}: layouts not all distinct')
for s in range(16):
 if all((m,s,'win') in overall for m in MODELS):
  req(len({overall[m,s,'win']['layout_sha256'] for m in MODELS})==1,f'{s}: cross robot layout mismatch')
for m in MODELS:
 req(len({(q['official_code'],q['portable_driver_sha256']) for q in manifests if q['model']==m})==1,f'{m}: mixed official code or portable hashes')
print(json.dumps({'pass':not fail,'failures':fail[:500],'failure_count':len(fail),'case_count':len(overall),'raw_recordings':len(overall),'archive_count':len(manifests),'ledger_schema':a.ledger,'exact_commit':a.commit,'exact_original_source_sha256':a.source_sha,'run_id':a.run_id,'cases':list(overall.values()),'manifests':manifests},indent=2))
sys.exit(bool(fail))
