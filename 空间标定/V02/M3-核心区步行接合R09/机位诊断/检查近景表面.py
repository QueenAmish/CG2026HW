from pathlib import Path
import sys, bpy, bmesh, json, math
from mathutils import Vector
root = Path.cwd()
scene = root/'中山大学南校园_全校园环境R09.blend'
asset = root/'建筑库/000284.blend'
idx=json.loads((root/'R09场景装配索引.json').read_text('utf8'))
a=Vector((207.,234.4,25.9))
b=Vector((194.7,247.5,16.6))
print('REVIEW_CAMERA', list(a+(a-b).normalized()*65.))
wanted={'SITE.N_ENTRY_TREADS','SITE.E_ENTRY_TREADS','SITE.NORTH_APPROACH','SITE.NORTH_FRONT_CROSS','SITE.EAST_APPROACH','SITE.EAST_FRONT_CROSS','ENTRY.N_STONE_PORCH','continuous_stone_paving_at_both_stair_toes'}
for file, key in ((asset,'Exterior_000284'),(scene,idx['local_exterior_overrides']['000291']['name'])):
    with bpy.data.libraries.load(str(file), link=False) as (src, dst):
        dst.collections=[key]
    for obj in dst.collections[0].all_objects:
        cid=obj.get('component_id')
        if cid not in wanted: continue
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.normal_update()
        count=0
        reversed_count=0
        islands=[]
        pending=set(bm.faces)
        while pending:
            face=pending.pop()
            stack=[face]
            seen=[face]
            while stack:
                f=stack.pop()
                for edge in f.edges:
                    for neighbor in edge.link_faces:
                        if neighbor in pending:
                            stack.append(neighbor)
                            seen.append(neighbor)
                            pending.remove(neighbor)
            count+=1
            zmax=max(v.co.z for f in seen for v in f.verts)
            near=[f for f in seen if abs(f.calc_center_median().z-zmax)<.001 and abs(f.normal.z)>.5]
            if near and near[0].normal.z<0: reversed_count+=1
        print('CHECK',cid,len(bm.faces),'closed', all(e.is_manifold for e in bm.edges),'vol',round(bm.calc_volume(signed=True),6),'islands',count,'inverted',reversed_count,'smooth',sum(p.use_smooth for p in obj.data.polygons),flush=True)
        bm.free()

