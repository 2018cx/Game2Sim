def play(api):
    high, offset = .240, -.002
    pads=api.geometry()['pads_xyz_m']
    def mv(p,z):
        api.move(p[0],p[1],z)
    def mechanism(name):
        for _ in range(3):
            g=api.geometry()['mechanisms'][name]
            p=g['handle_xyz_m']; a=g['travel_axis_world']; t=g['joint_range_m'][1]-g['joint_travel_m']
            if t<.014: break
            mv(p,high); api.release(); mv(p,p[2]); api.grasp()
            for f in (.34,.68,1):
                api.move(p[0]+a[0]*t*f,p[1]+a[1]*t*f,p[2])
            api.release(); q=api.geometry()['mechanisms'][name]['handle_xyz_m']; mv(q,high)
    def take(kind,dest):
        for attempt in range(5):
            g=api.geometry(); dst=pads[dest]
            src=None
            for it in g['items']:
                if it['kind']==kind:
                    p=it['center_xyz_m']
                    if (p[0]-dst[0])**2+(p[1]-dst[1])**2<.001: continue
                    c=g['conveyor']
                    if c['running'] and (p[0]-c['pickup_xy_m'][0])**2+(p[1]-c['pickup_xy_m'][1])**2<.03: continue
                    src=p; break
            if src is None: api.wait(4); continue
            api.release(); mv(src,high); mv(src,src[2]+offset); api.grasp(); mv(src,high)
            after=[i for i in api.geometry()['items'] if i['id']==it['id']]
            if after and after[0]['center_xyz_m'][2]<.13: continue
            mv(dst,high); mv(dst,dst[2]+.032); api.release(); mv(dst,high); api.wait(.3)
            return True
        return False
    def select(name):
        p=api.geometry()['mechanisms']['selector']['center_xyz_m']
        for _ in range(6):
            if api.observe()['selected_recipe']==name: return
            mv(p,high); api.grasp(); mv(p,p[2]-.02); mv(p,high); api.release()
    def metal(copper,dest):
        take('copper_ore' if copper else 'ore','ore')
        api.wait(16)
        return take('copper_plate' if copper else 'plate',dest)
    def gear(dest):
        metal(False,'gear_in'); metal(False,'gear_in'); api.wait(2.5); take('gear',dest)
    mechanism('hatch'); mechanism('drawer')
    take('coal','fuel')
    for _ in range(4): metal(False,'ship0')
    for _ in range(3): gear('ship1')
    take('coal','fuel')
    for n in range(3):
        select('cable')
        for _ in range(2 if n!=1 else 1):
            metal(True,'belt_plate'); api.wait(2.5)
            select('circuit')
            for j in range(2): take('cable','belt_gear')
            select('cable')
        select('circuit'); metal(False,'belt_plate'); api.wait(2.5); take('circuit','ship2')
    select('science'); metal(True,'belt_plate'); gear('belt_gear'); api.wait(25); take('science','ship3')
    select('belt'); metal(False,'belt_plate'); gear('belt_gear'); api.wait(2.5)
    for _ in range(2): take('belt','ore5')
    return api.observe()
