import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from mathutils import Vector
def collect(path,tag):
 s=op(path);s.view_layers[0].update()
 d=bpy.context.evaluated_depsgraph_get();parts={};owners=[];lines=[];lookup={}
 for ob in s.objects:
    if ob.type!='MESH'or ob.hide_render:continue
    k=str(cid(ob))
    if ob.name.startswith('YD.') or ('英东运动场.blend' in (ob.library.filepath if ob.library else '')):
        ev=ob.evaluated_get(d);m=ev.data
        if not m or not len(m.polygons):continue
        v=xyz(ev);m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
        key='t'+str(len(parts));parts[key]=v[f];owners.append(dict(key=k,name=ob.name,index=key,lo=v.min(0),hi=v.max(0),attrs=list(ob.keys())[:6]))
    if (ob.get('r17_garden_role')in ('tree_point_instances','ground_point_instances')or ob.get('r17_north_role')or k.startswith(('R172/PLANT/','R182/PLANT/','R185/PLANT/'))):
        v=xyz(ob);ix=(v[:,0]>248)&(v[:,0]<455)&(v[:,1]>-269)&(v[:,1]<-115)
        if tag=='final' and 'r185_hold'in ob.data.attributes:
            blocked=np.empty(len(v),bool);ob.data.attributes['r185_hold'].data.foreach_get('value',blocked);ix&=~blocked
        if not ix.any():continue
        lib=ob.library.filepath if ob.library else 'local'
        rec=dict(k=k,lib=lib,name=ob.name,role=ob.get('r17_garden_role'),n=len(v),attributes=[p.name for p in ob.data.attributes])
        rec['points']=[[int(j),*list(v[j])]for j in np.where(ix)[0]];lines.append(rec)
 np.savez_compressed(WORK/(tag+'-seat.npz'),**parts);write(WORK/(tag+'-seat.json.gz'),dict(seats=owners,anchors=lines))
 print('seat',len(owners),len(lines),flush=True)
 # Actual trunk triangles, including tapering branches, for low-level collision tests.
 geometry={};instances=[]
 for row in d.object_instances:
    if not row.is_instance:continue
    m=row.object
    if m.type!='MESH' or not m.data:continue
    xyz0=row.matrix_world.translation
    if not (247<xyz0.x<460 and -266<xyz0.y<-116):continue
    g=m.data;k=g.as_pointer()
    if k not in lookup:
        lookup[k]=None
        if not (100<len(g.vertices)<160000):continue
        if not any(t and t.get('r184_bark')for t in g.materials):continue
        pts=np.empty((len(g.vertices),3),'f');g.vertices.foreach_get('co',pts.ravel())
        if np.ptp(pts[:,2])<2. or pts[:,2].min()>1.:continue
        g.calc_loop_triangles();tri=np.empty((len(g.loop_triangles),3),'i');g.loop_triangles.foreach_get('vertices',tri.ravel())
        name='g'+str(len(geometry))
        geometry[name]=pts[tri];lookup[k]=name
    if lookup[k]:instances.append(dict(data=lookup[k],source=m.name,parent=row.parent.name if row.parent else None,matrix=np.asarray(row.matrix_world)))
 write(WORK/(tag+'-wood.json'),instances);np.savez_compressed(WORK/(tag+'-wood.npz'),**geometry)
 print('wood',len(instances),len(geometry))
if __name__=='__main__':
 k=sys.argv[-1];collect(MAIN if k=='final'else SOURCE,k)
