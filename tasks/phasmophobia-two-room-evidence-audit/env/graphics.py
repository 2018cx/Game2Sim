from functools import lru_cache
from io import BytesIO
import random
from PIL import Image,ImageDraw,ImageFont
def png(im):
 s=BytesIO(); im.save(s,format="PNG",compress_level=3);return s.getvalue()
def cube(im):
 a=Image.new("RGB",(480,320))
 for j in range(6):a.paste(im,(160*(j%3),160*(j//3)))
 return png(a)
def panel(title,sub,c=(20,48,56)):
 im=Image.new("RGB",(160,160),c);d=ImageDraw.Draw(im)
 d.rounded_rectangle((6,6,153,153),radius=8,outline=(193,203,195),width=3)
 d.text((80,57),title,font=ImageFont.load_default(size=19),anchor="mm",fill=(245,247,235))
 d.text((80,96),sub,font=ImageFont.load_default(size=14),anchor="mm",fill=(220,224,206))
 return im
@lru_cache(maxsize=1)
def scene_assets():
 rng=random.Random(832);floor=Image.new("RGB",(256,256),(100,74,49));d=ImageDraw.Draw(floor)
 for j in range(8):
  y=j*32;k=(147+j%3*10,106+j%3*7,71+j%3*5)
  d.rectangle((0,y+1,255,y+30),fill=k)
  for _ in range(100):
   x=rng.randrange(256);p=rng.randrange(y+2,y+30);d.line((x,p,min(255,x+rng.randrange(4,48)),p),fill=tuple(v-9 for v in k))
 book=Image.new("RGB",(160,160),(211,194,148));d=ImageDraw.Draw(book)
 d.rectangle((8,11,75,146),fill=(245,234,203));d.rectangle((82,11,152,146),fill=(245,234,203))
 for y in range(25,141,12):d.line((13,y,69,y),fill=(194,189,171));d.line((86,y,145,y),fill=(194,189,171))
 d.text((80,12),"FIELD JOURNAL",font=ImageFont.load_default(size=11),anchor="mt",fill=(51,47,42))
 written=book.copy();d=ImageDraw.Draw(written)
 for x in (21,91):
  for y in (46,70,94,118):d.line([(x+i*5,y+rng.randrange(-4,5)) for i in range(9)],fill=(72,55,53),width=2)
 mats={"roomA":panel("ROOM A","READING ROOM",(60,75,61)),"roomB":panel("ROOM B","GUEST ROOM",(77,54,52)),
       "station":panel("FIELD KIT","INVESTIGATION",(46,48,50)),"thermo":panel("THERMO","C / HOLD",(31,65,77)),
       "emf":panel("EMF METER","1 2 3 4 5",(34,79,54)),"book":book,"written":written,"freezing":panel("-5.2 C","FREEZING",(27,79,101)),"nonfreezing":panel("1.4 C","COLD",(33,76,89)),"emf5":panel("EMF 5","EVENT",(90,45,26)),"emf2":panel("EMF 2","EVENT",(36,80,54))}
 a={"floorwood.png":png(floor)}
 parts=['<texture name="floorwood" type="2d" file="floorwood.png"/><material name="wood" texture="floorwood" texrepeat="7 9" reflectance=".04"/>']
 for key,im in mats.items():
  a[key+".png"]=cube(im);parts.append(f'<texture name="{key}_tex" type="cube" file="{key}.png" gridsize="2 3" gridlayout="RLUDFB"/><material name="{key}" texture="{key}_tex" rgba="1 1 1 1"/>')
 return "".join(parts),a
