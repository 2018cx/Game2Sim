"""Original deterministic multiscale diffuse maps; no game assets or external downloads."""
from pathlib import Path
from PIL import Image,ImageDraw
import math,random
D=Path(__file__).resolve().parents[1]/"env/materials"
D.mkdir(exist_ok=True)
def map_texture(name,base,seed,scales,amplitudes,wear=False,grain=False):
 r=random.Random(seed);w=384
 layers=[]
 for n,m in scales:
  a=Image.new("L",(n,m));a.putdata([r.randrange(256) for _ in range(n*m)])
  layers.append(a.resize((w,w),Image.Resampling.BICUBIC).tobytes())
 pix=[]
 for i in range(w*w):
  x=i%w;y=i//w
  f=sum((a[i]-128)/128*k for a,k in zip(layers,amplitudes))
  if grain:f+=2.6*math.sin(.47*y+1.2*math.sin(x*.021))+1.2*math.sin(y*1.79)
  if wear:f-=max(0,(layers[0][i]-172)/10)*1.7
  f+=r.uniform(-1.7,1.7)
  pix.append(tuple(max(0,min(255,round(v+f))) for v in base))
 im=Image.new("RGB",(w,w));im.putdata(pix)
 if wear:
  d=ImageDraw.Draw(im,"RGBA")
  for j in range(45):
   x,y=r.randrange(w),r.randrange(w); k=r.randrange(12,68)
   d.line((x,y,x+k,y+r.randrange(-15,3)),fill=(41,40,34,r.randrange(4,15)))
 im.save(D/(name+".png"))
map_texture("plaster",(211,204,188),73,[(8,8),(53,53),(384,384)],[4,2.6,1.3],True)
map_texture("tile",(170,169,156),79,[(6,8),(58,39),(384,384)],[10,4,2.7],True)
map_texture("cabinet",(102,121,110),81,[(5,9),(14,61),(384,384)],[6,5,1.8],True,True)
map_texture("wood",(126,98,66),82,[(7,15),(12,190),(384,384)],[7,12,2],True,True)
map_texture("concrete",(125,124,115),83,[(6,8),(43,50),(384,384)],[16,11,4],True)
map_texture("painted_wall",(168,166,152),84,[(5,7),(57,67),(384,384)],[9,4,1.6],True)
map_texture("metal",(142,152,149),85,[(9,9),(71,342),(384,384)],[6,5,1.0],True,True)
for name,bg,band,title in [("trash0",(162,79,57),(231,215,182),"EMPTY"),("trash1",(77,117,137),(194,218,221),"CARTON"),("trash2",(174,151,106),(217,202,164),"PAPER"),("cloth",(69,143,160),(46,100,119),"WIPE PAD"),("sage",(97,131,97),(221,219,187),"SAGE"),("ochre",(181,137,63),(226,210,168),"OCHRE")]:
 r=random.Random(sum(map(ord,name)))
 im=Image.new("RGB",(256,256))
 im.putdata([tuple(max(0,min(255,k+r.randrange(-5,6)+(3 if name=="cloth" and i%3==0 else 0))) for k in bg) for i in range(256*256)])
 d=ImageDraw.Draw(im,"RGBA")
 d.rounded_rectangle((13,13,242,242),radius=6,outline=band,width=4)
 for y in (22,232):d.line((16,y,238,y),fill=(40,36,26,87),width=1)
 if name=="cloth":
  for i in range(14,240,6):
   d.line((i,16,i,240),fill=(27,87,105,48),width=1)
   d.line((16,i,240,i),fill=(171,205,214,34),width=1)
 d.rounded_rectangle((27,87,229,156),radius=3,fill=(*band,224))
 d.text((40,97),title,fill=(55,51,44))
 d.text((40,124),"UTILITY SUPPLY",fill=(55,51,44))
 if name.startswith("trash"):
  for j in range(15):
   x=65+j*8;d.line((x,173,x,196),fill=(48,45,42),width=1+(j%3))
  d.line((18,221,80,221,93,237),fill=(221,202,169,155),width=3)
 im.save(D/(name+".png"))
