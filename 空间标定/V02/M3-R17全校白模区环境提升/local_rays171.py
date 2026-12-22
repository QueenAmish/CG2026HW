"""Spatial acceleration for indoor support checks on the assembled campus.
Use actual evaluated triangles, including geometry-node instances. The untouched scene is used
as the reference on a sample of the casts. No building mesh or scene property is modified.
"""
import sys,bpy,numpy as np,math,time
from pathlib import Path
from mathutils import Matrix,Vector
from collections import defaultdict
from functools import wraps
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
class LiveSpace:
    def __init__(self,s,code):
        self.s=s
        dg=bpy.context.evaluated_depsgraph_get()
        start=time.monotonic()
        corners=read(R09/'装配记录'/(code+'.json'))['bounds_xyz']
        self.low=np.array(corners[0])-7.;self.high=np.array(corners[1])+7.
        self.bin=defaultdict(list);self.block=3.3
        self.scount=0;self.saved=[]
        self.raw=0;bounds={}
        self.bound_clamp=0
        for leaf in dg.object_instances:
            obj=leaf.object
            if obj.type!='MESH' or not obj.data.polygons or obj.hide_render:continue
            mat=leaf.matrix_world.copy()
            self.raw+=1
            name=obj.as_pointer()
            if name not in bounds:
                bb=np.array([tuple(q)for q in obj.bound_box])
                a=bb.min(0);b=bb.max(0)
                bounds[name]=((a+b)/2,(b-a)/2,(b*b).sum()+float(a@a))
            c,r,hi=bounds[name]
            if leaf.is_instance:
                px,py,pz=mat.translation
                # Loose sphere around the local origin in case an asset's root is off centre.
                if hi<400:
                    limit=math.sqrt(hi)*sum(abs(mat[i][j])for i in range(3)for j in range(3))
                    if px+limit<self.low[0] or px-limit>self.high[0]or py+limit<self.low[1] or py-limit>self.high[1]:continue
            w=np.array(mat)
            mid=w[:3,:3]@c+w[:3,3];rad=np.abs(w[:3,:3])@r
            lo=mid-rad-.002;high=mid+rad+.002
            if np.any(high<self.low) or np.any(lo>self.high):continue
            inv=mat.inverted_safe()
            # Each instance is kept as an exact transform to its actual source triangles.
            found=(obj.original,mat,inv,inv.to_3x3(),inv.to_3x3().transposed(),lo.tolist(),high.tolist())
            m=np.floor(np.maximum(lo,self.low)/self.block).astype(int)
            h=np.floor(np.minimum(high,self.high)/self.block).astype(int)
            for x in range(m[0],h[0]+1):
                for y in range(m[1],h[1]+1):self.bin[x,y].append(found)
            self.scount+=1
        print('lamp scene index',code,self.raw,self.scount,round(time.monotonic()-start,2),flush=True)
        self.count=0;self.hit=0;self.invalid=0;self.errors=[];self.calibration=[]
    def ray_cast(self,dg,origin,direction,distance):
        self.count+=1
        target=origin+direction*distance
        x,y=math.floor(origin.x/self.block),math.floor(origin.y/self.block)
        if math.floor(target.x/self.block)!=x or math.floor(target.y/self.block)!=y or any(min(a,b)<u or max(a,b)>v for a,b,u,v in zip(origin,target,self.low,self.high)):
            self.bound_clamp+=1
            return self.s.ray_cast(dg,origin,direction,distance=distance)
        limit=distance+.000001
        winner=None
        startx,starty,z0=origin
        lowz=min(z0,target.z);highz=max(z0,target.z)
        for obj,mat,inv,rotate,norm,lo,hi in self.bin[x,y]:
            if max(startx,target.x)<lo[0] or min(startx,target.x)>hi[0] or max(starty,target.y)<lo[1] or min(starty,target.y)>hi[1] or lowz>hi[2] or highz<lo[2]:continue
            step=rotate@direction
            localmax=step.length*limit
            if localmax<1.e-8:continue
            ok,p,n,face=obj.ray_cast(inv@origin,step.normalized(),distance=localmax,depsgraph=dg)
            if not ok:continue
            world=mat@p
            gap=(world-origin).length
            if gap<=limit:
                limit=gap;winner=(True,world,(norm@n).normalized(),face,obj,mat)
        if winner:self.hit+=1
        outcome=winner or (False,Vector((0.,0.,0.)),Vector((0.,0.,0.)),-1,None,Matrix.Identity(4))
        if self.count in [1,19,143]:
            raw=self.s.ray_cast(dg,origin,direction,distance=distance)
            tested=int(bool(raw[0]))==int(bool(outcome[0]))
            dev=(raw[1]-outcome[1]).length if raw[0]and outcome[0]else 0.
            tested=bool(tested and dev<.001)
            self.calibration.append(dict(n=self.count,matched=tested,distance_deviation_m=dev,original=raw[4].name if raw[0]else None,indexed=outcome[4].name if outcome[0]else None))
            if not tested:
                self.errors.append(self.calibration[-1])
                raise ValueError(('indoor index does not match full scene',self.errors))
        return outcome
    def __getattr__(self,k):return getattr(self.s,k)
    def report(self,code):
        return dict(code=code,queries=self.count,hits=self.hit,all_instances=self.raw,nearby=self.scount,
                   outside_index=self.bound_clamp,checked=self.calibration,errors=self.errors,passed=bool(self.count and not self.errors))
class Bind:
    def __init__(self,s,code,module,key):
        self.s=s;self.code=code;self.m=module;self.key=key
    def __enter__(self):
        self.proxy=LiveSpace(self.s,self.code);self.back=getattr(self.m,self.key)
        @wraps(self.back)
        def use(scene,*args,**kwargs):
            if scene!=self.s:raise ValueError('wrong active scene')
            return self.back(self.proxy,*args,**kwargs)
        setattr(self.m,self.key,use)
        return self.proxy
    def __exit__(self,*args):
        setattr(self.m,self.key,self.back)
