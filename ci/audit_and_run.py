"""Exact v4 native control replay with non-mutating hardware observers."""
import argparse,hashlib,json,sys,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--robot',choices=('tidybot','stretch3','tiago'),required=True)
p.add_argument('--seed',type=int,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--trial',action='append',choices=('win','lose','lose_rule_off','shortcut'))
args=p.parse_args()
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/args.robot))
from env import physics
from policies import plans
args.out.mkdir(parents=True,exist_ok=True)
CONDS={'win':('colder_room',(),True),'lose':('warmer_room',(),False),
       'lose_rule_off':('warmer_room',('local_evidence',),True),'shortcut':('guess',(),False)}
MODEL_CAPS={
 'stretch3':(.30,.30,.8,.15,*([None]*12)),
 'tiago':(.50,.50,.8,.05,1.95,1.95,2.35,2.35,1.95,1.76,1.76,.05,.05,None,None),
}
info=[]
for c in args.trial or CONDS:
 plan,off,want=CONDS[c]
 print('START',args.robot,args.seed,c,flush=True)
 trace=args.out/f'{args.robot}-{args.seed:02d}-{c}.jsonl.gz'
 with physics.output(str(trace) if c=='win' or (c=='lose' and args.seed==0) else None) as f:
  game=physics.FieldRobot(args.seed,off,recording=f)
  np=game.np
  start=game.start
  try:
   if args.robot=='tidybot':
    peak_q=np.abs(game.data.qvel[game.native_v]).copy()
    peak_force=np.abs(game.data.actuator_force).copy()
    vmax_target=np.zeros(10);current_target=game.data.ctrl[game.native_a].copy()
    previous_audit=game.audit_arm_force
    def native_sample():
     previous_audit()
     np.maximum(peak_q,np.abs(game.data.qvel[game.native_v]),out=peak_q)
     np.maximum(peak_force,np.abs(game.data.actuator_force),out=peak_force)
     target=game.data.ctrl[game.native_a].copy()
     np.maximum(vmax_target,np.abs(target-current_target)/physics.DT,out=vmax_target)
     current_target[:]=target
    game.audit_arm_force=native_sample
   if args.robot=='tiago':
    from policies import physical_lookahead as lk
    clone=lk.cloned_native
    def logged_clone(*a,**kw):
     print('PREVIEW',args.seed,c,round(game.rule.seconds,3),flush=True)
     return clone(*a,**kw)
    lk.cloned_native=logged_clone
   getattr(plans,plan)(game)
   game.rule.stop()
   game.write_frame()
   names=[game.model.actuator(i).name for i in range(game.model.nu)]
   if args.robot=='tiago':
    lk.cloned_native=clone
   if args.robot=='tidybot':
    speed=peak_q
    joint_names=['joint_x','joint_y','joint_th']+[f'joint_{i}' for i in range(1,8)]
    caps=(None,)*len(joint_names)
    target_limits=np.array([.64,.64,1.70]+[1.2]*7)
    slew=dict(peak=vmax_target.tolist(),caps=target_limits.tolist(),
              exceeded=np.where(vmax_target>target_limits+1e-6)[0].tolist())
    max_stroke=max(game.journal_metrics['max_travel_m'])
    contact=dict(journal=game.journal_metrics['hand_peak_normal_N'],hand_fixture=None,hand_tool=None)
    finger=None
   else:
    speed=game.max_robot_speed;peak_force=game.max_actuator_force
    joint_names=list(physics.N_JOINTS);caps=MODEL_CAPS[args.robot]
    slew=None;max_stroke=game.max_journal_travel_m
    contact=dict(hand_fixture=game.peak_hand_fixture_N,hand_tool=game.peak_hand_tool_N,journal=game.peak_journal_force_N)
    finger=(dict(min=game.min_finger_position_m.tolist(),max=game.max_finger_position_m.tolist(),
      in_bounds=min(game.min_finger_position_m)>=-1e-6 and max(game.max_finger_position_m)<=.04+1e-6)
      if args.robot=='tiago' else None)
    if finger is not None:finger['in_bounds']=bool(finger['in_bounds'])
   limited=game.model.actuator_forcelimited.astype(bool)
   cap_force=np.max(np.abs(game.model.actuator_forcerange),axis=1)
   fchecks=[dict(name=n,peak=float(x),native_cap=(float(k) if l else None),
      exceeded=bool(l and x>k+1e-5)) for n,x,k,l in zip(names,peak_force,cap_force,limited)]
   assert len(joint_names)==len(speed)==len(caps)
   rchecks=[dict(name=n,peak=float(x),cap=k,exceeded=(None if k is None else float(x)>k+1e-5))
           for n,x,k in zip(joint_names,speed,caps)]
   forbidden=[e for e in game.rule.events if e.get('event') in ('uncorroborated_credit','unpressed_credit')]
   row=dict(robot=args.robot,seed=args.seed,condition=c,start=start,steps=game.steps,seconds=game.rule.seconds,
    score=100 if game.rule.complete else 0,expected=100 if want else 0,
    completed=game.rule.complete,timed_out=game.rule.timed_out,prohibited=forbidden,
    hardware=dict(force=fchecks,actual_joint_rates=rchecks,command_slew=slew,journal_travel_m=max_stroke,
      actual_contact_peaks_N=contact,finger_travel=finger),events=game.rule.events,
    captured=trace.name if trace.exists() else None)
   row['functional_ok']=(game.rule.complete==want and not game.rule.timed_out and not forbidden)
   row['hardware_ok']=not (any(z['exceeded'] for z in fchecks) or any(z['exceeded'] for z in rchecks)
       or (slew and slew['exceeded']) or (finger and not finger['in_bounds'])
       or (contact['hand_fixture'] is not None and contact['hand_fixture']>=10)
       or (c!='shortcut' and not .007<=max_stroke<=.018+1e-6))
   info.append(row)
   (args.out/f'{c}.json').write_text(json.dumps(row,allow_nan=False,indent=2)+'\n')
   print('DONE',args.robot,args.seed,c,{k:row[k] for k in ('score','expected','seconds','functional_ok','hardware_ok')},flush=True)
  finally:
   game.close()
sys.exit(not all(r['functional_ok'] and r['hardware_ok'] for r in info))
