"""Independent native RGB/visual/contact audit, never alters an evaluated trial.

`surface` casts sampled collision rays through native segmentation/depth pixels
of touched bodies. `sweep` reconstructs recorded actual Panda configurations and
compares its physical collision shapes (and carried parts) against collision
proxies of otherwise noncollidable visible scene geometry. The proxies exist
ONLY in an offline inspection client. A stride audit is sampled, not a continuous
swept-volume certificate; it never generates benchmark scores.
"""
import argparse,collections,gzip,inspect,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pybullet as p
import env.visuals as visual
from env.workshop import Workshop, ARM_JOINTS, FINGERS


def surface(seed, samples):
    a=Workshop(seed); rng=np.random.default_rng(seed+6027)
    try:
        targets={info['name']:(b,-1) for b,info in a.parts.items()}
        targets.update({f'{k}_button':(b,0) for k,b in a.buttons.items()})
        results={}; w=h=128; n=.015;f=.7
        for name,(body,link) in targets.items():
            if link>=0: pos=np.array(a.call('getLinkState',body,link,computeForwardKinematics=True)[4])
            else: pos=np.array(a.pos(body))
            # Multiple external cameras; sample only pixels which genuinely see
            # this visual body/link. The installed filter may be occluded by lid.
            pools=[]
            for off in ((.17,0,.11),(-.17,0,.11),(0,.17,.11),(0,-.17,.11),(0,0,.23)):
                eye=pos+np.array(off);up=(0,1,0) if off[:2]==(0,0) else (0,0,1)
                v=p.computeViewMatrix(eye,pos,up);pr=p.computeProjectionMatrixFOV(56,1,n,f)
                _,_,_,depth,seg=a.call('getCameraImage',w,h,v,pr,renderer=p.ER_TINY_RENDERER,shadow=0,flags=p.ER_SEGMENTATION_MASK_OBJECT_AND_LINKINDEX)
                depth=np.asarray(depth).reshape(h,w);seg=np.asarray(seg).reshape(h,w)
                mask=(seg>=0)&((seg&((1<<24)-1))==body)&((seg>>24)==link+1)&(depth<.9999)
                pix=np.argwhere(mask)
                if not len(pix):continue
                inv=np.linalg.inv(np.asarray(pr).reshape(4,4,order='F')@np.asarray(v).reshape(4,4,order='F'))
                for y,x in pix:
                    ndc=np.array([2*(x+.5)/w-1,1-2*(y+.5)/h,2*float(depth[y,x])-1,1.])
                    world=inv@ndc; world=world[:3]/world[3]
                    d=world-eye; length=float(np.linalg.norm(d))
                    if length>1e-7:pools.append((eye,world+d/length*.04,length))
            if not pools:
                results[name]={'samples':0,'reason':'occluded or not visible from audit cameras'};continue
            take=min(samples,len(pools));idx=rng.choice(len(pools),take,replace=False)
            rays=[pools[i] for i in idx];starts=[v[0].tolist() for v in rays];ends=[v[1].tolist() for v in rays]
            hits=a.call('rayTestBatch',starts,ends,numThreads=1)
            delta=[];wrong=0;miss=0
            for ray,hit in zip(rays,hits):
                _,_,visible=ray
                if int(hit[0])<0:miss+=1;continue
                if (int(hit[0]),int(hit[1]))!=(body,link):wrong+=1;continue
                # Positive = physical hit BEFORE the visually rendered surface.
                delta.append(visible-(visible+.04)*float(hit[2]))
            arr=np.asarray(delta);results[name]={'samples':take,'same_body_link_hits':len(delta),'other_body_hits':wrong,'ray_misses':miss,
                'early_over_3mm':int((arr>.003).sum()),'early_over_1cm':int((arr>.01).sum()),'late_over_1cm':int((arr<-.01).sum()),
                'max_early_m':float(arr.max()) if len(arr) else None,'max_late_m':float(-arr.min()) if len(arr) else None,
                'median_signed_m':float(np.median(arr)) if len(arr) else None}
        return results
    finally:a.close()


