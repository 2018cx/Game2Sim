"""Additional embodied causal probes. No state reset/teleport in any trial.
Separate from official matrix and model policy evidence.
"""
import json,sys
from env.workshop import Workshop
from env.layout import PAD_TOP
from policies import plans
name=sys.argv[1];seed=int(sys.argv[2]) if len(sys.argv)>2 else 81
off=('job_minimum',) if name=='incomplete-off-minimum' else ()
a=Workshop(seed,off)
try:
    if name=='noop':plans.nothing(a)
    elif name=='hover':
        x,y=a.xy['submit'];a.move(x,y,.16);a.wait(35)
    elif name=='double-job':plans.submit_untouched(a)
    elif name=='locked-lid':
        plans.press(a,'submit');a.move(0.,-.16,.35);plans.bonnet(a,True)
        x,y,z=a.pos(a.lid);a.move(x,y,.46);a.move(x,y,z+.034)
        a.grip(True,4.)
        # Apply the same genuine 18mm attempted upward pull to a captive
        # cover in three settled 6mm strokes. The former abrupt 18mm
        # diagnostic itself induced a single native finger rate spike,
        # though the real lid correctly remained locked. Do not weaken
        # the actual fixture or score; exercise it in a hardware-safe way.
        for dz in (.040,.046,.052):
            a.move(x,y,z+dz);a.wait(.15)
        a.grip(False)
        # Actual locked fixture must still support the original lid.
        assert a.lid_constraint is not None and a.lid_seated()
        assert a.game.locked=={'left':True,'right':True}
        assert 'lid_parked' not in a.game.goals
    elif name in ('incomplete','incomplete-off-minimum'):
        plans.press(a,'submit');a.move(0.,-.16,.35);plans.bonnet(a,True)
        plans.retainer(a,'left',True);plans.retainer(a,'right',True)
        plans.transfer(a,a.lid,'park',PAD_TOP+.017)
        x,y,_=a.pos(a.old)
        for dx,dy,z in ((0.,0.,.25),(0.,.12,.23),(-.04,.12,.24),(.04,.10,.22)):
            if a.game.filter_examined:break
            a.move(x+dx,y+dy,z);a.wait(.4)
        assert a.game.filter_examined
        plans.transfer(a,a.old,'scrap',PAD_TOP+.024)
        i=next(i for i,q in enumerate(a.conditions) if q>=80)
        plans.transfer(a,a.stock[i],'box',PAD_TOP+.024)
        assert a.filter_seated(a.stock[i]) and a.game.filter_examined
        plans.press(a,'submit')
        assert 'incomplete_assembly_submission' in {e['event'] for e in a.game.events}
    elif name=='repeat-payout':
        plans.qualifying_spare(a)
        assert a.game.completed and a.game.credits==220
        old=len([e for e in a.game.events if e['event']=='order_complete'])
        plans.press(a,'submit');plans.press(a,'submit')
        assert a.game.credits==220 and old==1==len([e for e in a.game.events if e['event']=='order_complete'])
    else:raise ValueError(name)
    if name in ('noop','hover'):assert a.game.timed_out and not a.game.order_accepted
    if name=='double-job':
        assert a.game.order_accepted and not a.game.completed
        assert a.game.goals=={'order_accepted'}
        assert 'incomplete_assembly_submission' in {e['event'] for e in a.game.events}
    if name!='repeat-payout':assert not a.game.completed and a.game.credits==100
    audit=a.speed_audit()
    report={'probe':name,'seed':seed,'actual_seconds':a.game.t,'source_score':int(a.game.completed),'benchmark_score':a.game.score,'credits':a.game.credits,'actual_goals':sorted(a.game.goals),'events':[e for e in a.game.events if e['event']!='command'],'physical_limit_audit':audit}
    print('NATIVE_CAUSAL_PROBE '+json.dumps(report,separators=(',',':')),flush=True)
    for b in audit['physical_switches']['controls'].values():
        assert b['samples']==audit['measured_solver_ticks_including_settle'] and not any(b[k] for k in ('position_violation_ticks','rate_violation_ticks','spring_motor_effort_violation_ticks'))
    assert not any(audit['beyond_manufacturer_limits_counts']) and not any(audit['motor_effort_beyond_counts']) and not any(audit['mechanisms']['mechanism_limit_violation_ticks'].values())
finally:a.close()
