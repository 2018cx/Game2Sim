"""Seeded original geometric layout and safe clearance envelopes."""
import random

PAD_HALF = 0.067
PAD_TOP = 0.038
TOKEN_Z = 0.023
HOVER = 0.235
START = (0.0, 0.0, HOVER)
SELECTOR = (0.29,-0.218)
X_LIMIT = 1.13
Y_LIMIT = 0.68
Z_LIMIT = 0.38

NOMINAL = {
    "fuel": (-0.91, -0.44), "ore": (-0.71, -0.44), "plate_out": (-0.51, -0.44),
    "gear_in": (-0.31, -0.44), "gear_out": (-0.11, -0.44),
    "belt_plate": (0.09, -0.44), "belt_gear": (0.29, -0.44),
    "belt_out0": (0.49, -0.44), "belt_out1": (0.69, -0.44),
    "coal": (-0.91, 0.40),
    **{f"ore{i}":(-0.71 + (i%3)*.20, 0.28 + (i//3)*.24) for i in range(6)},
    **{f"ship{i}":(.28+i*.20, 0.43) for i in range(4)}
}
PORTS = ("fuel", "ore", "gear_in", "belt_plate", "belt_gear", *(f"ship{i}" for i in range(4)))
OUTPUTS = {"plate": ("plate_out",), "gear": ("gear_out",), "belt": ("belt_out0", "belt_out1")}

def coordinates(seed):
    rnd = random.Random(seed)
    return {port: [round(x+rnd.uniform(-.019,.019),3),round(y+rnd.uniform(-.028,.028),3)]
            for port,(x,y) in NOMINAL.items()}

def describe(seed):
    loc = coordinates(seed)
    names = sorted(loc)
    problems = []
    for i, n in enumerate(names):
        for m in names[:i]:
            dx = abs(loc[n][0]-loc[m][0])
            dy = abs(loc[n][1]-loc[m][1])
            if dx < 2*PAD_HALF+.014 and dy < 2*PAD_HALF+.014:
                problems.append(f"{n}/{m} clearance")
    return {"objects":7, "way_m": 2.0, "problems":problems,"layout":loc}
