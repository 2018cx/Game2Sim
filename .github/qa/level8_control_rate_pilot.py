"""Observer-only exact physical Level-8 native pilot including every solver tick."""
import json,math,os,runpy,sys
from pathlib import Path
folder=Path(sys.argv[1]).resolve();seed=int(sys.argv[2]);dest=Path(sys.argv[3]).resolve();mode=sys.argv[4] if len(sys.argv)>4 else "win";dest.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(folder));os.chdir(dest)
from env.factory import Factory,HZ
from env.panda import ARM,MAX_NATIVE,FINGERS
CAP={'factorio-belt-budget':(87,)*4+(12,)*3,'factorio-belt-budget-xarm6':(50,50,32,32,32,20),'factorio-belt-budget-gen3':(39,39,39,39,9,9,9)}[folder.name];assert len(ARM)==len(CAP) and HZ==240
orig=Factory.call;close=Factory.close

def measured(self,fn,*args,**kw):
 r=orig(self,fn,*args,**kw)
 if fn!='stepSimulation':return r
 a=getattr(self,'_native_rate',None)
 if a is None:
  a={'ticks':0,'motion_ticks':0,'arm_peak_Nm':[0.]*len(ARM),'arm_peak_rad_s':[0.]*len(ARM),'finger_peak_m_s':[0.,0.],'arm_effort_overruns':[0]*len(ARM),'arm_rate_overruns':[0]*len(ARM),'finger_rate_overruns':[0,0],'overshoot_witnesses':[]};self._native_rate=a
 st=self.robot.joints();a['ticks']+=1;a['motion_ticks']+=int(self.steps>0)
 if hasattr(self,'conveyor'):
  if 'roller_peak_rad_s' not in a:
   a['roller_peak_rad_s']=[0.]*5;a['roller_peak_Nm']=[0.]*5;a['roller_rate_overruns']=[0]*5;a['roller_effort_overruns']=[0]*5
  for i,x in enumerate(orig(self,'getJointStates',self.conveyor,tuple(range(5)))):
   m,v=abs(float(x[3])),abs(float(x[1]));assert math.isfinite(m) and math.isfinite(v);a['roller_peak_rad_s'][i]=max(a['roller_peak_rad_s'][i],v);a['roller_peak_Nm'][i]=max(a['roller_peak_Nm'][i],m);a['roller_rate_overruns'][i]+=int(v>12.+1e-8);a['roller_effort_overruns'][i]+=int(m>.10+1e-8)

 for i,x in enumerate(st[:len(ARM)]):
  m,v=abs(float(x[3])),abs(float(x[1]));assert math.isfinite(m) and math.isfinite(v);a['arm_peak_Nm'][i]=max(m,a['arm_peak_Nm'][i]);a['arm_peak_rad_s'][i]=max(v,a['arm_peak_rad_s'][i]);a['arm_effort_overruns'][i]+=int(m>CAP[i]+1e-8);a['arm_rate_overruns'][i]+=int(v>MAX_NATIVE+1e-8)
 for i,x in enumerate(st[-2:]):
  v=abs(float(x[1]));assert math.isfinite(v);a['finger_peak_m_s'][i]=max(v,a['finger_peak_m_s'][i]);a['finger_rate_overruns'][i]+=int(v>.05+1e-8)
 if max(abs(float(x[1])) for x in st[-2:])>.05+1e-8:
  def label(b):
   if b==self.tool:return 'robot'
   if b==self.hatch:return 'hatch'
   if b==self.drawer:return 'drawer'
   if b==self.selector:return 'selector'
   if b in self.items:return self.items[b]['name']
   if b in self.chest_walls:
    i=self.chest_walls.index(b);return 'chest:'+('coal','ore0','ore1','ship0','ship1','ship2','ship3','ore5')[i//4]+':'+str(i%4)
   return next((f'pad:{k}' for k,v in self.pads.items() if v==b),f'static:{b}')
  contacts=[]
  for c in orig(self,'getContactPoints'):
   if c[1]==self.tool and c[3] in FINGERS or c[2]==self.tool and c[4] in FINGERS:
    contacts.append({'a':label(c[1]),'b':label(c[2]),'links':[c[3],c[4]],'force_N':c[9],'normal':c[7],'contact_distance_m':c[8]})
  a['overshoot_witnesses'].append({'t':self.steps/HZ,'action':self.action,'tcp':self.robot.position(),'finger_vel':[float(x[1]) for x in st[-2:]],'finger_pos':[float(x[0]) for x in st[-2:]],'contacts':contacts})
 return r

def finished(self):
 a=self._native_rate;assert a['ticks']==self.steps+36 and a['motion_ticks']==self.steps
 a.update({'robot':folder.name,'seed':seed,'cap_Nm':CAP,'arm_rate_cap':MAX_NATIVE,'finger_rate_cap':.05,'actual_score':self.game.score,'complete':self.game.completed,'condition':mode})
 (dest/'native-rate-receipt.json').write_text(json.dumps(a,indent=2)+'\n');print('NATIVE_RATE',json.dumps({k:v for k,v in a.items() if k!='overshoot_witnesses'}),flush=True);close(self)
Factory.call=measured;Factory.close=finished
from env.rules import Game
from env.trial import run
old_emit=Game.emit
def watched(self,event,**kw):
 old_emit(self,event,**kw)
 if event in ('delivered','material_budget_exhausted','benchmark_timeout'):
  print('PROGRESS',json.dumps({'event':event,'t':self.t,'shipped':dict(self.shipped),'source_score':self.source_score,'benchmark_score':self.score}),flush=True)
Game.emit=watched
plans={'win':'reserve_plates','lose':'all_gears','lose_rule_off':'all_gears','shortcut':'raw_delivery','idle':'nothing'}
try:
 data=run(plans[mode],seed,('belt_needs_plate',) if mode=='lose_rule_off' else ())
 (dest/'actual-trial.json').write_text(json.dumps(data,indent=2)+'\n')
 print('FINAL',json.dumps({k:v for k,v in data.items() if k not in ('events','start')}),flush=True)
except Exception as e:
 print('PILOT_FAILURE',type(e).__name__,str(e),flush=True);raise
