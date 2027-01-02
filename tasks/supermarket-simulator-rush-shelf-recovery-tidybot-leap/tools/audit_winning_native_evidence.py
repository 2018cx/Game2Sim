"""Independent raw+trace audit for every winning model/seed. No simulation.
Fails if distinct physical action evidence is absent; does not manufacture it.
"""
import argparse,csv,gzip,hashlib,json,math,random
from collections import Counter,deque
from pathlib import Path

NATIVE_GROUPS={
 'stretch':({'finger_left'},{'finger_right'}),
 'leap':({'h_th_tip'}|{f'h_th_ds_collision_{i}' for i in (1,2,3)},{f'h_{d}_{k}' for d in ('if','mf','rf') for k in ('tip','md_collision_5','ds_collision_1','ds_collision_2','ds_collision_3')}),
 'tiago':({'tiago_left_finger','tiago_left_finger_transition'},{'tiago_right_finger','tiago_right_finger_transition'})}
SCAN=(.18,2.11,.90); WIDTHS=(.105,.085,.11); PACKS={0:(-.38,2.24),5:(.70,2.24)}; STOCK_MIN=5

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()

def contact_between(row,a,b,min_normal=0.):
 return [c for c in row['contacts'] if ((c[0]==a and c[1] in b) or (c[1]==a and c[0] in b)) and abs(c[4][0])>=min_normal]

def opposed_contact_witness(pair,pos):
 # The force-bearing thumb/finger surfaces must lie on opposite sides of
 # actual carton center; use the independent raw world contact locations.
 best=1.
 for a in pair[0]:
  for b in pair[1]:
   x=[v-p for v,p in zip(a[3],pos)];y=[v-p for v,p in zip(b[3],pos)]
   dr=math.sqrt(sum(v*v for v in x)*sum(v*v for v in y))
   if dr>1e-8:best=min(best,sum(i*j for i,j in zip(x,y))/dr)
 return best

def carton_bottom_height(pos,quat):
 # Native free-body quaternion w,x,y,z. The actual 110x60x110mm box can
 # rest upright or on its 60mm side after a physical release; require its
 # support plane and actual force-bearing contact, not an arbitrary center z.
 w,x,y,z=quat; vertical=(2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y))
 return pos[2]-sum(abs(v)*half for v,half in zip(vertical,(.055,.030,.055)))

