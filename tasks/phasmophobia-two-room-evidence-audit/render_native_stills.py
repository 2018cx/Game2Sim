"""Render actual recorded native TidyBot state for extra review screenshots."""
import argparse,base64,json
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
        def pose(r):
            m.data.qpos[:]=r['qpos'];m.data.qvel[:]=r['qvel'];m.data.ctrl[:]=r['ctrl'];m.update_displays(r['evidence']);m.mj.mj_forward(m.model,m.data)
        captures=[]
        def api_png(r,camera,name):
            pose(r);response=m.observe(camera)
            path=out/f'ghost-tidybot-{name}.png'
            path.write_bytes(base64.b64decode(response['png_b64']))
            captures.append({'file':path.name,'t':r['t'],'camera':camera,'motion':r['act'],'view':'raw model API PNG','record':record.name})
        api_png(row,'base','model-base-camera')
        api_png(row,'wrist','model-camera')
        # Additional raw native views, not a replacement for the genuine scan occlusion.
        approach=min((r for r in rows if r['act']=='drive'),key=lambda r:abs(r['t']-36.576))
        api_png(approach,'base','model-approach-base')
        api_png(approach,'wrist','model-approach-wrist')
        (out/'ghost-tidybot-native-stills.json').write_text(json.dumps(captures,indent=2)+'\n')
        pose(row)
        Renderer=m.mj.Renderer(m.model,height=576,width=1024)
        camera=m.mj.MjvCamera();m.mj.mjv_defaultCamera(camera)
        camera.lookat[:]=(-1.02,.12,.69);camera.distance=2.4;camera.elevation=-42.;camera.azimuth=-125
        Renderer.update_scene(m.data,camera=camera)
        working=Image.fromarray(Renderer.render())
        working.save(out/'ghost-tidybot-robot-working.png')
        working.crop((380,45,870,370)).save(out/'ghost-tidybot-handled-object.png')
        pose(rows[0]);camera.lookat[:]=(0,0,.4);camera.distance=7.4;camera.elevation=-75;camera.azimuth=90
        Renderer.update_scene(m.data,camera=camera)
        Image.fromarray(Renderer.render()).save(out/'ghost-tidybot-whole-scene.png')
        Renderer.close()
    finally:m.close()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('record',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);render(a.record,a.out)
