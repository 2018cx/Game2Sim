"""Verify per-seed Review B actual physical action evidence from existing traces only."""
from pathlib import Path
from collections import Counter
import json,gzip,hashlib,sys,csv
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def finger_contacts(frame,fixture,robot,fingers,threshold):
 out=[]
 for c in frame.get('contacts',[]):
  if len(c)<7:continue
  a,b,ia,ib,*_=c
  if (a,b)==(fixture,robot):a,b,ia,ib=b,a,ib,ia
  if (a,b)==(robot,fixture) and ia in fingers and ib==0 and c[6]>threshold:
   out.append({'finger':ia,'normal_force_N':c[6]})
 return out
def audit_seed(task,role,seed,official,record):
 model=json.loads((task/'task.json').read_text())['id']
 robot='kinova_gen3' if model.endswith('-gen3') else 'iiwa' if model.endswith('-iiwa') else 'xarm6' if model.endswith('-xarm6') else 'franka_panda'
 fingers={8,9} if robot=='xarm6' else {9,10}
 with official.open() as f:events=[json.loads(l) for l in f if l.strip()]
 targets={'furnace_access_opened':('furnace_hatch','hatch_joint_m',.112,.05,False),'output_drawer_pulled':('output_drawer','drawer_joint_m',.105,.05,True),'selector_pressed':('recipe_selector','selector_joint_m',.009,.12,False)}
 relevant=[e for e in events if e['event'] in targets or e['event'] in ('recipe_finished','delivered','trial_end')]
 chosen={};raw_recipe=[];raw_delivery=[];terminal=None
 with gzip.open(record,'rt') as f:
  for number,l in enumerate(f,1):
   frame=json.loads(l)
   for e in frame.get('events',[]):
    key=e['event']
    if key in targets:
     assert key not in chosen,(role,seed,key,'duplicate')
     fixture,joint,mintravel,minforce,bilateral=targets[key]
     measured=abs(float(frame[joint]));eventtravel=float(e['deflection_m'] if key=='selector_pressed' else e['travel_m'])
     contacts=finger_contacts(frame,fixture,robot,fingers,minforce)
     assert measured+1e-6>=mintravel and eventtravel+1e-6>=mintravel and contacts,(role,seed,key,'insufficient raw motion/contact',frame[joint],contacts)
     assert abs(measured-eventtravel)<.00011,(role,seed,key,'event/raw mismatch')
     if bilateral:assert {c['finger'] for c in contacts}==fingers and e['physical_bilateral_contact'] is True,(role,seed,key,'not bilateral')
     if key=='furnace_access_opened':assert e['physical_contact'] is True
     if key=='selector_pressed':assert e['contact_s']>=.0666
     chosen[key]={'frame_line':number,'raw_t':frame['t'],'event_t':e['t'],'joint':joint,'raw_travel_m':measured,'event_travel_m':eventtravel,'contact_threshold_N':minforce,'actual_finger_contacts':contacts,'contact_s':e.get('contact_s')}
    elif key=='recipe_finished':raw_recipe.append((number,e))
    elif key=='delivered':raw_delivery.append((number,e))
    elif key=='trial_end':terminal=e
 assert set(chosen)==set(targets),(role,seed,'missing physical action event',chosen)
 assert len(raw_recipe)==10 and len(raw_delivery)==4,(role,seed,len(raw_recipe),len(raw_delivery))
 produced=Counter();material_events=Counter()
 for _,e in raw_recipe:produced[e['material']]+=e['count'];material_events[e['material']]+=1
 assert dict(produced)=={'plate':6,'gear':2,'belt':4} and dict(material_events)=={'plate':6,'gear':2,'belt':2},(role,seed,produced)
 assert len({e['item'] for _,e in raw_delivery})==4 and all(e['material']=='belt' for _,e in raw_delivery)
 assert terminal and terminal['completed'] is True and events[-1]['event']=='trial_end' and events[-1]['completed'] is True
 # The official table's event trace and each native frame must independently agree.
 for key in targets:
  matches=[e for e in relevant if e['event']==key]
  assert len(matches)==1 and abs(matches[0]['t']-chosen[key]['event_t'])<.00011,(role,seed,key,'official/native event mismatch')
 assert [e for _,e in raw_recipe]==[e for e in relevant if e['event']=='recipe_finished']
 assert [e for _,e in raw_delivery]==[e for e in relevant if e['event']=='delivered']
 return {'model_role':role,'seed':seed,'official_trace':str(official.relative_to(task)),'official_sha256':sha(official),'raw_archive_member':f'recordings/win-{seed}.jsonl.gz','raw_sha256':sha(record),'scored_recipe_events':10,'scored_deliveries':4,'scored_subgoals_lower_bound':14,'additional_physical_prerequisites':3,'qualifying_non_grasp_action_kinds':3,'produced':dict(produced),'action_categories':{'opening':chosen['furnace_access_opened'],'pulling':chosen['output_drawer_pulled'],'pressing':chosen['selector_pressed']},'recipe_raw_frame_lines':[n for n,e in raw_recipe],'delivery_raw_frame_lines':[n for n,e in raw_delivery]}
