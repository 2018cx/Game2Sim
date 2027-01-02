"""Independent actual native House reference replay+raw+video, no uploads.
Run on a standard separate CPU runner with pinned task source, not a staged image."""
import argparse,csv,gzip,hashlib,json,math,os,pathlib,shutil,subprocess,sys,tarfile,tempfile
from collections import defaultdict
P=pathlib.Path
def sha(p):return hashlib.file_digest(P(p).open('rb'),'sha256').hexdigest()
def semantic(events):return [{k:v for k,v in e.items() if k!='t'} for e in events if e['event']!='command']
ap=argparse.ArgumentParser()
ap.add_argument('source',type=P);ap.add_argument('runnerdir',type=P);ap.add_argument('label',choices=['first','iiwa','xarm6']);ap.add_argument('plan',choices=['win','lose'])
ap.add_argument('code');ap.add_argument('reference_csv',type=P);ap.add_argument('reference_trace',type=P);ap.add_argument('output',type=P)
ap.add_argument('--original-win-sha');a=ap.parse_args()
source=a.source.resolve();runner=a.runnerdir.resolve();output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
assert a.plan=='win' or a.label=='first'
sys.path.insert(0,str(runner));from trials import code_of,load_task
assert code_of(source,load_task(source))==a.code
source_commit=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
src_bytes={p.relative_to(source).as_posix():sha(p) for d in ('env','policies') for p in (source/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
src_bytes['task.json']=sha(source/'task.json')
reference=next(r for r in csv.DictReader(a.reference_csv.open()) if r['condition']==a.plan and int(r['seed'])==101 and int(r['trial'])==0)
ref_events=[json.loads(x) for x in a.reference_trace.read_text().splitlines()]
completed=a.plan=='win';score=100 if completed else 60;reason='' if completed else 'wrong_finish_submission'
assert reference['code']==a.code and (int(reference['completed']),int(reference['timed_out']),float(reference['benchmark_score']),reference['prohibited_action'])==(int(completed),0,score,reason)
with tempfile.TemporaryDirectory(prefix='actual-house-media-') as td:
    tmp=P(td);root=tmp/source.name;root.mkdir()
    for d in ('env','policies'):shutil.copytree(source/d,root/d,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(source/'task.json',root/'task.json')
    (root/'tools').mkdir()
    for n in ('encode_native.py','arctic_hud.py','unlabeled_shots.py'):shutil.copy2(source/'tools'/n,root/'tools'/n)
    assert code_of(root,load_task(root))==a.code
    frames=tmp/'frames';cap=tmp/'raw';rates=root/'results/rate-audit'
    for d in (frames,cap,rates):d.mkdir(parents=True,exist_ok=True)
    env={**os.environ,'GAME2SIM_CAPTURE_DIR':str(cap),'GAME2SIM_VIDEO_CAPTURE_DIR':str(frames),'GAME2SIM_SPEED_AUDIT_DIR':str(rates),
       'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
    # A fully new genuine native execution with native cameras and recording.
    # No original result rows are imported into this trial workspace.
    subprocess.run([sys.executable,'-u',str(runner/'run_trials.py'),str(root),'--only',a.plan,'--seeds','101','--repeats','1'],env=env,check=True)
    assert code_of(root,load_task(root))==a.code and all(sha(root/k)==v for k,v in src_bytes.items())
    actual=list(csv.DictReader((root/'results/trials.csv').open()));assert len(actual)==1
    row=actual[0]
    assert row['code']==a.code and row['condition']==row['plan']==a.plan and int(row['seed'])==101 and int(row['trial'])==0
    assert row['start']==reference['start'] and (int(row['completed']),int(row['timed_out']),float(row['benchmark_score']),row['prohibited_action'])==(int(completed),0,score,reason),row
    trace=root/row['trace_ref'];evs=[json.loads(x) for x in trace.read_text().splitlines()]
    assert semantic(evs)==semantic(ref_events),(semantic(evs),semantic(ref_events))
    assert evs[-1]['event']=='trial_end' and bool(evs[-1]['completed'])==completed
    rate=rates/f'{a.plan}-101.json';audit=json.loads(rate.read_text())
    dimensions=8 if a.label=='xarm6' else 9
    assert audit['condition']==a.plan and audit['seed']==101 and audit['completed']==completed and audit['score']==score
    assert audit['solver_ticks_including_settle']==round(audit['simulated_seconds']*240)+40
    assert len(audit['hardware_rates'])==len(audit['actual_native_peak'])==len(audit['raw_joint_tick_excess'])==dimensions and not any(audit['raw_joint_tick_excess']) and not any(audit['excess_over_numerical_tolerance'])
    assert all(x<=y+1e-10 for x,y in zip(audit['actual_native_peak'],audit['hardware_rates']))
    raw=cap/f'{a.plan}-101.jsonl.gz';assert raw.is_file()
    raw_sha=sha(raw);n=0;all_events=[];loads={};bad=0;hits=0;edge=0.
    sys.path.insert(0,str(root));from env import softface
    with gzip.open(raw,'rt') as f:
        for line in f:
            state=json.loads(line);n+=1;all_events+=state['events']
            if state['soft_load_bearing_contacts'] or n%25==0:
                for nodes in state['soft_nodes'].values():
                    for i,j,_ in softface.EDGES:edge=max(edge,abs(math.dist(nodes[i],nodes[j])-math.dist(softface.POINTS[i],softface.POINTS[j])))
            for q in state['soft_load_bearing_contacts']:
                hits+=1;tool,tag=q['tool'],q['surface'];loads[tag]=max(loads.get(tag,0.),q['force_N'])
                native=sum(c[6] for c in state['contacts'] if tag in c[:2] and any(isinstance(t,str) and t.startswith('flex:'+tool+':') for t in c[:2]) and c[6]>0)
                reaction=abs(state['coupon_joint_states'][tag][3]);rigid=any({c[0],c[1]}=={tool,tag} and c[6]>.05 for c in state['contacts'])
                if tool not in state['held'] or native<.099999 or abs(reaction-q['force_N'])>.001 or rigid:bad+=1
    assert n>4000 and state['benchmark_score']==score and bool(state['source_score'])==completed and all_events==evs
    assert hits>0 and len(loads)==7 and bad==0 and edge>.0003,(hits,loads,bad,edge)
    print('ACTUAL NATIVE MEDIA STATE VERIFIED',json.dumps({'runtime':a.code,'native_ticks':audit['solver_ticks_including_settle'],'raw_frames':n,'raw_sha256':raw_sha,'actual_trace_events':len(evs),'score':score,'soft_load_samples':hits}),flush=True)
    # Exact remote native raw is used as a member solely for consistent video
    # audit schema. The actual compressed raw bytes are also exported directly.
    member=raw.name;archive=tmp/'media-raw-member.tar'
    with tarfile.open(archive,'w') as f:f.add(raw,arcname=member,recursive=False)
    stem=f'house-soft-{a.label}-{a.plan}-101'
    video=output/f'{stem}.mp4'
    result=json.loads(subprocess.check_output([sys.executable,str(root/'tools/encode_native.py'),str(frames/f'{a.plan}-101'),str(archive),str(video),'--member',member,'--sha',raw_sha],text=True))
    assert result['terminal_completed']==completed and result['terminal_score']==score and result['source_recording_sha256']==raw_sha
    assert result['samples_matched_native_mesh_and_score']>50 and float(result['ffprobe']['format']['duration'])<300
    raw_name=f'{stem}-media-state.jsonl.gz';shutil.copy2(raw,output/raw_name);assert sha(output/raw_name)==raw_sha
    tr_name=f'{stem}-native-events.jsonl.gz';(output/tr_name).write_bytes(gzip.compress(trace.read_bytes(),compresslevel=6,mtime=0));assert gzip.decompress((output/tr_name).read_bytes())==trace.read_bytes()
    rate_name=f'{stem}-native-rates.json';shutil.copy2(rate,output/rate_name);assert sha(output/rate_name)==sha(rate)
    frame_manifest=frames/f'{a.plan}-101/frames.jsonl'
    frame_manifest_name=f'{stem}-native-frame-manifest.jsonl.gz'
    (output/frame_manifest_name).write_bytes(gzip.compress(frame_manifest.read_bytes(),compresslevel=6,mtime=0))
    assert hashlib.sha256(gzip.decompress((output/frame_manifest_name).read_bytes())).hexdigest()==result['live_capture_frame_manifest_sha256']
    result.update(media_origin='independent actual native reference execution on standard GitHub CPU runner, live same-simulator camera capture, frame/SHA verification against its own actual full raw; local official raw remains separate',
      runtime=a.code,source_commit=source_commit,github_run_id=os.environ.get('GITHUB_RUN_ID',''),source_file_sha256=src_bytes,
      actual_media_raw_asset=raw_name,actual_media_raw_sha256=raw_sha,actual_official_trial_row=row,
      original_reference_row=reference,original_reference_trace_sha256=sha(a.reference_trace),original_win_recording_sha256=a.original_win_sha,
      exact_initial_fingerprint_match=True,semantic_event_sequence_match=True,exact_actual_raw_event_stream_match=True,byte_identical_original_trace=(trace.read_bytes()==a.reference_trace.read_bytes()),
      actual_events_asset=tr_name,actual_events_asset_sha256=sha(output/tr_name),native_rate_asset=rate_name,native_rate_asset_sha256=sha(output/rate_name),native_frame_manifest_asset=frame_manifest_name,native_frame_manifest_asset_sha256=sha(output/frame_manifest_name),
      native_full_raw_frames=n,native_solver_ticks=audit['solver_ticks_including_settle'],zero_native_joint_rate_breaches=True,
      native_verified_soft_load_samples=hits,native_invalid_soft_load_samples=bad,native_coupon_peak_reaction_N=loads,max_native_mesh_edge_change_m=edge,
      runtime_before_after_verified=True)
    if a.plan=='win':
        shots=tmp/'unlabelled-native-shots'
        shot_env={**env,'PYTHONPATH':str(root)}
        for var in ('GAME2SIM_CAPTURE_DIR','GAME2SIM_VIDEO_CAPTURE_DIR','GAME2SIM_SPEED_AUDIT_DIR'):shot_env.pop(var,None)
        subprocess.run([sys.executable,'-m','tools.unlabeled_shots',str(shots)],cwd=root,env=shot_env,check=True)
        proof=json.loads((shots/'native-unlabeled-shots.json').read_text())
        by={x['file']:x for x in proof};assert {'entry-overview.jpg','pregrasp-wrist.jpg','source-room-shop.jpg','source-applicator-wrist.jpg'}<=set(by)
        shot_assets={}
        for rowshot in proof:
            source_shot=shots/rowshot['file'];assert sha(source_shot)==rowshot['sha256']
            alias=f'house-soft-{a.label}-{rowshot["file"]}';shutil.copy2(source_shot,output/alias)
            assert sha(output/alias)==rowshot['sha256'];shot_assets[rowshot['file']]=alias
        shot_receipt=f'house-soft-{a.label}-native-unlabeled-shots.json'
        shutil.copy2(shots/'native-unlabeled-shots.json',output/shot_receipt)
        result.update(native_unlabeled_shot_receipt_asset=shot_receipt,native_unlabeled_shot_receipt_sha256=sha(output/shot_receipt),native_unlabeled_shot_assets=shot_assets)
    audit_path=output/f'house-soft-{a.label}-{a.plan}-video-audit.json';audit_path.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    # Output metadata excludes native capture JPEG duplication; actual inputs and
    # exact per-frame HUD receipt hashes permit independent verification.
    manifest=output/f'{stem}-SHA256SUMS.txt'
    artifacts=sorted(f for f in output.iterdir() if f.is_file() and f!=manifest)
    manifest.write_text(''.join(f'{sha(f)}  {f.name}\n' for f in artifacts))
    assert sum(f.stat().st_size for f in artifacts)<200_000_000
    print('HOUSE_MEDIA_RECEIPT',json.dumps({'runtime':a.code,'label':a.label,'plan':a.plan,'score':score,'raw_sha256':raw_sha,'video_sha256':sha(video),'duration_s':float(result['ffprobe']['format']['duration']),'artifact_total_bytes':sum(f.stat().st_size for f in artifacts)},sort_keys=True),flush=True)
