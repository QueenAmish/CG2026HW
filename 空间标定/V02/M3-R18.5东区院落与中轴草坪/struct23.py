import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
def inspect(p):
 s=op(p)
 for ob in s.objects:
    k=str(cid(ob))
    if k.startswith(('R182/PLANT/20','R182/PLANT/21','R182/PLANT/22','R182/PLANT/23','R182/PLANT/24','R182/PLANT/04','R182/PLANT/01','R182/PLANT/03','R182/PLANT/00','R182/PLANT/05','R182/PLANT/09','R182/PLANT/11'))or(k=='R183/TURF'):
        g=ob.data
        print(k,ob.name,ob.library,'attr',[(a.name,a.data_type)for a in g.attributes if a.name[:1]!='.'])
        for md in ob.modifiers:
            if md.type!='NODES' or not md.node_group:continue
            ng=md.node_group;print('  GN',ng.name,ng.library,[(a.inputs['Collection'].default_value.name,len(a.inputs['Collection'].default_value.objects))for a in ng.nodes if a.bl_idname=='GeometryNodeCollectionInfo'])
            if k=='R183/TURF':continue
            print([(n.inputs['Name'].default_value,n.data_type)for n in ng.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute'][:14])
            for prop in ['plant_scale','plant_variant']:
                if prop not in g.attributes:continue
                v=np.array([tuple(d.vector) if 'scale'in prop else d.value for d in g.attributes[prop].data]);print(prop,np.round(np.percentile(v,[0,50,100],axis=0),3).tolist())
    if k in ('CAMPUS/TERRAIN/2/0/0','CAMPUS/TERRAIN/0/-1/0'):
        print(k,ob.data.users,[(j,a.link,a.material.name[:30])for j,a in enumerate(ob.material_slots)if a.material])
    if k=='R183/TURF':
        print('carrier',g.users,len(g.polygons))
        print([(a.name,a.type,a.domain)for a in g.attributes if False])
    if 'R17_Out_000129' in k:
        print(ob.name,[a.name for a in ob.data.attributes])
if __name__=='__main__':
 for p in [was(GREEN),was(GROUNDCOVER),was(GEO)]:inspect(p)
