"""Runs inspectable public-controller code against a separate exact native API."""
import argparse,ast,base64,collections,hashlib,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
a=argparse.ArgumentParser()
a.add_argument('--robot',required=True,choices=('tidybot','stretch3','tiago'));a.add_argument('--code',required=True,type=Path)
a.add_argument('--out',required=True,type=Path);a.add_argument('--seed',type=int,default=19)
a=a.parse_args()
text=a.code.read_text();tree=ast.parse(text)
deny={'open','eval','exec','compile','getattr','setattr','delattr','globals','locals','vars','dir','input','__import__','breakpoint'}
for node in ast.walk(tree):
 if isinstance(node,ast.Import):assert {z.name for z in node.names}<={'math','base64','struct','zlib','re'}
 if isinstance(node,ast.ImportFrom):assert node.module=='math'
 if isinstance(node,ast.Attribute):assert not node.attr.startswith('_') or (node.attr=='__getitem__' and isinstance(node.value,ast.Name) and node.value.id=='temps')
 if isinstance(node,ast.Name):assert node.id not in deny and not node.id.startswith('__')
if re.search(r'(?:env\.physics|policies\.|\.rule\.|\.data\.|/tmp/|/workspace/)',text):
 raise RuntimeError('Player code includes inaccessible native/file names')
spec=importlib.util.spec_from_file_location('isolated_player',a.code)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
a.out.mkdir(parents=True,exist_ok=False)
author=Path(__file__).resolve().parents[1]/"model_session.py"
latest=None
sent=0
photos=collections.deque()
with (a.out/'bridge.err').open('x') as ef:
 child=subprocess.Popen([sys.executable,'-u',str(author),'--robot',a.robot,'--seed',str(a.seed),
                         '--record',str(a.out/'private-native.jsonl.gz'),'--requests',str(a.out/'public-actions.jsonl')],
     env={**os.environ,'MUJOCO_GL':'egl','OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'},stdin=subprocess.PIPE,
     stdout=subprocess.PIPE,stderr=ef,text=True,bufsize=1)
 def call(req):
  global latest,sent
  assert isinstance(req,dict) and isinstance(req.get('tool'),str) and isinstance(req.get('args'),dict)
  assert req['tool'] in {'observe','drive','home','gripper','wait','submit','arm','mast'}
  if sent>=350:raise RuntimeError('Public call allowance exceeded')
  child.stdin.write(json.dumps(req,allow_nan=False)+'\n');child.stdin.flush()
  line=child.stdout.readline()
  if not line:raise RuntimeError('Simulator bridge closed')
  result=json.loads(line)
  sent+=1;latest=result if 'journal' in result else latest
  if result.get('camera')=='wrist' and 'png_b64' in result:
   picture=a.out/f'wrist-{sent:03d}.png';picture.write_bytes(base64.b64decode(result['png_b64']))
   photos.append(picture)
   if len(photos)>64:photos.popleft().unlink()
  return result
 error=None
 try: value=mod.play(call)
 except Exception as exc: value=None;error=f'{type(exc).__name__}: {exc}'
 finally:
  child.stdin.close()
  code=child.wait(timeout=90)
 public_result=dict(robot=a.robot,seed=a.seed,calls=sent,program_sha256=hashlib.sha256(text.encode()).hexdigest(),
     process_exit=code,error=error,returned=(value if isinstance(value,(bool,int,float,str,type(None))) else None),
     journal=latest.get('journal') if latest else None)
 (a.out/'public-summary.json').write_text(json.dumps(public_result,indent=2,allow_nan=False)+'\n')
 print(json.dumps(public_result,allow_nan=False),flush=True)
 if code != 0 or sent < 1 or latest is None:raise SystemExit('Native player did not obtain valid observations')
