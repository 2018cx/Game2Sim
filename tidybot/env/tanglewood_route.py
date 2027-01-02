"""Visible named-layout route waypoints; native actuators traverse every leg."""
def path(current,target):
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
  push(0.,-3.00);push(0.,-2.27)
 elif origin=='master':
  push(x0,5.11);push(.04,5.11)
 elif origin=='dining':
  push(max(3.84,x0),4.83);push(.38,4.83)
 if dest=='truck':
  push(0.,-2.29);push(0.,-3.00)
 elif dest in ('dining','master','living'):
  if origin in ('hall','truck'):push(.13,4.74)
  if dest=='master':push(.12,5.11);push(-1.08,5.11)
  if dest=='dining':push(3.14,4.83);push(3.85,4.83)
 else:
  # Circle back down the actual central foyer, not across auxiliary rooms.
  push(.10,min(4.03,max(-2.27,y)))
 push(x,y)
 return tuple(pts)
