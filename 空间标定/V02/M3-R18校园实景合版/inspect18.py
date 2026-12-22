import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
def collect():
 ret={}
 for f in FILES:
    if '实网格' not in f and '新增入图库' not in f:continue
    s=op(REV/f);code0=Path(f).stem
    layers={}
    for c in bpy.data.collections:
        if '_Out_' not in c.name and '_In_' not in c.name:continue
        mats=collections.defaultdict(lambda:[0,0,0,0,0])
        for o in c.all_objects:
            if o.type!='MESH' or not len(o.data.polygons):continue
            m=o.data;n=len(m.polygons)
            k=np.empty(n,'i');a=np.empty(n,'f');norm=np.empty((n,3),'f')
            m.polygons.foreach_get('area',a);m.polygons.foreach_get('material_index',k);m.polygons.foreach_get('normal',norm.ravel())
            for j in np.unique(k):
                if j>=len(o.material_slots):continue
                mat=o.material_slots[j].material
                if mat is None:continue
                v=k==j
                info=mats[mat.name];info[0]+=int(v.sum());info[1]+=float(a[v].sum());info[2]+=float(a[v&(abs(norm[:,2])<.05)].sum());info[3]+=float(a[v&(norm[:,2]>.68)].sum());info[4]+=int((v&(a>.4)).sum())
        layers[c.name]=sorted([dict(name=k,source=getattr(bpy.data.materials[k].get('r17_source_surface'),'name',k),faces=n,area=round(a,2),vertical=round(w,2),upper=round(u,2),large_faces=l,color=list(bpy.data.materials[k].diffuse_color)[:3])for k,(n,a,w,u,l)in mats.items()],key=lambda r:-r['area'])
    ret[code0]=layers
    if len(ret)%20==0:print(len(ret),flush=True)
 write(CHECK/'原材质逐面.json.gz',ret)
if __name__=='__main__':collect()
