import random
HOVER=.41
START=(0.,-.15,HOVER)
COLORS=("sage","ochre")
def layout(seed):
    r=random.Random(seed)
    dx=r.uniform(-.015,.015)
    def xy(x,y):return (round(x+r.uniform(-.012,.012),4),round(y+r.uniform(-.012,.012),4))
    trash=[xy(x,-.13) for x in (-.41,-.12,.19)]
    tools={k:xy(x,-.33) for k,x in zip(("cloth","sage","ochre"),(-.35,.03,.30))}
    patches={}
    for i,x in enumerate((-.47,-.16,.16)):
        patches["stain"+str(i)]=(round(x+dx,4),.15)
    for i,x in enumerate((-.48,-.19,.11,.40)):
        patches["paint"+str(i)]=(round(x+dx,4),.34)
    return {"trash":trash,"tools":tools,"patches":patches,"request":r.choice(COLORS),"slots":[(.55,-.29),(.55,-.14),(.55,.01)],"submit":(-.64,-.12)}
def describe(seed):
    l=layout(seed)
    coords=l["trash"]+list(l["tools"].values())+l["slots"]+[l["submit"]]
    problems=[] if all(abs(x)<.70 and abs(y)<.48 for x,y in coords) else ["reach"]
    if any(abs(a[0]-b[0])<.09 and abs(a[1]-b[1])<.09 for i,a in enumerate(coords) for b in coords[i+1:]):problems.append("overlap")
    return {"objects":6,"problems":problems,"layout":l}
