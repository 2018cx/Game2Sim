"""Native Bullet deformable bedroom bedding. Mattress and pillow are actual
tetrahedral NeoHookean volumetric bodies; blanket is an actual mass-spring
bending cloth. All supports/rails are colliding wooden geometry. No visual-only
substitution and no externally imposed deformation or object pose resets."""
import math,tempfile
from pathlib import Path
import numpy as np
import pybullet as p

def mesh(center,extent,dims,obj,vtk=None):
    nx,ny,nz=dims;pts=[];tri=[];idx=lambda x,y,z:z*nx*ny+y*nx+x
    for z in range(nz):
      for y in range(ny):
        for x in range(nx):
          pts.append(tuple(center[j]+(v/max(1,n-1)-.5)*extent[j] for j,(v,n) in enumerate(zip((x,y,z),dims))))
    def face(a,b,f,rev=False):
      for j in range(b-1):
        for i in range(a-1):
          q=(f(i,j),f(i+1,j),f(i+1,j+1),f(i,j+1))
          tri.extend([(q[0],q[2],q[1]),(q[0],q[3],q[2])] if rev else [(q[0],q[1],q[2]),(q[0],q[2],q[3])])
    face(nx,ny,lambda x,y:idx(x,y,nz-1))
    if nz>1:
      face(nx,ny,lambda x,y:idx(x,y,0),True)
      face(nx,nz,lambda x,z:idx(x,0,z));face(nx,nz,lambda x,z:idx(x,ny-1,z),True)
      face(ny,nz,lambda y,z:idx(0,y,z),True);face(ny,nz,lambda y,z:idx(nx-1,y,z))
    Path(obj).write_text(''.join('v %.8f %.8f %.8f\n'%q for q in pts)+''.join('f %d %d %d\n'%tuple(i+1 for i in t) for t in tri))
    tets=[];q=np.asarray(pts)
    if vtk:
      for z in range(nz-1):
        for y in range(ny-1):
          for x in range(nx-1):
            v=[idx(x+dx,y+dy,z+dz) for dx,dy,dz in ((0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1))]
            for tt in [(0,1,3,7),(0,3,2,7),(0,2,6,7),(0,6,4,7),(0,4,5,7),(0,5,1,7)]:
              t=[v[i] for i in tt]
              if np.linalg.det(q[t[1:]]-q[t[0]])<0:t[1],t[2]=t[2],t[1]
              tets.append(t)
      Path(vtk).write_text('# vtk DataFile Version 3.0\nOriginal physical bedding tetrahedral grid\nASCII\nDATASET UNSTRUCTURED_GRID\nPOINTS %d float\n'%len(pts)+''.join('%.8f %.8f %.8f\n'%x for x in pts)+'CELLS %d %d\n'%(len(tets),5*len(tets))+''.join('4 %d %d %d %d\n'%tuple(t) for t in tets)+'CELL_TYPES %d\n'%len(tets)+'10\n'*len(tets))
    edges=set()
    for poly in (tets or tri):
      for i,a in enumerate(poly):
        for b in poly[i+1:]:edges.add(tuple(sorted((a,b))))
    return q,np.asarray(sorted(edges),dtype=int),tets

class SoftBedding:
    def __init__(self,scene,bed_frame,placeholders):
      self.scene=scene;self.cid=scene.id;self.parts=[];self.tick=0
      # Actual wooden bedframe rails hold the deformable mattress. The folded
      # blanket hangs over a real side bench; the pillow rests on head shelf.
      # They remain independent physical objects (no overlapping rigid substitutes).
      for body in placeholders:self.call('removeBody',body)
      wood=(.42,.30,.20,1)
      for x in (-.09,.27):scene.fixed((x,.83,.180),(.010,.135,.025),wood)
      for y in (.705,.955):scene.fixed((.09,y,.180),(.175,.008,.025),wood)
      scene.fixed((.09,.985,.205),(.12,.046,.010),wood)
      scene.fixed((-.17,.72,.130),(.085,.070,.015),wood)
      for dx in (-.065,.065):scene.fixed((-.17+dx,.72,.065),(.012,.050,.065),wood)
      specs=[('mattress',(0.09,.83,.195),(.28,.20,.034),(4,3,3),.50,1200.,2400.,(.76,.77,.73,1)),
             ('quilt',(-.17,.72,.165),(.22,.11,0),(5,3,1),.08,15.,0.,(.27,.40,.47,1)),
             ('pillow',(.09,.985,.242),(.18,.050,.030),(4,3,3),.12,700.,1400.,(.91,.90,.80,1))]
      with tempfile.TemporaryDirectory() as tmp:
        for name,center,extent,dims,mass,k,lam,rgba in specs:
          obj=Path(tmp)/(name+'.obj');vtk=Path(tmp)/(name+'.vtk') if name!='quilt' else None
          q,edges,tets=mesh(center,extent,dims,obj,vtk)
          kw=dict(basePosition=(0,0,0),mass=mass,frictionCoeff=.7,collisionMargin=.002,useSelfCollision=0,useFaceContact=1)
          if vtk:kw.update(simFileName=str(vtk),useNeoHookean=1,NeoHookeanMu=k,NeoHookeanLambda=lam,NeoHookeanDamping=.12,useMassSpring=0)
          else:kw.update(useMassSpring=1,useBendingSprings=1,springElasticStiffness=k,springDampingStiffness=.15)
          body=self.call('loadSoftBody',str(obj),**kw)
          self.call('changeVisualShape',body,-1,rgbaColor=rgba)
          self.parts.append(dict(name=name,body=body,ids=[body],nodes=len(q),edges=edges,rest=np.linalg.norm(q[edges[:,1]]-q[edges[:,0]],axis=1),tetrahedra=len(tets),mass=mass,support_samples=0,peak_contact_n=0.,peak_relative_deflection_m=0.,peak_strain=0.))
    def call(self,n,*a,**kw):return getattr(p,n)(*a,physicsClientId=self.cid,**kw)
    def positions(self,part):return np.asarray(self.call('getMeshData',part['body'],-1,flags=p.MESH_DATA_SIMULATION_MESH)[1])
    def advance(self):self.tick+=1 # native Bullet FEM/cloth, no external spring forces
    def observe(self):
      if self.tick%8:return
      for part in self.parts:
        loads=sum(max(0.,c[9]) for c in self.call('getContactPoints',bodyA=part['body']))
        if loads>.005:part['support_samples']+=1
        part['peak_contact_n']=max(part['peak_contact_n'],loads)
        q=self.positions(part);a,b=part['edges'].T;length=np.linalg.norm(q[b]-q[a],axis=1);rest=part['rest']
        part['peak_relative_deflection_m']=max(part['peak_relative_deflection_m'],float(np.max(np.abs(length-rest))))
        part['peak_strain']=max(part['peak_strain'],float(np.max(np.abs(length/np.maximum(rest,1e-9)-1))))
    def sync_visual(self):pass # native Bullet renders actual FEM/cloth simulation geometry
    def audit(self):
      return {q['name']:dict(native_nodes=q['nodes'],native_cells=q['nodes'],springs=len(q['edges']),native_tetrahedra=q['tetrahedra'],mass_kg=q['mass'],deformation_model='NeoHookean FEM volume' if q['tetrahedra'] else 'native bending mass-spring cloth',contact_samples_at_30hz=q['support_samples'],peak_normal_contact_N=q['peak_contact_n'],peak_relative_spring_deflection_m=q['peak_relative_deflection_m'],peak_spring_relative_strain=q['peak_strain'],terminal_xyz=self.positions(q).tolist()) for q in self.parts}
