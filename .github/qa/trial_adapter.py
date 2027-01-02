import os,json,gzip,tempfile,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MODEL=(ROOT/'variant.txt').read_text().strip()
def run(plan,seed,rules_off=(),recording=None,frame_sink=None):
    if plan not in ('win','lose','shortcut','nothing'):raise ValueError('unknown plan')
    if any(x!='requested_finish' for x in rules_off):raise ValueError('unknown rule')
    env=os.environ.copy();env['HOUSE_ROBOT']=MODEL;env['HOUSE_SEED']=str(seed);env['PYTHONPATH']=str(ROOT.parent)
    for k in ('HOUSE_PLAN','HOUSE_MODE','HOUSE_VIDEO','HOUSE_CAPTURE','HOUSE_TRACE'):env.pop(k,None)
    if plan=='lose':env['HOUSE_MODE']='wrong-ruleoff' if rules_off else 'wrong'
    elif rules_off:raise ValueError('diagnosis only for lose')
    condition='lose_rule_off' if rules_off else plan
    out=os.getenv('HOUSE_VALIDATION_RAW')
    if out:Path(out).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); result=d/'result.json';raw=Path(recording) if recording else (Path(out)/f'win-{seed:02}.jsonl.gz' if out and plan=='win' else d/'trace.jsonl.gz')
        raw.parent.mkdir(parents=True,exist_ok=True);env['HOUSE_TRACE']=str(raw)
        if plan in ('shortcut','nothing'):
            public={'zones':[[],[],[]],'travel':[None,None],'submit':False}
            if plan=='shortcut':
                public={'zones':[[{'tcp_m':[.02,.42,.67]},{'tcp_m':[.18,.42,.67]}],[{'tcp_m':[.86,.42,.67]},{'tcp_m':[.98,.42,.67]}],[{'tcp_m':[1.62,.42,.67]},{'tcp_m':[1.78,.42,.67]}]],
                        'travel':[{'target_x_m':.80,'speed_m_s':.064},{'target_x_m':1.49,'speed_m_s':.064}],'submit':True}
            p=d/'public-plan.json';p.write_text(json.dumps(public));env['HOUSE_PLAN']=str(p)
        proc=subprocess.run([sys.executable,str(ROOT/'mission.py'),str(result)],env=env,capture_output=True,text=True,cwd=ROOT.parent)
        if proc.returncode or not result.exists():raise RuntimeError(proc.stderr[-3000:]+proc.stdout[-1000:])
        r=json.loads(result.read_text());events=[];seen=set();start=None;last=None
        with gzip.open(raw,'rt') as f:
            for line in f:
                q=json.loads(line);last=q
                if start is None:start={'seed':seed,'request':r['requested_pigment'],'native_initial_poses':q['poses']}
                for k,g in (('surface',q['score_goals']),('prop',q['object_goals']),('door',q['portal_state'])):
                    for item in g:
                        key=(k,json.dumps(item,sort_keys=True))
                        if key not in seen:seen.add(key);events.append({'t':q['time_s'],'event':k+'_goal_sampled','state':item})
        assert last and last['tick']==r['native_steps'] and last['action'].get('tool')=='terminal'
        if r['submitted']:events.append({'t':r['native_steps']/240,'event':'physical_submit_contact','switch_displacement_m':r['max_button_displacement']})
        if r['submitted'] and not r['completed']:events.append({'t':r['native_steps']/240,'event':'wrong_finish_submission' if r['requested_pigment']!=r['applied_pigment'] and not r['rule_off'] else 'incomplete_submission'})
        events.append({'t':r['native_steps']/240,'event':'trial_end','completed':r['completed']})
        if out:(Path(out)/f'{condition}-{seed:02}.native.json').write_text(json.dumps(r,indent=2)+'\n')
    return {'completed':r['completed'],'timed_out':False,'seconds':r['native_steps']/240,
            'source_score':int(r['completed']),'benchmark_score':r['score'],'start':start,
            'events':events,'notes':'Source-inspired compact commission; binary source completion proxy, not original payout. Original game fidelity not established.'}
