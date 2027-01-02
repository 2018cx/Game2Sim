from env.layout import HOVER,PAD_TOP
from env.mechanisms import hood_handle_xyz,retainer_handle_xyz,HOOD_MAX,SLIDE_TRAVEL

def bonnet(a,opening):
    # Follow the actual known revolute arc using ordinary Cartesian move
    # and the native jaw. There is no command that writes the hood angle.
    q0=a.mech.q("hood");goal=HOOD_MAX-.045 if opening else .037
    x,y,z=hood_handle_xyz(a.xy,q0)
    a.move(x,y,min(.475,z+.065));a.move(x,y,z);a.grip(True)
    n=max(1,int(abs(goal-q0)/.10)+1)
    for j in range(1,n+1):
        q=q0+(goal-q0)*j/n
        a.move(*hood_handle_xyz(a.xy,q))
    a.wait(.25);a.grip(False)
    x,y,z=hood_handle_xyz(a.xy,a.mech.q("hood"));a.move(x,y,min(.475,z+.065))

def retainer(a,tag,pull):
    # Native prismatic travel orthogonal to the opposing fingers' closing
    # axis. Pull against the passive detent, not against a free carried item.
    q0=a.mech.q(tag);q1=SLIDE_TRAVEL-.005 if pull else .004
    x,y,z=retainer_handle_xyz(a.xy,tag,q0)
    a.move(x,y,HOVER);a.move(x,y,z);a.grip(True)
    n=max(1,int(abs(q1-q0)/.007)+1)
    for i in range(1,n+1):
        a.move(*retainer_handle_xyz(a.xy,tag,q0+(q1-q0)*i/n))
    a.wait(.22);a.grip(False)
    x,y,z=retainer_handle_xyz(a.xy,tag,a.mech.q(tag));a.move(x,y,HOVER)

def press(a,tag):
    if tag!="submit":raise ValueError("side retainers now require a native pull/reseat")
    x,y=a.xy[tag]
    a.move(x,y,HOVER);a.grip(True);a.move(x,y,.081);a.wait(.2);a.move(x,y,HOVER);a.grip(False)
def transfer(a,b,tag,z):
    x,y,h=a.pos(b);u,v=a.xy[tag]
    # Carry at real clearance above the opened physical hood (~0.407m).
    # Avoid the unsafe diagonal through the raised bodywork from box to scrap.
    clear=.460
    a.move(x,y,clear);a.move(x,y,h+.034 if b==a.lid else h);a.grip(True);a.move(x,y,clear)
    a.move(u,v,clear);a.move(u,v,z+.034 if b==a.lid else z);a.grip(False);a.wait(.12);a.move(u,v,clear)

def repair(a,condition_ok):
    bonnet(a,True);retainer(a,"left",True);retainer(a,"right",True)
    transfer(a,a.lid,"park",PAD_TOP+.017)
    transfer(a,a.old,"scrap",PAD_TOP+.024)
    i=next(i for i,v in enumerate(a.conditions) if (v>=80)==condition_ok)
    transfer(a,a.stock[i],"box",PAD_TOP+.024)
    transfer(a,a.lid,"box",.121)
    retainer(a,"left",False);retainer(a,"right",False);bonnet(a,False);press(a,"submit")
    return "Service sequence completed; work-order threshold checked."
def qualifying_spare(a):return repair(a,True)
def under_condition_spare(a):return repair(a,False)
def submit_untouched(a):press(a,"submit");return "Tried to submit without servicing."
def nothing(a):a.wait(60);return "Idle."

def premature_assembly(a):
    """Supplemental causal control: install good spare, omit lid and locks."""
    bonnet(a,True);retainer(a,"left",True);retainer(a,"right",True)
    transfer(a,a.lid,"park",PAD_TOP+.017)
    transfer(a,a.old,"scrap",PAD_TOP+.024)
    i=next(i for i,v in enumerate(a.conditions) if v>=80)
    transfer(a,a.stock[i],"box",PAD_TOP+.024)
    press(a,"submit")
    return "Supplemental probe: qualifying spare fitted, open housing submitted."
