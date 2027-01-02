"""Merge only distinct exact-source, verified actual native model shard receipts."""
import argparse,csv,hashlib,json,shutil,tarfile,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('downloads',type=Path);p.add_argument('out',type=Path);p.add_argument('--model',required=True,choices=['panda','iiwa','xarm6']);p.add_argument('--code',required=True);p.add_argument('--run',required=True);o=p.parse_args()
o.out.mkdir(exist_ok=True,parents=True)
shards=sorted(list(o.downloads.glob(f'car-normal-{o.model}-*-success-*-{o.code}-{o.run}-1.tar.gz'))+
              list(o.downloads.glob(f'car-normal-{o.model}-*-reverified-*-{o.code}-{o.run}-1.tar.gz')))
assert len(shards)==8,len(shards)
rows=[];seen=set();raw={};ticks=0
for i,archive in enumerate(shards,1):
    psha=archive.with_name(archive.name.removesuffix('.tar.gz')+'.SHA256SUM')
    h=hashlib.file_digest(archive.open("rb"),"sha256").hexdigest()
    assert psha.is_file() and psha.read_text().split()[0]==h,(archive,psha)
    part=o.out/f'part-{i}';part.mkdir()
    with tarfile.open(archive,'r:gz') as tar:tar.extractall(part,filter='data')
    r=json.loads((part/'verified-receipt.json').read_text());assert r['code']==o.code and r['rows']==8 and r['rate_audits']==8
    if '-reverified-' in archive.name:
        proof=json.loads((part/'REVERIFICATION.json').read_text())
        assert proof['runtime']==o.code and str(proof['original_native_matrix_run'])==o.run
        assert proof['original_sha256'] and proof['original_archive_asset_id'] and proof['reverification_run']
        assert proof['correction']=='unrounded_native_submit_witness'
        os.link(part/'REVERIFICATION.json',o.out/f'reverification-part-{i}.json')
    ticks+=r['actual_solver_ticks']
    for row in csv.DictReader((part/'results/trials.csv').open()):
        assert row['code']==o.code and row['timed_out']=='0'
        expected=row['condition'] in ('win','lose_rule_off');assert bool(int(row['completed']))==expected
        assert float(row['benchmark_score'])==100. if expected else (abs(float(row['benchmark_score'])-(1200/13 if row['condition']=='lose' else 100/13))<1e-6)
        key=(int(row['seed']),row['condition']);assert key not in seen
        seen.add(key);rows.append(row)
        dest=o.out/row['trace_ref'];dest.parent.mkdir(parents=True,exist_ok=True);os.link(part/row['trace_ref'],dest)
    for d in ('raw','rate'):
        for f in (part/d).glob('*'):
            dest=o.out/d/f.name;dest.parent.mkdir(parents=True,exist_ok=True)
            assert not dest.exists(),dest;os.link(f,dest)
    for w in r['raw_wins']:
        assert w['file'] not in raw and w['non_grasp_place_kinds']==['opening','pulling','pressing'] and len(w['scored_goals'])==13
        assert hashlib.file_digest((part/'raw'/w['file']).open('rb'),'sha256').hexdigest()==w['sha256']
        raw[w['file']]=w
    os.link(part/'results/trials.csv',o.out/'results'/f'trials.part-{i:02d}.csv')
assert len(rows)==64 and seen=={(s,c) for s in range(81,97) for c in ('win','lose','lose_rule_off','shortcut')}
assert len(raw)==16
assert len(list((o.out/'rate').glob('*.json')))==64
switch_summary={}
for f in (o.out/'rate').glob('*.json'):
    a=json.loads(f.read_text());n=a['measured_solver_ticks_including_settle'];s=a['physical_switches']
    assert s['native_urdf_travel_m']==[-.022,.002] and s['native_rate_limit_m_s']==.35 and set(s['controls'])=={'submit','prop_release'}
    for name,b in s['controls'].items():
        assert b['samples']==n and not any(b[k] for k in ('position_violation_ticks','rate_violation_ticks','spring_motor_effort_violation_ticks')),(f,name,b)
        c=switch_summary.setdefault(name,{'samples':0,'measured_min_travel_m':0.,'measured_max_travel_m':0.,'measured_peak_rate_m_s':0.,'measured_peak_spring_motor_N':0.,'violation_ticks':0})
        c['samples']+=b['samples'];c['measured_min_travel_m']=min(c['measured_min_travel_m'],b['min_travel_m']);c['measured_max_travel_m']=max(c['measured_max_travel_m'],b['max_travel_m']);c['measured_peak_rate_m_s']=max(c['measured_peak_rate_m_s'],b['peak_rate_m_s']);c['measured_peak_spring_motor_N']=max(c['measured_peak_spring_motor_N'],b['peak_spring_motor_effort_N'])
assert all(v['samples']==ticks for v in switch_summary.values())
(o.out/'MERGE.json').write_text(json.dumps({'exact_runtime':o.code,'actual_rows':64,'actual_solver_ticks':ticks,'raw_wins':raw,'all_part_receipts_verified':True,'physical_switch_summary':switch_summary},indent=2)+'\n')
print('Verified 8 archive SHA, 64 exact native rows, 16 raw wins, solver ticks',ticks)
print('Copy results/trials.part-*.csv and results/traces into exact frozen task; official python ci/run_trials.py TASK --merge then strict check.')
