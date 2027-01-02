import base64,json,hashlib,sys,shutil
from pathlib import Path
from env.workshop import Workshop
from tools.public_player import Player
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,sys.argv[2]);from trials import code_of
native=Workshop(81)
try:
 obs=Player(native).observe()
 for k,v in obs.pop('images_jpeg_base64').items():(out/(k+'.jpg')).write_bytes(base64.b64decode(v))
finally:native.close()
(out/'initial-public.json').write_text(json.dumps(obs,indent=2)+'\n');shutil.copyfile(sys.argv[3],out/'README.md')
code=code_of(Path.cwd(),json.loads(Path('task.json').read_text()));assert code==sys.argv[4]
(out/'manifest.json').write_text(json.dumps({'runtime_digest':code,'robot':sys.argv[5],'seed':81,'public_adapter_sha256':hashlib.sha256(Path('tools/public_player.py').read_bytes()).hexdigest(),'initial_public_files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir() if f.name!='manifest.json'}},indent=2)+'\n')
print('exact clean public packet',code,out)
