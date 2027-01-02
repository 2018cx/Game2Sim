from pathlib import Path
import hashlib,json,sys
v=sys.argv[1];d=Path(v);expected=json.loads(Path('ci/runtime-sources.json').read_text())[v]
actual={p.relative_to(d).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for x in ('env','policies') for p in (d/x).glob('**/*.py')}
assert actual==expected
print('Exact frozen source files:',v,len(actual))
