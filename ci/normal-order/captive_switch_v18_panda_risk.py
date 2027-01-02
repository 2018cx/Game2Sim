"""Exact full source risk trial from fresh native reset; compact actual proof."""
import json,sys
from pathlib import Path
from trials import code_of,load_task
from env.workshop import Workshop
from policies import plans
expected,seed,plan,model=sys.argv[1:5];seed=int(seed);code=code_of(Path('.'),load_task(Path('.')));assert code==expected,code
a=Workshop(seed)
try:
 err=None
 try:getattr(plans,plan)(a)
 except Exception as e:err=type(e).__name__+': '+str(e)
 audit=a.speed_audit();goals={'order_accepted','filter_examined','order_complete','hood_opened','unlock_left','unlock_right','lid_parked','old_removed','spare_installed','lid_installed','lock_left','lock_right','hood_closed_after_service'};events=[v for v in a.game.events if v['event']!='command'];found={v['event'] for v in events}
 result={'runtime_digest':code,'model':model,'seed':seed,'plan':plan,'error':err,'completed':a.game.completed,'timed_out':a.game.timed_out,'seconds':a.game.t,'source_score':int(a.game.completed),'benchmark_score':a.game.score,'actual_goals':sorted(goals&found),'events':events,'rate_audit':audit}
 print('NATIVE_PILOT '+json.dumps(result,separators=(',',':')),flush=True)
 assert not err and not a.game.timed_out
 if plan=='qualifying_spare':assert a.game.completed and a.game.score==100 and goals<=found
 elif plan=='submit_untouched':assert not a.game.completed and abs(a.game.score-100/13)<1e-7 and goals&found=={'order_accepted'}
 else:assert not a.game.completed and abs(a.game.score-1200/13)<1e-7 and goals-{'order_complete'}<=found
 assert not any(audit['beyond_manufacturer_limits_counts']) and not any(audit['motor_effort_beyond_counts']) and not any(audit['mechanisms']['mechanism_limit_violation_ticks'].values())
 for b in audit['physical_switches']['controls'].values():
  assert b['samples']==audit['measured_solver_ticks_including_settle'] and not any(b[k] for k in ('position_violation_ticks','rate_violation_ticks','spring_motor_effort_violation_ticks'))
finally:a.close()
