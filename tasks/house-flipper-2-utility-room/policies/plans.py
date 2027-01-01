from env.layout import HOVER,COLORS
def pickup(a,b):
    x,y,z=a.pos(b);a.move(x,y,HOVER);a.move(x,y,z);a.grip(True);a.move(x,y,HOVER)
def put(a,x,y,z):
    a.move(x,y,HOVER);a.move(x,y,z);a.grip(False);a.wait(.1);a.move(x,y,HOVER)
def submit(a):
    x,y=a.layout["submit"];a.move(x,y,HOVER);a.grip(True)
    for z in (.12,.10,.095,.091,.089):
        a.move(x,y,z);a.wait(.15)
def sweep(a,tag,contact=True):
    x,z=a.layout["patches"][tag]
    a.move(x-.045,.125,HOVER);a.move(x-.045,.125,z)
    a.move(x-.045,.195 if contact else .125,z)
    for dx in (-.035,0,.035,.045):a.move(x+dx,.195 if contact else .125,z)
    a.move(x+.045,.125,z);a.move(x+.045,.125,HOVER)
def work(a,correct):
    for i,b in a.trash.items():
        pickup(a,b);x,y=a.layout["slots"][i];put(a,x,y,.063)
    pickup(a,a.tools["cloth"])
    for i in range(3):sweep(a,"stain"+str(i))
    put(a,*a.layout["tools"]["cloth"],.025)
    color=a.game.request if correct else next(c for c in COLORS if c!=a.game.request)
    pickup(a,a.tools[color])
    for i in range(4):sweep(a,"paint"+str(i))
    put(a,*a.layout["tools"][color],.025)
    submit(a);return "Completed physical work sequence; submitted color checked."
def win(a):return work(a,True)
def lose(a):return work(a,False)
def shortcut(a):
    for tag in a.layout["patches"]:sweep(a,tag,False)
    submit(a);return "Moved near patches without collecting or applying tools."
def nothing(a):a.wait(100);return "Idle."
