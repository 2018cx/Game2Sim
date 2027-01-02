"""Stage exact immutable validation artifacts into the named draft, never publish."""
import argparse,hashlib,json,math,os,pathlib,subprocess,tempfile,urllib.parse,zipfile
P=argparse.ArgumentParser()
P.add_argument('--role',required=True);P.add_argument('--artifact',type=int,required=True);P.add_argument('--sha',required=True);P.add_argument('--runtime',required=True);P.add_argument('--kind',choices=['media','aggregate'],required=True);P.add_argument('--expected-score',type=float);P.add_argument('--expected-complete',choices=['true','false']);P.add_argument('--actor-sha');P.add_argument('--receipt',required=True)
a=P.parse_args();repo='2018cx/Game2Sim';release_id=507807155;tag='game2sim-factorio-level8-three-robot-full-20270102'
def api(path,*args):return subprocess.check_output(['gh','api',path,*args])
def get_json(path,*args):return json.loads(api(path,*args))
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for x in iter(lambda:f.read(1<<20),b''):h.update(x)
 return h.hexdigest()
def draft():
 d=get_json(f'repos/{repo}/releases/{release_id}');assert d['draft'] and d['tag_name']==tag and d['target_commitish']=='039f6044b3ead3c8e403bd223dad58d676472dbb';return d
def current_assets():
 return {r['name']:r for r in get_json(f'repos/{repo}/releases/{release_id}/assets?per_page=100')}
def check_asset(r,name,size,digest):
 assert r['name']==name and int(r['size'])==size and r['state']=='uploaded',(r,name,size)
 if r.get('digest'):
  assert r['digest']=='sha256:'+digest,(r['digest'],digest)
 else:
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'verified'
   with p.open('wb') as f:subprocess.run(['gh','api',f'repos/{repo}/releases/assets/{r["id"]}','-H','Accept: application/octet-stream'],stdout=f,check=True)
   assert p.stat().st_size==size and sha(p)==digest
 return {'name':name,'asset_id':r['id'],'bytes':size,'sha256':digest}
draft()
metadata=get_json(f'repos/{repo}/actions/artifacts/{a.artifact}')
assert not metadata['expired'] and metadata['digest']=='sha256:'+a.sha,(metadata.get('digest'),a.sha)
with tempfile.TemporaryDirectory(prefix='factorio-release-verified-') as work:
 work=pathlib.Path(work);zpath=work/'artifact.zip'
 with zpath.open('wb') as f:subprocess.run(['gh','api',f'repos/{repo}/actions/artifacts/{a.artifact}/zip'],stdout=f,check=True)
 assert zpath.stat().st_size==metadata['size_in_bytes'] and sha(zpath)==a.sha
 with zipfile.ZipFile(zpath) as z:
  names=[n for n in z.namelist() if not n.endswith('/')];assert len(names)==len(set(names));assert all(pathlib.PurePosixPath(n).name==n for n in names),names
  mname='native-media-manifest.json' if a.kind=='media' else 'aggregate-manifest.json';assert mname in names
  m=json.loads(z.read(mname));assert m['exact_runtime_digest']==a.runtime
  if a.kind=='media':
   terminal=m['actual_terminal'];assert abs(terminal['benchmark_score']-a.expected_score)<1e-7 and terminal['completed']==(a.expected_complete=='true')
   assert m['first_native_frame']['native_tick']==0 and abs(m['last_native_frame']['physical_s']-terminal['seconds'])<.03
   if a.actor_sha:assert m['model_player_script_sha256']==a.actor_sha
   listed={x['name']:{'bytes':x['bytes'],'sha256':x['sha256']} for x in m['assets']}
  else:
   assert m['actual_conditions']=={'win':16,'lose':16,'lose_rule_off':16,'shortcut':16} and m['all_native_limit_overruns']==0 and len(m['per_win'])==16
   listed=m['archives']
  assert set(names)==set(listed)|{mname},(names,listed.keys())
  verified={}
  for n in names:
   p=work/n
   with z.open(n) as src,p.open('wb') as out:
    for data in iter(lambda:src.read(1<<20),b''):out.write(data)
   actual={'bytes':p.stat().st_size,'sha256':sha(p)}
   if n!=mname:assert actual==listed[n],(n,actual,listed[n])
   verified[n]=actual
  if a.kind=='aggregate':
   import tarfile
   recfile=next(n for n in listed if n.endswith('-recordings.tar.gz'))
   with tarfile.open(work/recfile,'r:gz') as tar:
    rec={x['relative_path']:x['manifest'] for x in m['per_win']};assert set(tar.getnames())==set(rec)
    for n in rec:
     f=tar.extractfile(n);h=hashlib.sha256();size=0
     for data in iter(lambda:f.read(1<<20),b''):h.update(data);size+=len(data)
     assert size==rec[n]['bytes'] and h.hexdigest()==rec[n]['sha256']
  result=[]
  for n,info in sorted(verified.items()):
   name=a.role+'--'+n;existing=current_assets().get(name)
   if existing:r=existing
   else:
    draft();url='https://uploads.github.com/repos/'+repo+'/releases/'+str(release_id)+'/assets?name='+urllib.parse.quote(name,safe='')
    r=json.loads(subprocess.check_output(['gh','api','--method','POST',url,'-H','Content-Type: application/octet-stream','--input',str(work/n)]))
   result.append(check_asset(r,name,info['bytes'],info['sha256']))
  draft()
  receipt={'draft_release_id':release_id,'tag':tag,'draft':True,'role':a.role,'runtime':a.runtime,'source_artifact_id':a.artifact,'artifact_sha256':a.sha,'artifact_bytes':metadata['size_in_bytes'],'verified_release_members':result}
  p=pathlib.Path(a.receipt);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2),flush=True)
