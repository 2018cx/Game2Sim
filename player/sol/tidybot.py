from math import pi
import re

ROBOT = 'tidybot'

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
            e = max(0., min(.52, distance-.29+shift)) if not retracted else .04
            return do('mast',extension_m=e,z_m=z,mode=mode,camera='wrist')
        x = side*(distance+shift) if not retracted else side*.46
        return do('mast',x_m=max(-.8,min(.8,x)),y_m=offset,z_m=z,mode=mode,camera='wrist')
    def kit_pick(name):
        i = kit.index(name)
        align(-1.40,rack_y[i],-1)
        openjaw()
        arm(.94,shift=-.15)
        arm(.86,shift=-.22)
        arm(.835,shift=-.05)
        closejaw()
        arm(1.10,'lift',shift=-.05)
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
        arm(1.00,shift=-.05)
        arm(.835,'place',shift=-.05)
        pause(.6)
        openjaw()
        pause(.8)
        arm(.86,'reach',shift=-.24)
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
    # Interpret the three actual exposed instrument readings, not the earlier handheld survey.
    temperature = emf = None
    writing = False
    for _ in range(9):
        r=pause(6.)
        evidence=journal(r).get('evidence',{})
        temperature=evidence.get('thermometer')
        emf=evidence.get('emf')
        writing=evidence.get('book') is True
        if (isinstance(temperature,(int,float)) and isinstance(emf,(int,float))
                and writing):
            break
    else:
        return {'blocked':'equipment evidence incomplete', 'journal':journal(r)}
    if temperature < 0 and emf >= 5:
        ghost='Shade'
    elif temperature >= 0 and emf >= 5:
        ghost='Myling'
    elif temperature < 0 and emf < 5:
        ghost='Revenant'
    else:
        return {'blocked':'unrecognized evidence combination', 'journal':journal(r)}
    y=dict(Shade=-1.85, Myling=-1.43, Revenant=-1.01)[ghost]
    align(.84,y,1,d=.59 if stretch else .64)
    arm(1.02,'reach',shift=-.10)
    # Gradual contact, then small measured strokes; never continue after selection.
    button_idx={'Shade':0, 'Myling':1, 'Revenant':2}[ghost]
    reach=distance-.10
    increment=.006
    for _ in range(64):
        reach=min(distance+.015,reach+increment)
        r=arm(1.02,'press',shift=reach-distance)
        j=journal(r)
        travel=j.get('button_travel_m',[0.,0.,0.])[button_idx]
        if (j.get('journal_selected') or j.get('selected')) == ghost:
            break
        if travel >= .0175 or reach >= distance+.015:
            arm(1.02,'reach',shift=-.10)
            return {'blocked':'safe journal stroke not confirmed','journal':j}
        if travel >= .010:
            increment=.0005
        elif travel >= .004:
            increment=.001
        else:
            increment=.003
    else:
        arm(1.02,'reach',shift=-.10)
        return {'blocked':'journal button not confirmed','journal':j}
    # Disengage in the contact normal before lifting the hand.
    arm(1.02,'reach',shift=-.10)
    arm(1.11,'lift',retracted=True)
    r=nav(0.,-4.14)
    if not journal(r).get('returned_to_truck'):
        r=nav(0.,-4.50)
    if not journal(r).get('returned_to_truck'):
        return {'blocked':'truck return not confirmed', 'journal':journal(r)}
    return do('submit',ghost=ghost)

