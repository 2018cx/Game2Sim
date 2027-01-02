"""Visible named-layout route waypoints; native actuators traverse every leg."""
def path(current,target,entry_bias=0.):
 x0,y0=current;x,y=target
 pts=[]
 def push(a,b):
  if pts and max(abs(pts[-1][0]-a),abs(pts[-1][1]-b))<.06:return
  pts.append((a,b))
 def zone(a,b):
  if b< -2.60:return 'truck'
  if b<4.19:return 'hall'
  if a<-.84:return 'master'
  if a>3.30:return 'dining'
  return 'living'
 origin=zone(x0,y0);dest=zone(x,y)
 if origin==dest:return ((x,y),)
 if origin=='truck':
  push(entry_bias,-3.00);push(entry_bias,-2.27)
 elif origin=='master':
  push(x0,5.11);push(.04,5.11)
 elif origin=='dining':
  push(max(3.84,x0),4.83);push(.38,4.83)
 if dest=='truck':
  push(entry_bias,-2.29);push(entry_bias,-3.00)
 elif dest in ('dining','master','living'):
  if origin in ('hall','truck'):push(.13,4.74)
  if dest=='master':push(.12,5.11);push(-1.08,5.11)
  if dest=='dining':push(3.14,4.83);push(3.85,4.83)
 else:
  # Circle back down the actual central foyer, not across auxiliary rooms.
  push(.10,min(4.03,max(-2.27,y)))
 push(x,y)
 return tuple(pts)

# Three planar base models have no staircase-descent controller. Use the
# actual aperture and a conservative footprint radius, not a ghost-state
# predicate. Invalid unsupported moves are rejected before motors run.
STAIR_APERTURE=(2.41,3.50,5.90,8.88)
FOOTPRINT_CLEARANCE=.40
def crosses_stair(a,b):
    """Segment vs expanded physical support boundary (Liang–Barsky slabs)."""
    x0,x1,y0,y1=STAIR_APERTURE
    r=FOOTPRINT_CLEARANCE
    lo,hi=0.,1.
    for p,q,xmin,xmax in ((a[0],b[0],x0-r,x1+r),(a[1],b[1],y0-r,y1+r)):
        d=q-p
        if abs(d)<1e-12:
            if p<xmin or p>xmax:return False
            continue
        s,t=sorted(((xmin-p)/d,(xmax-p)/d))
        lo=max(lo,s);hi=min(hi,t)
        if lo>hi:return False
    return True
def floor_supported_polyline(origin,waypoints):
    a=tuple(origin)
    for b in waypoints:
        if crosses_stair(a,b):
            return False
        a=b
    return True
