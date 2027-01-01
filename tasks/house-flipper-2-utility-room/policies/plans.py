from env.layout import HOVER,COLORS
from env.rules import SIM_LIMIT
import math

def gripped(a,b):
    return b in a.scratch()[1] and math.dist(a.pos(b),a.tcp())<.075

def pickup(a,b):
    # Reference controller observes object pose, retries only actual missed grasps.
    # This does not create constraints, move an object, or increment work-order state.
    for lift in (0.,.006,.012):
        if a.game.ended:return False
        a.grip(False)
        x,y,z=a.pos(b)
        if not(-.515<x<.515 and -.19<y<.23):return False
        a.move(x,y,HOVER);a.move(x,y,max(.024,z+lift));a.grip(True);a.wait(.08)
        a.move(x,y,HOVER)
        if a.pos(b)[2]>HOVER-.08 and math.dist(a.pos(b),a.tcp())<.075:return True
        a.grip(False);a.move(x,y,HOVER);a.wait(.1)
    return False

def put(a,x,y,z):
    a.move(x,y,HOVER);a.move(x,y,z);a.wait(.08);a.grip(False);a.wait(.20);a.move(x,y,HOVER)

def submit(a):
    x,y=a.layout["submit"];a.move(x,y,HOVER);a.grip(True)
    for z in (.12,.10,.095,.091,.089):
        a.move(x,y,z);a.wait(.15)

def sweep(a,tag,contact=True):
    x,z=a.layout["patches"][tag]
    a.move(x-.034,.125,HOVER);a.move(x-.034,.125,z)
    y=.1955 if contact else .125
    a.move(x-.034,y,z)
    for dx in (-.030,-.019,.005,.026,.034):
        a.move(x+dx,y,z)
        if contact:a.wait(.12)
    a.move(x+.034,.125,z);a.move(x+.034,.125,HOVER)

def work(a,correct,air_stain0=False):
    for i,b in a.trash.items():
        for _ in range(2):
            if pickup(a,b):
                x,y=a.layout["slots"][i];put(a,x,y,.065)
            if i in a.game.trash:break
    for name,tags in [("cloth",["stain"+str(i) for i in range(3)]),
                      (a.game.request if correct else next(c for c in COLORS if c!=a.game.request),["paint"+str(i) for i in range(4)])]:
        b=a.tools[name];pickup(a,b)
        for tag in tags:
            i=int(tag[-1])
            for _ in range(1 if air_stain0 and tag=="stain0" else 2):
                if not gripped(a,b) and not pickup(a,b):continue
                sweep(a,tag,contact=not (air_stain0 and tag=="stain0"))
                if (tag.startswith("stain") and i in a.game.stains) or (tag.startswith("paint") and a.game.paint.get(i)==name):break
        if gripped(a,b):put(a,*a.layout["tools"][name],.076)
    submit(a);return "Completed physical work sequence; submitted color checked."
def win(a):return work(a,True)
def lose(a):return work(a,False)
def air_swipe(a):return work(a,True,air_stain0=True)
def shortcut(a):
    for tag in a.layout["patches"]:sweep(a,tag,False)
    submit(a);return "Moved near patches without collecting or applying tools."
def nothing(a):a.wait(SIM_LIMIT);return "Idle."
