"""Generate original procedural materials for a small utility room."""
from pathlib import Path
from PIL import Image,ImageDraw
import random
D=Path(__file__).resolve().parents[1]/"env/materials"
D.mkdir(exist_ok=True)
r=random.Random(73)
def noise(name,base,amplitude=5):
 im=Image.new("RGB",(192,192)); im.putdata([tuple(max(0,min(255,int(c+r.gauss(0,amplitude)))) for c in base) for _ in range(192*192)]);im.save(D/(name+".png"))
noise("plaster",(223,217,202),2)
noise("tile",(164,147,123),4)
for name,bg,band in [("trash0",(166,73,46),(243,216,168)),("trash1",(62,108,151),(214,226,232)),("trash2",(197,162,100),(125,99,62)),("cloth",(70,166,193),(40,110,132)),("sage",(95,145,109),(220,220,190)),("ochre",(217,154,65),(226,220,185))]:
 im=Image.new("RGB",(128,128),bg);d=ImageDraw.Draw(im)
 d.rectangle((4,4,123,123),outline=band,width=3)
 d.rectangle((14,52,114,76),fill=band)
 if name.startswith("trash"):
  for j in range(12):d.line((19+j*6,55,19+j*6,70),fill=(50,48,44),width=1+(j%2))
  d.rectangle((10,10,118,28),fill=band);d.text((20,14),("PAPER" if name=="trash2" else "EMPTY"),fill=(56,52,45))
 else:
  for j in range(9):d.line((15,12+j*12,113,12+j*12),fill=tuple(max(0,c-18) for c in bg),width=1)
 im.save(D/(name+".png"))
