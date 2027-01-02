"""Original domestic scene with physical equipment and a bounded mobile base."""
import random,math
TOP=.730
DOCK=.830
HALF=.047
STAGING_Y=(-4.85,-4.28,-3.71)
ROOM_Y=(5.06,5.64,6.22)
ROOM_X={"A":-2.10,"B":4.90}
COLORS=((.22,.56,.70),(.25,.55,.30),(.71,.58,.39))
JOURNAL_X=.84
JOURNAL_Y=(-1.85,-1.43,-1.01)
JOURNAL_Z=1.02
JOURNAL_TRAVEL=.018
JOURNAL_THRESHOLD=.007
def build_layout(seed):
    r=random.Random(seed);order=list(range(3));r.shuffle(order)
    return {"base":(r.uniform(-.10,.10),-4.15+r.uniform(-.10,.10)),
     "manifest":tuple(order),"receiving":{sku:(-1.40+r.uniform(-.005,.005),STAGING_Y[k]+r.uniform(-.006,.006)) for k,sku in enumerate(order)},
     "rooms":{name:{i:(x,y) for i,y in enumerate(ROOM_Y)} for name,x in ROOM_X.items()}}
def describe(seed):
    layout=build_layout(seed);reasons=[];vals=list(layout["receiving"].values())
    if min(math.dist(a,b) for i,a in enumerate(vals) for b in vals[i+1:])<.22:reasons.append("overlap")
    return {"objects":3,"way_m":round(sum(abs(y+1) for x,y in vals),3),"problems":reasons,"layout":layout}
