"""Independent native 6 Tanglewood Drive v0.16 topology pilot; not the v4 task."""
from xml.etree.ElementTree import Element, SubElement, tostring
WS=.06
HEIGHT=2.35
# Source: in-game truck-map ground floor and basement screenshots, cross-
# checked with Kinetic's v0.16 release. Scale is an authored mobile-friendly
# approximation. Coordinate order is x1/x2/y1/y2; +y is deeper into the house.
ROOMS={
 'foyer_hall':(-.72,.94,-2.70,4.20),
 'craft_hobby':(-4.65,-.72,-2.70,-.31),
 'hall_bath':(-4.65,-.72,-.31,1.42),
 'child_bed':(-4.65,-.72,1.42,4.10),
 'master_bed':(-4.65,-.72,4.10,7.10),
 'master_bath':(-4.65,-2.47,7.10,8.88),
 'master_closet':(-2.47,-.72,7.10,8.88),
 'living':(-.72,2.41,4.20,8.88),
 'dining':(3.50,5.52,4.20,8.88),
 'kitchen':(2.75,5.52,1.80,4.20),
 'laundry':(.94,2.75,1.80,4.20),
 'garage':(.94,5.52,-2.70,1.80),
 'stairs':(2.41,3.50,5.90,8.88),
 'circulation':(2.41,3.50,4.20,5.90),
 'basement':(1.75,5.45,4.00,8.95),
 'patio':(-.72,5.52,8.88,10.92),
 'truck':(-1.80,1.80,-5.45,-3.05),
 'approach':(-.83,.83,-3.05,-2.70),
}
# Walls are axis-line segments with controlled physical door gaps. Columns:
# axis constant ("x" vertical, "y" horizontal), constant, low/high movable
# values, opening intervals, and name. No model can pass through a wall.
WALLS=[
 ('x',-4.65,-2.70,8.88,(),'west_exterior'),
 ('x',5.52,-2.70,8.88,(),'east_exterior'),
 ('y',-2.70,-4.65,5.52,((-.66,.70),),'street_front_door'),
 ('y',8.88,-4.65,5.52,((-.35,1.08),(3.15,5.10)),'rear_patio_non_exit'),
 ('x',-.72,-2.70,8.88,((-1.77,-.46),(-.14,1.20),(2.0,3.40),(4.42,5.78)),'west_room_door_wall'),
 ('x',.94,-2.70,4.20,((2.0,3.45),),'laundry_from_hall_no_direct_garage'),
 ('x',2.75,1.80,4.20,(),'laundry_kitchen_partition'),
 ('y',-.31,-4.65,-.72,(),'hobby_bath_partition'),
 ('y',1.42,-4.65,-.72,(),'bath_child_partition'),
 ('y',4.10,-4.65,-.72,(),'child_master_partition'),
 ('y',7.10,-4.65,-.72,((-4.10,-2.74),(-2.24,-.91)),'master_bath_closet_access'),
 ('x',-2.47,7.10,8.88,(),'bath_closet_partition'),
 ('y',1.80,.94,5.52,((1.24,2.58),),'garage_entry_via_laundry'),
 ('y',4.20,.94,2.75,(),'laundry_back_wall'),
 # Living and Dining remain a continuous accessible plan via the gap before
 # the real basement staircase; a rail separates the staircase opening.
 ('x',2.41,5.90,8.88,(),'stair_living_rail'),
 ('x',3.50,5.90,8.88,(),'stair_dining_rail'),
 ('y',8.88,-.72,5.52,(),'north_exterior_patio_wall'),
]
def material(parent,name,rgb,texture=None):
 a={'name':name,'rgba':f'{rgb[0]} {rgb[1]} {rgb[2]} 1'}
 if texture:a.update(texture=texture,texrepeat='5 6',texuniform='true')
 SubElement(parent,'material',a)
def tex(parent,name,rgb1,rgb2,style='checker'):
 SubElement(parent,'texture',name=name,type='2d',builtin=style,width='128',height='128',rgb1=rgb1,rgb2=rgb2)
def s(items):return ' '.join(map(str,items))
def put(p,n,x,y,z,dx,dy,dz,mat='walnut',*_,**kv):
 SubElement(p,'geom',name=n,type='box',pos=s((x,y,z)),size=s((dx,dy,dz)),material=mat,**kv)
