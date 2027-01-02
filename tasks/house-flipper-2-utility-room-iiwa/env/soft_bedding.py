"""Native mass-spring bedroom bedding with physically touching cells and live mesh skins.
No decorative rigid substitute: Bullet advances every colliding mass, while
stretch/compression springs apply forces between the native bodies.
"""
import math
import numpy as np
import pybullet as p
class SoftBedding:
    def __init__(self,scene,bed_frame,placeholders):
        self.scene=scene;self.cid=scene.id;self.bed_frame=bed_frame;self.parts=[];self.tick=0;self.placeholders=list(placeholders)
        self._create('mattress',(0.09,.83,.202),(.28,.20,.034),(4,3,2),2.0,75.,(.76,.77,.73,1))
        self._create('quilt',(0.025,.765,.245),(.29,.105,0),(5,3,1),.08,7.,(.27,.40,.47,1))
        self._create('pillow',(0.09,.927,.262),(.18,.050,.030),(4,2,2),.20,15.,(.91,.90,.80,1))
    def call(self,n,*a,**kw):return getattr(p,n)(*a,physicsClientId=self.cid,**kw)
    def _create(self,name,centre,extent,dims,mass,k,color):
        nx,ny,nz=dims
        dx=extent[0]/max(1,nx-1);dy=extent[1]/max(1,ny-1);dz=extent[2]/max(1,nz-1)
        half=(dx*.51,dy*.51,.0058 if nz==1 else max(.008,dz*(.40 if name=='mattress' else .35)))
        col=self.call('createCollisionShape',p.GEOM_BOX,halfExtents=half)
        points=[];ids=[];edges=[]
        for z in range(nz):
            for y in range(ny):
                for x in range(nx):
                    q=(centre[0]+(x-(nx-1)/2)*dx,centre[1]+(y-(ny-1)/2)*dy,centre[2]+(z-(nz-1)/2)*dz)
                    body=self.call('createMultiBody',mass/(nx*ny*nz),col,-1,q)
                    self.call('changeDynamics',body,-1,lateralFriction=.72,linearDamping=.20,angularDamping=.60,restitution=0.,contactStiffness=3500,contactDamping=45)
                    for old_idx,old in enumerate(ids):
                        if old_idx//(nx*ny)==z:self.call('setCollisionFilterPair',old,body,-1,-1,0)
                    ids.append(body);points.append(q)
        index=lambda x,y,z:z*nx*ny+y*nx+x
        for z in range(nz):
            for y in range(ny):
                for x in range(nx):
                    a=index(x,y,z)
                    for dz0 in range(-1,2):
                        for dy0 in range(-1,2):
                            for dx0 in range(-1,2):
                                if not(0<=x+dx0<nx and 0<=y+dy0<ny and 0<=z+dz0<nz):continue
                                b=index(x+dx0,y+dy0,z+dz0)
                                if b>a:
                                    ks=k if abs(dx0)+abs(dy0)+abs(dz0)==1 else .55*k
                                    edges.append((a,b,ks))
                    for dx0,dy0 in ((2,0),(0,2)):
                        if 0<=x+dx0<nx and 0<=y+dy0<ny:edges.append((a,index(x+dx0,y+dy0,z),.15*k))
        q=np.asarray(points); edge=np.asarray(edges);a=edge[:,0].astype(int);b=edge[:,1].astype(int)
        length=np.linalg.norm(q[b]-q[a],axis=1)
        tri=[]
        def face(gx,gy,idx):
            for j in range(gy-1):
                for i in range(gx-1):
                    a0=idx(i,j);b0=idx(i+1,j);c0=idx(i,j+1);d0=idx(i+1,j+1)
                    tri.extend((a0,b0,d0,a0,d0,c0))
        face(nx,ny,lambda x,y:index(x,y,nz-1))
        if nz>1:
            face(nx,ny,lambda x,y:index(x,y,0))
            for y in (0,ny-1):face(nx,nz,lambda x,z:index(x,y,z))
            for x in (0,nx-1):face(ny,nz,lambda y,z:index(x,y,z))
        self.parts.append({'name':name,'ids':ids,'a':a,'b':b,'k':edge[:,2],'rest':length,'q0':q,'net':np.zeros_like(q),'color':color,'tri':tri,'visual':None,'support_samples':0,'peak_contact_n':0.,'peak_strain':0.,'peak_relative_deflection_m':0.})
    def positions(self,part):return np.asarray([self.call('getBasePositionAndOrientation',x)[0] for x in part['ids']])
    def advance(self):
        # Native contact and spring forces are computed each 240 Hz solver tick.
        if True:
            for part in self.parts:
                q=self.positions(part);v=np.asarray([self.call('getBaseVelocity',x)[0] for x in part['ids']]);a,b=part['a'],part['b'];dx=q[b]-q[a]
                length=np.maximum(np.linalg.norm(dx,axis=1),1e-8);u=dx/length[:,None]
                rel=np.einsum('ij,ij->i',v[b]-v[a],u)
                force=u*np.clip(part['k']*(length-part['rest'])+.015*rel,-(.5 if part['name']=='mattress' else .10),(.5 if part['name']=='mattress' else .10))[:,None]
                net=np.zeros_like(q);np.add.at(net,a,force);np.add.at(net,b,-force)
                part['net']=net;part['coords']=q
                part['peak_strain']=max(part['peak_strain'],float(np.max(abs(length/part['rest']-1))))
                part['peak_relative_deflection_m']=max(part['peak_relative_deflection_m'],float(np.max(abs(length-part['rest']))))
        for part in self.parts:
            for body,force,at in zip(part['ids'],part['net'],part['coords']):
                # Apply at actual body COM (local zero) with world direction.
                if any(abs(force)>1e-6):
                    self.call('applyExternalForce',body,-1,tuple(force),tuple(at),p.WORLD_FRAME)
        self.tick+=1
    def observe(self):
        if self.tick%8:return
        by_body={body:i for i,part in enumerate(self.parts) for body in part['ids']}
        loads=[0.]*len(self.parts)
        for c in self.call('getContactPoints'):
            ia=by_body.get(c[1]);ib=by_body.get(c[2])
            load=max(0.,c[9])
            if ia is not None and (c[2]==self.bed_frame or ib is not None and ib!=ia):loads[ia]+=load
            if ib is not None and (c[1]==self.bed_frame or ia is not None and ia!=ib):loads[ib]+=load
        for part,normal in zip(self.parts,loads):
            if normal>.005:part['support_samples']+=1
            part['peak_contact_n']=max(part['peak_contact_n'],normal)
    def sync_visual(self):
        for body in self.placeholders:self.call('removeBody',body)
        self.placeholders=[]
        for part in self.parts:
            if part['visual'] is not None:self.call('removeBody',part['visual'])
            q=self.positions(part)
            v=self.call('createVisualShape',p.GEOM_MESH,vertices=q.tolist(),indices=part['tri'],rgbaColor=part['color'])
            part['visual']=self.call('createMultiBody',0,-1,v,(0,0,0));self.call('changeVisualShape',part['visual'],-1,rgbaColor=part['color'])
    def audit(self):
        return {part['name']:{'native_cells':len(part['ids']),'springs':len(part['a']),'contact_samples_at_30hz':part['support_samples'],'peak_normal_contact_N':part['peak_contact_n'],'peak_relative_spring_deflection_m':part['peak_relative_deflection_m'],'peak_spring_relative_strain':part['peak_strain'],'terminal_xyz':self.positions(part).tolist()} for part in self.parts}
