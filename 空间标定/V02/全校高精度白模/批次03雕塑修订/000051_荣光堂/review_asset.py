"""Inspect a photographed-bust candidate and replace only the registered sculpture."""

import argparse
import hashlib
import json
import math
import shutil
import sys
from array import array
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/"批次03"/HERE.name
SHARED=HERE.parents[1]/"共享"
ROOM="L1-HISTORY"
BASE_COMPONENT="L1-HISTORY.zhong_portrait_pedestal.stone_light"
ACTIVE_COMPONENT="L1-HISTORY.zhong_rongguang.portrait"
REVIEW_SOURCE="RG-TRIPO-BUST-01"
CORROBORATION="RG-LN188-BUST"
HEIGHT=.766
SEAT_EMBED=.001


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def basis_of(data):
    a,b=data["basis"]["origin_xy"]
    u=data["basis"]["local_east"]
    v=data["basis"]["local_north"]
    return Matrix(((u[0],v[0],0.,a),(u[1],v[1],0.,b),(0.,0.,1.,0.),(0.,0.,0.,1.)))


def open_original():
    anchor=read(HERE/"输入与锚点.json")["anchor"]
    if sha(OLD/"model.blend")!=anchor["old_blend_sha256"]:
        raise ValueError("The accepted Rongguang file changed")
    bpy.ops.wm.open_mainfile(filepath=str(OLD/"model.blend"),load_ui=False)
    return read(OLD/"model.json"),anchor


def components():
    return {obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"}


def record_hash(objects,exceptions):
    digest=hashlib.sha256()
    for key,obj in sorted(objects.items()):
        if key in exceptions:
            continue
        meta={k:obj.get(k) for k in ("part_id","component_id","source_ids_json","room_id","level_id","walk_role","evidence_state")}
        digest.update(json.dumps([meta,list(map(list,obj.matrix_world))],sort_keys=True,ensure_ascii=False).encode("utf-8"))
        digest.update(json.dumps([len(obj.data.vertices),len(obj.data.polygons),len(obj.data.loops)]).encode("ascii"))
        for group,field,width,dtype in ((obj.data.vertices,"co",3,"f"),
                                     (obj.data.loops,"vertex_index",1,"i"),
                                     (obj.data.polygons,"loop_total",1,"i")):
            values=array(dtype,[0])*(len(group)*width)
            group.foreach_get(field,values)
            digest.update(values.tobytes())
    return digest.hexdigest()


def points_of(objects,frame=Matrix.Identity(4)):
    return [frame @ obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]


def bounds(points):
    return tuple((min(p[i] for p in points),max(p[i] for p in points)) for i in range(3))


def baseline():
    data,anchor=open_original()
    parts=components()
    basis=basis_of(data)
    bust=[parts[name] for name in anchor["bust_component_ids"]]
    plinth=[parts[name] for name in anchor["preserved_plinth_component_ids"]]
    x,y,_=anchor["local_plinth_top_xyz_m"]
    z=ray_local([parts[BASE_COMPONENT]],basis,x,y)
    result={"sha256":sha(OLD/"model.blend"),"non_bust_sha256":record_hash(parts,anchor["bust_component_ids"]),
            "components":len(parts),"bust_local_bounds_m":bounds(points_of(bust,basis.inverted())),
            "plinth_local_bounds_m":bounds(points_of(plinth,basis.inverted())),
            "actual_plinth_top_at_anchor_m":z,"anchor":anchor}
    write(HERE/"原版回读.json",result)
    print("Reference plinth height",z,"preserved components",len(parts)-len(bust),flush=True)


def neutral():
    found=bpy.data.materials.get("荣光堂胸像白模")
    if found:
        return found
    found=bpy.data.materials.new("荣光堂胸像白模")
    found.diffuse_color=(.73,.722,.705,1.)
    return found


def trim_bottom(mesh,height):
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bisect=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=1e-7,
            plane_co=(0.,0.,height),plane_no=(0.,0.,1.),clear_inner=True)
        edges=[edge for edge in bisect["geom_cut"] if isinstance(edge,bmesh.types.BMEdge)
               and edge.is_valid and edge.is_boundary]
        if edges:
            bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()


