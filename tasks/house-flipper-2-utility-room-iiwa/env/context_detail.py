"""Original procedural architectural context; no copied game assets."""
import math
import pybullet as p

def finish_utility_room(room,piece):
    # Outside the reachable service bay: longer architectural return walls,
    # a real-looking electrical conduit, an open laundry cart and a utility cabinet.
    for i,x in enumerate((-1.50,1.50)):
        piece(f'outer_return{i}',(x,-.41,.61),(.021,.30,.66),(.63,.62,.58,1),'painted_wall',False)
        piece(f'outer_skirt{i}',(x*.99,-.38,.022),(.009,.29,.028),(.33,.35,.33,1),None,False)
    piece('distant_fuse_box',(-.47,1.091,.92),(.075,.014,.105),(.46,.51,.51,1),'metal',False)
    piece('fuse_box_door',(-.47,1.071,.92),(.070,.006,.099),(.62,.65,.64,1),'cabinet',False)
    piece('fuse_box_latch',(-.415,1.062,.91),(.010,.005,.014),(.23,.28,.30,1),None,False)
    piece('fuse_conduit',(-.47,1.079,1.115),(.006,.006,.090),(.52,.56,.56,1),'metal',False)
    for j in range(3):
        piece(f'conduit_clamp{j}',(-.47,1.069,1.05+.065*j),(.016,.004,.005),(.25,.28,.30,1),None,False)
    # Tall, inset cabinet in the context, away from any manipulated object.
    piece('storage_tall_body',(.94,.54,.272),(.145,.116,.325),(.44,.50,.43,1),'cabinet',False)
    piece('storage_tall_top',(.94,.54,.603),(.154,.122,.010),(.68,.68,.63,1),'wood',False)
    for j,z in enumerate((.124,.439)):
        piece(f'storage_door{j}',(.94,.420,z),(.131,.009,.142),(.55,.58,.51,1),'cabinet',False)
        piece(f'storage_pull{j}',(1.045,.399,z),(.009,.008,.039),(.26,.32,.33,1),'metal',False)
    # Laundry-cart frame with slatted walls rather than a closed plain box.
    x,y,z=-.94,.54,.18
    piece('cart_lower_shelf',(x,y,.025),(.141,.098,.008),(.44,.47,.45,1),'metal',False)
    for i,dx in enumerate((-.126,.126)):
        for j,dy in enumerate((-.087,.087)):
            piece(f'cart_upright{i}{j}',(x+dx,y+dy,.16),(.007,.007,.135),(.34,.39,.40,1),'metal',False)
    for j in range(5):
        for k,dx in enumerate((-.126,.126)):
            piece(f'cart_side{j}{k}',(x+dx,y,.088+.047*j),(.006,.095,.008),(.42,.46,.46,1),'metal',False)
        for k,dy in enumerate((-.087,.087)):
            piece(f'cart_end{j}{k}',(x,y+dy,.088+.047*j),(.13,.005,.008),(.42,.46,.46,1),'metal',False)
    for i,dx in enumerate((-.099,.099)):
        for j,dy in enumerate((-.068,.068)):
            v=room.call('createVisualShape',p.GEOM_CYLINDER,radius=.031,length=.019,
                 visualFrameOrientation=p.getQuaternionFromEuler((math.pi/2,0,0)),
                 rgbaColor=(.17,.20,.20,1))
            room.call('createMultiBody',0,-1,v,(x+dx,y+dy,-.015))
    piece('cart_folded_neutral_mat',(x-.035,y,.065),(.069,.055,.024),(.70,.70,.63,1),'painted_wall',False)
    # Painted window recess behind existing sash, visible through neutral glazing.
    piece('window_backdrop',(.945,1.089,.951),(.148,.005,.123),(.32,.48,.56,1),'painted_wall',False)
    for i,xx in enumerate((.795,1.095)):
        piece(f'outer_window_frame_v{i}',(xx,1.077,.951),(.011,.012,.133),(.75,.74,.67,1),'wood',False)
    for i,zz in enumerate((.821,1.081)):
        piece(f'outer_window_frame_h{i}',(.945,1.073,zz),(.160,.015,.011),(.75,.74,.67,1),'wood',False)
    piece('outer_window_mullion',(.945,1.065,.951),(.008,.015,.125),(.76,.75,.68,1),'wood',False)
    piece('outer_window_sill',(.945,1.034,.810),(.170,.046,.010),(.69,.68,.61,1),'wood',False)