def numbers(seq):return " ".join(f"{float(n):.8g}" for n in seq)
def box(name,pos,size,color,extra=""):return f'<geom name="{name}" type="box" pos="{numbers(pos)}" size="{numbers(size)}" rgba="{numbers(color)}" {extra}/>'
def apparatus_world(seed):
    from env.graphics import scene_assets
    layout=build_layout(seed);body=[];visual='contype="0" conaffinity="0" group="2"'
    def soft(name,pos,size,color,kind,mat):
        # Articulated physical discretization. Native joint springs oppose
        # deformation, native geometry is both the contact and visible shape.
        # Soft cell/strip collision bit excludes adjacent cloth cells only;
        # robot, rigid furniture and floor still collide with the soft bodies.
        collision='contype="2" conaffinity="1" friction=".7 .01 .001"'
        material=f' material="{mat}"' if mat else ""
        if kind=="curtain":
            strips=3;segments=3
            width=2*size[1]/strips;length=2*size[2]/segments
            for i in range(strips):
                y=pos[1]+(i-(strips-1)/2)*width
                tip=pos[2]+size[2]
                for j in range(segments):
                    key=f"{name}_{i}_{j}"
                    local=(pos[0],y,tip) if j==0 else (0,0,-length)
                    body.append(f'<body name="{key}" pos="{numbers(local)}">')
                    body.append(f'<joint name="{key}_flex" type="hinge" axis="0 1 0" limited="true" range="-.50 .50" stiffness=".25" damping=".06" armature=".0005"/>')
                    body.append(box(key,(0,0,-length/2),(.012,width/2-.002,length/2),color,collision+' mass=".020"'+material))
                body.append('</body>'*segments)
        elif kind=="backrest":
            # A backed nine-cell foam panel. The visible front face is also
            # the contacting face. Positive spring travel compresses away
            # from the seat into the documented gap ahead of the frame.
            n=3; ystep=2*size[1]/n; zstep=2*size[2]/n
            sign=1 if pos[0]>0 else -1
            for i in range(n):
                for j in range(n):
                    key=f"{name}_{i}_{j}"
                    o=(pos[0],pos[1]+(i-1)*ystep,pos[2]+(j-1)*zstep)
                    body.append(f'<body name="{key}" pos="{numbers(o)}">')
                    body.append(f'<joint name="{key}_flex" type="slide" axis="{sign} 0 0" limited="true" range="-.002 .019" stiffness="120" damping="2.8" armature=".0008"/>')
                    body.append(box(key,(0,0,0),(size[0],ystep/2-.001,zstep/2-.001),color,collision+' mass=".055"'+material))
                    body.append('</body>')
        else:
            n=3; softness=kind=="cushion"
            xstep=2*size[0]/n;ystep=2*size[1]/n
            spring=110. if softness else 420.
            travel=.038 if softness else .004
            mass=.090 if softness else .055
            for i in range(n):
                for j in range(n):
                    key=f"{name}_{i}_{j}"
                    o=(pos[0]+(i-1)*xstep,pos[1]+(j-1)*ystep,pos[2])
                    body.append(f'<body name="{key}" pos="{numbers(o)}">')
                    body.append(f'<joint name="{key}_flex" type="slide" axis="0 0 1" limited="true" range="-{travel} .006" stiffness="{spring}" damping="5" armature=".001"/>')
                    body.append(box(key,(0,0,0),(xstep/2-.001,ystep/2-.001,size[2]),color,collision+f' mass="{mass}"'+material))
                    body.append('</body>')
    def decor(name,pos,size,color,mat=None):
        if name.startswith(("curtain_","rug_","sofa_pad_")) or name=="entry_rug":
            kind="curtain" if name.startswith("curtain_") else "cushion" if name.startswith("sofa_pad_") else "rug"
            # Set the cushioned surface above the lower solid plinth.
            if kind=="cushion":pos=(pos[0],pos[1],pos[2]+.096)
            if kind=="rug":pos=(pos[0],pos[1],pos[2]+.003)
            soft(name,pos,size,color,kind,mat)
            return
        # Wood grain, border labels, and flat panel details follow their
        # substrate; actual protruding architectural geometry is tactile.
        fixed=name.startswith(("sofa_base_","sofa_back_","room_wall_half_","door_post_","door_lintel_","window_border_","window_pane_","mullion_","window_rail_","skirting_","room_sign_","kit_sign"))
        body.append(box(name,pos,size,color,("" if fixed else visual)+(f' material="{mat}"' if mat else "")))
    body.append('<geom name="floor" type="plane" size="4 6 .1" material="wood"/>')
    body.append(box("north_wall",(0,2.57,1.05),(2.28,.045,1.05),(.63,.62,.53,1),'material="plasterA"'))
    for side in (-1,1):
        body.append(box(f"south_wall_{side}",(side*1.60,-2.67,1.05),(.68,.045,1.05),(.61,.58,.50,1),'material="plasterB"'))
        body.append(box(f"truck_wall_{side}",(side*1.82,-4.33,1.00),(.045,1.04,1.0),(.30,.36,.38,1),'material="staging"'))
    body.append(box("south_lintel",(0,-2.67,1.95),(.92,.045,.15),(.61,.58,.50,1),'material="plasterB"'))
    body.append(box("truck_rear",(0,-5.43,1.0),(1.82,.045,1.0),(.3,.36,.38,1),'material="staging"'))
    body.append(box("truck_roof",(0,-4.33,2.05),(1.85,1.09,.045),(.36,.39,.42,1),'material="staging"'))
    body.append('<light name="truck_light" pos="0 -4.63 1.9" dir="0 0 -1" diffuse=".60 .68 .72" directional="false" castshadow="false"/>')
    for x in (-2.30,2.30):
        body.append(box(f"outer_{x}",(x,0,1.05),(.045,2.65,1.05),(.65,.63,.55,1),'material="plasterA"'))
        decor(f"skirting_{x}",(x*.982,0,.085),(.019,2.57,.075),(.35,.24,.16,1),"skirtWood")
        decor(f"window_border_{x}",(x*.974,.65,1.39),(.035,.64,.48),(.40,.28,.18,1),"skirtWood")
        decor(f"window_pane_{x}",(x*.960,.65,1.39),(.018,.54,.38),(1,1,1,1),"garden")
        decor(f"mullion_{x}",(x*.950,.65,1.39),(.019,.025,.38),(.75,.69,.58,1))
        decor(f"window_rail_{x}",(x*.950,.65,1.39),(.019,.54,.020),(.75,.69,.58,1))
        for j,dy in enumerate((-.57,.57)):decor(f"curtain_{x}_{j}",(x*.938,.65+dy,1.39),(.055,.12,.52),(.33,.35,.29,1))
    for room,x in ROOM_X.items():
        side=1 if x>0 else -1
        decor(f"room_wall_half_{room}",(side*1.42,1.99,1.10),(.038,.40,1.10),(.60,.58,.52,1),"plasterB")
        decor(f"door_post_{room}",(side*1.42,-.22,1.01),(.04,.052,1.01),(.38,.27,.18,1),"skirtWood")
        decor(f"door_lintel_{room}",(side*1.42,.77,1.96),(.04,1.,.05),(.38,.27,.18,1),"skirtWood")
        for i,y in enumerate(ROOM_Y):
            body.append(box(f"furniture_top_{room}_{i}",(x,y,TOP-.035),(.205,.23,.035),(.44,.30,.20,1),'material="counterWood"'))
            body.append(box(f"table_top_{room}_{i}",(x,y,DOCK-.05),(.055,.039,.05),(.37,.41,.40,1)))
            body.append(box(f"table_leg_{room}_{i}",(x,y,.32),(.155,.18,.32),(.39,.28,.20,1),'material="cabinet"'))
            decor(f"panel_grain_{room}_{i}",(x-side*.156,y,.48),(.001,.15,.055),(.52,.37,.25,1),"cabinet")
            # Readable drawer joinery and shelf edge, within original furniture footprint.
            for k,h in enumerate((.19,.33)):
                decor(f"panel_{room}_{i}_{k}",(x-side*.155,y,h),(.001,.147,.051),(1,1,1,1),"cabinet")

            decor(f"table_edge_{room}_{i}",(x-side*.205,y,TOP-.042),(.001,.227,.026),(1,1,1,1),"skirtWood")
        decor(f"rug_{room}",(side*1.65,.76,.005),(.37,1,.005),(.43,.31,.27,1) if room=="B" else (.31,.38,.34,1),"carpetB" if room=="B" else "carpetA")
        decor(f"sofa_base_{room}",(side*1.91,1.78,.24),(.24,.42,.24),(.45,.39,.28,1),"skirtWood")
        decor(f"sofa_back_{room}_frame",(side*2.17,1.78,.58),(.04,.42,.33),(.45,.39,.28,1),"skirtWood")
        soft(f"sofa_back_{room}_panel",(side*2.089,1.78,.793),(.019,.369,.117),(.58,.51,.39,1),"backrest","upholstery")
        decor(f"sofa_pad_{room}",(side*1.86,1.78,.50),(.242,.36,.065),(.62,.56,.43,1),"cushion")
        decor(f"room_sign_{room}",(side*2.18,.65,1.95),(.025,.31,.16),(1,1,1,1),"room"+room)
        # Grounded floor lamps: physical fixtures with no decorative/solid mismatch.
        # The base cylinder touches z=0; the stem meets the base and shade.
        lx=side*1.88
        body.append(f'<geom name="lamp_base_{room}" type="cylinder" pos="{lx} -.22 .024" size=".123 .024" rgba=".26 .21 .16 1"/>')
        body.append(f'<geom name="lamp_stem_{room}" type="cylinder" pos="{lx} -.22 .454" size=".015 .423" rgba=".37 .29 .21 1"/>')
        body.append(f'<geom name="lamp_shade_{room}" type="cylinder" pos="{lx} -.22 .988" size=".116 .112" rgba=".82 .70 .44 1" material="linen"/>')
        body.append(f'<geom name="lamp_shade_bottom_rim_{room}" type="cylinder" pos="{lx} -.22 .878" size=".115 .005" rgba=".55 .46 .32 1" {visual} mass="0"/>')
        body.append(f'<geom name="lamp_socket_{room}" type="cylinder" pos="{lx} -.22 .871" size=".031 .012" rgba=".38 .32 .23 1" {visual} mass="0"/>')
        body.append(f'<light name="lamp_light_{room}" pos="{lx} -.22 .865" dir="{-.16*side} 0 -1" attenuation="1 .24 .60" cutoff="70" exponent="3" diffuse=".64 .44 .27" specular=".18 .13 .10" castshadow="false"/>')
        # Daylight originates on the room side of the actual modelled windows.
        body.append(f'<light name="window_light_{room}" pos="{side*2.145} .65 1.62" dir="{-side} -.05 -.42" attenuation="1 .12 .10" cutoff="75" exponent="2" diffuse=".62 .65 .71" specular=".18 .19 .21" castshadow="{"true" if room=="A" else "false"}"/>')
    decor("entry_rug",(1.48,-2.15,.006),(.46,.35,.006),(.35,.32,.27,1))
    decor("kit_sign",(-1.76,-4.28,1.40),(.02,.48,.20),(1,1,1,1),"station")
    for i,y in enumerate(STAGING_Y):
        body.append(box(f"kit_furniture_{i}",(-1.4,y,TOP-.035),(.2,.23,.035),(.29,.31,.30,1),'material="staging"'))
        body.append(box(f"kit_top_{i}",(-1.4,y,DOCK-.05),(.055,.039,.05),(.37,.41,.40,1)))
        body.append(box(f"kit_legs_{i}",(-1.4,y,.32),(.16,.18,.32),(.29,.31,.30,1),'material="staging"'))
        decor(f"kit_brass_{i}",(-1.2,y,.55),(.008,.11,.022),(.70,.56,.29,1))
    # Original physical journal selector on the previously empty east
    # entry side, outside the through-hall and all six room fixtures.
    body.append(box("journal_cabinet",(1.47,-1.43,.45),(.23,.66,.45),(.44,.30,.20,1),'material="cabinet"'))
    decor("journal_cabinet_panel",(1.235,-1.43,.47),(.008,.59,.35),(1,1,1,1),"skirtWood")
    body.append(box("journal_backplate",(1.42,-1.43,1.02),(.030,.65,.135),(.31,.29,.25,1),'material="staging"'))
    decor("journal_heading",(1.387,-1.43,1.14),(.002,.58,.025),(1,1,1,1),"journalPanel")
    for i,(y,mat) in enumerate(zip(JOURNAL_Y,("journalShade","journalMyling","journalRevenant"))):
        # Mechanical travel stop: the initial button rear is x=1.350,
        # so this front face x=1.368 arrests 18 mm of positive displacement.
        body.append(box(f"journal_button_backstop_{i}",(1.378,y,JOURNAL_Z),(.010,.080,.047),(.30,.29,.25,1),'material="staging"'))
        body.append(f'<body name="journal_button_body_{i}" pos="{numbers((JOURNAL_X+.49,y,JOURNAL_Z))}">')
        body.append(f'<joint name="journal_button_slide_{i}" type="slide" axis="1 0 0" limited="true" range="0 {JOURNAL_TRAVEL}" solreflimit=".008 1" solimplimit=".99 .999 .001" stiffness="90" damping="1.2" springref="0" armature=".0002"/>')
        body.append(box(f"journal_button_{i}",(0,0,0),(.020,.080,.047),(1,1,1,1),f'mass=".06" friction=".65 .004 .001" material="{mat}"'))
        body.append(box(f"journal_button_stem_{i}",(.037,0,0),(.019,.020,.020),(.35,.33,.29,1),visual+' mass="0"'))
        body.append('</body>')
    for i,(x,y) in layout["receiving"].items():
        mat=("thermo","emf","book")[i]
        body.append(f'<body name="device_{i}" pos="{numbers((x,y,DOCK+HALF+.006))}"><freejoint name="free_{i}"/>')
        body.append(box(f"instrument_{i}",(0,0,0),(HALF,.032,HALF),(1,1,1,1),f'mass="0.095" friction="1.1 .006 .001" material="{mat}"'))
        body.append(box(f"device_tag_{i}",(0,0,HALF+.001),(.035,.030,.001),(*COLORS[i],1),visual))
        # Zero-mass identity cues on the real proxy casing, away from the
        # opposing side-contact surfaces. No new collision or grasp pad.
        vd=visual+' mass="0"'
        if i==0:
            for j in (-1,0,1):
                body.append(box(f"thermo_button_{j}",(.039,j*.012,HALF+.001),(.005,.004,.001),(.18,.22,.23,1),vd))
        elif i==1:
            for j in range(5):
                body.append(box(f"emf_lens_{j}",(-.038,-.022+j*.011,HALF+.001),(.005,.004,.001),(.19,.24,.21,1),vd))
        else:
            body.append(box("book_spine",(0,0,HALF+.001),(.003,.030,.001),(.28,.17,.10,1),vd))
            for j in range(4):
                body.append(box(f"book_page_edge_{j}",(-.02+j*.013,.0318,HALF-.001),(.005,.0002,.001),(.84,.78,.63,1),vd))
        body.append('</body>')
    bx,by=layout["base"]
    body.append(f'''<body name="base" pos="0 0 0">
        <joint name="base_x" type="slide" axis="1 0 0" damping="90" range="-1.02 1.02" limited="true"/>
        <joint name="base_y" type="slide" axis="0 1 0" damping="90" range="-2.34 2" limited="true"/>
        <geom name="chassis" type="box" pos="0 0 .155" size=".27 .25 .055" rgba=".24 .34 .42 1" mass="10"/>
        <geom name="mast" type="box" pos="0 .12 .58" size=".06 .055 .38" rgba=".34 .45 .52 1" mass="1.8" contype="0" conaffinity="0"/>
        <camera name="N" pos="0 -.03 1.48" xyaxes="1 0 0 0 .52 .854" fovy="65"/>
        <camera name="S" pos="0 -.13 1.48" xyaxes="-1 0 0 0 -.52 .854" fovy="65"/>
        <camera name="E" pos=".115 -.075 1.48" xyaxes="0 -1 0 .52 0 .854" fovy="65"/>
        <camera name="W" pos="-.115 -.075 1.48" xyaxes="0 1 0 -.52 0 .854" fovy="65"/>
        <camera name="DOWN" pos="0 0 1.55" xyaxes="1 0 0 0 1 0" fovy="86"/>
        <body name="armx"><joint name="arm_x" type="slide" axis="1 0 0" damping="12" range="-.81 .81" limited="true"/>
         <inertial pos="0 0 .96" mass=".65" diaginertia=".012 .012 .012"/>
         <body name="army"><joint name="arm_y" type="slide" axis="0 1 0" damping="12" range="-.64 .64" limited="true"/>
          <inertial pos="0 0 .96" mass=".65" diaginertia=".012 .012 .012"/>
          <body name="palm">
           <joint name="lift" type="slide" axis="0 0 1" damping="16" range=".75 1.31" limited="true"/>
           <geom name="grip_beam" type="box" pos="0 0 .103" size=".107 .04 .021" rgba=".23 .39 .43 1" mass=".40"/>
           <geom name="visual_link" type="box" pos="0 0 .168" size=".024 .027 .049" rgba=".30 .46 .52 1" mass=".14" contype="0" conaffinity="0"/>
           <camera name="wrist" pos="0 -.145 .17" xyaxes="1 0 0 0 .74 .67" fovy="69"/>
           <body name="left" pos="-.114 0 0">
            <joint name="finger_l" type="slide" axis="1 0 0" damping="3.8" range="0 .080" limited="true"/>
            <geom name="finger_left" type="box" pos="0 0 0" size=".013 .038 .049" friction="2.2 .012 .001" rgba=".20 .23 .24 1" mass=".08"/>
           </body>
           <body name="right" pos=".114 0 0">
            <joint name="finger_r" type="slide" axis="-1 0 0" damping="3.8" range="0 .080" limited="true"/>
            <geom name="finger_right" type="box" pos="0 0 0" size=".013 .038 .049" friction="2.2 .012 .001" rgba=".20 .23 .24 1" mass=".08"/>
           </body>
          </body>
         </body>
        </body>
    </body>''')
    for j,(x,y) in enumerate([(-.24,-.20),(-.24,.20),(.24,-.20),(.24,.20)]):
        wheel=box(f"wheel_visual_{j}",(x,y,.077),(.057,.058,.077),(.11,.14,.16,1),visual)
        body[-1]=body[-1].replace('<geom name="mast"',wheel+'<geom name="mast"',1)
    acts=[]
    # Force limits are per linear actuator (newtons); the idealized base is not a traction model.
    for name,gain,rng,force in [("base_x",3200,(-1.02,1.02),280),("base_y",3200,(-2.34,2),280),
                                 ("arm_x",1200,(-.81,.81),60),("arm_y",1200,(-.64,.64),60),
                                 ("lift",2900,(.75,1.31),65),("finger_l",550,(0,.08),22),("finger_r",550,(0,.08),22)]:
        acts.append(f'<position name="{name}_cmd" joint="{name}" kp="{gain}" ctrlrange="{numbers(rng)}" '
                    f'forcelimited="true" forcerange="{-force} {force}"/>')
    content=''.join(body)
    return f"""<mujoco model="Two-room evidence audit"><compiler angle="radian"/>
    <option timestep=".004" integrator="implicitfast" gravity="0 0 -9.81"/>
    <visual><global offwidth="1280" offheight="720"/><quality shadowsize="2048" offsamples="4"/><headlight ambient=".24 .24 .24" diffuse=".34 .34 .34"/></visual>
    <asset>{scene_assets()[0]}</asset><default><geom condim="4" friction=".9 .01 .001" solimp=".92 .99 .001" solref=".015 1"/></default>
    <worldbody>
    <camera name="overview" pos="3.4 -4.5 5.4" xyaxes=".79 .61 0 -.41 .53 .74" fovy="52"/>{content}</worldbody>
    <actuator>{''.join(acts)}</actuator></mujoco>"""


