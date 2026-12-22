"""R16.2 room objects. Identify actual support faces again in the combined district files."""
from pathlib import Path
import sys,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
sys.path.insert(0,str(R16/'生活细节'))
import props162
from ground17 import pull
class Support:
    def __init__(self,scene,records):
        selected={}
        for row in records:
            b=row['part'][-6:];selected.setdefault(b,set()).update(row['support'])
        self.by={}
        for b,ids in selected.items():
            normal=read(ROOT/'装配/构件定位'/(b+'.json.gz'))
            for name,entries in normal['parts'].items():
                col=next(x for x in bpy.data.collections if x.name==name)
                for key,role,mesh,start,count,fs,num,room in entries:
                    if key not in ids:continue
                    ob=col.objects[mesh];me=ob.data
                    pts=pull(me.vertices,'co','f',3)[start:start+count]@np.array(ob.matrix_world.to_3x3()).T+np.array(ob.matrix_world.translation)
                    me.calc_loop_triangles()
                    pi=pull(me.loop_triangles,'polygon_index','i')
                    face_ix=(pi>=fs)&(pi<fs+num)
                    f=pull(me.loop_triangles,'vertices','i',3)[face_ix]-start
                    assert f.min()>=0 and f.max()<count
                    tree=BVHTree.FromPolygons(pts.tolist(),f.tolist(),all_triangles=True)
                    self.by[(b,key)]=(tree,pi[face_ix],mesh)
    def height(self,row,x,y,around):
        lower,upper=around;found=[]
        for k in row['support']:
            entry=self.by.get((row['part'][-6:],k))
            if not entry:continue
            tree,ix,_=entry
            p,n,i,d=tree.ray_cast((x,y,upper),(0.,0.,-1.),upper-lower)
            if p is not None and n.z>.72:found.append((float(p.z),k,int(ix[i]),float(n.z)))
        return max(found,default=None,key=lambda h:h[0])
def select(scene):
    active={c.name for c in bpy.data.collections}
    return [r for r in props162.rows() if r['part'].startswith('SYSU-SC-DRAFT-PART-') and 'R17_In_'+r['part'][-6:] in active]
def from_placement(scene):
    records=select(scene)
    support=Support(scene,records)
    root=bpy.data.collections.new('R17 · 北区室内生活细节')
    scene.collection.children.link(root)
    for r in records:
        obj=props162.seat(r,support)
        root.objects.link(obj)
    scene.view_layers[0].update()
    return review(scene)
def review(scene):
    records=select(scene);support=Support(scene,records)
    by={cid(o):o for o in scene.objects if cid(o).startswith(props162.PREFIX)}
    err=[];points=[];details=[]
    for row in records:
        obj=by[props162.PREFIX+row['id']];shift=[]
        for p in props162.contact_points(row):
            x,y,_=obj.matrix_world@Vector((*p,0.))
            probe=support.height(row,x,y,row['probe_m'])
            assert probe is not None,(cid(obj),x,y)
            success,co,n,ix=obj.ray_cast((p[0],p[1],-.16),(0.,0.,1.),distance=.3)
            if not success:
                err.append([cid(obj),'no contact',p]);continue
            dz=float((obj.matrix_world@co).z-probe[0]);shift.append(dz);points.append(dz)
            if abs(dz)>.025:err.append([cid(obj),'separation',dz])
        details.append(dict(id=cid(obj),support=row['support'],dz=shift))
    return dict(passed=not err and len(records)==len(by),components=len(records),probes=len(points),
             max_error_m=max(map(abs,points),default=0.),issues=err,details=details)
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    for b in ['000010','000011','000037','000038']:
        with bpy.data.libraries.load(str(ROOT/'装配/实网格'/(b+'.blend')),link=True) as (_,t):t.collections=['R17_Out_'+b,'R17_In_'+b]
        for c in t.collections:s.collection.children.link(c)
    s.view_layers[0].update()
    proof=from_placement(s)
    write(QA/'北区桌面与器物.json',proof)
    print(proof['components'],proof['probes'],proof['max_error_m'],proof['issues'][:8],flush=True)
    assert proof['passed']
