"""Render actual recorded native TidyBot state for extra review screenshots."""
import argparse
from pathlib import Path
from env.render import load
from env.physics import FieldRobot
from PIL import Image

def render(record,out):
    rows=load(record)
    row=next(r for r in rows if any(e.get('event')=='survey_sample' and e.get('room')=='A' for e in r['events']))
    assert 0 in row['grip_skus']  # instrument 0 is the thermometer
    m=FieldRobot(0)
    try:
        m.data.qpos[:]=row['qpos'];m.data.qvel[:]=row['qvel'];m.data.ctrl[:]=row['ctrl'];m.update_displays(row['evidence']);m.mj.mj_forward(m.model,m.data)
        Image.fromarray(m.image('base',640,480)).save(out/'ghost-tidybot-model-base-camera.png')
        Image.fromarray(m.image('wrist',640,480)).save(out/'ghost-tidybot-model-camera.png')
        Renderer=m.mj.Renderer(m.model,height=576,width=1024)
        camera=m.mj.MjvCamera();m.mj.mjv_defaultCamera(camera)
        camera.lookat[:]=(-1.02,.12,.69);camera.distance=2.4;camera.elevation=-42.
        # Review cameras only, not available on the model surface.
        for az in (-125,-75,-35,25,75,125,175):
            camera.azimuth=az;Renderer.update_scene(m.data,camera=camera)
            Image.fromarray(Renderer.render()).save(out/f'work-angle-{az}.png')
        # Same rendered physical state, unobstructed external review view.
        working=Image.open(out/'work-angle--125.png')
        working.save(out/'ghost-tidybot-robot-working.png')
        working.crop((380,45,870,370)).save(out/'ghost-tidybot-handled-object.png')
        row=rows[0];m.data.qpos[:]=row['qpos'];m.data.qvel[:]=row['qvel'];m.data.ctrl[:]=row['ctrl'];m.update_displays(row['evidence']);m.mj.mj_forward(m.model,m.data)
        camera.lookat[:]=(0,0,.4);camera.distance=7.4;camera.elevation=-75;camera.azimuth=90;Renderer.update_scene(m.data,camera=camera);Image.fromarray(Renderer.render()).save(out/'ghost-tidybot-whole-scene.png')
        Renderer.close()
    finally:m.close()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);render(a.record,a.out)
