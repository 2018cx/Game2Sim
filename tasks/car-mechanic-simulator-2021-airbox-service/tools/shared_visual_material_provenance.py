"""Author's native visual-only, paired workshop candidate; no deployment."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
D=Path(__file__).resolve().parent
rng=np.random.default_rng(81063);N=512
def smooth(n,s):
 x=np.uint8(np.clip(rng.normal(128,s,(n,n)),0,255))
 return np.asarray(Image.fromarray(x).resize((N,N),Image.Resampling.BICUBIC)).astype(float)-128
def gray(base,tint):
 base=np.clip(base,30,255)
 return Image.fromarray(np.stack([np.uint8(np.clip(base*d,0,255)) for d in tint],axis=-1))
# Bright diffuse multiplier maps so the existing authored colors remain intact.
wall=gray(233+smooth(7,8)+smooth(43,4)+rng.normal(0,1.4,(N,N)),(1.0,.992,.97))
d=ImageDraw.Draw(wall,"RGBA")
for _ in range(150):
 x,y=rng.integers(0,N,2);r=rng.integers(1,6);d.ellipse((x-r,y-r,x+r,y+r),fill=(153,146,132,int(rng.integers(7,31))))
paint=gray(228+smooth(12,5)+smooth(76,3)+rng.normal(0,1.8,(N,N)),(1.,1.,1.01))
d=ImageDraw.Draw(paint,"RGBA")
for _ in range(120):
 x,y=rng.integers(0,N,2); d.line((x,y,x+int(rng.integers(2,22)),y),fill=(204,202,198,int(rng.integers(15,38))))
peg=gray(222+smooth(16,6)+rng.normal(0,2,(N,N)),(1.,.987,.96));p=ImageDraw.Draw(peg,"RGBA")
for x in range(8,N,16):
 for y in range(8,N,16):
  p.ellipse((x-2,y-2,x+2,y+2),fill=(29,26,25,120))
out=Path(__file__).resolve().parents[1]/"env/materials"
for filename,img in (("garage-wall.png",wall),("powdercoat.png",paint),("pegboard.png",peg)):
  img.save(out/filename,optimize=True)
