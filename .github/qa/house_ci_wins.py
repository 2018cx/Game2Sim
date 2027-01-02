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
    evs=[json.loads(x) for x in trace.read_text().splitlines()];all_events=[];n=0;edge=0.;loads={};hits=0;bins=defaultdict(set);trash={};button=[];motor=[0.]*len(caps);last_t=-1.
    with gzip.open(raw,'rt') as f:
        for line in f:
            s=json.loads(line);n+=1;all_events+=s['events'];assert s['t']>=last_t;last_t=s['t']
            assert len(s['joints'])==len(caps) and len(s['poses'])==6 and set(s['soft_nodes'])=={'cloth','sage','ochre'} and all(len(v)==25 for v in s['soft_nodes'].values())
            for i,j in enumerate(s['joints']):
                motor[i]=max(motor[i],abs(j[3]));assert abs(j[3])<=caps[i]+.005
            for k,x in s['coverage'].items():
                tag,material=ast.literal_eval(k);bins[tag].update(x)
            for e in s['events']:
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
    assert set(trash)=={'trash0','trash1','trash2'} and len(button)==1 and hits>0 and edge>.0003 and len(loads)==7
    assert set(bins)=={*(f'stain{i}' for i in range(3)),*(f'paint{i}' for i in range(4))} and all(x=={0,1,2} for x in bins.values())
    for event,indices in [('trash_collected',{0,1,2}),('stain_removed',{0,1,2}),('patch_painted',{0,1,2,3})]:assert {e['index'] for e in evs if e['event']==event}==indices
    assert sum(e['event']=='work_order_completed' for e in evs)==1 and evs[-1]['event']=='trial_end' and evs[-1]['completed']
    return {'seed':seed,'runtime':code,'source_start':row['start'],'native_raw_sha256':sha(raw),'native_frames':n,'native_ticks':a['solver_ticks_including_settle'],'trace_sha256':sha(trace),'rate_sha256':sha(rate),
      'actual_raw_event_stream_equals_official_trace':True,'native_zero_rate_violations':True,'scored_subgoals':10,'native_physical_surface_bins':{k:sorted(v) for k,v in bins.items()},'actual_soft_load_samples':hits,'peak_native_coupon_load_N':loads,'max_actual_mesh_edge_change_m':edge,'trash_contact_proof':trash,'button_contact_proof':button,'actual_motor_load_caps':caps,'actual_motor_peak':motor}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('source',type=P);ap.add_argument('runnerdir',type=P);ap.add_argument('code');ap.add_argument('span');ap.add_argument('output',type=P);ap.add_argument('--expected-starts',type=P);a=ap.parse_args()
 root=a.source.resolve();runner=a.runnerdir.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);seeds=seeds_of(a.span)
 sys.path.insert(0,str(runner));import trials
 assert trials.code_of(root,trials.load_task(root))==a.code and not (root/'results/trials.csv').exists()
 gitsha=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
 source_files={p.relative_to(root).as_posix():sha(p) for d in ('env','policies') for p in (root/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts};source_files['task.json']=sha(root/'task.json')
 sys.path.insert(0,str(root));from env.room import Room
 starts={}
 expected=json.loads(a.expected_starts.read_text()) if a.expected_starts else {}
 for s in seeds:
    r=Room(s)
    try:starts[str(s)]=trials.digest(r.start)
    finally:r.close()
    if str(s) in expected:assert starts[str(s)]==expected[str(s)]
 rates=root/'results/rate-audit';rates.mkdir(parents=True);record=root/'recordings';record.mkdir(exist_ok=True)
 env={**os.environ,'GAME2SIM_CAPTURE_DIR':str(record),'GAME2SIM_SPEED_AUDIT_DIR':str(rates),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'};env.pop('GAME2SIM_VIDEO_CAPTURE_DIR',None)
 subprocess.run([sys.executable,'-u',str(runner/'run_trials.py'),str(root),'--only','win','--seeds',a.span,'--repeats','1'],env=env,check=True)
 assert trials.code_of(root,trials.load_task(root))==a.code and all(sha(root/k)==v for k,v in source_files.items())
 rows=list(csv.DictReader((root/'results/trials.csv').open()));assert {int(r['seed']) for r in rows}==set(seeds) and len(rows)==len(seeds)
 proof=[];prefix=f'house-win-ci-{root.name}-{a.span}'
 for r in rows:
    s=int(r['seed']);assert r['start']==starts[str(s)]
    raw=record/f'win-{s}.jsonl.gz';trace=root/r['trace_ref'];rate=rates/f'win-{s}.json'
    v=verify_win(root,r,raw,trace,rate,a.code);proof.append(v)
    for path,name in ((raw,f'{prefix}-win-{s}.jsonl.gz'),(trace,f'{prefix}-trace-{s}.jsonl'),(rate,f'{prefix}-rate-{s}.json')):
      if path==trace:(out/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes(),compresslevel=6,mtime=0))
      else:shutil.copy2(path,out/name);assert sha(out/name)==sha(path)
 shutil.copy2(root/'results/trials.csv',out/f'{prefix}-trials.csv')
 receipt={'task':root.name,'runtime':a.code,'span':a.span,'source_commit':gitsha,'github_run_id':os.environ.get('GITHUB_RUN_ID',''),
    'official_runner_sha256':{k:sha(runner/k) for k in ('trials.py','run_trials.py')},'source_file_sha256':source_files,'independent_actual_start_fingerprints':starts,
    'expected_control_starts_checked':{k:expected[k] for k in starts if k in expected},'verified_native_wins':proof,'result_asset_sha256':{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}}
 f=out/f'{prefix}-receipt.json';f.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
 assert sum(p.stat().st_size for p in out.iterdir() if p.is_file())<150000000
 print('HOUSE_WIN_RECEIPT',json.dumps({'task':root.name,'runtime':a.code,'span':a.span,'actual_verified_wins':len(proof),'receipt_sha256':sha(f),'raw_sha256':[q['native_raw_sha256'] for q in proof]},sort_keys=True),flush=True)
if __name__=='__main__':main()
