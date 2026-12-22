import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
from mathutils import Vector
def scan(i=0,stage='base'):
 s=op(SOURCE25[i]if stage=='base' else ENTRY[i]);s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
 pts=[];rows=[];properties=[]
 for o in s.objects:
    k=str(cid(o));role=o.get('r17_garden_role')
    if o.type!='MESH' or o.hide_render:continue
    lib='local' if not o.library else Path(bpy.path.abspath(o.library.filepath)).name
    if not len(o.data.polygons)or role in ('ground_point_instances','tree_point_instances')or k.startswith(('R182/PLANT/','R172/PLANT/','R185/PLANT/','R186/PLANT/')):
        if not len(o.data.vertices):continue
        v=xyz(o);x,y,z=v.T
        j=np.where((((x>-113)&(x<57)&(y>11)&(y<89))|((x>194)&(x<315)&(y>506)&(y<643)))&(z>-1)&(z<30))[0]
        if not len(j):continue
        row=dict(k=k,n=o.name,lib=lib,role=role,idx=j.tolist(),v=v[j],mod=[m.name for m in o.modifiers],attr=[u.name for u in o.data.attributes],size=len(v))
        pts.append(row);continue
    bb=np.array([o.matrix_world@Vector(a)for a in o.bound_box]);lo=bb.min(0);hi=bb.max(0)
    if not isregion(lo,hi)or lo[2]>32 or hi[2]<0:continue
    row=dict(k=k,n=o.name,lib=lib,role=role,size=len(o.data.polygons),center=(lo+hi)/2,lo=lo,hi=hi)
    if k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05','R18/NETWORK/','R182/FLAGS/','R185/PAVE/','R186/AXIS/paving','R183/TURF','R171/TURF','R187/'))or '根'in o.name:
        ob=o if 'TURF'in k else o.evaluated_get(dg);v=xyz(ob);m=ob.data
        if not len(m.polygons):continue
        m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
        t=v[f];x,y,z=t.mean(1).T
        idx=((x>=-128)&(x<76)&(y>=-13)&(y<117))|((x>175)&(x<343)&(y>484)&(y<680))
        if not idx.any():continue
        pi=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',pi)
        mi=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',mi)
        name=stage+'_%04d.npz'%len(rows);np.savez_compressed(SCR/name,t=t[idx].astype('f'),mi=mi[idx],pi=pi[idx])
        row.update(file=name,attr=[(a.name,a.domain,a.data_type)for a in m.attributes],materials=[m.name if m else '' for m in m.materials],matrix=np.asarray(o.matrix_world),mod=[m.name for m in o.modifiers],col=[c.name for c in o.users_collection])
    rows.append(row)
 print('counts',len(pts),len(rows),flush=True)
 write(SCR/(stage+'.json.gz'),dict(points=pts,objects=rows))
if __name__=='__main__':scan()
