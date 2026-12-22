"""Film-only spatial streaming for the northern travel arc. Keep the complete authored master.
Separate depth prepass from construction. Discard unseen triangle ranges in this process only."""
from project162 import *
import bpy,bmesh,math,numpy as np
from mathutils import Vector
from site_support import world_vertices
def release_north(s,sector):
    left=sector==2
    prune=[];trimmed=0;materialcount=len(bpy.data.materials)
    for o in list(s.objects):
        if o.type not in ('MESH','LIGHT','CURVE','FONT'):continue
        k=key(o);part=str(o.get('part_id',''));role=o.get('role','')
        if o.type=='LIGHT':
            if o.data.type!='SUN':
                # In the morning a very small number of active lobby luminaires can be seen through glass.
                p=o.matrix_world.translation
                if not (left and 75<p.x<102 and 452<p.y<482 and p.z<14.):prune.append(o)
            continue
        b=np.asarray([o.matrix_world@Vector(v) for v in o.bound_box])
        lo=b.min(0);hi=b.max(0)
        if k.startswith('CAMPUS/R07/NORTH/'):continue
        if o.type!='MESH':continue
        if part.endswith(('000010','000037','000277')):prune.append(o);continue
        if part.endswith('000011') and role in ('furniture','sign','equipment','door','ceiling','fixture','stair','railing'):
            if hi[2]<7. or lo[2]>13.8 or (not left) or hi[0]<75.:
                if k not in ('front-chinese-letters','front-english-letters','lobby-department-lettering','east-lingnan-emblem'):prune.append(o);continue
        if k.startswith(('R13/TURF/','R10-T-','R10-U-','R12/PLANT/','R162/MICRO/SLOPE','R11/SITE/GROUND/359-','R162/SURFACE-LIFE/PAVEMENT/R11','R162/SURFACE-LIFE/PAVEMENT/R12')):
            prune.append(o);continue
        if hi[1]<411. or (hi[1]<446. and hi[0]<100.) or (hi[0]<43. and hi[1]<532.) or (lo[0]>253. and hi[1]<528. and left):
            prune.append(o);continue
        if k.startswith('R162/DISTANCE/') and '邻接低细节地表' not in k:continue
        # Preserve node instances only within each detail's real influence. Far soil
        # still uses the live habitat shader.
        if not o.data.polygons and o.modifiers and len(o.data.vertices)>350 and k.startswith(('R152/TURF/','R16/PLANTING/TURF/','R162/MICRO/','R162/SOIL/','R151/LANDSCAPE/UNDERSTORY/','R152/SHORE/UNDERSTORY/','R16/PLANTING/LOW/','R161/HABITAT/')):
            xyz=world_vertices(o)
            close=k.startswith(('R152/TURF/','R16/PLANTING/TURF/','R162/MICRO/','R162/SOIL/'))
            keep=(xyz[:,1]>(429. if left else 449.))&(xyz[:,1]<(527. if close else 715.))&(xyz[:,0]>(82. if close else 61.))&(xyz[:,0]<(177. if close else 240.))
            if not keep.any():prune.append(o);continue
            if np.mean(keep)>.91:continue
            prv=o.data;mesh=bpy.data.meshes.new(o.name+' · 路线')
            raw=np.empty(len(xyz)*3,'f');prv.vertices.foreach_get('co',raw)
            mesh.vertices.add(int(keep.sum()));mesh.vertices.foreach_set("co",raw.reshape(-1,3)[keep].ravel())
            for a in prv.attributes:
                if a.name.startswith('.') or a.domain!='POINT' or a.name=='position':continue
                if a.data_type not in ('INT','FLOAT','FLOAT_VECTOR','BOOLEAN'):raise ValueError((k,a.name,a.data_type))
                size=3 if a.data_type=='FLOAT_VECTOR' else 1;prop="vector" if size==3 else "value"
                A=np.empty(len(xyz)*size,{'INT':'i','BOOLEAN':'?'}.get(a.data_type,'f'));a.data.foreach_get(prop,A)
                mesh.attributes.new(a.name,a.data_type,'POINT').data.foreach_set(prop,A.reshape(-1,size)[keep].ravel())
            mesh.update();o.data=mesh
        elif len(o.data.polygons)>15000 and (k.startswith(('R16/WALK/','R16/SITE/NATIVE','R16/ROAD/PAVING/','R162/DISTANCE/邻接','R162/SURFACE-LIFE/PAVEMENT/'))):
            xyz=world_vertices(o)
            trim=(xyz[:,1]<417.)|((xyz[:,0]<42.)&(xyz[:,1]<512.))
            if trim.all():prune.append(o);continue
            if not trim.any():continue
            b=bmesh.new();b.from_mesh(o.data)
            marked=[v for v in b.verts if trim[v.index]]
            n=len(b.faces);bmesh.ops.delete(b,geom=marked,context='VERTS')
            trimmed+=n-len(b.faces);b.to_mesh(o.data);b.free();o.data.update()
    parents=set(o.parent for o in s.objects if o.parent)
    bpy.data.batch_remove(ids=list(set(prune)-parents))
    bpy.data.orphans_purge(do_recursive=True)
    s.view_layers[0].update()
    rec=dict(region=sector,culled_objects=len(prune),cropped_polygons=trimmed,
             remaining_polygons=sum(len(o.data.polygons) for o in s.objects if o.type=='MESH' and not o.hide_render),
             remaining_materials=len(bpy.data.materials),initial_materials=materialcount)
    print('north frustum',rec,flush=True);return rec
