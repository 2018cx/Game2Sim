"""Observer-only exact physical Level-8 native pilot including every solver tick."""
import json,math,os,runpy,sys
from pathlib import Path
folder=Path(sys.argv[1]);seed=int(sys.argv[2]);dest=Path(sys.argv[3]);dest.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(folder));os.chdir(dest)
from env.factory import Factory,HZ
from env.panda import ARM,MAX_NATIVE
CAP={'factorio-belt-budget':(87,)*4+(12,)*3,'factorio-belt-budget-xarm6':(50,50,32,32,32,20),'factorio-belt-budget-gen3':(39,39,39,39,9,9,9)}[folder.name];assert len(ARM)==len(CAP) and HZ==240
orig=Factory.call;close=Factory.close

def measured(self,fn,*args,**kw):
 r=orig(self,fn,*args,**kw)
 if fn!='stepSimulation':return r
 a=getattr(self,'_native_rate',None)
 if a is None:
  a={'ticks':0,'motion_ticks':0,'arm_peak_Nm':[0.]*len(ARM),'arm_peak_rad_s':[0.]*len(ARM),'finger_peak_m_s':[0.,0.],'arm_effort_overruns':[0]*len(ARM),'arm_rate_overruns':[0]*len(ARM),'finger_rate_overruns':[0,0]};self._native_rate=a
 st=self.robot.joints();a['ticks']+=1;a['motion_ticks']+=int(self.steps>0)
 for i,x in enumerate(st[:len(ARM)]):
  m,v=abs(float(x[3])),abs(float(x[1]));assert math.isfinite(m) and math.isfinite(v);a['arm_peak_Nm'][i]=max(m,a['arm_peak_Nm'][i]);a['arm_peak_rad_s'][i]=max(v,a['arm_peak_rad_s'][i]);a['arm_effort_overruns'][i]+=int(m>CAP[i]+1e-8);a['arm_rate_overruns'][i]+=int(v>MAX_NATIVE+1e-8)
 for i,x in enumerate(st[-2:]):
  v=abs(float(x[1]));assert math.isfinite(v);a['finger_peak_m_s'][i]=max(v,a['finger_peak_m_s'][i]);a['finger_rate_overruns'][i]+=int(v>.05+1e-8)
 return r

def finished(self):
 a=self._native_rate;assert a['ticks']==self.steps+36 and a['motion_ticks']==self.steps
 a.update({'robot':folder.name,'seed':seed,'cap_Nm':CAP,'arm_rate_cap':MAX_NATIVE,'finger_rate_cap':.05,'actual_score':self.game.score,'complete':self.game.completed})
 (dest/'native-rate-receipt.json').write_text(json.dumps(a,indent=2)+'\n');print('NATIVE_RATE',json.dumps(a),flush=True);close(self)
Factory.call=measured;Factory.close=finished
sys.argv=[str(folder/'level8_physical_pilot.py'),str(seed)];runpy.run_path(sys.argv[0],run_name='__main__')
