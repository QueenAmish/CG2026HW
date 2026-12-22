import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sites191 import *
import verify19 as validator
def test():
 validator.final=updated
 validator.validate()
 s=bpy.context.scene
 G=groups(s);h=Surface(s);data=read(QA/'191实景树位.json')
 trees={o['r191_tree']:o for o in s.objects if o.get('r191_role')=='wood'}
 crowns={o['r191_tree']:o for o in s.objects if o.get('r191_role')=='shoots'}
 assert len(trees)==len(crowns)==len(data)
 dg=bpy.context.evaluated_depsgraph_get()
 posts={};collisions=[];bases=[]
 for k,o in sorted(trees.items()):
    row=data[k];p=Vector(row['point']);v=xyz(o)
    z,kind,*_=h.hit(p.x,p.y,only=['soil'])
    mesh=o.data
    where=np.linalg.norm(v[:,:2]-np.array(p[:2]),axis=1)<.42
    assert where.any()
    t=BVHTree.FromObject(o,dg)
    cross=0
    for a in np.arange(0,math.tau,.39):
        q=Vector((math.cos(a),math.sin(a),0))
        for alt in [-.028,.045]:
            start=p+q*1.38+Vector((0,0,alt))
            if t.ray_cast(start,-q,1.42)[0]is not None:cross+=1
    v2=xyz(crowns[k]);b1=v.min(0);b2=v.max(0)
    bases.append(dict(index=k,seat_error=abs(z-p.z),radial_hits=cross,low=float(np.min(v[where,2])-p.z),crown_tips=len(v2),low_tip=float(v2[:,2].min()-p.z),high_tip=float(v2[:,2].max()-p.z)))
    for other in s.objects:
        if other.type!='MESH' or not (pid(other) or key(other) in ['R186/AXIS/roof','R186/AXIS/columns','R186/AXIS/bell']):continue
        if pid(other)not in [3,4,5,14,43,67,91,96,98,115,129,139,288,None]:continue
        if other not in posts:posts[other]=[bounds(other),None]
        bb,accel=posts[other]
        if not intersects(bb,[*b1,*b2]) or bb[5]<b1[2]+.85 or bb[2]>b2[2]:continue
        if accel is None:
            accel=BVHTree.FromObject(other,dg);posts[other][1]=accel
        mx=other.matrix_world
        if (np.abs(np.array(mx)-np.eye(4))>.00001).any():
            q=np.array(mx.inverted_safe());arr=v@q[:3,:3].T+q[:3,3]
            xt=BVHTree.FromPolygons(arr.tolist(),[x.vertices[:] for x in o.data.polygons])
        else:xt=t
        hits=xt.overlap(accel)
        bad=[x for x,y in hits if o.data.polygons[x].center[2]>p.z+.78]
        if bad:
            collisions.append([k,other.name,len(bad),list(o.data.polygons[bad[0]].center)])
    if k%8==0:note('checked',k,cross)
 report=dict(sha256=sha(updated),samples=bases,wood_intersections=collisions)
 dump(QA/'191树体回读.json',report)
 note('contact',len(collisions),collisions[:4],min(b['radial_hits']for b in bases),max(b['seat_error']for b in bases))
if __name__=='__main__':test()
