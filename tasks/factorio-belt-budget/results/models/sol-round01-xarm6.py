CLEAR = 0.235
PICK = 0.003
DROP = 0.033
HANDLE = -0.002
PRESS = 0.025
def dist(a,b):
    return (a[0]-b[0])**2 + (a[1]-b[1])**2
def move(api,p,z=None):
    api.move(p[0],p[1],p[2] if z is None else z)
def mechanism(api,name,flag):
    if api.observe().get(flag):
        return True
    for dz in (HANDLE, 0.0, -0.012, 0.010):
        m = api.geometry()["mechanisms"][name]
        h=m["handle_xyz_m"]; d=m["travel_axis_world"]
        remaining=m["joint_range_m"][1]-m["joint_travel_m"]
        z=max(0.038,h[2]+dz)
        move(api,h,CLEAR)
        move(api,h,z)
        api.grasp()
        for f in (0.42,0.79,1.0):
            api.move(h[0]+d[0]*remaining*f,h[1]+d[1]*remaining*f,z)
            if api.observe().get(flag):
                break
        api.release()
        g=api.geometry()
        move(api,g["tcp_xyz_m"],CLEAR)
        if api.observe().get(flag):
            return True
    return False
def select(api,r):
    for j in range(10):
        label=str(api.observe().get("selected_recipe")).lower()
        if r in label:
            return True
        p=api.geometry()["mechanisms"]["selector"]["center_xyz_m"]
        move(api,p,0.15)
        api.grasp()
        move(api,p,max(0.035,p[2]-PRESS-(0.008 if j>=5 else 0)))
        move(api,p,0.13)
        api.release()
    return r in str(api.observe().get("selected_recipe")).lower()
def near(g,keys,wanted=None):
    chosen=None; best=0.043**2
    c=g["conveyor"]
    for k in keys:
        p=g["pads_xyz_m"][k]
        for a in g["items"]:
            if wanted is not None and a["kind"] not in wanted:
                continue
            if k=="belt_out1" and c["running"] and a["id"] not in c["arrived_visible_ids"]:
                continue
            dd=dist(a["center_xyz_m"],p)
            if dd<best:
                best=dd; chosen=a
    return chosen
def locate(api,keys,wanted=None,w=28):
    for i in range(w//2+1):
        a=near(api.geometry(),keys,wanted)
        if a is not None:
            return a
        if i<w//2:
            api.wait(2)
    return None
def transfer(api,keys,dest,wanted=None,w=28):
    item=locate(api,keys,wanted,w)
    if item is None:
        return False
    ident=item["id"]
    for dz in (PICK,PICK-0.009,PICK+0.009):
        g=api.geometry()
        item=None
        for a in g["items"]:
            if a["id"]==ident:
                item=a
        if item is None:
            return True
        p=item["center_xyz_m"]; q=g["pads_xyz_m"][dest]
        move(api,p,CLEAR)
        move(api,p,max(0.037,p[2]+dz))
        api.grasp()
        move(api,p,CLEAR)
        a0=None
        for a in api.geometry()["items"]:
            if a["id"]==ident:
                a0=a
        if a0 is not None and a0["center_xyz_m"][2]<0.12:
            api.release()
            continue
        move(api,q,CLEAR)
        move(api,q,q[2]+DROP)
        api.release()
        move(api,q,CLEAR)
        api.wait(0.3)
        for a in api.geometry()["items"]:
            if a["id"]==ident and (dist(a["center_xyz_m"],q)>0.035**2 or dest not in ("ore2",)):
                break
        else:
            return True
        api.wait(0.6)
    return not any(a["id"]==ident for a in api.geometry()["items"])
def plate(api,raw,dest):
    if not transfer(api,[raw],"ore",w=2):
        return False
    return transfer(api,["plate_out"],dest,w=22)
def product(api,dest,w=12):
    return transfer(api,["belt_out0","belt_out1"],dest,w=w)
def play(api):
    if not mechanism(api,"hatch","furnace_access_open"):
        return api.observe()
    if not mechanism(api,"drawer","output_drawer_open"):
        return api.observe()
    if not transfer(api,["coal"],"fuel",w=2):
        return api.observe()
    for j in range(4):
        if not plate(api,"ore0","ship0"):
            return api.observe()
    for j in range(3):
        for i in range(2):
            if not plate(api,"ore0","gear_in"):
                return api.observe()
        if not transfer(api,["gear_out"],"ship1",w=6):
            return api.observe()
    if not select(api,"science"):
        return api.observe()
    if not plate(api,"ore1","belt_plate"):
        return api.observe()
    for i in range(2):
        if not plate(api,"ore0","gear_in"):
            return api.observe()
    if not transfer(api,["gear_out"],"belt_gear",w=6) or not product(api,"ship3",30):
        return api.observe()
    if not select(api,"belt") or not plate(api,"ore0","belt_plate"):
        return api.observe()
    for i in range(2):
        if not plate(api,"ore0","gear_in"):
            return api.observe()
    if not transfer(api,["gear_out"],"belt_gear",w=6):
        return api.observe()
    for j in range(2):
        if not product(api,"ore5"):
            return api.observe()
    # Queue up circuit iron, then manufacture cable in two-unit batches.
    if not select(api,"circuit"):
        return api.observe()
    for j in range(3):
        if not plate(api,"ore0","belt_plate"):
            return api.observe()
    for j in range(5):
        if not select(api,"cable") or not plate(api,"ore1","belt_plate"):
            return api.observe()
        if not locate(api,["belt_out0","belt_out1"],w=8):
            return api.observe()
        if not select(api,"circuit"):
            return api.observe()
        for i in range(2):
            if i==1 and j==4:
                continue
            if not transfer(api,["belt_out0","belt_out1"],"belt_gear",["cable","copper_cable"],w=10):
                return api.observe()
            if (2*j+i+1)%3==0:
                if not transfer(api,["belt_out0","belt_out1"],"ship2",["circuit","electronic_circuit"],w=12):
                    # Last batch can leave a cable physically blocking a fixture.
                    if j!=4 or not transfer(api,["belt_out0","belt_out1"],"ore2",["cable","copper_cable"],w=4) or not transfer(api,["belt_out0","belt_out1"],"ship2",["circuit","electronic_circuit"],w=8):
                        return api.observe()
    return api.observe()

