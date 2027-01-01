'''Independently join all official rows with native per-solver-tick rate audits and raw state files.'''
import argparse,collections,csv,gzip,hashlib,json,math
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('rates',type=Path);p.add_argument('recordings',type=Path);p.add_argument('--partial',action='store_true');a=p.parse_args();base=Path(__file__).resolve().parents[1]
limits=[2.175]*4+[2.610]*3+[.05]*2;fq_lo=[-2.8973,-1.7628,-2.8973,-3.0718,-2.8973,-.0175,-2.8973,0.,0.];fq_hi=[2.8973,1.7628,2.8973,-.0698,2.8973,3.7525,2.8973,.04,.04]
rows=list(csv.DictReader((base/'results/trials.csv').open()));assert len(rows)==64 or a.partial
expected={'win':('qualifying_spare','',True,100),'lose':('under_condition_spare','',False,800/9),'lose_rule_off':('under_condition_spare','_off_job_minimum',True,100),'shortcut':('submit_untouched','',False,0)}
maxima=[0.]*9;maxat=[None]*9;exceed=[0]*9;sampled_max=[0.]*9;position_min=[float('inf')]*9;position_max=[-float('inf')]*9;position_exceed=[0]*9;total_ticks=0;total_frames=0;by=collections.Counter();items={}
for r in rows:
 c=r['condition'];s=int(r['seed']);plan,off,done,score=expected[c];rate=a.rates/f'{plan}{off}-{s}.json';rec=a.recordings/f'{c}-{s}.jsonl.gz'
 if a.partial and (not rate.exists() or not rec.exists()):continue
 v=json.loads(rate.read_text());assert v['seed']==s and v['plan']==plan and v['rules_off']==(['job_minimum'] if off else []);assert v['completed']==done and math.isclose(float(v['benchmark_score']),score,abs_tol=1e-7);assert int(r['completed'])==int(done) and not int(r['timed_out']);assert v['manufacturer_limits_rad_or_m_s']==limits;assert abs(v['measured_solver_ticks_including_settle']-36-float(r['seconds'])*240)<1.001
 for i,x in enumerate(v['actual_joint_speed_peak_rad_or_m_s']):
  if x>maxima[i]:maxima[i]=x;maxat[i]={'condition':c,'seed':s,'tick':v['peak_tick_each_joint'][i]}
  assert x<=limits[i]+1e-9 and v['beyond_manufacturer_limits_counts'][i]==0,(c,s,i,x,v['outlier_samples'])
  exceed[i]+=v['beyond_manufacturer_limits_counts'][i]
 assert not v['outlier_samples'];total_ticks+=v['measured_solver_ticks_including_settle'];by[c]+=1;frames=0;last=None;events=[]
 with gzip.open(rec,'rt') as f:
  for line in f:
   state=json.loads(line);frames+=1;last=state;events+=state['events']
   for i,j in enumerate(state['joints']):
    q,dq=j[:2];speed=abs(dq);assert speed<=limits[i]+1e-9 and speed<=v['actual_joint_speed_peak_rad_or_m_s'][i]+1e-9,(c,s,i,speed)
    sampled_max[i]=max(sampled_max[i],speed);position_min[i]=min(position_min[i],q);position_max[i]=max(position_max[i],q);position_exceed[i]+=not fq_lo[i]<=q<=fq_hi[i]
 assert last and last['events'][-1]['event']=='trial_end' and math.isclose(last['t'],float(r['seconds']),abs_tol=.001);assert events==[json.loads(l) for l in (base/r['trace_ref']).read_text().splitlines()]
 total_frames+=frames;items[f'{c}-{s}']={'rate_file_sha256':hashlib.sha256(rate.read_bytes()).hexdigest(),'record_sha256':hashlib.sha256(rec.read_bytes()).hexdigest(),'solver_ticks':v['measured_solver_ticks_including_settle'],'raw_frames':frames,'actual_peak':v['actual_joint_speed_peak_rad_or_m_s'],'above_limit':v['beyond_manufacturer_limits_counts']}
if not a.partial:assert len(items)==64 and set(by.values())=={16}
print(json.dumps({'code':rows[0]['code'],'commit':rows[0]['commit'],'conditions':dict(by),'solver_ticks_total':total_ticks,'raw_20hz_frames':total_frames,'native_peak_per_joint':maxima,'peak_location':maxat,'native_rate_exceedance_counts':exceed,'raw_recorded_peak_per_joint':sampled_max,'limits':limits,'sampled_position_min':position_min,'sampled_position_max':position_max,'sampled_FCI_position_limit_excursions':position_exceed,'rate_conformance_scope':'nominal joint angular and finger sliding speeds only; no FCI position, acceleration, jerk or hardware safety conformance claimed','trials':items},indent=2))
