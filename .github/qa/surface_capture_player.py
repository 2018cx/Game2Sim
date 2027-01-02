import base64,json,os,sys,hashlib,pathlib
from env.market import Market
m=Market(0)
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
try:
    observations={}
    for camera in ('head','nav','wrist'):
        o=m.observe(camera);raw=base64.b64decode(o.pop("png_b64"));(out/(camera+'.png')).write_bytes(raw);o['image_file']=camera+'.png';o['image_sha256']=hashlib.sha256(raw).hexdigest();observations[camera]=o
    (out/'initial_observation.json').write_text(json.dumps(observations,indent=2))
    print("actual native initial",out.name,observations['head']['register'])
finally:m.close()
