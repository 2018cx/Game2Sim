"""Copy only qualified exact Gen3 evidence into the authorised final draft.
This runs on a GitHub-hosted runner so the Dot cloud does not hold duplicate raw files.
"""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, tempfile, time
stage=507258479; final=507321327
repo='repos/2018cx/Game2Sim'; tag='game2sim-factorio-three-robot-oem-hand-20270102'
code='b2aa9cae67'; source='4bb0fcd26b60fad5c4c1bdd56824ea855c0610ed'
assert os.environ['GITHUB_REPOSITORY']=='2018cx/Game2Sim'
def gh(*args):
    return subprocess.check_output(['gh',*args])
def rel(n):
    return json.loads(gh('api',f'{repo}/releases/{n}'))
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
mapping={f'factorio-gen3-handrate-margin-all-gen3-handrate-margin-{k}':f'third-{v}' for k,v in (
    ('recordings.tar.gz','recordings.tar.gz'),('motor-review-b.json','oem-motor-review-b.json'),
    ('official-results.tar.gz','oem-official-results.tar.gz'),('strict.txt','oem-strict.txt'))}
for c in ('win','lose'):
    for n in (f'third-{c}-41.mp4',f'third-{c}-41.camera.jsonl',f'third-{c}-native-media-manifest.json'):
        mapping[f'factorio-gen3-handrate-margin-{c}-{n}']=n
for n in [*(f'third-product-{x}.png' for x in ('plate','gear','belt')),
          *(f'third-native-{x}.png' for x in ('start','held','drawer','terminal'))]:
    mapping['factorio-gen3-handrate-margin-win-'+n]=n
mapping['factorio-gen3-handrate-margin-lose-lose-41.jsonl.gz']='third-lose-41-native.jsonl.gz'
mapping['factorio-gen3-handrate-margin-lose-lose-41-native-motor.jsonl']='third-lose-41-native-motor.jsonl'
assert len(mapping)==len(set(mapping.values()))
dst=rel(final)
assert dst['draft'] and dst['tag_name']==tag and not any(a['name'].startswith('third-') for a in dst['assets'])
for _ in range(130):
    assets={a['name']:a for a in rel(stage)['assets']}
    if set(mapping)<=set(assets): break
    time.sleep(6)
assert set(mapping)<=set(assets),sorted(set(mapping)-set(assets))
target=Path('factorio-gen3-handrate-margin-final-assets');target.mkdir()
compact=set()
for old,new in mapping.items():
    a=assets[old]; h=a['digest']; assert re.fullmatch(r'sha256:[0-9a-f]{64}',h)
    p=target/new
    with p.open('wb') as f:
        subprocess.run(['gh','api','-H','Accept: application/octet-stream',f'{repo}/releases/assets/{a["id"]}'],stdout=f,check=True)
    assert p.stat().st_size==a['size'] and 'sha256:'+digest(p)==h,old
strict=(target/'third-oem-strict.txt').read_text()
assert 'The folder is ready for a review.' in strict and 'problem  ' not in strict and 'FAIL  ' not in strict
audit=json.loads((target/'third-oem-motor-review-b.json').read_text())
assert (audit['runtime_digest'],audit['source_commit'],audit['rows'],audit['wins'])==(code,source,64,16)
assert len(audit['trace_rows'])==64 and len(audit['review_b_wins'])==16
assert all(m['speed_overruns']==m['force_overruns']==[0]*7 and m['finger_speed_overruns']==[0]*2 for m in audit['trace_rows'])
assert all(v<=c+1e-8 for v,c in zip(audit['max_actual_motor_Nm'],[39]*4+[9]*3))
for c in ('win','lose'):
    m=json.loads((target/f'third-{c}-native-media-manifest.json').read_text())
    assert (m['runtime_digest'],m['condition'],m['scored_end'],m['seed'])==(code,c,100 if c=='win' else 0,41)
    assert (m['ffprobe']['width'],m['ffprobe']['height'])==(1280,720)
    if c=='win':
        assert m['bound_native_raw_sha256']==next(w['evidence']['raw_sha256'] for w in audit['review_b_wins'] if w['seed']==41)
    else:
        assert m['bound_native_raw_sha256']==digest(target/'third-lose-41-native.jsonl.gz')
        one=json.loads((target/'third-lose-41-native-motor.jsonl').read_text())
        assert one['seed']==41 and not one['completed'] and not one['timed_out'] and one['benchmark_score']==0
        assert one['force_overruns']==one['speed_overruns']==[0]*7 and one['finger_speed_overruns']==[0]*2
    for n,z in m['files'].items():
        a=assets[f'factorio-gen3-handrate-margin-{c}-{n}']
        assert a['digest']=='sha256:'+z['sha256'] and a['size']==z['size']
sha=target/'third-SHA256SUMS.txt'
sha.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(target.iterdir())))
dst=rel(final)
assert dst['draft'] and dst['tag_name']==tag and not any(a['name'].startswith('third-') for a in dst['assets'])
subprocess.run(['gh','release','upload',tag,'-R','2018cx/Game2Sim',*map(str,sorted(target.iterdir()))],check=True)
after={x['name']:x for x in rel(final)['assets']}
receipt=[]
for p in sorted(target.iterdir()):
    a=after[p.name]
    assert a['digest']=='sha256:'+digest(p) and a['size']==p.stat().st_size
    receipt.append({'name':p.name,'bytes':a['size'],'sha256':a['digest'].split(':',1)[1],'asset_id':a['id'],'release_id':final})
Path('gen3-handrate-margin-final-receipt.json').write_text(json.dumps({'preuploaded_assets':receipt,'verified_sha_bytes':len(receipt),'tag':tag,'runtime_digest':code,'source_commit':source},indent=2)+'\n')
print(f'Staged and independently verified {len(receipt)} immutable Gen3 arm/hand-rate assets (draft {final}, still unpublished).')