def captured_workshop(seed):
    shapes=[];oldv,oldm=visual.visual,visual.mesh
    def label(fn):
        caller=inspect.currentframe().f_back.f_back
        return f'{fn}@{caller.f_code.co_name}:{caller.f_lineno}'
    def v(call,primitives,xyz=(0,0,0)):
        result=oldv(call,primitives,xyz);shapes.append((label('array'),primitives,xyz));return result
    def m(call,vertices,faces,color):
        result=oldm(call,vertices,faces,color);shapes.append((label('mesh'),vertices,faces));return result
    visual.visual=v;visual.mesh=m
    try:a=Workshop(seed)
    finally:visual.visual=oldv;visual.mesh=oldm
    proxies=[]
    for name,first,last in shapes:
        if name.startswith('array'):
            # Exact primitive geometry and local pose mirrored from the scene.
            c=a.call('createCollisionShapeArray',shapeTypes=[x[0] for x in first],
                     collisionFramePositions=[x[1] for x in first],halfExtents=[x[2] for x in first],
                     radii=[x[3] for x in first],lengths=[x[4] for x in first],collisionFrameOrientations=[x[6] for x in first])
            origin=last
        else:
            c=a.call('createCollisionShape',p.GEOM_MESH,vertices=first,indices=last,flags=p.GEOM_FORCE_CONCAVE_TRIMESH);origin=(0,0,0)
        b=a.call('createMultiBody',baseMass=0,baseCollisionShapeIndex=c,baseVisualShapeIndex=-1,basePosition=origin)
        proxies.append((name,b,a.call('getAABB',b)))
    return a,proxies


def overlap(a,b):return all(a[0][k]<=b[1][k]+.001 and b[0][k]<=a[1][k]+.001 for k in range(3))
def sweep(record,stride):
    seed=int(record.stem.split('-')[-1].split('.')[0]);a,proxies=captured_workshop(seed)
    links=range(-1,a.call('getNumJoints',a.tool));byname={x['name']: b for b,x in a.parts.items()};seen=collections.Counter();worst={};frames=0
    try:
        with gzip.open(record,'rt') as f:
            for i,line in enumerate(f):
                if i%stride:continue
                row=json.loads(line);frames+=1
                for j,q in zip(ARM_JOINTS+FINGERS,row['joints']):a.call('resetJointState',a.tool,j,q[0])
                for name,(pos,ori) in row['poses'].items():a.call('resetBasePositionAndOrientation',byname[name],pos,ori)
                # Checked bodies: every Panda link + objects actually held at this instant.
                parts=[(a.tool,j,'robot') for j in links]+[(byname[n],-1,n) for n in row['held'] if n in byname]
                for body,j,part in parts:
                    bounds=a.call('getAABB',body,j)
                    for name,ob,obounds in proxies:
                        if not overlap(bounds,obounds):continue
                        contacts=a.call('getClosestPoints',body,ob,distance=0.,linkIndexA=j)
                        for item in contacts:
                            penetration=-float(item[8]);
                            if penetration<=.001:continue # numerical/paint-thickness tolerance, disclosed
                            key=f'{part}:{j} / {name}';seen[key]+=1
                            if penetration>worst.get(key,{}).get('penetration_m',0):worst[key]={'penetration_m':penetration,'t':row['t'],'record':record.name}
        return {'record':record.name,'stride':stride,'sampled_frames':frames,'visible_proxies':len(proxies),'penetrations_over_1mm':dict(seen),'worst':worst}
    finally:a.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('surface','sweep'));ap.add_argument('--seed',type=int,default=81);ap.add_argument('--samples',type=int,default=1000);ap.add_argument('--stride',type=int,default=4);ap.add_argument('--records',type=Path,nargs='*');args=ap.parse_args()
    if args.mode=='surface':out={'seed':args.seed,'requested_rays_per_body':args.samples,'results':surface(args.seed,args.samples)}
    else:out={'method':'sampled exact recorded poses and geometry proxies, not continuous proof','results':[sweep(r,args.stride) for r in args.records or []]}
    print(json.dumps(out,indent=2))
