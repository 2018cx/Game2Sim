"""Genuine exact-source native House win-only shard with original raw physical evidence."""
import argparse,ast,csv,gzip,hashlib,json,math,os,pathlib,shutil,subprocess,sys
from collections import defaultdict
P=pathlib.Path
def sha(p):return hashlib.file_digest(P(p).open('rb'),'sha256').hexdigest()
def seeds_of(span):
    lo,hi=map(int,span.split('-'));assert 101<=lo<=hi<=116;return list(range(lo,hi+1))
def verify_win(root,row,raw,trace,rate,code):
    from env import softface
    from env.room import FINGERS
    from env.layout import layout
    seed=int(row['seed']);assert row['code']==code and row['condition']==row['plan']=='win' and row['trial']=='0' and row['completed']=='1' and row['timed_out']=='0' and float(row['benchmark_score'])==100 and not row['prohibited_action']
    a=json.loads(rate.read_text());caps=[87,87,87,87,12,12,12,20,20] if root.name=='house-flipper-2-utility-room' else ([140,140,120,110,70,32,32,20,20] if root.name.endswith('iiwa') else [50,50,32,32,32,20,20,20])
    assert a['seed']==seed and a['condition']=='win' and a['score']==100 and a['completed'] and not any(a['raw_joint_tick_excess']) and not any(a['excess_over_numerical_tolerance'])
    assert a['solver_ticks_including_settle']==round(a['simulated_seconds']*240)+40 and len(a['actual_native_peak'])==len(a['hardware_rates'])==len(caps)
    assert all(x<=y+1e-10 for x,y in zip(a['actual_native_peak'],a['hardware_rates']))
    evs=[json.loads(x) for x in trace.read_text().splitlines()];all_events=[];n=0;edge=0.;loads={};hits=0;bins=defaultdict(set);trash={};button=[];motor=[0.]*len(caps);last_t=-1.; dust=[]; suction_frames=0; last_vacuum=None
    with gzip.open(raw,'rt') as f:
        for line in f:
            s=json.loads(line);n+=1;all_events+=s['events'];assert s['t']>=last_t;last_t=s['t']
            assert len(s['joints'])==len(caps) and len(s['poses'])==11 and set(s['soft_nodes'])=={'cloth','sage','ochre'} and all(len(v)==25 for v in s['soft_nodes'].values())
            for i,j in enumerate(s['joints']):
                motor[i]=max(motor[i],abs(j[3]));assert abs(j[3])<=caps[i]+.005
            for k,x in s['coverage'].items():
                tag,material=ast.literal_eval(k);bins[tag].update(x)
            v=s["vacuum_physical"]
            assert len(v["force_ticks"])==len(v["intake_contact_ticks"])==len(v["max_lift_m"])==len(v["cup_support_ticks"])==4
            assert all(0<=x<=.03600001 for x in v["active_forces_N"])
            assert 0<=v["peak_equal_opposite_reaction_N"]<=.14400001
            if last_vacuum is not None:
                for key in ("force_ticks","intake_contact_ticks","max_lift_m","cup_support_ticks"):
                    assert all(b>=a-1e-12 for a,b in zip(last_vacuum[key],v[key])),(seed,key)
            last_vacuum=v
            for grain,force,position in v["actual_force_samples"]:
                assert 0<=grain<4 and 0<math.sqrt(sum(x*x for x in force))<=.03600001
                if v["actual_held"] and v["motor_on"]:suction_frames+=1
            for e in s['events']:
                if e["event"]=="dust_zone_vacuumed":
                    assert e["particles"]==4 and v["dust_cleaned"] and v["currently_supported"]==[0,1,2,3] and not v["motor_on"]
                    assert all(x>=20 for x in v["force_ticks"]+v["intake_contact_ticks"])
                    assert all(x>=.028 for x in v["max_lift_m"]) and all(x>=8 for x in v["cup_support_ticks"])
                    for grain in range(4):
                        tag="dust"+str(grain)
                        x,y,z=s["poses"][tag][0];speed=math.sqrt(sum(u*u for u in s["velocities"][tag][0]))
                        assert abs(x-.41)<.046 and abs(y-.214)<.034 and .029<z<.065 and speed<.03
                        contact=[c for c in s["contacts"] if set(c[:2])=={tag,"dust_cup"} and c[6]>.0001]
                        assert contact,(seed,tag)
                    dust.append({"t":s["t"],"force_ticks":v["force_ticks"],"intake_contact_ticks":v["intake_contact_ticks"],"max_lift_m":v["max_lift_m"],"cup_support_ticks":v["cup_support_ticks"],"peak_equal_opposite_reaction_N":v["peak_equal_opposite_reaction_N"]})

                if e['event']=='trash_collected':
                    tag='trash'+str(e['index']);x,y,z=s['poses'][tag][0];speed=math.sqrt(sum(u*u for u in s['velocities'][tag][0]))
                    ct=[c for c in s['contacts'] if tag in c[:2] and any(str(v).startswith('static:') for v in c[:2]) and c[6]>.035]
                    assert tag not in s['held'] and .35<x<.47 and -.21<y<.17 and .04<z<.08 and speed<.05 and ct
                    trash[tag]={'t':s['t'],'xyz':[x,y,z],'speed_m_s':speed,'native_support_force_N':max(c[6] for c in ct)}
                if e['event']=='submit_button':
                    names={'panda','kuka-iiwa14-r820','ufactory-xarm6'};native=[]
                    for c in s['contacts']:
                        if c[0] in names and str(c[1]).startswith('static:') and c[3]==0 and c[2] in FINGERS and c[6]>.035:native.append(c)
                        if c[1] in names and str(c[0]).startswith('static:') and c[2]==0 and c[3] in FINGERS and c[6]>.035:native.append(c)
                    assert native;button.append({'t':s['t'],'native_finger_button_normal_N':max(c[6] for c in native)})
            if n%25==0 or s['soft_load_bearing_contacts']:
                for nodes in s['soft_nodes'].values():
                    for i,j,_ in softface.EDGES:edge=max(edge,abs(math.dist(nodes[i],nodes[j])-math.dist(softface.POINTS[i],softface.POINTS[j])))
            for q in s['soft_load_bearing_contacts']:
                tool,tag=q['tool'],q['surface'];native=sum(c[6] for c in s['contacts'] if tag in c[:2] and any(isinstance(v,str) and v.startswith('flex:'+tool+':') for v in c[:2]) and c[6]>0)
                reaction=abs(s['coupon_joint_states'][tag][3]);assert tool in s['held'] and native>=.10-1e-6 and abs(reaction-q['force_N'])<.001 and not any({c[0],c[1]}=={tool,tag} and c[6]>.05 for c in s['contacts'])
                hits+=1;loads[tag]=max(loads.get(tag,0.),q['force_N'])
    assert n>4000 and all_events==evs and s['source_score']==1 and s['benchmark_score']==100 and abs(last_t-float(row['seconds']))<.00051
    assert s['trash']==[0,1,2] and s['stains']==[0,1,2] and len(s['paint'])==4 and set(s['paint'].values())=={layout(seed)['request']}
    assert suction_frames>0 and len(dust)==1 and s['vacuum_physical']['dust_cleaned']
    assert set(trash)=={'trash0','trash1','trash2'} and len(button)==1 and hits>0 and edge>.0003 and len(loads)==7
    assert set(bins)=={*(f'stain{i}' for i in range(3)),*(f'paint{i}' for i in range(4))} and all(x=={0,1,2} for x in bins.values())
    for event,indices in [('trash_collected',{0,1,2}),('stain_removed',{0,1,2}),('patch_painted',{0,1,2,3})]:assert {e['index'] for e in evs if e['event']==event}==indices
    assert sum(e['event']=='work_order_completed' for e in evs)==1 and evs[-1]['event']=='trial_end' and evs[-1]['completed']
    return {'seed':seed,'runtime':code,'source_start':row['start'],'native_raw_sha256':sha(raw),'native_frames':n,'native_ticks':a['solver_ticks_including_settle'],'trace_sha256':sha(trace),'rate_sha256':sha(rate),
      'actual_raw_event_stream_equals_official_trace':True,'native_zero_rate_violations':True,'scored_subgoals':11,'action_kinds':['wiping','vacuuming','pressing'],'native_suction_samples':suction_frames,'native_dust_proof':dust,'native_physical_surface_bins':{k:sorted(v) for k,v in bins.items()},'actual_soft_load_samples':hits,'peak_native_coupon_load_N':loads,'max_actual_mesh_edge_change_m':edge,'trash_contact_proof':trash,'button_contact_proof':button,'actual_motor_load_caps':caps,'actual_motor_peak':motor}
