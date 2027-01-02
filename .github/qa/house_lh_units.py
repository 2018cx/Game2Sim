"""Run exact real native tests independently, never accepting skipped tests."""
import argparse,hashlib,json,os,pathlib,re,subprocess,sys
P=pathlib.Path
def sha(p):return hashlib.file_digest(P(p).open('rb'),'sha256').hexdigest()
def source_files(root):return {p.relative_to(root).as_posix():sha(p) for d in ('env','policies') for p in (root/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts}|{'task.json':sha(root/'task.json')}
ap=argparse.ArgumentParser();ap.add_argument('model');ap.add_argument('code');ap.add_argument('out',type=P);ap.add_argument('--source-run-id',required=True);ap.add_argument('--source-commit',required=True);a=ap.parse_args()
repo=P(__file__).resolve().parents[2];root=repo/'tasks'/a.model;runner=repo/'skills/game2sim/scripts';sys.path.insert(0,str(runner));import trials
assert trials.code_of(root,trials.load_task(root))==a.code
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
src=source_files(root);tests={p.relative_to(root).as_posix():sha(p) for p in sorted((root/'tests').rglob('*.py'))}
for k,v in {**src,**tests}.items():assert subprocess.check_output(['git','-C',str(repo),'show',a.source_commit+':tasks/'+a.model+'/'+k])==(root/k).read_bytes(),k
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);prefix=f'house-lh-units-{a.source_run_id}-{a.model}';log=out/(prefix+'.log')
with log.open('w') as f:subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-t','.'],cwd=root,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},check=True)
text=log.read_text();m=re.search(r"Ran (\d+) tests?.*?\n\s*OK(?=\s|$)",text,re.S);assert m and int(m.group(1))>0 and 'skipped=' not in text
assert trials.code_of(root,trials.load_task(root))==a.code and source_files(root)==src and all(sha(root/k)==v for k,v in tests.items())
proof={'model':a.model,'runtime':a.code,'original_matrix_source_commit':a.source_commit,'original_matrix_run_id':a.source_run_id,'actual_unit_source_commit':commit,'actual_unit_run_id':os.environ['GITHUB_RUN_ID'],'source_file_sha256':src,'test_files':tests,'native_tests_sha256':sha(log),'tests':int(m.group(1)),'native_tests_command':'python -m unittest discover -s tests -t .','actual_exit_zero_no_skips':True}
receipt=out/(prefix+'.json');receipt.write_text(json.dumps(proof,indent=2,sort_keys=True));print(text);print('HOUSE_LH_UNIT_RECEIPT',json.dumps({'model':a.model,'runtime':a.code,'tests':proof['tests'],'log_sha256':sha(log),'receipt_sha256':sha(receipt)},sort_keys=True))
