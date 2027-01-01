"""Seeded layout and original MuJoCo geometry; no external models or textures."""
import random

COLORS = ((.91,.24,.24),(.93,.56,.17),(.85,.78,.22),(.25,.72,.37),(.31,.60,.91),(.68,.34,.83))
COLOR_NAMES = ("red","orange","yellow","green","blue","purple")
YROWS = (-1.66,-1.08,-.50,.08,.66,1.24)
RX, SX = -1.40, 1.40
TOP = .730
HALF = .055
SCAN = (.18, 2.11, .90)
PACKS = {0:(-.38, 2.24),5:(.70, 2.24)}


def build_layout(seed):
    rng=random.Random(seed)
    order=list(range(6))
    rng.shuffle(order)
    receiving={sku:(RX+rng.uniform(-.012,.012),YROWS[slot]+rng.uniform(-.028,.028)) for slot,sku in enumerate(order)}
    slots={sku:(SX,YROWS[sku]) for sku in range(6)}
    return {"receiving":receiving,"manifest":tuple(order),"slots":slots,"base":(rng.uniform(-.16,.16),rng.uniform(-.45,-.30))}


def describe(seed):
    layout=build_layout(seed)
    return {"objects":6,"way_m":round(6*abs(SX-RX)+6*abs(SX-RX)*.5,3),"problems":[],
            "layout":layout}


def numbers(seq):
    return " ".join(f"{float(n):.8g}" for n in seq)


def box(name, pos, size, color, extra=""):
    return f'<geom name="{name}" type="box" pos="{numbers(pos)}" size="{numbers(size)}" rgba="{numbers(color)}" {extra}/>'


