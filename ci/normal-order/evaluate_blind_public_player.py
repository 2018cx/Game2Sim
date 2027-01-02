"""Independent model script executes only allowed public robot I/O on exact source.
Model cannot access native simulator, reference policies, scorer, filesystem,
network, or mutation APIs. This is a restricted interpreter contract; it is
not a general-purpose sandbox for arbitrary hostile programs.
"""
import argparse,ast,builtins,hashlib,json,math,sys,time
from pathlib import Path
from trials import code_of,load_task
from env.workshop import Workshop
from tools.public_player import Player
ALLOWED_MATH={'sin','cos','tan','asin','acos','atan','atan2','hypot','sqrt','dist','ceil','floor','pi','exp','log','isfinite','degrees','radians','fabs'}
PUBLIC={'observe','move','grip','wait'}
CONTAINERS={'append','extend','pop','get','keys','items','values','copy','sort','count','index','join','strip','startswith','endswith'}
SAFE={k:getattr(builtins,k) for k in ('abs','all','any','bool','dict','enumerate','float','int','len','list','max','min','range','round','set','sorted','str','sum','tuple','zip','isinstance','RuntimeError','ValueError','Exception','print')}
def restricted_import(name,globals=None,locals=None,fromlist=(),level=0):
    if name!='math' or level or any(k not in ALLOWED_MATH for k in fromlist):raise ImportError('only public math operations allowed')
    return math
SAFE['__import__']=restricted_import
class Validate(ast.NodeVisitor):
    def visit_Import(self,n):
        assert all(x.name=='math' for x in n.names),'non-math import';self.generic_visit(n)
    def visit_ImportFrom(self,n):
        assert n.module=='math' and not n.level and all(x.name in ALLOWED_MATH for x in n.names),'non-public import';self.generic_visit(n)
    def visit_Attribute(self,n):
        assert n.attr in PUBLIC|CONTAINERS|ALLOWED_MATH,'private or unsupported attribute '+n.attr
        assert isinstance(n.ctx,ast.Load),'attribute mutation prohibited';self.generic_visit(n)
    def visit_Name(self,n):
        assert not n.id.startswith('__') and n.id not in {'open','exec','eval','compile','globals','locals','vars','getattr','setattr','delattr','dir','input','breakpoint','memoryview','type','object','super','help','exit','quit'},'disallowed name: '+n.id
    def visit_ClassDef(self,n):raise ValueError('model classes are not supported')
    def visit_Global(self,n):raise ValueError('global writes not supported')
    def visit_Nonlocal(self,n):raise ValueError('nonlocal writes not supported')

def public_summary(p):
    x=p.observe();x.pop('images_jpeg_base64',None);return x

def main():
    ap=argparse.ArgumentParser();ap.add_argument('script',type=Path);ap.add_argument('out',type=Path);ap.add_argument('code');ap.add_argument('model_name');ap.add_argument('robot');ap.add_argument('--seed',type=int,default=81);o=ap.parse_args();o.out.mkdir(parents=True,exist_ok=True)
    actual=code_of(Path('.'),load_task(Path('.')));assert actual==o.code,(actual,o.code)
    data=o.script.read_text();tree=ast.parse(data,str(o.script));Validate().visit(tree)
    ns={'__builtins__':SAFE};exec(compile(tree,str(o.script),'exec'),ns);play=ns.get('play');assert callable(play),'script must define play(player)'
    # Never alter exact env/policies or share source internals with player.
    record=o.out/'native-model-recording.jsonl.gz';a=Workshop(o.seed,recording=record);player=Player(a);before=public_summary(player);err=None;notes=None;wall=time.monotonic()
    try:
        try:notes=play(player)
        except Exception as e:err=type(e).__name__+': '+str(e)
        if not a.game.timed_out:a.game.emit('trial_end',completed=a.game.completed)
        a.frame(final=True);end=public_summary(player);audit=a.speed_audit()
        events=[e for e in a.game.events if e['event']!='command'];goals=sorted(a.game.goals)
        result={'runtime_digest':actual,'public_interface_version':end.get('public_interface_version'),'model_name':o.model_name,'robot':o.robot,'seed':o.seed,'generated_script_sha256':hashlib.sha256(o.script.read_bytes()).hexdigest(),'error':err,'completed':a.game.completed,'timed_out':a.game.timed_out,'seconds':a.game.t,'score':a.game.score,'source_score':int(a.game.completed),'scored_goals':goals,'actual_public_start':before,'actual_public_end':end,'events':events,'physical_limit_audit':audit,'wall_seconds':time.monotonic()-wall,'player_notes':str(notes)[:1000]}
    finally:a.close()
    result['recording_sha256']=hashlib.file_digest(record.open('rb'),'sha256').hexdigest();result['recording_bytes']=record.stat().st_size
    (o.out/'model-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('MODEL_TRIAL '+json.dumps({k:result[k] for k in ('runtime_digest','public_interface_version','model_name','robot','seed','generated_script_sha256','error','completed','timed_out','seconds','score','scored_goals','events','recording_sha256','recording_bytes','wall_seconds')},separators=(',',':')),flush=True)
if __name__=='__main__':main()
