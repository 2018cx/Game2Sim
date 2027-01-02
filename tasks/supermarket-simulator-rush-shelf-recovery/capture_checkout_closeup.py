"""Actual checkout pose from a native state recording, with physical scale audit."""
import argparse
import gzip
import json
from pathlib import Path

from PIL import Image

from env.market import Market
from env.scene import SCAN
from render_review import restore


def checkout(recording, output):
    with gzip.open(recording,"rt") as f:
        for line in f:
            row=json.loads(line)
            if any(e["event"]=="checkout_paid" and e["sku"]==0 for e in row["events"]):
                assert row["act"]=="scan" and 0 in row["grip_skus"]
                break
        else:
            raise ValueError("recording has no native held red checkout sample")
    output.mkdir(exist_ok=True,parents=True)
    m=Market(0)
    try:
        restore(m,row)
        camera=m.mj.MjvCamera()
        camera.type=m.mj.mjtCamera.mjCAMERA_FREE
        camera.lookat[:]=(.36,2.28,.91)
        camera.distance=1.36
        camera.azimuth=67.
        camera.elevation=-20.
        renderer=m.mj.Renderer(m.model,height=720,width=1280)
        try:
            renderer.update_scene(m.data,camera=camera,scene_option=m.visual_option)
            Image.fromarray(renderer.render()).save(output/"market-checkout-at-paid-scan.png")
        finally:
            renderer.close()
        dims={}
        for name in ("carton_0","scanner_panel","register_lcd","cash_drawer","shelf_top_0"):
            geom=m.model.geom(name).id
            dims[name]=[round(2*float(v),5) for v in m.model.geom_size[geom]]
        masses=[round(float(m.model.body_mass[m.model.body(f"sku_{i}").id]),6) for i in range(6)]
        assert dims["carton_0"]==[.11,.09,.11] and .095<=min(masses)<=max(masses)<.12
        report={"seed":0,"actual_scan_t_s":next(e["t"] for e in row["events"] if e["event"]=="checkout_paid" and e.get("sku")==0),"recorded_pose_t_s":row["t"],"printed_net_contents_kg":.095,
                "primary_collidable_carton_geom_mass_kg":.095,"carton_total_body_masses_kg":masses,
                "dimensions_m":dims,"reader_window_center_m":SCAN,
                "carton_center_at_scan_m":[round(float(v),6) for v in m.xyz(0)],
                "scope":"Adapted small 95 g net dry-goods carton (compiled body adds label geometries), simplified optical reader and register LCD/drawer. No simulated keypad or payment-card entry."}
        (output/"market-checkout-scale.json").write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report))
    finally:
        m.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    checkout(a.recording,a.output)
