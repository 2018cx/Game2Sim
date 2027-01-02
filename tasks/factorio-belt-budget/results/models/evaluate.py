"""Evaluator-only: verify a blinded player's restricted script, execute native actions, record actual evidence."""
import ast,collections,hashlib,json,sys,traceback
from pathlib import Path
from geometry_adapter import PlayerAPI,geometry

src=Path(sys.argv[1]);script=Path(sys.argv[2]);out=Path(sys.argv[3]);seed=int(sys.argv[4]) if len(sys.argv)>4 else 41
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src))
from env.factory import Factory

source=script.read_text();tree=ast.parse(source,filename=script.name)
api_names={'observe','geometry','move','grasp','release','wait'}
object_methods={'get','lower','replace','append','join','items','values','keys','startswith','endswith','sort','copy','count','index','extend','pop'}
allowed_names={'next','min','max','range','int','float','str','len','sum','abs','any','all','list','tuple','dict','set','enumerate','zip','round','sorted','bool','print','isinstance','Exception','ValueError','RuntimeError','TypeError'}
for n in ast.walk(tree):
 if isinstance(n,(ast.Import,ast.ImportFrom,ast.With,ast.AsyncWith,ast.Await,ast.Yield,ast.YieldFrom,ast.Global,ast.Nonlocal,ast.ClassDef,ast.Delete)):
  raise ValueError(f'forbidden actor syntax {type(n).__name__}')
 if isinstance(n,ast.Name) and ((n.id.startswith('_') and n.id!='_') or n.id in {'open','eval','exec','compile','globals','locals','getattr','setattr','delattr','vars','dir','type','object','__import__','input','help','breakpoint'}):raise ValueError(f'forbidden actor name {n.id}')
 if isinstance(n,ast.Attribute):
  assert isinstance(n.ctx,ast.Load),('attribute write',n.attr)
  if isinstance(n.value,ast.Name) and n.value.id=='api': assert n.attr in api_names,n.attr
  else: assert n.attr in object_methods,n.attr
 if isinstance(n,ast.FunctionDef) and n.name.startswith('_'):raise ValueError('private function')
import builtins
allowed={name:getattr(builtins,name) for name in allowed_names};env={'__builtins__':allowed};exec(compile(tree,script.name,'exec'),env,env);assert callable(env['play'])
steps=[]
class AuditPlayer(PlayerAPI):
 def capture(self,op,*args):
  # Only public geometry and public screen-derived displayed game values.
  g=self._sim.game
  steps.append({'tool':op,'args':args,'elapsed_s':round(g.t,4),'produced':dict(g.produced),'delivered':g.delivered,'shipment_counts':dict(g.shipped),'source_score':g.source_score,'benchmark_score':g.score,'hatch_open':self._sim.hatch_open,'drawer_open':self._sim.tray_pulled,'configured':g.belt_configured,'geometry':geometry(self._sim)})
 def move(self,*args):
  try:return super().move(*args)
  finally:self.capture('move',*args)
 def grasp(self):
  try:return super().grasp()
  finally:self.capture('grasp')
 def release(self):
  try:return super().release()
  finally:self.capture('release')
 def wait(self,s):
  try:return super().wait(s)
  finally:self.capture('wait',s)
raw=out/'native.jsonl.gz'; sim=Factory(seed,recording=raw);error=None
try:
 api=AuditPlayer(sim)
 try:notes=env['play'](api)
 except (Exception,AssertionError) as e:notes=f'error: {type(e).__name__}: {e}';error=traceback.format_exc(limit=5)
 sim.game.emit('trial_end',completed=sim.game.completed,notes=notes);sim._record_frame(final=True)
 public=sim.observe();images=public.pop('images_jpeg_base64')
 import base64
 for k,v in images.items():(out/f'final-{k}.jpg').write_bytes(base64.b64decode(v))
 outcome={'model_script':script.name,'script_sha256':hashlib.sha256(source.encode()).hexdigest(),'robot':src.name,'seed':seed,'note':notes,'public_observation':public,'final_geometry':geometry(sim),'actual_completed':sim.game.completed,'actual_timed_out':sim.game.timed_out,'actual_delivered_score':sim.game.score,'actual_source_score':sim.game.source_score,'actual_quota_counts':dict(sim.game.shipped),'actual_event_counts':dict(collections.Counter(e['event'] for e in sim.game.events)),'public_action_count':len(steps),'error':error}
 (out/'public-feedback.json').write_text(json.dumps(outcome,indent=2)+'\n');(out/'public-action-history.json').write_text(json.dumps(steps,separators=(',',':'))+'\n');(out/'actual-events.jsonl').write_text(''.join(json.dumps(e,separators=(',',':'))+'\n' for e in sim.game.events));print(json.dumps(outcome),flush=True)
finally:sim.close()
assert raw.is_file() and raw.stat().st_size>0
