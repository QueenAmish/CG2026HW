import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
life=BASE21.parent/'全校高精度白模/批次21/000140_生命科学学院'
def extract():
 s=op(life/'model.blend');s.view_layers[0].update();data={};parts={}
 for o in s.objects:
    if o.type!='MESH':continue
    k=str(cid(o));g=o.data
    if '.PILASTERS'in k and 'L1'in k:
        x=xyz(o)
        print(k,len(x),x.min(0).round(3),x.max(0).round(3),flush=True)
        parts[k]=x
    if o.get('display_group')=='Site' or 'PLINTH'in k or 'BASE'in k and k.startswith('A.'):
        g.calc_loop_triangles();f=np.empty((len(g.loop_triangles),3),'i');g.loop_triangles.foreach_get('vertices',f.ravel());data[k]=xyz(o)[f]
 np.savez_compressed(WD/'140.npz',**parts);np.savez_compressed(WD/'140ground.npz',**data)
 print('keys',len(parts),len(data),list(data)[:8],flush=True)
 s=op(DIST/'装配/实网格/000140.blend')
 for o in s.objects:
    if o.type=='MESH' and o.name=='R17_Out_000140_000':
        g=o.data;g.calc_loop_triangles();v=xyz(o)
        f=np.empty((len(g.loop_triangles),3),'i');g.loop_triangles.foreach_get('vertices',f.ravel())
        mi=np.empty(len(f),'i');g.loop_triangles.foreach_get('material_index',mi)
        print(o.name,len(v),len(f),v.min(0),v.max(0),[m.name[:37] for m in g.materials][:19])
        np.savez_compressed(WD/'140full.npz',v=v,f=f,mi=mi,mats=[m.name for m in g.materials])
if __name__=='__main__':extract()
