"""Generate direct TinyRenderer evidence from this robot, using its own framing."""
import base64
from pathlib import Path
from PIL import Image
import io
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.factory import Factory
from env.layout import HOVER
from env.mobile import DOCK_X

def save(sim,name,view):
    data=sim.rgb(1280,720,view)
    Image.frombytes("RGBA",(1280,720),data).convert("RGB").save(Path("evidence")/name)
def main():
    sim=Factory(41)
    try:
        save(sim,"dingo-original-shot.png","shop")
        sim.drive(DOCK_X)
        save(sim,"dingo-docked.png","shop")
        b=next(i for i,s in sim.items.items() if s["origin"]=="ore1")
        x,y,z=sim.pos(b); sim.move(x,y,HOVER);sim.move(x,y,z);sim.grip(True);sim.move(x,y,HOVER)
        assert b in sim._contacts()[1]
        save(sim,"dingo-real-grip.png","shop")
        for view,b64 in sim.observe()["images_jpeg_base64"].items():
            (Path("evidence")/f"dingo-model-{view}.jpg").write_bytes(base64.b64decode(b64))
    finally: sim.close()
if __name__=="__main__":main()
