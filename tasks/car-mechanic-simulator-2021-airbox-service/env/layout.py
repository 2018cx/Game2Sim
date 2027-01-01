import random
PAD_TOP=.052
HOVER=.35
START=(0.,-.16,HOVER)
X_LIMIT=.65
Y_LIMIT=.58
Z_LIMIT=.48

def coordinates(seed):
    r=random.Random(seed)
    x,y=r.uniform(-.025,.025),r.uniform(-.025,.025)
    slots={"box":(round(x,3),round(y-.25,3)),
           "park":(-.45,-.09),"scrap":(-.27,.10),
           "spare0":(.27,.10),"spare1":(.45,-.09),"submit":(.43,-.27)}
    for k in slots:
        if k!="box":
            a,b=slots[k];slots[k]=(round(a+r.uniform(-.017,.017),3),round(b+r.uniform(-.017,.017),3))
    a,b=slots["box"];slots.update(left=(a-.157,b),right=(a+.157,b))
    condition=[92,48]
    if r.randrange(2):condition.reverse()
    return slots,condition

def describe(seed):
    p,c=coordinates(seed)
    problems=[]
    for k,(x,y) in p.items():
        if abs(x)>.7 or abs(y)>.5:problems.append(k)
    return {"objects":4,"left_spare_condition":c[0],"problems":problems,"layout":{"pads":p,"conditions":c}}
