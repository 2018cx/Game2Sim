"""Observe every native solver tick; the official runner still runs the real policy."""
import json,math,os,runpy,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]; model=os.environ['GAME2SIM_MODEL']; folder=root/'tasks'/model
scripts=root/'skills/game2sim/scripts'; sys.path[:0]=[str(folder),str(scripts)]
from env.factory import Factory,HZ
from env.panda import ARM,MAX_NATIVE
caps={'factorio-belt-budget':(87,)*4+(12,)*3,'factorio-belt-budget-xarm6':(50,50,32,32,32,20),'factorio-belt-budget-gen3':(39,39,39,39,9,9,9)}[model]
assert len(caps)==len(ARM) and HZ==240
p=Path(os.environ['GAME2SIM_RECEIPT']); call,close=Factory.call,Factory.close
if loss_path:=os.environ.get('GAME2SIM_LOSS_RAW'):
 from env import trial
 original_run=trial.run
 def capture(plan,seed,rules_off=(),recording=None,frame_sink=None):
  if plan=='all_gears' and seed==41 and not rules_off:
   assert recording is None;recording=Path(loss_path)
  return original_run(plan,seed,rules_off,recording,frame_sink)
 trial.run=capture

def measure(self,function,*args,**kw):
 result=call(self,function,*args,**kw)
 if function!='stepSimulation':return result
 a=getattr(self,'_stdout_native_audit',None)
 if a is None:
  a={'solver_ticks':0,'motion_ticks':0,'arm_peak_Nm':[0.]*len(ARM),'arm_peak_rad_s':[0.]*len(ARM),'finger_peak_m_s':[0.,0.],'arm_force_overruns':[0]*len(ARM),'arm_speed_overruns':[0]*len(ARM),'finger_speed_overruns':[0,0]}; self._stdout_native_audit=a
 states=self.robot.joints(); assert len(states)==len(ARM)+2
 a['solver_ticks']+=1;a['motion_ticks']+=int(self.steps>0)
 for i,s in enumerate(states[:len(ARM)]):
  t,v=abs(float(s[3])),abs(float(s[1]));assert math.isfinite(t) and math.isfinite(v)
  a['arm_peak_Nm'][i]=max(a['arm_peak_Nm'][i],t);a['arm_peak_rad_s'][i]=max(a['arm_peak_rad_s'][i],v)
  a['arm_force_overruns'][i]+=int(t>caps[i]+1e-8);a['arm_speed_overruns'][i]+=int(v>float(MAX_NATIVE)+1e-8)
 for i,s in enumerate(states[-2:]):
  v=abs(float(s[1]));assert math.isfinite(v);a['finger_peak_m_s'][i]=max(a['finger_peak_m_s'][i],v);a['finger_speed_overruns'][i]+=int(v>.05+1e-8)
 return result

def finish(self):
 a=self._stdout_native_audit;assert a['solver_ticks']==self.steps+36 and a['motion_ticks']==self.steps
 with p.open('a',encoding='utf-8') as f:f.write(json.dumps({**a,'seed':self.seed,'completed':self.game.completed,'timed_out':self.game.timed_out,'ended_sim_s':self.game.t,'benchmark_score':self.game.score,'source_score':self.game.produced['belt'],'arm_caps_Nm':caps,'arm_speed_cap_rad_s':float(MAX_NATIVE),'finger_speed_cap_m_s':.05},separators=(',',':'))+'\n')
 close(self)
Factory.call,Factory.close=measure,finish
sys.argv[0]=str(scripts/'run_trials.py');runpy.run_path(sys.argv[0],run_name='__main__')
