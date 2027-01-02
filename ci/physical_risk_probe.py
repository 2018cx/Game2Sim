"""First actual native physical mechanism pilot; run only after global resource approval."""
import argparse,json,sys,os
from pathlib import Path
from env.workshop import Workshop
from policies.plans import bonnet,retainer,transfer,press
from env.layout import PAD_TOP
p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=81);p.add_argument('--output',required=True);p.add_argument('--mechanisms-only',action='store_true');o=p.parse_args()
out=Path(o.output);out.mkdir(exist_ok=True,parents=True)
a=Workshop(o.seed,recording=out/'risk-recording.jsonl.gz')
def report(stage):
    r={'stage':stage,'sim_seconds':a.game.t,'goals':sorted(a.game.goals),'completed':a.game.completed,
       'mechanism_state':{k:list(v[:2]) for k,v in a.mech.states().items()},'contacts':len(a.call('getContactPoints')),
       'events':a.game.events[-12:],'tool_xyz':a.ee(),'actual_limit_audit':a.speed_audit(),
       'parts':{v['name']:{'xyz':a.pos(b),'velocity':a.call('getBaseVelocity',b)[0]} for b,v in a.parts.items()},
       'body_names':{str(a.tool):'robot',**{str(b):v['name'] for b,v in a.parts.items()},**{str(b):k for k,b in a.mech.ids.items()},**{str(b):k for k,b in a.pads.items()},**{str(b):k for k,b in a.buttons.items()}},
       'held_now':[a.parts[b]['name'] for b in a.scratch()[1]],
       'flags':{'old_removed':a.old_removed,'reinstalled':a.reinstalled,'hood_closed_after_service':a.hood_closed_after_service}}
    print(json.dumps(r),flush=True)
    (out/(stage+'.json')).write_text(json.dumps(r,indent=2)+'\n')
    return r
try:
    report('initial')
    bonnet(a,True);report('hood-open')
    if not a.hood_opened:raise RuntimeError('physical bonnet open contact event missing')
    retainer(a,'left',True);report('left-open')
    if a.game.locked['left']:raise RuntimeError('physical left pull event missing')
    retainer(a,'right',True);report('right-open')
    if a.game.locked['right']:raise RuntimeError('physical right pull event missing')
    if not o.mechanisms_only:
        transfer(a,a.lid,'park',PAD_TOP+.017);report('lid-park')
        transfer(a,a.old,'scrap',PAD_TOP+.024);report('old-out')
        i=next(i for i,v in enumerate(a.conditions) if v>=80)
        transfer(a,a.stock[i],'box',PAD_TOP+.024);report('spare-seated')
        transfer(a,a.lid,'box',.121);report('lid-seated')
        retainer(a,'left',False);report('left-closed')
        retainer(a,'right',False);report('right-closed')
        bonnet(a,False);report('hood-closed')
        press(a,'submit');a.frame(final=True);report('complete')
        assert a.game.completed and len(a.game.goals)==11
        audit=a.speed_audit()
        assert not any(audit['beyond_manufacturer_limits_counts'])
        assert not any(audit['motor_effort_beyond_counts'])
        assert not any(audit['mechanisms']['mechanism_limit_violation_ticks'].values())
except Exception:
    report("failure-terminal")
    raise
finally:
    a.close()
