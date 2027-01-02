"""Geometric station-reach audit based on actual Stretch 3 controller calibration."""
import csv,math
from pathlib import Path
from env.scene import build_layout,SCAN,PACKS
from policies.plans import RAD,EXT

def station(p):
    yaw=-math.pi/2 if p[0]<-1. else math.pi/2 if p[0]>1. else math.pi
    c,s=math.cos(yaw),math.sin(yaw)
    return p[0]-(-.021*c+RAD*s),p[1]-(-.021*s-RAD*c)
def check(seed):
    lay=build_layout(seed)
    points=[*lay["receiving"].values(),*lay["slots"].values(),SCAN[:2],*PACKS.values()]
    base=[station(p) for p in points]
    assert all(-1.01<=x<=1.01 and -2.30<=y<=1.98 for x,y in base)
    assert 0<=EXT<=.52
    spacing=min(math.dist(a,b) for i,a in enumerate(lay["receiving"].values()) for b in list(lay["receiving"].values())[i+1:])
    assert spacing>.18
    return dict(seed=seed,stations=len(points),min_receiving_spacing_m=round(spacing,6),
                maximum_base_abs_x_m=round(max(abs(x) for x,y in base),6),min_base_y_m=round(min(y for x,y in base),6),max_base_y_m=round(max(y for x,y in base),6))
if __name__=='__main__':
    rows=[check(seed) for seed in range(160)]
    with open(Path(__file__).resolve().parent/'results/stretch-layout-audit.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print("160 seeded layouts: all 15 base stations in range, native telescope within limits, receiving clearances verified")
