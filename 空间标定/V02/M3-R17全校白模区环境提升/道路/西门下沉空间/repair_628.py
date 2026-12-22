"""Bounded display-only repair between the signed 628 steps and inferred garage solids."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from west_common import HERE, PLAN, R17, WORK, read, sha, write
from west17 import STAIR, faces, identifier, location, matrix_of, world


SOURCE=R17/"建筑"/"材质库"/"000102.blend"
SOURCE_SHA="651d183a600e17d804447f6ec6af6db378c1377965d59d0cbe52a492acc4ccd0"
OUT=HERE/"000102西门净空派生材质库.blend"
RECEIPT=HERE/"628下行净空派生库回读.json"
INITIAL=WORK/"628净空原始构件指纹.json"
VISIBLE_GROUPS=("Exterior_000102","Interior_000102")
HISTORY="R17 628 原净空冲突构件 · 回退档案"
GUIDE="R17 628 下行净空显示收边"
DRIVE="site-west-garage-carriageway"
VERGE="site-west-garage-ramp-edge-walls"
LANDING_ID="R17/WEST/000102/PORTAL/LANDING-SCREEN"
TRIMMED=(DRIVE,VERGE)
SAFE=("L1-metro-independent-down-flight","L1-metro-rails-and-cheek-walls","L1-continuous-concrete-slab","site-metro-external-risers")
TRIM_BOX=(10.875,16.785,3.50,6.775)
LOWER_RETURN=(10.84,16.84,6.751,6.84,11.247,13.696)
TREAD_Z=(11.4833333,11.300)
Z_CAP=14.276


def arr(seq,key,shape,dtype):
    v=np.empty(shape,dtype=dtype)
    seq.foreach_get(key,v.ravel())
    return v


def candidates(scene):
    catalog={group.name:group for group in scene.collection.children_recursive}
    groups=[catalog.get(k) for k in VISIBLE_GROUPS]
    if any(g is None for g in groups):
        raise ValueError("628 完整支集缺少 Exterior 或 Interior 的原集合")
    by={}
    for group in groups:
        for obj in group.all_objects:
            if obj.type=="MESH" and not obj.hide_render:
                stable=identifier(obj)
                if stable in by and by[stable]!=obj:
                    raise ValueError(f"628 有重复活动构件 {stable}")
                by[stable]=obj
    if missing:=set((*TRIMMED,*SAFE))-by.keys():
        raise ValueError(f"628 已签名入口缺少实存构件 {sorted(missing)}")
    return groups,by


def object_state(obj,transform=None):
    mesh=obj.data
    h=sha256()
    if transform is None:
        points=world(obj)
    else:
        local=arr(mesh.vertices,"co",(len(mesh.vertices),3),"f4").astype(float)
        matrix=np.asarray(transform,dtype=float)
        points=local@matrix[:3,:3].T+matrix[:3,3]
    for a in (points,faces(mesh),arr(mesh.polygons,"material_index",len(mesh.polygons),"i4")):
        h.update(np.ascontiguousarray(a).tobytes())
    return {"world_and_slots":h.hexdigest(),"vertices":len(mesh.vertices),"faces":len(mesh.polygons),
            "slots":[s.material.name if s.material else None for s in obj.material_slots],
            "slot_link":[s.link for s in obj.material_slots]}


def location_mesh(name,points,polys,group):
    axes=matrix_of(read(PLAN))
    local=np.asarray(points,dtype=float)
    xyz=np.column_stack((location(local[:,:2],axes),local[:,2]))
    pivot=np.rint(xyz.mean(axis=0))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata((xyz-pivot).tolist(),[],polys)
    mesh.update()
    b=bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    b.to_mesh(mesh)
    b.free()
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    obj.location=pivot
    return obj


def cutter(scene):
    left,right,start,end=TRIM_BOX
    profile=((start,TREAD_Z[0]-.012),(3.814,TREAD_Z[0]-.012),(3.814,TREAD_Z[1]-.012),
             (end,TREAD_Z[1]-.012),(end,Z_CAP),(start,Z_CAP))
    points=[(u,v,z) for u in (left,right) for v,z in profile]
    faces_=[tuple(range(5,-1,-1)),tuple(range(6,12))]
    faces_.extend((i,k,k+6,i+6) for i in range(6) for k in [(i+1)%6])
    return location_mesh("628 · 临时净空体",points,faces_,scene.collection)


def material_state(obj):
    return [(s.link,s.material) for s in obj.material_slots]


def rebind(obj,saved):
    for i,(binding,material) in enumerate(saved):
        obj.material_slots[i].link=binding
        obj.material_slots[i].material=material


def sealed(mesh):
    b=bmesh.new()
    b.from_mesh(mesh)
    report={"open_edges":sum(len(e.link_faces)!=2 for e in b.edges),"vertices":len(b.verts),"faces":len(b.faces),
            "signed_volume_m3":float(b.calc_volume(signed=True))}
    b.free()
    return report


def trim_verge(obj):
    """Cut the south edge's overrun at one plane. The separated north edge is kept verbatim."""
    mesh=obj.data.copy()
    mesh.use_fake_user=False
    bm=bmesh.new()
    bm.from_mesh(mesh)
    origin,axis=matrix_of(read(PLAN))
    matrix=obj.matrix_world.copy()
    world_matrix=np.asarray(matrix,dtype=float)
    cutting_groups=[]
    remaining=set(bm.verts)
    while remaining:
        seed=remaining.pop()
        vertices={seed}
        pending=[seed]
        while pending:
            a=pending.pop()
            for edge in a.link_edges:
                b=edge.other_vert(a)
                if b in remaining:
                    remaining.remove(b)
                    vertices.add(b)
                    pending.append(b)
        xy=np.asarray([v.co[:] for v in vertices],dtype=float)@world_matrix[:3,:3].T+world_matrix[:3,3]
        uv=(xy[:,:2]-origin)@axis.T
        if uv[:,1].max()<4.0 and uv[:,0].min()<TRIM_BOX[0]<uv[:,0].max():
            edges={edge for v in vertices for edge in v.link_edges}
            faces_={f for v in vertices for f in v.link_faces}
            cutting_groups.append([*vertices,*edges,*faces_])
    position=location((TRIM_BOX[0],3.69),(origin,axis))
    point=matrix.inverted()@Vector((*position,13.6))
    normal=matrix.to_3x3().transposed()@Vector((*axis[0],0.))
    for faces_ in cutting_groups:
        cut=bmesh.ops.bisect_plane(bm,geom=faces_,dist=1.e-7,plane_co=point,plane_no=normal.normalized(),clear_outer=True)
        rim=[e for e in cut["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if not rim:
            raise ValueError("628 原推定边墙越界处未形成可验证闭合同一平面")
        closed=bmesh.ops.holes_fill(bm,edges=rim,sides=0)["faces"]
        for f in closed:
            donors=Counter(n.material_index for e in f.edges for n in e.link_faces if n!=f)
            if donors:
                f.material_index=donors.most_common(1)[0][0]
        bmesh.ops.recalc_face_normals(bm,faces=closed)
    if len(cutting_groups)!=2:
        raise ValueError(f"628 推定边墙实体与护管的越界数量变化 {len(cutting_groups)}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def crop_geometry(scene,obj,volume,archive,cap_material):
    if obj.modifiers:
        raise ValueError(f"628 原部件不少于一个修改器，先读实际网格项目 {identifier(obj)}")
    raw=obj.data
    state=object_state(obj)
    original_bind=material_state(obj)
    original=sealed(raw)
    memo=obj.copy()
    saved_matrix=obj.matrix_world.copy()
    memo.name="原模型归档 · "+identifier(obj)
    memo["r17_source_component_id"]=identifier(obj)
    memo["component_id"]="R17/WEST/000102/ARCHIVE/"+identifier(obj)
    memo["r17_display_origin"]="matched R17 signed 628 material model"
    memo["r17_source_matrix_world"]=json.dumps([list(row) for row in saved_matrix])
    memo.parent=None
    archive.objects.link(memo)
    memo.matrix_world=saved_matrix
    scene.view_layers[0].update()
    memo.hide_render=True
    raw.use_fake_user=True
    if identifier(obj)==VERGE:
        mesh=trim_verge(obj)
    else:
        mesh=boolean_content(scene,obj,volume,raw,original_bind)
    result=sealed(mesh)
    if not result["faces"] or result["open_edges"]>original["open_edges"]:
        raise ValueError(f"628 裁缘拓扑未闭合 {identifier(obj)}: 原 {original}, 裁体 {sealed(volume.data)}, 新 {result}")
    for i,material in enumerate(mesh.materials):
        if material is None:
            mesh.materials[i]=cap_material
    mesh.name="628 派生净空 · "+identifier(obj)
    obj.data=mesh
    rebind(obj,original_bind)
    obj["r17_source_mesh_before_landing_clip"]=raw.name
    obj["r17_source_library_sha256"]=SOURCE_SHA
    obj["r17_west_landing_revision"]="R17-WEST-628-DISPLAY-03"
    obj["r17_landing_clip_source"]=json.dumps({"old_mesh":raw.name,"archived_object":memo.name},ensure_ascii=False)
    return {"source":state,"result":object_state(obj),"source_edge_topology":original,"retained_edge_topology":result}


def boolean_content(scene,obj,volume,raw,original_bind):
    sculpt=raw.copy()
    sculpt.use_fake_user=False
    work=bmesh.new()
    work.from_mesh(sculpt)
    bmesh.ops.recalc_face_normals(work,faces=list(work.faces))
    work.to_mesh(sculpt)
    work.free()
    worker=bpy.data.objects.new("628 · 局部实体运算原件",sculpt)
    scene.collection.objects.link(worker)
    worker.matrix_world=obj.matrix_world.copy()
    for index,(_,material) in enumerate(original_bind):
        sculpt.materials[index]=material
    mod=worker.modifiers.new("仅裁原踏步和平台净空","BOOLEAN")
    mod.operation="DIFFERENCE"
    mod.solver="EXACT"
    mod.object=volume
    try:
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        mesh=bpy.data.meshes.new_from_object(worker.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        if not len(mesh.polygons):
            bpy.data.meshes.remove(mesh)
            mod.solver="MANIFOLD"
            bpy.context.view_layer.update()
            deps=bpy.context.evaluated_depsgraph_get()
            mesh=bpy.data.meshes.new_from_object(worker.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
    finally:
        bpy.data.objects.remove(worker,do_unlink=True)
        bpy.data.meshes.remove(sculpt)
    return mesh


def add_box(points,faces_,x0,x1,y0,y1,z0,z1):
    start=len(points)
    points.extend([(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))])
    faces_.extend(tuple(start+k for k in item) for item in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))


def finish_return(group,reference):
    points=[];indices=[]
    add_box(points,indices,*LOWER_RETURN)
    # Close the two shallow exposed slab edges beside the original landing.
    add_box(points,indices,10.811,10.895,4.485,6.751,11.216,12.340)
    add_box(points,indices,16.765,16.849,4.485,6.751,11.216,12.340)
    obj=location_mesh("628 · 下行平台口部的退后显示收边",points,indices,group)
    base=next((s.material for s in reference.material_slots if s.material),None)
    if base is None:
        raise ValueError("628 原踏面未找到可接续的实体饰面")
    obj.data.materials.append(base)
    obj["component_id"]=LANDING_ID
    obj["part_id"]="SYSU-SC-DRAFT-PART-000102"
    obj["entity_id"]="SYSU-SC-DRAFT-BLDG-000102"
    obj["geometry_revision"]="R17-WEST-628-DISPLAY-03"
    obj["evidence_state"]="inferred display"
    obj["source_record_id"]="same building signed lower platform back line; no external evidence for the room behind"
    obj["role"]="wall"
    return obj


def world_tree(items):
    vertices=[];polys=[];from_id=[];off=0
    for obj in items:
        vertex=world(obj);tri=faces(obj.data)
        vertices.extend(vertex.tolist());polys.extend((tri+off).tolist());off+=len(vertex)
        from_id.extend([identifier(obj)]*len(tri))
    return BVHTree.FromPolygons(vertices,polys,all_triangles=True),from_id


def floor_probes(by):
    basis=matrix_of(read(PLAN))
    origin,axis=basis
    candidate,labels=world_tree([by[i] for i in (STAIR,*TRIMMED)])
    stairs,only=world_tree([by[STAIR]])
    rows=[]
    for u in (11.02,11.37,12.62,13.81,15.10,16.30,16.65):
        for v in np.linspace(-1.141,6.718,64):
            p=(*location((u,v),basis),14.81)
            original=stairs.ray_cast(p,(0.,0.,-1.),9.)
            now=candidate.ray_cast(p,(0.,0.,-1.),9.)
            floor=float(original[0].z) if original[0] is not None else None
            new=float(now[0].z) if now[0] is not None else None
            rows.append({"uv":[u,float(v)],"first_mesh":labels[now[2]] if new is not None else None,
                         "stair_floor_m":floor,"first_height_m":new,"conflicting_support":new is None or floor is None or abs(new-floor)>.008})
    return rows


def original_stamps(by,exclude=()):
    return {key:object_state(o)["world_and_slots"] for key,o in by.items() if key not in exclude}


def protected_ramp_surfaces(by,archive):
    frame=matrix_of(read(PLAN))
    checked=[]
    for key in TRIMMED:
        old,_=world_tree([archive[key]])
        current,_=world_tree([by[key]])
        if key==DRIVE:
            controls=[(u,v) for u in (-6.,-.5,1.5,8.,10.60,17.0,22.0) for v in (3.75,4.2,6.5,7.25,8.08)]
        else:
            controls=[(u,v) for u in (.2,4.0,8.1,9.9,10.81) for v in (3.66,3.73,8.16,8.22)]
            controls.extend([(11.04,8.16),(11.50,8.22)])
        for u,v in controls:
            ray=(*location((u,v),frame),16.)
            baseline=old.ray_cast(ray,(0.,0.,-1.),9.)[0]
            final=current.ray_cast(ray,(0.,0.,-1.),9.)[0]
            if baseline is None or final is None:
                checked.append((key,u,v,None))
            else:
                checked.append((key,u,v,float(abs(final.z-baseline.z))))
    readings=[v for _,_,_,v in checked if v is not None]
    return {"controls":len(checked),"actual_surface_hits_paired":len(readings),"maximum_world_surface_difference_m":max(readings,default=None),
            "passed":len(readings)==len(checked) and max(readings,default=1.)<.001}


def restore_inferred_628(scene):
    archive=scene.collection.children.get(HISTORY)
    if archive is None:
        return False
    _,active=candidates(scene)
    versions={o.get("r17_source_component_id"):o for o in archive.objects}
    for key in TRIMMED:
        active[key].data=versions[key].data
        rebind(active[key],material_state(versions[key]))
        for field in ("r17_source_mesh_before_landing_clip","r17_source_library_sha256","r17_west_landing_revision","r17_landing_clip_source"):
            if field in active[key]:
                del active[key][field]
    for group in list(scene.collection.children_recursive):
        if group.name==GUIDE:
            for obj in list(group.objects):
                bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.collections.remove(group)
            break
    scene.view_layers[0].update()
    return True


def build(scene):
    if sha(SOURCE)!=SOURCE_SHA:
        raise ValueError("628 签名源材质库变化，停止派生")
    groups,by=candidates(scene)
    old=original_stamps(by,TRIMMED)
    before=floor_probes(by)
    archive=bpy.data.collections.new(HISTORY)
    archive.hide_render=True
    scene.collection.children.link(archive)
    working=bpy.data.collections.new(GUIDE)
    groups[0].children.link(working)
    volume=cutter(scene)
    clipped={}
    concrete=by[STAIR].material_slots[0].material
    try:
        for key in TRIMMED:
            clipped[key]=crop_geometry(scene,by[key],volume,archive,concrete)
    finally:
        bpy.data.objects.remove(volume,do_unlink=True)
    archive.hide_viewport=True
    end=finish_return(working,by[STAIR])
    scene.view_layers[0].update()
    after=floor_probes(by)
    stable=old==original_stamps(by,TRIMMED)
    if not stable or any(r["conflicting_support"] for r in after):
        raise ValueError("628 原净空仍与推定源坡或未验证的其他构件相交")
    data={"source_sha256":SOURCE_SHA,"preserved_active_component_geometry_and_bindings":old,"before_floor_probes":before,
          "after_floor_probes":after,"original_groups":list(VISIBLE_GROUPS),"clipped_components":clipped,
          "back_display_piece":identifier(end),"boundaries_local":{"volume_xy":TRIM_BOX,"rear_return":LOWER_RETURN},
          "source_components_visible_archive_count":len(archive.objects)}
    write(INITIAL,data)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
    print("628 saved",OUT.stat().st_size,sha(OUT),sum(r["conflicting_support"] for r in before),len(after),flush=True)


def verify(scene):
    work=read(INITIAL)
    _,by=candidates(scene)
    open_floor=floor_probes(by)
    immutable=original_stamps(by,(*TRIMMED,LANDING_ID))==work["preserved_active_component_geometry_and_bindings"]
    archive=scene.collection.children.get(HISTORY)
    archived_objects={o.get("r17_source_component_id"):o for o in archive.objects} if archive else {}
    archived={key:object_state(o,json.loads(o["r17_source_matrix_world"]))["world_and_slots"] for key,o in archived_objects.items()}
    matches_source=archived=={key:stat["source"]["world_and_slots"] for key,stat in work["clipped_components"].items()}
    if archive is not None:
        archive.hide_viewport=False
        bpy.context.view_layer.update()
    retained=protected_ramp_surfaces(by,archived_objects) if matches_source else {"passed":False}
    if archive is not None:
        archive.hide_viewport=True
        bpy.context.view_layer.update()
    materials=[im.name for im in bpy.data.images if im.source=="FILE" and not im.packed_file]
    total={"passed":immutable and matches_source and retained["passed"] and len(open_floor)==448 and not any(r["conflicting_support"] for r in open_floor) and
                    len(bpy.data.libraries)==0 and not materials,
           "preserved_original_mesh_and_material_index_count":len(work["preserved_active_component_geometry_and_bindings"]),
           "saved_sha256":sha(OUT),"saved_size_bytes":OUT.stat().st_size,"original_library_sha256":sha(SOURCE),
           "external_libraries":len(bpy.data.libraries),"unpacked_material_images":materials,"saved_groups":list(VISIBLE_GROUPS),
           "saved_near_tread_and_landing_probes":len(open_floor),"before_conflicts":sum(r["conflicting_support"] for r in work["before_floor_probes"]),
           "after_conflicts":sum(r["conflicting_support"] for r in open_floor),"historical_source_meshes_match":matches_source,
           "protected_active_meshes_match":immutable,"historical_saved_material_and_mesh_stamps":archived,
           "garage_outside_the_cut":retained,"clipped_components":work["clipped_components"],"display_return":LANDING_ID}
    write(RECEIPT,total)
    print(total,flush=True)
    if not total["passed"]:
        raise ValueError("628 西门净空派生材质库保存重开未通过")


if __name__=="__main__":
    {"build":build,"verify":verify}[sys.argv[-1]](bpy.context.scene)
