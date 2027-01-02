"""Compact stdout receipt for an independent official GitHub control-only job.
No secret values, no raw win recording, no upload or repository modification.
"""
from pathlib import Path
import os,csv,json,sys,hashlib,gzip,base64
p=Path(sys.argv[1]);seed=int(sys.argv[2]);expected_code=sys.argv[3];model=sys.argv[4];rows=list(csv.DictReader((p/'results/trials.csv').open()));expected={'lose':0,'lose_rule_off':1,'shortcut':0};r=[x for x in rows if int(x['seed'])==seed and x['condition'] in expected];assert len(r)==3
traces={}
for x in r:
 assert x['code']==expected_code and x['completed']==str(expected[x['condition']]) and float(x['source_score'])==(9.48 if expected[x['condition']] else 0) and not x['prohibited_action']
 b=(p/x['trace_ref']).read_bytes();traces[x['trace_ref']]={'sha256':hashlib.sha256(b).hexdigest(),'utf8':b.decode()}
receipt={'format':'game2sim-market-ci-controls-v1','model':model,'seed':seed,'code':expected_code,'runtime_branch_commit':os.environ.get('GITHUB_SHA'),'github_run_id':os.environ.get('GITHUB_RUN_ID'),'runner_os':os.environ.get('RUNNER_OS'),'rows':r,'traces':traces}
payload=base64.b64encode(gzip.compress(json.dumps(receipt,separators=(',',':')).encode(),mtime=0)).decode();print('MARKET_CI_CONTROL_RECEIPT_BEGIN');print(payload);print('MARKET_CI_CONTROL_RECEIPT_END');print('SHA256_GZIP',hashlib.sha256(base64.b64decode(payload)).hexdigest())