def slab(p,key,rect,mat='oak',z=-.05):
 x0,x1,y0,y1=rect
 put(p,'floor_'+key,(x0+x1)/2,(y0+y1)/2,z,(x1-x0)/2,(y1-y0)/2,.05,mat)
def walls(world):
 for axis,c,lo,hi,doors,key in WALLS:
  start=lo
  for i,(left,right) in enumerate((*doors,(hi,hi))):
   if left-start>.001:
    h=1.10 if key.endswith('_rail') else HEIGHT
    args=(c,(left+start)/2,WS,(left-start)/2) if axis=='x' else ((left+start)/2,c,(left-start)/2,WS)
    x,y,sx,sy=args
    put(world,f'{key}_{i}',x,y,h/2,sx,sy,h/2,'plaster')
   if right>left:
    x,y,sx,sy=(c,(left+right)/2,WS,(right-left)/2) if axis=='x' else ((left+right)/2,c,(right-left)/2,WS)
    put(world,f'{key}_header_{i}',x,y,2.20,sx,sy,.15,'walnut')
   start=right
def furniture(w):
 # Original simple rigid facades and support bodies; flexible furnishings
 # intentionally excluded from this topology-only development run.
 put(w,'living_coffee_table',1.37,7.95,.34,.47,.28,.035,'walnut')
 for i,(x,y) in enumerate(((.23,7.73),(.23,8.17),(1.01,7.73),(1.01,8.17))):
  put(w,f'coffee_support_{i}',x+.75,y,.15,.03,.03,.15,'walnut')
 put(w,'dining_table',4.73,7.81,.44,.39,.59,.045,'walnut')
 for i,(x,y) in enumerate(((4.44,7.33),(4.44,8.29),(5.02,7.33),(5.02,8.29))):
  put(w,f'dining_support_{i}',x,y,.20,.04,.04,.20,'walnut')
 put(w,'kitchen_outer_counter',5.23,3.32,.50,.29,.69,.50,'tile')
 put(w,'kitchen_corner_sink',4.70,2.12,.49,.44,.28,.49,'tile')
 put(w,'laundry_washer',2.41,3.47,.44,.30,.29,.44,'metal')
 put(w,'garage_vehicle_body',3.90,-.65,.53,.79,1.58,.24,'vehicle')
 put(w,'garage_vehicle_roof',3.90,-.52,.95,.61,.71,.22,'vehicle')
 for x in (3.12,4.68):
  for y in (-1.54,.42):
   SubElement(w,'geom',name=f'garage_tire_{x}_{y}',type='cylinder',pos=s((x,y,.34)),size='.33 .13',euler='0 90 0',material='rubber')
 # The developer's distinctive basement train set is represented only by
 # original coarse rail/table geometry, not the source artwork or model.
 put(w,'basement_train_table',4.56,7.47,-1.92,.55,.88,.075,'walnut')
 for x in (4.12,4.98):
  for y in (6.76,8.18):
   put(w,f'train_table_support_{x}_{y}',x,y,-2.24,.04,.04,.26,'walnut')
 put(w,'basement_train_platform',4.56,7.47,-1.81,.43,.68,.04,'metal')
 for i in range(10):
  lo=5.90+i*(2.98/10);hi=5.90+(i+1)*(2.98/10)
  top=-.239*(i+1)
  put(w,f'physical_basement_stair_{i}',(2.41+3.50)/2,(lo+hi)/2,top-.108,
      (3.50-2.41)/2,(hi-lo)/2,.108,'walnut')
 # Tanglewood's dining patio glazing is kept visible and non-traversable.
 put(w,'closed_rear_patio_glazing',4.125,8.86,1.045,.975,.024,1.045,'glass')
 for x in (3.17,4.125,5.08):
  put(w,f'patio_frame_{x}',x,8.84,1.045,.022,.046,1.045,'walnut')
 put(w,'patio_threshold',4.125,8.83,.032,.975,.060,.032,'walnut')
 put(w,'patio_header',4.125,8.83,2.066,.975,.060,.028,'walnut')
 # Rear lounge window has a real lower wall, a four-sided frame and a
 # transparent physical pane showing the actual existing rear patio.
 put(w,'lounge_window_lower_wall',.365,8.88,.499,.715,.061,.499,'plaster')
 put(w,'lounge_window_glazing',.365,8.86,1.544,.715,.020,.549,'glass')
 for x in (-.337,1.065):
  put(w,f'lounge_window_jamb_{x}',x,8.83,1.545,.026,.049,.546,'walnut')
 for z in (1.0,2.071):
  put(w,f'lounge_window_rail_{z}',.365,8.83,z,.715,.049,.028,'walnut')
 put(w,'lounge_curtain_rod',.365,8.70,2.04,.81,.026,.024,'metal')
 for x in (-.36,1.09):
  put(w,f'lounge_curtain_rod_bracket_{x}',x,8.77,2.055,.040,.10,.033,'metal')
 # Temporary size references for testing walkable routes; not task instruments.
 put(w,'potential_living_evidence_stand',.13,5.93,.41,.19,.26,.41,'walnut')
 put(w,'potential_dining_evidence_stand',4.94,5.15,.41,.19,.26,.41,'walnut')
