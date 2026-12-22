import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
def shell(path,tag):
 s=op(path)
 result=[]
 for k,ob in enumerate(bpy.data.objects):
    if ob.library or ob.type!='MESH' or 'R17_Out_'not in ob.name:continue
    m=ob.data;v=xyz(ob);m.calc_loop_triangles()
    tri=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',tri.ravel())
    sl=np.empty(len(tri),'i');m.loop_triangles.foreach_get('material_index',sl)
    cnt=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',cnt)
    md=[]
    for j,slot in enumerate(ob.material_slots):
        mat=slot.material
        md.append(dict(name=mat.name,link=slot.link,props=list(mat.keys()),rgba=list(mat.diffuse_color),number=int(sum(cnt==j))))
    result.append(dict(name=ob.name,vertex=len(v),polys=len(m.polygons),count=len(tri),mats=md,mods=[q.name for q in ob.modifiers],attributes=[q.name for q in m.attributes],matrix=np.asarray(ob.matrix_world),collections=[q.name for q in ob.users_collection]))
    np.savez_compressed(WORK/(tag+'-'+ob.name+'.npz'),v=v,f=tri,mi=sl,pc=cnt)
 write(WORK/(tag+'-objects.json'),result)
 print(tag,[(k['name'],k['vertex'],k['collections'])for k in result])
if __name__=='__main__':shell(was(HUA),'hallold')