def run(root,out,roles=None):
 roles=roles or {'first':'factorio-belt-budget','second':'factorio-belt-budget-xarm6','third':'factorio-belt-budget-iiwa'}
 rows=[];wins=[]
 for role,name in roles.items():
  task=root/Path(name)
  model_id=json.loads((task/'task.json').read_text())['id']
  with (task/'results/trials.csv').open() as f:table=list(csv.DictReader(f))
  for seed in range(41,57):
   official_rows=[r for r in table if r['condition']=='win' and int(r['seed'])==seed and int(r['trial'])==0]
   assert len(official_rows)==1 and int(official_rows[0]['completed'])==1 and not int(official_rows[0]['timed_out']) and not official_rows[0]['prohibited_action']
   t=official_rows[0]['trace_ref']
   assert t and (task/t).resolve().is_relative_to(task.resolve())
   row=audit_seed(task,role,seed,task/t,task/'downloads/recordings'/f'win-{seed}.jsonl.gz')
   rows.append(row)
   wins.append({'model_id':model_id,'seed':seed,'subgoals':row['scored_subgoals_lower_bound'],'action_kinds':['opening','pulling','pressing'],'trace_ref':t,'evidence':row})
 minima={}
 for role in roles:
  r=[x for x in rows if x['model_role']==role]
  minima[role]={'wins_checked':len(r),'min_actual_scored_subgoals':min(x['scored_subgoals_lower_bound'] for x in r),'min_non_grasp_action_kinds':min(x['qualifying_non_grasp_action_kinds'] for x in r),'min_open_travel_m':min(x['action_categories']['opening']['raw_travel_m'] for x in r),'min_pull_travel_m':min(x['action_categories']['pulling']['raw_travel_m'] for x in r),'min_press_travel_m':min(x['action_categories']['pressing']['raw_travel_m'] for x in r),'min_press_event_contact_s':min(x['action_categories']['pressing']['contact_s'] for x in r)}
 assert len(rows)==len(wins)==48 and len({(w['model_id'],w['seed']) for w in wins})==48 and all(q['wins_checked']==16 for q in minima.values())
 data={'ready':True,'description':'Actual official event traces cross-matched to native raw frame events and measured finger contacts/fixture travel, all 48 winning trials. No new simulator runs. Opening/pulling/pressing categories are distinct real physical mechanisms, not grasp/place or motion commands. Production lower bound count excludes interface prerequisites. Press dwell is code-recorded consecutive detector samples; raw storage sampled at native frame cadence, so the threshold event frame independently confirms contact and travel but does not store every detector sample.','per_model_minima':minima,'wins':wins,'per_seed_evidence':rows}
 out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(out)
 return data
if __name__=='__main__':
 run(Path(sys.argv[1]),Path(sys.argv[2]))