def audit(model,seed,raw,table=None):
 groups=NATIVE_GROUPS[model]; order=list(range(6));random.Random(seed).shuffle(order); bodyids={sku:i+1 for i,sku in enumerate(order)}
 ring=deque(maxlen=5);last=None;count=0;drive_distance=0.;drives=0;scan_proofs=[];press_proofs=[];stock_proofs=[];events=[]
 for line in gzip.open(raw,'rt'):
  row=json.loads(line);count+=1
  if last is not None:
   assert row['t']>=last['t'],(seed,'nonmonotonic native time')
   if row['act']=='drive' and last['act']=='drive':drive_distance+=math.dist(row['body_pos'][7][:2],last['body_pos'][7][:2])
  ring.append(row)
  for e in row['events']:
   events.append(e);kind=e['event'];ts=e['t']; nearby=[q for q in ring if abs(q['t']-ts)<.13]
   if kind=='action' and e.get('action')=='drive':drives+=1
   if kind=='shelf_stocked':
    sku=e['sku'];slot=e['slot']; witnesses=[]
    for q in nearby:
     pos=q['body_pos'][bodyids[sku]]; c=contact_between(q,f'carton_{sku}',{f'shelf_top_{slot}'},.001)
     if sku not in q['grip_skus'] and c and .770<pos[2]<.829:witnesses.append({'t':q['t'],'position_m':pos,'support_contacts':[x[:2] for x in c]})
    assert witnesses,(model,seed,'stock support not shown',e)
    stock_proofs.append({'event':e,'native_support':witnesses[-1]})
   if kind=='checkout_scanned':
    sku=e['sku'];w=[]
    for q in nearby:
     pos=q['body_pos'][bodyids[sku]]; pair=[contact_between(q,f'carton_{sku}',g,.001) for g in groups]
     if q['act']=='scan' and sku in q['grip_skus'] and sku in q['stocked'] and all(abs(a-b)<d+.002 for a,b,d in zip(pos,SCAN,WIDTHS)) and all(pair):
      opposition=opposed_contact_witness(pair,pos)
      if model=='leap' and opposition>=0:continue
      w.append({'t':q['t'],'held_position_m':pos,'opposition_cosine':round(opposition,5),'opposing_native_contacts':[[x[:2]+[x[3],x[4][0]] for x in gp] for gp in pair]})
    assert w,(model,seed,'held scan not shown in raw native window',e)
    scan_proofs.append({'event':e,'native_held_scan':w[-1]})
   if kind=='card_terminal_pressed':
    pending=[x['event']['sku'] for x in scan_proofs if not any(z['event']=='checkout_paid' and z['sku']==x['event']['sku'] for z in events)]
    assert len(pending)==1,(model,seed,'no unique pending receipt',e);sku=pending[0]
    assert e['travel_m']>=.0085 and e['normal_contact_n']>=.35 and e['dwell_s']>=.064,e
    w=[]
    for q in nearby:
     contact=contact_between(q,'payment_approval_key',set.union(*groups),.35)
     pos=q['body_pos'][bodyids[sku]]; supported=contact_between(q,f'carton_{sku}',{f'pack_table_{sku}'},.001)
     bottom=carton_bottom_height(pos,q['body_quat'][bodyids[sku]])
     on_tray=supported and abs(bottom-.730)<.004 and all(abs(a-b)<d for a,b,d in zip(pos[:2],PACKS[sku],(.19,.22)))
     if q['act']=='press' and not q['grip_skus'] and q.get('card_button_travel_m',0)>=.0085 and contact and on_tray:
      w.append({'t':q['t'],'travel_m':q['card_button_travel_m'],'actual_native_terminal_contact':[x[:2]+[x[4][0]] for x in contact],'scanned_sku':sku,'actual_packed_position_m':pos,'actual_carton_bottom_m':round(bottom,6),'actual_pack_support_contacts':[x[:2]+[x[4][0]] for x in supported]})
    assert w,(model,seed,'physical terminal press not shown in raw native window',e)
    press_proofs.append({'event':e,'native_press':w[-1]})
  last=row
 assert last and count>0 and drive_distance>.2 and drives>0,(model,seed,'no actual base travel')
 assert len({e['event']['sku'] for e in stock_proofs})>=STOCK_MIN and len(scan_proofs)==2 and len(press_proofs)==2,(model,seed,'wrong workflow count')
 paid=[e for e in events if e['event']=='checkout_paid']; assert {e['sku'] for e in paid}=={0,5} and len(paid)==2
 assert last['score_cents']==948 and sorted(last['paid'])==[0,5] and any(e['event']=='round_complete' for e in events)
 assert all(any(p['event']['t']<=e['t']<=p['event']['t']+.001 for p in press_proofs) for e in paid)
 scored=[e for e in events if e.get('scored_subgoal')];assert len(scored)>=STOCK_MIN
 result={'model':model,'seed':seed,'raw_recording':str(raw),'raw_sha256':digest(raw),'recorded_samples':count,'sim_seconds':last['t'],'source_score':last['score_cents']/100,'real_supported_stock_count':len(stock_proofs),'scored_subgoal_count':len(scored),'scored_subgoal_types':dict(Counter(e['event'] for e in scored)),'distinct_non_grasp_action_kinds':['drive','held_optical_scan','native_card_terminal_press'],'actual_native_base_distance_m':round(drive_distance,5),'drive_action_events':drives,'stock_native_witnesses':stock_proofs,'held_scan_native_witnesses':scan_proofs,'spring_press_native_witnesses':press_proofs,'per_physics_tick_motor_audit':last.get('motor_audit')}
 if table is not None:
  row=next(r for r in csv.DictReader(Path(table).open()) if r['condition']=='win' and int(r['seed'])==seed and r['completed']=='1')
  assert abs(float(row['seconds'])-last['t'])<1e-5 and float(row['source_score'])==result['source_score']
  trace=Path(table).parent/Path(row['trace_ref']).relative_to('results'); assert trace.exists()
  trace_events=[json.loads(l) for l in trace.open()]; assert trace_events==events,(model,seed,'official event trace differs from native raw events')
  result.update(runtime_digest=row['code'],trial_commit=row['commit'],official_trace_ref=row['trace_ref'],official_trace_sha256=digest(trace))
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--model',choices=NATIVE_GROUPS,required=True);ap.add_argument('--recordings',required=True);ap.add_argument('--table');ap.add_argument('--out',required=True);ap.add_argument('--seed',type=int);a=ap.parse_args();results=[]
 for seed in ([a.seed] if a.seed is not None else range(16)):
  raw=Path(a.recordings)/f'win-{seed:02d}.jsonl.gz';r=audit(a.model,seed,raw,a.table);results.append(r);print(a.model,seed,r['real_supported_stock_count'],r['scored_subgoal_count'],r['distinct_non_grasp_action_kinds'],flush=True)
 Path(a.out).write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