def import_candidate(path,yaw,trim,width_scale):
    if not 0.<=trim<=.25:
        raise ValueError("Trim must be a ratio within the lowest quarter of the original extent")
    if not math.isfinite(width_scale) or width_scale<=0.:
        raise ValueError("A positive width scale is required")
    before=set(bpy.data.objects)
    groups=(bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.collections)
    old_data=[set(group) for group in groups]
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported=set(bpy.data.objects)-before
    items=[obj for obj in sorted(imported,key=lambda record:record.name) if obj.type=="MESH"]
    if not items:
        raise ValueError("GLB has no mesh")
    rotation=Matrix.Rotation(math.radians(yaw),4,"Z")
    points,faces=[],[]
    for obj in items:
        offset=len(points)
        points.extend([rotation@obj.matrix_world@v.co for v in obj.data.vertices])
        faces.extend(tuple(offset+i for i in face.vertices) for face in obj.data.polygons)
    for obj in imported:
        bpy.data.objects.remove(obj,do_unlink=True)
    for group,old in zip(groups,old_data,strict=True):
        for unused in set(group)-old:
            if unused.users==0:
                group.remove(unused)
    if not faces or any(not math.isfinite(value) for p in points for value in p):
        raise ValueError("Invalid candidate coordinates")
    limits=bounds(points)
    if min(b-a for a,b in limits)<=1e-6:
        raise ValueError("Degenerate candidate bounds")
    mesh=bpy.data.meshes.new("钟荣光胸像（三维照片重建候选）")
    mesh.from_pydata(points,[],faces)
    if trim:
        trim_bottom(mesh,limits[2][0]+trim*(limits[2][1]-limits[2][0]))
    points=[v.co.copy() for v in mesh.vertices]
    limits_after=bounds(points)
    low,high=limits_after[2]
    if high-low<=1e-6:
        raise ValueError("No sculpted bust after trimming")
    bottom=[p for p in points if p.z<=low+(high-low)*.024]
    foot_xy=[(min(p[i] for p in bottom)+max(p[i] for p in bottom))*.5 for i in (0,1)]
    shift=Vector((*foot_xy,low))
    scale=HEIGHT/(high-low)
    for v in mesh.vertices:
        v.co=(v.co-shift)*scale
        v.co.x*=width_scale
    mesh.materials.append(neutral())
    for poly in mesh.polygons:
        poly.use_smooth=any(mesh.vertices[i].co.z>1e-6 for i in poly.vertices)
    mesh.update()
    mesh.calc_loop_triangles()
    topology=bmesh.new()
    try:
        topology.from_mesh(mesh)
        edge_report={"boundary_edges":sum(edge.is_boundary for edge in topology.edges),
                     "nonmanifold_edges":sum(not edge.is_manifold for edge in topology.edges)}
    finally:
        topology.free()
    report={"file":path.name,"source_sha256":sha(path),"yaw_deg":yaw,"trim_bottom_ratio":trim,
            "original_bounds_rotated":limits,"raw_base_center":tuple(shift),"scale_uniform":scale,
            "additional_width_scale":width_scale,
            "normalized_bounds_m":bounds([v.co for v in mesh.vertices]),"triangles":len(mesh.loop_triangles),
            "vertices":len(mesh.vertices),**edge_report}
    return mesh,report


def camera(scene,name,view,target,ortho):
    cam=bpy.data.cameras.new(name)
    cam.type="ORTHO"
    cam.ortho_scale=ortho
    obj=bpy.data.objects.new(name,cam)
    scene.collection.objects.link(obj)
    obj.location=view
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=obj
    return obj


def style(scene,res):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x,scene.render.resolution_y=res
    scene.render.resolution_percentage=100
    scene.display.render_aa="16"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    shading=scene.display.shading
    shading.color_type="MATERIAL"
    shading.light="STUDIO"
    shading.studio_light="studio.sl"
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.14
    shading.cavity_valley_factor=1.17
    shading.show_shadows=False
    shading.background_type="WORLD"


def render_study(folder):
    scene=bpy.context.scene
    if not scene.world:
        scene.world=bpy.data.worlds.new("Neutral sculpture check")
    scene.world.color=(.26,.263,.268)
    style(scene,(980,1060))
    focal=Vector((0.,0.,.385))
    cameras=[("front",(0.,-2.2,.099)),("threequarter",(1.50,-1.75,.61)),
             ("profile",(2.15,0.,.12)),("back",(0.,2.15,.122)),("base",(1.18,-1.40,-.67))]
    for name,offset in cameras:
        v=camera(scene,name,focal+Vector(offset),focal,1.085)
        scene.render.filepath=str(folder/(name+".png"))
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(v,do_unlink=True)


def inspect(path,yaw,trim,width_scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh,report=import_candidate(path,yaw,trim,width_scale)
    scene=bpy.context.scene
    figure=bpy.data.objects.new("照片重建候选 · 中性白模",mesh)
    scene.collection.objects.link(figure)
    figure["evidence_state"]="unapproved_reconstruction_candidate"
    scene.unit_settings.system="METRIC"
    folder=HERE/"候选诊断"
    folder.mkdir(exist_ok=True)
    write(folder/"候选网格.json",report)
    render_study(folder)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"候选可编辑.blend"),compress=True)
    print(json.dumps(report,ensure_ascii=False),flush=True)