def xml():
 r=Element('mujoco',model='tanglewood-v016-isolated-shell-pilot')
 SubElement(r,'compiler',angle='degree')
 SubElement(r,'option',timestep='.004',gravity='0 0 -9.81')
 heap=SubElement(r,'asset')
 tex(heap,'oak_pattern','.64 .44 .30','.70 .51 .35','checker')
 tex(heap,'fabric_pattern','.37 .34 .30','.44 .41 .36','checker')
 tex(heap,'tile_pattern','.54 .56 .53','.63 .64 .61','checker')
 tex(heap,'paint_pattern','.60 .62 .57','.63 .65 .59','checker')
 material(heap,'oak',(.73,.56,.42),'oak_pattern')
 material(heap,'earth',(.38,.44,.29),'fabric_pattern')
 material(heap,'walnut',(.37,.24,.16),'oak_pattern')
 material(heap,'plaster',(.68,.64,.58),'paint_pattern')
 material(heap,'tile',(.82,.82,.76),'tile_pattern')
 material(heap,'concrete',(.64,.62,.57),'tile_pattern')
 material(heap,'rubber',(.19,.20,.20))
 material(heap,'metal',(.62,.65,.65))
 material(heap,'vehicle',(.16,.28,.40))
 SubElement(heap,'material',name='glass',rgba='.55 .69 .72 .19',shininess='.9',reflectance='.05')
 w=SubElement(r,'worldbody')
 for k in ROOMS:
  if k in ('basement','stairs'):continue
  slab(w,k,ROOMS[k],'concrete' if k in ('garage','patio','approach') else 'tile' if k in ('kitchen','hall_bath','master_bath') else 'oak')
 slab(w,'basement',ROOMS['basement'],'concrete',-2.46)
 slab(w,'street_drive',(-7.4,8.4,-9.1,-2.70),'concrete',-.051)
 slab(w,'lawn_west',(-8.9,-4.65,-2.70,10.92),'earth')
 slab(w,'lawn_east',(5.52,9.4,-2.70,10.92),'earth')
 walls(w);furniture(w)
 put(w,'truck_left',-1.80,-4.25,.96,.04,1.19,.96,'metal')
 put(w,'truck_right',1.80,-4.25,.96,.04,1.19,.96,'metal')
 put(w,'truck_rear',0,-5.45,.96,1.80,.04,.96,'metal')
 for i,y in enumerate((-4.8,-4.24,-3.68)):
  put(w,f'truck_rack_{i}',-1.38,y,.43,.22,.23,.43,'metal')
 for name,pos,dir,diffuse in [('street','0 -8 7','0 .5 -1','.4 .40 .46'),
  ('truck','0 -4.4 1.9','0 0 -1','.72 .72 .69'),('foyer','0 .3 2.23','0 0 -1','.4 .36 .33'),
  ('living','0.8 7 2.28','0 0 -1','.55 .46 .36'),('dining','4.15 7.5 2.28','0 0 -1','.62 .52 .42')]:
  SubElement(w,'light',name=name,pos=pos,dir=dir,diffuse=diffuse,castshadow='true')
 SubElement(w,'camera',name='map_native',pos='0 3 17',quat='1 0 0 0',fovy='56')
 return tostring(r,encoding='unicode')
if __name__=='__main__':
 print(xml())
