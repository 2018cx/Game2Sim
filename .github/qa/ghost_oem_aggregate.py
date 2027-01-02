from pathlib import Path
import csv, json, re, shutil, sys, tarfile, hashlib
base=Path(sys.argv[1]); dest=Path(sys.argv[2]); work=Path('/tmp/ghost-shards'); work.mkdir(exist_ok=True)
rows=[]; fields=None; shas={}; names=set(); maxes=[0.0]*7;ticks=0
for path in sorted(base.rglob('ghost-oem-seeds-*.tar.gz')):
    shard=work/path.stem;shard.mkdir();shas[path.name]=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
    with tarfile.open(path) as tf:tf.extractall(shard,filter='data')
    with (shard/'results/trials.csv').open() as f:
        rr=csv.DictReader(f);field=rr.fieldnames;assert fields is None or fields==field;fields=field;part=list(rr);assert len(part)==8;rows+=part
    for stem in ('results/traces','downloads/first-recordings'):
        for f in (shard/stem).rglob('*'):
            if f.is_file():
                q=dest/stem/f.relative_to(shard/stem);q.parent.mkdir(parents=True,exist_ok=True);assert str(q) not in names;names.add(str(q));shutil.copy2(f,q)
assert len(shas)==8 and len(rows)==64,len(rows)
assert len({(r['seed'],r['condition'],r['trial']) for r in rows})==64
assert len({r['code'] for r in rows})==1
for r in rows:
    assert r['timed_out']=='0' and not r['prohibited_action'];assert (r['completed']=='1')==(r['condition'] in ('win','lose_rule_off'))
    m=re.search(r'native OEM arm maxima Nm (\[[^]]+\]), native audited ticks (\d+)',r['notes']);assert m;v=json.loads(m[1]);assert len(v)==7;maxes=[max(x,y) for x,y in zip(maxes,v)];ticks+=int(m[2]);assert int(m[2])>=125
assert all(x<=c+1e-7 for x,c in zip(maxes,[39]*4+[9]*3));assert len(list((dest/'downloads/first-recordings').glob('*.jsonl.gz')))==17
with (dest/'results/trials.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(sorted(rows,key=lambda r:(int(r['seed']),r['condition'])))
(dest/'results/first-oem-all-tick-receipt.json').write_text(json.dumps({'runtime':rows[0]['code'],'source_validation_run':53260099186,'rows':64,'wins':16,'native_torque_caps_nm':[39]*4+[9]*3,'actual_native_actuator_maxima_nm':maxes,'actual_native_ticks_audited':ticks,'exceedances':0,'archive_SHA256':shas},indent=2)+'\n')
print(f'Actual native rows=64, proof ticks={ticks}, max Nm={maxes}, runtime={rows[0]["code"]}')