def render_original_study():
    data,anchor=open_original()
    indexed=components()
    basis=basis_of(data).inverted()
    x,y,z=anchor["local_plinth_top_xyz_m"]
    center=Vector((x,y,z-SEAT_EMBED))
    points,faces=[],[]
    for key in anchor["bust_component_ids"]:
        obj=indexed[key]
        start=len(points)
        points.extend([tuple(value-center) for value in points_of([obj],basis)])
        faces.extend(tuple(start+i for i in face.vertices) for face in obj.data.polygons)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh=bpy.data.meshes.new("原版钟荣光胸像对照")
    mesh.from_pydata(points,[],faces)
    mesh.materials.append(neutral())
    for poly in mesh.polygons:
        poly.use_smooth=True
    mesh.update()
    obj=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    folder=HERE/"原版对照"
    folder.mkdir(exist_ok=True)
    render_study(folder)


def ray_local(objects,basis,x,y):
    vertices,faces=[],[]
    for obj in objects:
        n=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([n+i for i in p.vertices] for p in obj.data.polygons)
    tree=BVHTree.FromPolygons(vertices,faces)
    hit=tree.ray_cast(basis@Vector((x,y,14.25)),Vector((0,0,-1)),.42)[0]
    return float(hit.z) if hit else None


def install(path,yaw,trim,width_scale):
    data,anchor=open_original()
    objects=components()
    original=objects[ACTIVE_COMPONENT]
    props={key:original[key] for key in original.keys()}
    group=original.users_collection[0]
    basis=basis_of(data)
    x,y,z=anchor["local_plinth_top_xyz_m"]
    measured_display_contact=ray_local([objects[BASE_COMPONENT]],basis,x,y)
    if measured_display_contact is None or abs(measured_display_contact-z)>.003:
        raise ValueError("The existing pedestal no longer has the expected top")
    mesh,observation=import_candidate(path,yaw,trim,width_scale)
    low_foot=min(v.co.z for v in mesh.vertices)
    for v in mesh.vertices:
        v.co+=Vector((x,y,z-SEAT_EMBED))
    for key in anchor["bust_component_ids"]:
        bpy.data.objects.remove(objects[key],do_unlink=True)
    new=bpy.data.objects.new(ACTIVE_COMPONENT,mesh)
    group.objects.link(new)
    new.matrix_world=basis
    for key,value in props.items():
        new[key]=value
    proof=read(HERE/"输入与锚点.json")
    extra=next((row for row in proof.get("additional_sources",[]) if row["id"]==CORROBORATION),None)
    source_ids=["RG-INTERVIEW",REVIEW_SOURCE]
    if extra:
        source_ids.append(CORROBORATION)
    new["source_ids_json"]=json.dumps(source_ids,ensure_ascii=False)
    new["evidence_state"]="photo_estimated"
    new["sculpture_method"]="image-to-3D candidate after visual geometry review"
    new["source_sha256"]=observation["source_sha256"]
    keep=next(q for q in data["rooms"] if q["id"]==ROOM)
    keep["fixture_ids"]=[q for q in keep["fixture_ids"] if q not in anchor["bust_component_ids"] or q==ACTIVE_COMPONENT]
    data["components"]-=len(anchor["bust_component_ids"])-1
    provenance_path=HERE/"Tripo原始/生成记录.json"
    provenance=read(provenance_path) if provenance_path.is_file() else {}
    data["sculpture_revision"]={"stable_fixture_id":"L1-HISTORY.zhong_rongguang",
        "active_component_id":ACTIVE_COMPONENT,"former_components":anchor["bust_component_ids"],
        "seating_plane_world_m":anchor["campus_plinth_top_xyz_m"],"contact_embed_m":SEAT_EMBED,
        "review_status":"local visual acceptance; factual geometry remains a photo-derived reconstruction",
        "source_id":REVIEW_SOURCE,"generation":provenance if provenance.get("glb_sha256")==observation["source_sha256"] else None,
        **observation}
    write(HERE/"model.json",data)
    evidence=read(OLD/"evidence.json")
    reference=proof["source"]
    evidence["records"].append({"id":REVIEW_SOURCE,"title":"钟荣光胸像图像重建显示修订",
        "publisher":"南校园开放世界项目使用 Tripo Studio 的几何候选","url":reference["page"],
        "kind":"photo_derived_display_reconstruction","era":"入选输入取自 2019 年采访，模型此次修订",
        "observations":["圆框眼镜、发型、脸部比例、西服领带及真实头肩轮廓受荣光堂同物照片约束"],
        "limits":["单视照片未覆盖背面，实际铜像尺度未知，使用旧项目座台锚点与显示高度",
                  "图像许可未确认为开放复用，母图及裁切留在私有取证目录"]})
    if extra:
        evidence["records"].append({"id":CORROBORATION,
            "title":"《岭南通讯》荣光堂访客休息室铜像照片",
            "publisher":extra["publisher"],"url":extra["page"],"kind":"independent_corroborating_photo",
            "era":extra["circa"],"observations":[extra["identity"]],
            "limits":[extra["relative_view"],"供形貌、台座和建筑身份复核，生成服务的主输入为 RG-INTERVIEW"]})
    write(HERE/"evidence.json",evidence)
    shutil.copyfile(OLD/"campus_input.json",HERE/"campus_input.json")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)
    print("Installed",ACTIVE_COMPONENT,"mesh",len(mesh.vertices),"vertices; normalized bottom",low_foot,flush=True)


