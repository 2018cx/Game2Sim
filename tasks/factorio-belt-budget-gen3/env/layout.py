"""Metric workcell, all stations lie in Panda's 0.7 m working semicircle."""
import random, math
PAD_HALF=.055
PAD_TOP=.038
TOKEN_Z=.023
HOVER=.235
START=(.40,0.,HOVER)
SELECTOR=(.40,0.)
X_LIMIT=.72
Y_LIMIT=.72
Z_LIMIT=.40
INNER=("fuel","ore","plate_out","gear_in","gear_out","belt_plate","belt_gear","belt_out0")
OUTER=("coal","ore0","ore1","ore2","ore3","ore4","ore5","belt_out1","ship0","ship1","ship2","ship3")
NOMINAL={}
for r,names in ((.395,INNER),(.645,OUTER)):
    for i,name in enumerate(names):
        a=math.radians(-99+198*i/(len(names)-1))
        NOMINAL[name]=(r*math.cos(a),r*math.sin(a))
PORTS=("fuel","ore","gear_in","belt_plate","belt_gear",*(f"ship{i}" for i in range(4)),"ore5")
OUTPUTS={"plate":("plate_out",),"copper_plate":("plate_out",),"gear":("gear_out",), **{k:("belt_out0","belt_out1") for k in ("cable","circuit","science","belt")}}
def coordinates(seed):
    rnd=random.Random(seed)
    xy={port:[round(x+rnd.uniform(-.006,.006),3),round(y+rnd.uniform(-.006,.006),3)]
            for port,(x,y) in NOMINAL.items()}
    # Real stock-bin and delivery-chest positions vary macroscopically, while
    # preserving native arm reach, pad spacing and the machine/selector geometry.
    # Equal task/scoring rules; only positions of physical labelled fixtures change.
    # Draw full physical fixture arrangements without replacement in each
    # 16-seed evaluation cohort. Millimetre jitter alone is not a new layout.
    # Keep the same deterministic distribution for any seed and reject only
    # repeated permutations, without using task score, physics, or policy.
    groups=(("coal","ore0","ore1"),("ship0","ship1","ship2","ship3","ore5"))
    cohort_start=41+16*((seed-41)//16)
    used=set()
    for candidate in range(cohort_start,seed+1):
        arrangement=random.Random(8191+candidate)
        while True:
            slots=[]
            for group in groups:
                ordered=list(group);arrangement.shuffle(ordered);slots.append(tuple(ordered))
            key=tuple(slots)
            if key not in used:
                used.add(key);break
    for group,slots in zip(groups,key):
        before={k:xy[k] for k in group}
        for label,slot in zip(group,slots):xy[label]=before[slot]
    return xy
def describe(seed):
    loc=coordinates(seed); problems=[]
    names=sorted(loc)
    for i,n in enumerate(names):
        for m in names[:i]:
            if math.dist(loc[n],loc[m])<.16: problems.append(f"{n}/{m} clearance")
    return {"objects":3,"way_m":1.2,"problems":problems,"layout":loc}
