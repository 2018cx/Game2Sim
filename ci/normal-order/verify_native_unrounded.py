"""Independent actual native trace/receipt validation without reconstructing evidence."""
import argparse,csv,gzip,hashlib,json
from pathlib import Path
from trials import code_of
def load(p):return json.loads(p.read_text())
goals={'hood_opened','unlock_left','unlock_right','lid_parked','old_removed','spare_installed','lid_installed','lock_left','lock_right','hood_closed_after_service','order_complete','order_accepted','filter_examined'}
def rate(a):
    assert not any(a['beyond_manufacturer_limits_counts'])
    assert not any(a['motor_effort_beyond_counts'])
    assert not any(a['mechanisms']['mechanism_limit_violation_ticks'].values())
    switches=a['physical_switches'];assert switches['native_urdf_travel_m']==[-.022,.002]
    assert switches['native_rate_limit_m_s']==.35 and switches['spring_motor_cap_N']==2.2
    assert set(switches['controls'])=={'submit','prop_release'}
    for b in switches['controls'].values():
        assert b['samples']==a['measured_solver_ticks_including_settle']
        assert not any(b[k] for k in ('position_violation_ticks','rate_violation_ticks','spring_motor_effort_violation_ticks'))
    return a['measured_solver_ticks_including_settle']
def win_raw(path):
    found=set();witness=set();last=None;frames=0
    with gzip.open(path,'rt') as f:
        for l in f:
            r=json.loads(l);last=r;frames+=1
            assert all(-.0240001<=j[0]<=.0040001 and abs(j[1])<=.3500001 for j in r['button_joints'].values())
            for e in r['events']:
                k=e['event'];found.add(k)
                if k=='order_accepted':
                    assert r['normal_order']['accepted'] and not r['normal_order']['examined']
                    assert r['normal_order']['credits']==100 and e['t']<30.
                    assert r['button_joints']['submit'][0]<-.008;witness.add('accept')
                if k=='filter_examined':
                    assert e['physical_camera_ray_hit'] and e['condition']==12
                    assert r['normal_order']['examined'] and r['normal_order']['accepted']
                    assert r['normal_order']['credits']==100;witness.add('inspect')
                if k=='order_complete':
                    assert e['labor_credit']==120 and e['credits']==220
                    assert r['normal_order']['credits']==220;witness.add('credits')
                if k=='hood_opened':
                    assert e['actual_angle_rad']>=1.85 and r['mechanism_joints']['hood'][0]>=1.85
                    assert e['bilateral_contact_s']>=4/60-1e-6;witness.add('open')
                if k=='physical_retainer_pulled':
                    assert e['actual_travel_m']>=.030 and r['mechanism_joints'][e['retainer']][0]>=.030
                    assert e['bilateral_contact_s']>=4/60-1e-6;witness.add('pull:'+e['retainer'])
                if k=='hood_prop_released':
                    assert e['physical_pin_deflection_m']>.008 and r['button_joints']['prop_release'][0]<-.008
                    witness.add('pin')
                if k=='hood_closed_after_service':
                    assert e['actual_angle_rad']<=.085 and r['mechanism_joints']['hood'][0]<=.085
                    assert abs(r['mechanism_joints']['hood'][1])<.09 and e['settled_s']>=4/60-1e-6
                    witness.add('close')
                if k=='control_pressed' and e['control']=='submit':
                    # Event text is rounded to 5 decimal places for display.
                    # The authoritative actual native joint must still be
                    # strictly below -8 mm, with sustained native contact.
                    q=r['button_joints']['submit'][0]
                    assert q<-.008
                    assert abs(e['deflection_m']-round(-q,5))<1e-12
                    assert e['contact_s']>=4/60-1e-6
                    witness.add('press')
    assert last and last['source_score']==1 and last['benchmark_score']==100.
    assert goals<=found and {'open','pull:left','pull:right','pin','close','press','accept','inspect','credits'}<=witness
    return {'file':path.name,'frames':frames,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'scored_goals':sorted(goals),'non_grasp_place_kinds':['opening','pulling','pressing'],'witnesses':sorted(witness)}
def main():
    p=argparse.ArgumentParser();p.add_argument('mode');p.add_argument('task',type=Path);p.add_argument('out',type=Path);p.add_argument('seeds');p.add_argument('expected_code');o=p.parse_args()
    task=load(o.task/'task.json');actual=code_of(o.task,task);assert actual==o.expected_code,(actual,o.expected_code)
    if o.mode=='matrix':
        seeds=list(map(int,o.seeds.split(',')));rows=list(csv.DictReader((o.out/'results/trials.csv').open()))
        assert len(rows)==len(seeds)*4
        assert {(int(r['seed']),r['condition']) for r in rows}=={(s,c) for s in seeds for c in ('win','lose','lose_rule_off','shortcut')}
        for r in rows:
            assert r['code']==actual and r['timed_out']=='0',(r['seed'],r['condition'],r)
            expected=r['condition'] in ('win','lose_rule_off');assert r['completed']==str(int(expected)),r
            if expected:assert float(r['benchmark_score'])==100. and not r['prohibited_action'],r
            elif r['condition']=='lose':assert r['prohibited_action']=='under_condition_submission' and abs(float(r['benchmark_score'])-1200/13)<1e-6,r
            elif r['condition']=='shortcut':assert r['prohibited_action']=='incomplete_assembly_submission' and abs(float(r['benchmark_score'])-100/13)<1e-6,r
            assert (o.task/r['trace_ref']).is_file()
        audits=list((o.out/'rate').glob('*.json'));assert len(audits)==len(rows)
        ticks=sum(rate(load(f)) for f in audits)
        raw=[win_raw(o.out/'raw'/f'win-{s}.jsonl.gz') for s in seeds]
        report={'code':actual,'seeds':seeds,'rows':len(rows),'rate_audits':len(audits),'actual_solver_ticks':ticks,'raw_wins':raw}
    else:
        a=load(o.out/'complete.json');assert a['completed'] and set(a['goals'])==goals
        report={'code':actual,'seed':int(o.seeds),'actual_solver_ticks':rate(a['actual_limit_audit']),'raw_win':win_raw(o.out/'risk-recording.jsonl.gz')}
    (o.out/'verified-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)
if __name__=='__main__':main()