def verify():
    source=read(HERE/"原版回读.json")
    data=read(HERE/"model.json")
    anchor=source["anchor"]
    if sha(OLD/"model.blend")!=source["sha256"]:
        raise ValueError("The accepted model changed")
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    objects=components()
    if record_hash(objects,anchor["bust_component_ids"])!=source["non_bust_sha256"]:
        raise ValueError("Non-sculpture geometry or world transformations changed")
    basis=basis_of(data)
    inverse=basis.inverted()
    bust=objects[ACTIVE_COMPONENT]
    xyz=points_of([bust],inverse)
    dst=bounds(xyz)
    bottom=dst[2][0]
    sketch=Vector(anchor["local_plinth_top_xyz_m"])
    if abs(sketch.z-bottom-SEAT_EMBED)>.002 or abs((dst[2][1]-bottom)-HEIGHT)>.003:
        raise ValueError("Sculpture geometry moved off the support or changed stature")
    contact=[v for v in xyz if v.z<=bottom+.009]
    # Check the actual projection at lower shell vertices against the unchanged cap.
    pedestal=objects[BASE_COMPONENT]
    pverts=points_of([pedestal])
    tree=BVHTree.FromPolygons(pverts,[tuple(p.vertices) for p in pedestal.data.polygons])
    seat=[]
    budget=max(1,len(contact)//180)
    for q in contact[::budget]:
        start=basis@Vector((q.x,q.y,14.15))
        hit=tree.ray_cast(start,Vector((0,0,-1)),.14)[0]
        seat.append(hit is not None and abs(hit.z-sketch.z)<=.010)
    if len(seat)<5 or not all(seat):
        raise ValueError(f"Underside footprint overhangs the original pedestal ({sum(seat)}/{len(seat)} supported)")
    history=bpy.data.collections["Historical_2021_Courtyard"]
    if not history.hide_viewport or not history.hide_render:
        raise ValueError("Historic courtyard toggle changed")
    sys.path.insert(0,str(SHARED))
    from check_model import validate
    checks=validate(HERE,True)
    write(HERE/"自检.json",checks)
    write(HERE/"修订回读.json",{"passed":True,
        "source_blend_sha256":source["sha256"],"revised_blend_sha256":sha(HERE/"model.blend"),
        "preserved_non_bust_sha256":source["non_bust_sha256"],"new_bust_local_bounds_m":dst,
        "north_door_and_paths_check":checks,"seat_samples":len(seat),"seat_supported":sum(seat),
        "contact_top_minus_lowest_geometry_m":sketch.z-bottom,
        "historical_2021_disabled":True})
    print("Rongguang revision passed",len(seat),"pedestal samples",flush=True)


def render_installed():
    sys.path.insert(0,str(OLD))
    import build_model

    build_model.HERE=HERE
    build_model.VISUAL=HERE/"visual"
    build_model.FILE=HERE/"model.blend"
    build_model.render(["portrait","portrait_context","floor_L1","section"],False,False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("baseline","original-views","inspect","install","verify","installed-views"))
    parser.add_argument("glb",type=Path,nargs="?")
    parser.add_argument("--yaw-deg",type=float,default=0.)
    parser.add_argument("--trim-bottom",type=float,default=0.)
    parser.add_argument("--width-scale",type=float,default=1.)
    options=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if options.action in {"inspect","install"}:
        if options.glb is None or not options.glb.is_file():
            parser.error("an existing GLB is required")
        function=inspect if options.action=="inspect" else install
        function(options.glb.resolve(),options.yaw_deg,options.trim_bottom,options.width_scale)
    else:
        {"baseline":baseline,"original-views":render_original_study,
         "verify":verify,"installed-views":render_installed}[options.action]()


if __name__=="__main__":
    main()
