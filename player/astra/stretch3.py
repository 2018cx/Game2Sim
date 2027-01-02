def play(call):
    import math,re
    kind='stretch3'
    last={}
    def act(t,**kw):
        nonlocal last
        last=call({'tool':t,'args':kw})
        return last
    def journal():return last['journal']
    order=act('observe')['kit_manifest']
    sign=-1
    def drive(x,y,angle=None):
        args=dict(x_m=x,y_m=y)
        if angle is not None:args['yaw_rad']=angle
        act('drive',**args)
    def arm(ext,z,mode):
        if kind=='tidybot': act('mast',x_m=sign*ext,y_m=0,z_m=z,mode=mode)
        else:act('mast',extension_m=ext,z_m=z,mode=mode)
    reach={'tidybot':.64,'tiago':.28,'stretch3':.34}[kind]
    def station(x,y):
        nonlocal sign
        sign=1 if x>0 else -1
        gap={'tiago':.68,'stretch3':.62,'tidybot':.64}[kind]
        yaw=(math.pi if sign<0 else 0) if kind!='stretch3' else (-math.pi/2 if sign<0 else math.pi/2)
        drive(x-sign*gap,y,yaw)
    def lift():arm(.40 if kind=='tidybot' else .08,1.12,'lift')
    def pick(t):
        station(-1.4,[-4.85,-4.28,-3.71][order.index(t)])
        act('gripper',closed=False)
        arm(reach,1.06,'reach');arm(reach,.864,'reach');act('gripper',closed=True)
        arm(reach,1.10,'lift');lift()
    def wait(n):act('wait',seconds=n)
    def place(x,i):
        station(x,[5.06,5.64,6.22][i]);arm(reach,1.03,'reach')
        arm(reach,.864,'place');act('gripper',closed=False);wait(.5);lift()
    pick('thermometer')
    temps=[]
    for x in [-2.10,4.90]:
        station(x,5.06);arm(reach,.91,'scan');wait(2)
        s=journal().get('survey_c',{});temps=list(s.values());lift()
    if len(temps)<2:return
    x=-2.1 if float(temps[0])<float(temps[1]) else 4.90
    place(x,0)
    for i,t in [(1,'emf'),(2,'book')]:
        pick(t);place(x,i)
    drive(0,-1.4)
    for _ in range(10):
        wait(4);e=journal().get('evidence',{})
        if len(e)>=3:break
    if not e:return
    emf=next((str(v) for k,v in e.items() if 'emf' in k.lower()),'')
    temperature=next((v for k,v in e.items() if 'temp' in k.lower() or 'freez' in k.lower()),None)
    if not emf or temperature is None:return
    def cold(v):
        if isinstance(v,bool):return v
        m=re.search(r'-?[0-9]+(?:[.][0-9]+)?',str(v))
        if m:return float(m.group())<0
        return 'freez' in str(v).lower() and 'non' not in str(v).lower()
    ghost=('Shade' if cold(temperature) else 'Myling') if '5' in emf else 'Revenant'
    station(.84,{'Shade':-1.85,'Myling':-1.43,'Revenant':-1.01}[ghost])
    for delta in [-.10,-.04,0,.04,.10]:
        arm(min(.8 if kind=='tidybot' else .52,reach+delta),1.02,'press')
        if ghost in [journal().get('selected'),journal().get('journal_selected')]:break
    lift();drive(0,-4.2);return act('submit',ghost=ghost)
