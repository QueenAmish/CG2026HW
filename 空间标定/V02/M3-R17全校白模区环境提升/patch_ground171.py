"""Recover exact, visible nearby surfaces, fixture anchors and high-polygon doorway faces."""
from pathlib import Path
import sys,bpy,math,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from director17 import import_groups
CAPTURE=TEMP/'联合景观.blend'
areas={'348':(116.,231.,142.3,279.),'161':(640.,305.,678.,324.4),'609':(-460.,-449.,-381.,-368.2),
       '306':(118.,-126.,161.,-75.),'301':(542.,-78.,631.,-10.),'东湖':(471.,-131.,597.,-50.)}
codes={'348':'000291','161':'000283','609':'000218','306':'000091','301':'000295'}
def unpack():
    signature=digest(CAPTURE)
    stage='两湖与校道合并复验.json' if CAPTURE.name=='两湖与校道.blend'else'联合景观合并复验.json'
    assert signature==read(VER/stage)['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(CAPTURE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    root_lists={k:[]for k in areas}; allmeta={k:[]for k in areas}; kits={k:{} for k in areas}
    sites=read(VER/stage)['site_collections']
    for root in s.collection.children:
        if root.name not in sites:continue
        for o in root.all_objects:
            if o.type!='MESH'or o.hide_render:continue
            role=o.get('r17_garden_role')or o.get('r17_north_role','')
            if role in ('tree_point_instances','archived_broadleaf','hero_tree_instance','palms'):
                points=get_xyz(o) if role!='hero_tree_instance'else np.array([tuple(o.matrix_world.translation)])
                for zone,(l,b,r,t)in areas.items():
                    inds=np.flatnonzero((points[:,0]>l-1)&(points[:,0]<r+1)&(points[:,1]>b-1)&(points[:,1]<t+1))
                    for j in inds:
                        mask=any(u.domain=='POINT'and u.data_type=='BOOLEAN' and any(word in u.name for word in ('omit','skip','hide','mask')) and u.data[j].value for u in o.data.attributes)
                        root_lists[zone].append((o.name,role,int(j),points[j],bool(mask)))
                continue
            if '园林'in root.name or not o.data.polygons:continue
            if o.get('r17_garden_role')or role:continue
            bounds=np.array([o.matrix_world@Vector(f)for f in o.bound_box]);bot=bounds.min(0);top=bounds.max(0)
            using=[z for z,(l,b,r,t) in areas.items()if l<top[0]and r>bot[0] and b<top[1]and t>bot[1]and bot[2]<30.]
            if not using:continue
            m=o.data;m.calc_loop_triangles();points=get_xyz(o);f=pull(m.loop_triangles,'vertices','i',3)
            tri=points[f];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            pick=normal[:,2]>1.e-7
            idx=pull(m.loop_triangles,'material_index','i');tags=[q.material.name if q.material else '无' for q in o.material_slots]
            for z in using:
                l,b,r,t=areas[z]
                chosen=pick&(tri[:,:,0].min(1)<r)&(tri[:,:,0].max(1)>l)&(tri[:,:,1].min(1)<t)&(tri[:,:,1].max(1)>b)
                if not chosen.any():continue
                i=len(allmeta[z]);kits[z]['p'+str(i)]=tri[chosen];kits[z]['m'+str(i)]=idx[chosen]
                allmeta[z].append([cid(o),o.name,root.name,tags])
    rows=read(ROOT/'公共设施/现场落位.json')['objects']
    for z in areas:
        bundle=PLAN/(z+'周边地表.npz');np.savez_compressed(bundle,**kits[z])
        l,b,r,t=areas[z];unit=codes.get(z)
        lights=[q for q in rows if l<=q['xy'][0]<=r and b<=q['xy'][1]<=t]
        write(PLAN/(z+'周边地表.json'),{'area':areas[z],'code':unit,'source':signature,'sha':digest(bundle),
           'objects':allmeta[z],'trees':root_lists[z],'furniture':lights})
        print(z,len(allmeta[z]),len(root_lists[z]),len(lights),flush=True)
if __name__=='__main__':
    if 'forests'in sys.argv:
        areas={'西湖园林':(-533.,-449.,-382.,-323.),'东湖园林':(435.,-153.,630.,-36.),'西廊园林':(105.,224.,166.,303.)}
        CAPTURE=TEMP/'两湖与校道.blend'
    unpack()