def world(seed):
    layout=build_layout(seed)
    body=[]
    visual='contype="0" conaffinity="0" group="2"'
    body.append('<geom name="floor" type="plane" size="4 5 .1" material="tiles"/>')
    body.append(box("north_wall",(0,2.95,.82),(2.13,.04,.82),(.76,.81,.84,1)))
    for side in (-1,1):
        body.append(box(f"side_{side}",(2.15*side,.25,.80),(.04,2.75,.8),(.82,.86,.88,1)))
        for y in (-1.9, 0, 1.6):
            body.append(box(f"trim_{side}_{y}",(2.10*side,y,.33),(.014,.20,.33),(.22,.37,.42,1),visual))
    for kind,x in [("receiving",RX),("shelf",SX)]:
        for i,y in enumerate(YROWS):
            body.append(box(f"{kind}_top_{i}",(x,y,TOP-.038),(.20,.23,.038),(.29,.36,.38,1)))
            body.append(box(f"{kind}_pedestal_{i}",(x,y,.30),(.16,.193,.30),(.47,.51,.49,1)))
            rgb=COLORS[i] if kind=="shelf" else (.45,.50,.51)
            body.append(box(f"{kind}_label_{i}",(x+(.19 if x<0 else -.19),y,TOP+.003),
                            (.034,.132,.003),(*rgb,1),visual))
            if kind=="shelf":
                body.append(box(f"shelf_border_{i}",(x+.20,y,TOP+.125),(.02,.23,.125),(*rgb,1)))
                for strip in range(i+1):
                    body.append(box(f"shelf_mark_{i}_{strip}",(x-.10,y+(strip-(i/2))*.037,TOP+.005),
                                    (.026,.009,.002),(.10,.13,.14,1),visual))
    for n,(px,py) in PACKS.items():
        body.append(box(f"pack_table_{n}",(px,py,TOP-.038),(.19,.22,.038),(.29,.35,.38,1)))
        body.append(box(f"pack_post_{n}",(px,py,.30),(.15,.18,.30),(.46,.50,.48,1)))
        body.append(box(f"pack_label_{n}",(px,py-.12,TOP+.004),(.14,.035,.004),(*COLORS[n],1),visual))
    body.append(box("scanner_pedestal",(SCAN[0],2.45,.36),(.107,.12,.36),(.28,.40,.45,1)))
    body.append(box("scanner_panel",(SCAN[0],2.37,.783),(.117,.041,.067),(.36,.92,.68,1)))
    body.append(box("scanner_beam",(SCAN[0],SCAN[1],SCAN[2]-.094),(.12,.11,.003),(.23,.90,.61,.60),visual))
    for i,(x,y) in layout["receiving"].items():
        body.append(f'<body name="sku_{i}" pos="{numbers((x,y,TOP+HALF+.012))}"><freejoint name="free_{i}"/>')
        body.append(box(f"carton_{i}",(0,0,0),(HALF,.045,HALF),(*COLORS[i],1),
                        'mass="0.095" friction="1.1 .006 .001"'))
        for strip in range(i+1):
            body.append(box(f"sku_mark_{i}_{strip}",((strip-i/2)*.013,0,HALF+.001),
                            (.004,.031,.001),(.98,.96,.89,1),visual))
        body.append(box(f"sku_band_{i}",(0,-.046,.005),(.040,.001,.019),(.92,.92,.83,1),visual))
        body.append('</body>')
    bx,by=layout["base"]
    body.append(f'''<body name="base" pos="0 0 0">
        <joint name="base_x" type="slide" axis="1 0 0" damping="90" range="-1.02 1.02" limited="true"/>
        <joint name="base_y" type="slide" axis="0 1 0" damping="90" range="-2.34 2" limited="true"/>
        <geom name="chassis" type="box" pos="0 0 .155" size=".27 .25 .055" rgba=".24 .34 .42 1" mass="10"/>
        <geom name="mast" type="box" pos="0 .12 .58" size=".06 .055 .38" rgba=".34 .45 .52 1" mass="1.8" contype="0" conaffinity="0"/>
        <camera name="N" pos="0 -.10 1.32" xyaxes="1 0 0 0 .43 .90" fovy="65"/>
        <camera name="S" pos="0 .10 1.32" xyaxes="-1 0 0 0 -.43 .90" fovy="65"/>
        <camera name="E" pos="-.10 0 1.32" xyaxes="0 -1 0 .43 0 .90" fovy="65"/>
        <camera name="W" pos=".10 0 1.32" xyaxes="0 1 0 -.43 0 .90" fovy="65"/>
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
    for name,gain,rng in [("base_x",3200,(-1.02,1.02)),("base_y",3200,(-2.34,2)),
                           ("arm_x",1200,(-.81,.81)),("arm_y",1200,(-.64,.64)),
                           ("lift",2900,(.75,1.31)),("finger_l",550,(0,.08)),("finger_r",550,(0,.08))]:
        acts.append(f'<position name="{name}_cmd" joint="{name}" kp="{gain}" ctrlrange="{numbers(rng)}"/>')
    content=''.join(body)
    return f'''<mujoco model="Rush Shelf Recovery">
      <compiler angle="radian"/><option timestep=".004" integrator="implicitfast" gravity="0 0 -9.81"/>
      <visual><global offwidth="1280" offheight="720"/><quality shadowsize="2048"/><headlight ambient=".35 .35 .35" diffuse=".62 .62 .62" specular=".12 .12 .12"/></visual>
      <asset><texture name="floortex" type="2d" builtin="checker" rgb1=".69 .73 .72" rgb2=".64 .69 .68" width="128" height="128"/><material name="tiles" texture="floortex" texrepeat="8 8" reflectance=".04"/></asset>
      <default><geom condim="4" friction=".9 .01 .001" solimp=".92 .99 .001" solref=".015 1"/></default>
      <worldbody>
       <light pos="-.4 -1.7 5" dir=".2 .45 -1" directional="true" diffuse=".63 .63 .63" castshadow="true"/>
       <light pos="1 2.1 3" dir="-.1 -.2 -1" directional="true" diffuse=".26 .26 .26"/>
       <camera name="overview" pos="3.15 -3.95 5.25" xyaxes=".779 .627 0 -.48 .596 .644" fovy="51"/>
       {content}
      </worldbody>
      <actuator>{''.join(acts)}</actuator>
      <keyframe><key name="initial" ctrl="{bx} {by} 0 0 1.16 0 0"/></keyframe>
    </mujoco>'''
