from math import pi
import re

ROBOT = 'stretch3'

def play(call):
    stretch = ROBOT == 'stretch3'
    front = 'head' if stretch else 'base'
    def do(tool, camera=None, **args):
        args['camera'] = camera or front
        return call({"tool":tool,"args":args})
    def journal(o):
        return o.get('journal', {})
    rack_y = [-4.85, -4.28, -3.71]
    stand_y = [5.06, 5.64, 6.22]
    r = do('observe')
    kit = r['kit_manifest']
    def openjaw():
        return do('gripper', closed=False, camera='wrist')
    def closejaw():
        return do('gripper', closed=True, camera='wrist')
    def pause(s):
        return do('wait', seconds=s)
    def nav(x,y,yaw=None):
        p = dict(x_m=x,y_m=y)
        if yaw is not None: p['yaw_rad'] = yaw
        return do('drive', **p)
    side = 1
    distance = .65
    offset = 0.
    def align(x,y,s,d=None):
        nonlocal side,distance,offset
        side = s
        distance = d if d is not None else (.62 if stretch else .64)
        offset = 0.
        yaw = s*pi/2 if stretch else (0 if s>0 else pi)
        return nav(x-s*distance,y,yaw)
    def arm(z, mode='reach', shift=0., retracted=False):
        if stretch:
            e = max(0., min(.52, distance-.45+shift)) if not retracted else .04
            return do('mast',extension_m=e,z_m=z,mode=mode,camera='wrist')
        x = side*(distance+shift) if not retracted else side*.46
        return do('mast',x_m=max(-.8,min(.8,x)),y_m=offset,z_m=z,mode=mode,camera='wrist')
    def kit_pick(name):
        i = kit.index(name)
        align(-1.40,rack_y[i],-1)
        openjaw()
        arm(.94,shift=-.15)
        arm(.86,shift=-.22)
        arm(.91,shift=-.03)
        closejaw()
        arm(1.10,'lift')
        return arm(1.10,'lift',retracted=True)
    def stands(x,i,s):
        return align(x,stand_y[i],s)
    def survey(x,s):
        stands(x,0,s)
        out = arm(.97,'scan')
        if not journal(out).get('survey_c'):
            out = arm(.93,'scan')
        arm(1.10,'lift',retracted=True)
        return journal(out).get('survey_c',{})
    def place(x,i,s):
        stands(x,i,s)
        arm(1.00)
        arm(.94,'place')
        openjaw()
        pause(.45)
        return arm(1.10,'lift',retracted=True)
    def readings(val):
        if isinstance(val,(float,int)) and not isinstance(val,bool): return [float(val)]
        if isinstance(val,dict):
            return [x for v in val.values() for x in readings(v)]
        if isinstance(val,list):
            return [x for v in val for x in readings(v)]
        if isinstance(val,str):
            return [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?',val)]
        return []
    def new_value(old,new):
        for k,v in new.items():
            if k not in old or old[k]!=v:
                n=readings(v)
                if n: return n[0]
        return None
    openjaw()
    arm(1.27,'lift',retracted=True)
    kit_pick('thermometer')
    a=survey(-2.10,-1)
    b=survey(4.90,1)
    ta,tb=new_value({},a),new_value(a,b)
    if tb is None: 
        out=arm(.93,'scan')
        b=journal(out).get('survey_c',b)
        tb=new_value(a,b)
        arm(1.10,'lift',retracted=True)
    if ta is None or tb is None:
        return {'blocked':'both room temperatures are needed', 'survey':b}
    x,s = (-2.10,-1) if ta<tb else (4.90,1)
    place(x,0,s)
    for i,name in enumerate(('emf','book'),1):
        kit_pick(name)
        place(x,i,s)
    nav(0.,-.28)
    def find(o, test):
        if isinstance(o,dict):
            for k,v in o.items():
                if test(str(k).lower()): return v
                got=find(v,test)
                if got is not None: return got
        return None
    emf=None
    writing=None
    def interpret(ev):
        nonlocal emf,writing
        e=find(ev,lambda k:'emf' in k)
        vals=readings(e)
        if vals: emf=max(vals)
        w=find(ev,lambda k:'writ' in k)
        if w not in (None,False,'',0,'false','none','pending','unobserved','no'):
            writing=True
    for _ in range(9):
        r=pause(6.)
        interpret(journal(r).get('evidence',{}))
        if emf is not None and writing: break
    if emf is None or not writing:
        return {'blocked':'equipment evidence incomplete', 'journal':journal(r)}
    ghost=('Shade' if emf>=5 else 'Revenant') if min(ta,tb)<0 else 'Myling'
    y=dict(Shade=-1.85, Myling=-1.43, Revenant=-1.01)[ghost]
    align(.84,y,1,d=.59 if stretch else .64)
    arm(1.02,'reach',shift=-.10)
    for dx in (.015,.035,.065,.085):
        r=arm(1.02,'press',shift=dx)
        j=journal(r)
        if (j.get('journal_selected') or j.get('selected')) == ghost: break
    else:
        return {'blocked':'journal button not confirmed','journal':j}
    arm(1.11,'lift',retracted=True)
    nav(0.,-4.14)
    return do('submit',ghost=ghost)

