from env.layout import PAD_TOP
HOVER=.30
def press(a,tag):
    x,y=a.xy[tag]
    hover=.25 if tag=="submit" else HOVER
    a.move(x,y,hover);a.grip(True);a.move(x,y,.081);a.wait(.2)
    # Break the physical spring/fingertip contact before retracting the arm
    # to full height; prevents the real moving spring cap following pinched
    # jaws and applying an impulse to the prismatic fingers.
    a.move(x,y,.116);a.grip(False);a.move(x,y,hover)
def transfer(a,b,tag,z):
    x,y,h=a.pos(b);u,v=a.xy[tag]
    a.move(x,y,HOVER);a.move(x,y,h+.034 if b==a.lid else h);a.grip(True);a.move(x,y,HOVER)
    a.move(u,v,HOVER);a.move(u,v,z+.034 if b==a.lid else z);a.grip(False);a.wait(.12);a.move(u,v,HOVER)

def repair(a,condition_ok):
    press(a,"left");press(a,"right")
    transfer(a,a.lid,"park",PAD_TOP+.017)
    transfer(a,a.old,"scrap",PAD_TOP+.024)
    i=next(i for i,v in enumerate(a.conditions) if (v>=80)==condition_ok)
    transfer(a,a.stock[i],"box",PAD_TOP+.024)
    transfer(a,a.lid,"box",.121)
    press(a,"left");press(a,"right");press(a,"submit")
    return "Service sequence completed; work-order threshold checked."
def qualifying_spare(a):return repair(a,True)
def under_condition_spare(a):return repair(a,False)
def submit_untouched(a):press(a,"submit");return "Tried to submit without servicing."
def nothing(a):a.wait(60);return "Idle."

def premature_assembly(a):
    """Supplemental causal control: install good spare, omit lid and locks."""
    press(a,"left");press(a,"right")
    transfer(a,a.lid,"park",PAD_TOP+.017)
    transfer(a,a.old,"scrap",PAD_TOP+.024)
    i=next(i for i,v in enumerate(a.conditions) if v>=80)
    transfer(a,a.stock[i],"box",PAD_TOP+.024)
    press(a,"submit")
    return "Supplemental probe: qualifying spare fitted, open housing submitted."
