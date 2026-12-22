"""Recover actual supports and reserved hard areas. Use a separate planting model, no change to terrain."""
import bpy,numpy as np,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from metrics17 import mem
HANDOFF=PLAN/'低草实面.npz'
def capture(file= SURF):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    active={x.name for x in s.collection.children if not x.hide_render and x.name not in
        ['R17 · 全校园林','R17 · 北湖及岭南松园湖标志群落','R17 · 北门校外两翼林团','Building_Massing']}
    seen={};grass=[];wet=[];reserved=[];foliage=[]
    for group in s.collection.children:
        if group.name not in active:continue
        for o in group.all_objects:
            if o.type!='MESH' or o.hide_render or o.hide_viewport or o in seen or not o.data.polygons:continue
            if o.get('r17_garden_role') or o.get('r17_north_role'):continue
            k=cid(o)
            tags=[m.material.get('r171_surface','')if m.material else ''for m in o.material_slots]
            info=[(m.material.name,m.material.get('r17_road_family',''))if m.material else ('','') for m in o.material_slots]
            kind=o.get('r17_bank_surface') or o.get('r17_extra_surface_kind') or o.get('r17_contact_surface_kind')or''
            direct=k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05','CAMPUS/R06','R17/NORTH/JOIN','CAMPUS/R17/','R11/PAVING','R12/ROAD','R03-CAMPUS','SYSU-SC/B3A-01','R152/SHORE','R15/CONTEXT/','R17/BANK'))
            direct=direct or k.startswith(('R171/ROAD/','R17/LINGNAN/','R17/EAST-LAKE/','R171/000291/','R171/161/'))
            direct=direct or k.startswith(('R171/BRIDGE/','CAMPUS/R17/BRIDGE/'))
            if o.get('r17_east_lake_shore_kind')=='plant' or k.startswith('R171/WET-EAST/'):continue
            if not (direct or kind or any(tags)):continue
            seen[o]=dict(id=k,group=group.name,role=kind,entries=[])
            m=o.data;verts=get_xyz(o)
            m.calc_loop_triangles();tri=verts[pull(m.loop_triangles,'vertices','i',3)]
            mat=pull(m.loop_triangles,'material_index','i')
            n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            up=n[:,2]>1.e-5;natural=up&(n[:,2]>.76*np.linalg.norm(n,axis=1))
            for j,role in enumerate(tags):
                use=mat==j
                if not (use&up).any():continue
                name,family=info[j]
                soil=role in ('verified_soft','soft_bank','mixed_ground_inferred') or kind in ('soft','bank','grass','soil')and any(word in name for word in ('地表','草','落叶','土地','湿润','缓岸','根区'))
                if role.startswith('road_'):soil=False
                if kind in ('hard','paving','bank_stone','water','stone') or '运动' in name:soil=False
                water=family.startswith('water:') or kind=='water' or ('水面' in name or '水体' in name)and'岸' not in name
                if water:soil=False
                if soil:
                    layer=use&natural
                    if not layer.any():continue
                    grass.append(tri[layer].astype('f'))
                    part=2 if role=='mixed_ground_inferred' else 1 if kind in ('bank','soft')or any(w in name for w in ('岸','透水','湿脚'))else 0
                    wet.append(np.full(layer.sum(),part,'uint8'))
                    label='sward'+str(part)
                else:
                    label='water' if water else 'reserved';layer=use&up
                    if not layer.any():continue
                    # A compact blocker mesh under the plant instances. No part can be seen or cast into the scene.
                    reserved.append(tri[layer,:,:2].astype('f'))
                seen[o]['entries'].append(dict(name=name,layer=label,slot=j,faces=int(layer.sum()),surface_m2=float(n[layer,2].sum()*.5)))
    for o in s.objects:
        role=o.get('r17_garden_role')or o.get('r17_north_role')
        if role in ['tree_point_instances','archived_broadleaf','palms'] and not o.hide_render:
            p=get_xyz(o)
            foliage.extend(p[:,:2].tolist())
        elif role=='hero_tree_instance':foliage.append(o.matrix_world.translation[:2])
    # Exact on-slope patches, no duplicated visible ground.
    base=np.concatenate(grass);reservations=np.concatenate(reserved)
    wet=np.concatenate(wet)
    np.savez_compressed(HANDOFF,base=base,cases=wet,hard=reservations,canopies=np.asarray(foliage,dtype='f'))
    rec=dict(items=list(seen.values()),source_sha=digest(file),source_file=file.name,cache=digest(HANDOFF),
        candidates=len(base),blocked=len(reservations),classes=np.bincount(wet),canopy_samples=len(foliage))
    write(PLAN/'原地被控制.json',rec)
    print('live grade',base.shape,reservations.shape,np.bincount(wet),len(foliage),mem(),flush=True)
if __name__=='__main__':
    latest=TEMP/'联合景观.blend'
    if 'joined' in sys.argv:
        src=TEMP/'两湖与校道.blend';proof=read(VER/'两湖与校道合并复验.json')
        assert proof['passed'] and digest(src)==proof['sha256']
        capture(src)
    elif 'micro' in sys.argv:
        src=TEMP/'根土和花境.blend';proof=read(VER/'草土层合并复验.json')
        assert proof['passed'] and digest(src)==proof['sha256']
        capture(src)
    elif 'latest' in sys.argv:
        source=read(VER/'联合景观合并复验.json')
        assert source['passed'] and digest(latest)==source['sha256']
        capture(latest)
    else:capture()