def world(seed):
    """Merge retained task apparatus into the verified-layout native shell."""
    from xml.etree.ElementTree import fromstring, tostring
    from env.tanglewood_shell import xml as shell_xml
    root=fromstring(apparatus_world(seed));shell=fromstring(shell_xml())
    native=root.find('worldbody');asset=root.find('asset')
    names={x.get('name') for x in shell.find('asset')}
    for el in shell.find('asset'):
        if el.get('texture') in names:el.set('texture','tw_'+el.get('texture'))
        el.set('name','tw_'+el.get('name'));asset.append(el)
    saved=[];soft=[];view=[]
    for el in list(native):
        nm=el.get('name','')
        native.remove(el)
        if nm in ('base',):saved.append(el);continue
        if nm=='overview':
            el.set('pos','7.6 -7.1 9.6');view.append(el);continue
        if nm.startswith(('kit_','table_top_','table_leg_','furniture_top_','panel_','table_edge_','device_','journal_','truck_roof')):
            if nm.startswith('journal_'):
                x,y,z=map(float,el.get('pos','0 0 0').split());el.set('pos',numbers((x-.49,y,z)))
            saved.append(el)
        if nm.startswith(('sofa_base_A','sofa_back_A','sofa_pad_A','curtain_-2.3_0_','rug_A_')):
            x,y,z=map(float,el.get('pos','0 0 0').split())
            if nm.startswith(('sofa_','rug_A')):
                el.set('pos',numbers((x+2.1,y+6.6,z)))
            else:
                # Low-vis position uses a real spring-hinged strip in the final room.
                # Root-to-rod mounting: align the strip width along the rear
                # window and keep a closed route around the fixed pane.
                el.set('pos',numbers((.25-(y-.08),8.70,z+.106)))
                el.set('euler',numbers((0,0,-math.pi/2)))
            soft.append(el)
    for el in shell.find('worldbody'):
        name=el.get('name','')
        if name.startswith(('truck_rack_','potential_','north_exterior_patio_wall_')):
            continue
        for entry in el.iter('geom'):
            if entry.get('material') in names:entry.set('material','tw_'+entry.get('material'))
        native.append(el)
    # Keep actuator-critical dynamic joint ordering stable relative to the
    # kinematic robot integrated by the stock adapter.
    for el in (*view,*saved,*soft):native.append(el)
    return tostring(root,encoding='unicode')
