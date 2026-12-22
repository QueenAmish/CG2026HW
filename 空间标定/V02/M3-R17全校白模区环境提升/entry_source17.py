"""Export the exact common display triangles in six entry neighbourhoods; this never loads an entire campus."""
from pathlib import Path
import sys, numpy as np,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from north_io17 import get_xyz,pull
DST=PRE/'校门阶';TMP=WORK/'校门阶'
MASTER=ROOT/'装配/校园连续地表.blend'
REGIONS={
 '010':(73.,349.,101.,390.),
 '037':(-8.,386.,56.,445.),
 '135':(-54.,-248.,-7.,-172.),
 '220':(-121.,-344.,-22.,-253.),
 '273':(121.,-451.,143.,-435.),
 '290':(468.,247.,491.,268.)}
KEYS=['/0/1','/-1/1','/-1/-1','/-1/-2','/0/-2','/1/1','/1/0']
def targets():
    return ['CAMPUS/TERRAIN'+t+'/'+str(j)for t in KEYS for j in (0,1)]
def extract():
    source=read(WORK/'环境构件索引.json.gz')
    dst={r['name']:r['id']for r in source if r['id']in targets()}
    assert digest(MASTER)==read(QA/'连续环境重开.json')['sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
    with bpy.data.libraries.load(str(MASTER),link=False)as(a,d):d.objects=list(dst)
    for o in d.objects:scene.collection.objects.link(o)
    scene.view_layers[0].update()
    data={};objects={}
    for i,o in enumerate(d.objects):
        name=cid(o);assert name==dst[o.name]
        xyz=get_xyz(o)
        m=o.data;m.calc_loop_triangles()
        ff=pull(m.loop_triangles,'vertices','i',3)
        ii=pull(m.loop_triangles,'polygon_index','i')
        slots=pull(m.polygons,'material_index','i')[ii]
        tag='T%02d'%i
        tri=xyz[ff]
        low=tri[:,:,:2].min(1);hi=tri[:,:,:2].max(1)
        mask=np.zeros(len(ff),bool)
        for w,z,y,t in REGIONS.values():
            mask|=(low[:,0]<y)&(low[:,1]<t)&(hi[:,0]>w)&(hi[:,1]>z)
        sub=tri[mask]
        data[tag+'tri']=sub;data[tag+'mat']=slots[mask];data[tag+'poly']=ii[mask]
        objects[name]=dict(tag=tag,name=o.name,slots=[s.name for s in o.material_slots],n=len(ff),npoly=len(m.polygons),
          region_faces=len(sub),is_road=name.endswith('/1'),worldmatrix=np.asarray(o.matrix_world))
    DST.mkdir(exist_ok=True);TMP.mkdir(exist_ok=True)
    np.savez_compressed(TMP/'邻接实网.npz',**data)
    write(DST/'地域与母件.json',dict(source=digest(MASTER),area=REGIONS,objects=objects,selected=digest(TMP/'邻接实网.npz')))
    print('selected',len(objects),sum(r['region_faces']for r in objects.values()),flush=True)
if __name__=='__main__':extract()
