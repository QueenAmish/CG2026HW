from pathlib import Path
import bpy,sys,os,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
from probe19 import xyz
from base19 import note
def run():
    photos=['wood_table_001','rosewood_veneer1','denim_fabric_03','granite_tile','concrete_floor_worn_001','granular_concrete','concrete_wall_004','clay_plaster','red_brick_03','brick_wall_11','white_stucco_02','concrete_tile_facade']
    name=['木石长凳 · ','北面分砌砖皮 · L1','公共校道 · 分材实铺 0266','逸仙路 · 右岸横展 · 主干','R17_Out_000004_000','124 · 入口广场','北校道至踏步短接铺装','北门实心石阶与埋入承梁','R17_Out_000129_000','R17_Out_000139_000','R17_Out_000067_000']
    with bpy.data.libraries.load(str(target197),link=False)as (src,to):
        to.objects=[k for k in src.objects if k.startswith(tuple(name))]
        to.images=[k for k in src.images if k.split('-')[0]in photos and k.endswith('.jpg')]
    for o in to.objects:bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    stamps={}
    for i in to.images:
        p=T8/i.name
        if i.packed_file:
            p.write_bytes(i.packed_file.data);stamps[i.name]=sha(p)
    dump(T8/'scans.json',stamps)
    cases=[]
    for ix,o in enumerate(to.objects):
        m=o.data;v=xyz(o)
        f=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',f);st=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',st)
        mi=st.copy();m.polygons.foreach_get('material_index',mi)
        it=dict(v=v,loop=f,st=st,mi=mi,mw=np.array(o.matrix_world))
        if m.uv_layers.active:
            uv=np.empty((len(m.loops),2),'f');m.uv_layers.active.data.foreach_get('uv',uv.ravel());it['uv']=uv
        np.savez(T8/f'geo{ix}.npz',**it)
        cases.append([ix,o.name,[t.name for t in m.materials],len(v),list(m.attributes.keys())])
    dump(T8/'cases.json',cases);note('read',len(stamps),len(cases))
if __name__=='__main__':run()
