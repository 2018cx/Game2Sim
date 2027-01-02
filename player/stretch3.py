def play(call):
    robot='stretch3'
    def c(tool,**kw):
        kw.setdefault('camera','wrist')
        return call({'tool':tool,'args':kw})
    o=c('observe',camera='wrist')
    kit=o['kit_manifest']
    def drive(x,y,side=1):
        kw=dict(x_m=x,y_m=y)
        if robot!='tidybot':
            kw['yaw_rad']=(0 if side>0 else 3.14159) if robot=='tiago' else (1.5708 if side>0 else -1.5708)
        return c('drive',**kw)
    def arm(s,dist,z,mode):
        kw=dict(z_m=z,mode=mode)
        if robot=='tidybot':
            kw.update(x_m=s*dist,y_m=0)
        else:
            kw['extension_m']=max(0,min(.52,dist-(.37 if robot=='tiago' else .30)))
        return c('mast',**kw)
    bx=.76
    dist=1.4-bx
    arm(1,.40,1.16,'lift')
    def get(item):
        y=[-4.85,-4.28,-3.71][kit.index(item)]
        drive(-bx,y,-1)
        arm(-1,.40,1.08,'lift')
        c('gripper',closed=False)
        # Approach laterally at device height rather than lowering onto it.
        arm(-1,.40,.93,'reach')
        arm(-1,.52,.93,'reach')
        arm(-1,.59,.93,'reach')
        arm(-1,dist,.93,'reach')
        c('gripper',closed=True)
        arm(-1,dist,1.12,'lift')
        arm(-1,.41,1.08,'lift')
        drive(0,-3.05)
        drive(0,-.48)
    def stand(s,y,mode):
        drive(s*bx,y,s)
        return arm(s,dist,.93,mode)
    def routeout():
        drive(0,-.46)
        drive(0,-3.08)
    def leave(s,y):
        drive(s*bx,y,s)
        arm(s,dist,1.05,'place')
        arm(s,dist,.90,'place')
        c('gripper',closed=False)
        arm(s,.40,1.06,'lift')
    get('thermometer')
    surveys={}
    for s in (-1,1):
        j=stand(s,.12,'scan')['journal']
        if not j['survey_c']:
            j=arm(s,dist,.99,'scan')['journal']
        surveys.update(j.get('survey_c',{}))
        arm(s,.42,1.07,'lift')
        drive(0,-.42)
    def roomtemp(side):
        for k,v in surveys.items():
            label=str(k).lower().replace('room','').strip(' _-')
            if label==('a' if side==-1 else 'b') or label==('west' if side==-1 else 'east'):
                return float(v)
        return 100
    s=min((-1,1),key=roomtemp)
    leave(s,.12)
    for item,y in [('emf',.70),('book',1.28)]:
        routeout()
        get(item)
        leave(s,y)
    drive(0,-1.43)
    e={}
    for _ in range(8):
        j=c('wait',seconds=3)['journal']
        e=j['evidence']
        if len(e)>=3: break
    def flatten(d):
        out={}
        for k,v in d.items():
            if isinstance(v,dict): out.update(flatten(v))
            else: out[str(k).lower()]=v
        return out
    vals=flatten(e)
    cold=roomtemp(s)<0
    high=True
    for k,v in vals.items():
        if 'freez' in k: cold=bool(v) and str(v).lower() not in ('false','no','non-freezing')
        if 'temp' in k and isinstance(v,(float,int)): cold=v<0
        if 'emf' in k:
            high=v if isinstance(v,bool) else ('5' in str(v) or str(v).lower()=='true')
    g=('Shade' if high else 'Revenant') if cold else 'Myling'
    y={'Shade':-1.85,'Myling':-1.43,'Revenant':-1.01}[g]
    drive(bx,y,1)
    for x in (1.29,1.345,1.38,1.41):
        j=arm(1,x-bx,1.02,'press')['journal']
        if j.get('selected',j.get('journal_selected'))==g: break
    arm(1,.40,1.08,'lift')
    drive(0,-2.20)
    drive(0,-4.16)
    return c('submit',ghost=g)
