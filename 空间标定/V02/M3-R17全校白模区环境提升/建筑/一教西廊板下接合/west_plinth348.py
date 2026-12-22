"""Place the 348 south west-portico plinth against the signed underside and upper grade."""

from collections import Counter
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
PLAN=HERE/"西廊南段实网托脚控制.json"
TILES={"CAMPUS/TERRAIN/0/0/0","CAMPUS/TERRAIN/0/1/0"}
TILE_NAMES={"E+00 N+00 · 接地与绿地","E+00 N+01 · 接地与绿地"}
SLAB="L2_west_portico_bearing_slab"
COLLECTION="R171 · 一教西廊南端承托"
TAG="r171_west_plinth348"
GRANITE="R17 一教348 landing 4c238d676c8"
BED="R17 000291 stone 6add5c4bc7f"


def _read():
    return json.loads(PLAN.read_text(encoding="utf-8"))


def _sources(scene):
    sites=[]
    envelope=[]
    for obj in scene.objects:
        if obj.type!="MESH":
            continue
        key=obj.get("component_id") or obj.get("feature_id") or ""
        if key in TILES or obj.name in TILE_NAMES:
            sites.append(obj)
        if key.rsplit("/",1)[-1]==SLAB or obj.name.startswith("R17_Out_000291"):
            envelope.append(obj)
    return sites,envelope


def _world(p,s,u,z):
    frame=p["axis"]
    x,y=[frame["toe"][i]+s*frame["s"][i]+u*frame["u"][i] for i in range(2)]
    return Vector((x,y,z))


def _local(p,point):
    f=p["axis"]
    delta=Vector((point.x-f["toe"][0],point.y-f["toe"][1]))
    return delta.dot(Vector(f["s"])),delta.dot(Vector(f["u"])),point.z


def _hit(obj,inverse,eye,axis,reach):
    v=inverse.to_3x3()@axis
    success,pos,n,idx=obj.ray_cast(inverse@eye,v.normalized(),distance=reach*v.length)
    return (obj.matrix_world@pos,n,idx) if success else None


def _underside(plan,envelope):
    nodes=[]
    polys=[]
    z=plan["slab_underside_m"]
    u0,u1=plan["u_limits_m"]
    for obj in envelope:
        mesh=obj.data
        normal_matrix=obj.matrix_world.to_3x3().inverted().transposed()
        coordinates={}
        for f in mesh.polygons:
            if (normal_matrix@f.normal).normalized().z>-.95:
                continue
            face=[]
            for ix in f.vertices:
                if ix not in coordinates:
                    coordinates[ix]=obj.matrix_world@mesh.vertices[ix].co
                face.append(coordinates[ix])
            if not all(abs(p.z-z)<.004 for p in face):
                continue
            uv=[_local(plan,p)[:2] for p in face]
            if min(q[0] for q in uv)>-4.52 or max(q[0] for q in uv)<-4.706:
                continue
            if min(q[1] for q in uv)>u1 or max(q[1] for q in uv)<u0:
                continue
            polys.append(tuple(range(len(nodes),len(nodes)+len(face))))
            nodes.extend(face)
    return BVHTree.FromPolygons(nodes,polys) if polys else None


def _support(scene,plan,sites,envelope):
    bpy.context.view_layer.update()
    if not sites or not envelope:
        return {"passed":False,"missing":{"terrain":not sites,"000291":not envelope}}
    ground=[(o,o.matrix_world.inverted()) for o in sites]
    under=_underside(plan,envelope)
    floor_error=[]
    earth_error=[]
    pads=[]
    z=plan["slab_underside_m"]
    for r in plan["source_ground_measurements"]:
        s,u,expected=r["s"],r["u"],r["z"]
        eye=_world(plan,s,u,21.)
        soil=[h[0].z for obj,inv in ground for h in [_hit(obj,inv,eye,Vector((0.,0.,-1.)),8.)] if h]
        observed=max(soil,default=0.)
        earth_error.append(abs(observed-expected))
        if under is not None:
            hit,_,_,_=under.ray_cast(_world(plan,s,u,z-.07),Vector((0.,0.,1.)),.12)
        else:
            hit=None
        floor_error.append(abs(hit.z-z) if hit is not None else 1.)
        if hit is None or abs(observed-expected)>.015:
            pads.append({"su":[s,u],"observed_soil_z":observed,"z_residual":round(observed-expected,6),
                         "underside_hit":hit is not None})
    report={"passed":max(earth_error)<.015 and max(floor_error)<.004,"count":len(earth_error),
            "max_grade_error_m":round(max(earth_error),6),"max_underside_error_m":round(max(floor_error),6),
            "tile_names":[o.name for o in sites],"envelope_names":[o.name for o in envelope],"failed_points":pads}
    return report


def _materials(scene):
    options={slot.material.name:slot.material for obj in scene.objects if obj.type=="MESH"
             and (obj.name.startswith("R17_Out_000291") or "000291" in obj.get("component_id",""))
             for slot in obj.material_slots if slot.material is not None}
    surface=options.get(GRANITE)
    bearing=options.get(BED)
    if surface is None:
        for name,mat in options.items():
            if "348 landing" in name:
                surface=mat
                break
    if surface is None:
        raise ValueError("一教西廊实体勒脚找不到当前西阶侧面石材")
    return surface,bearing or surface


def _group(scene):
    return next((g for g in scene.collection.children if g.get(TAG)),None)


def _make(scene,plan):
    mats=_materials(scene)
    new=bpy.data.collections.new(COLLECTION)
    new[TAG]=True
    scene.collection.children.link(new)
    origin=Vector(plan["vertices"][0])
    mesh=bpy.data.meshes.new(plan["component_id"])
    mesh.from_pydata([Vector(x)-origin for x in plan["vertices"]],[],plan["faces"])
    mesh.validate(clean_customdata=False)
    mesh.update()
    for mat in mats:
        mesh.materials.append(mat)
    for face,slot in zip(mesh.polygons,plan["surface_indexes"],strict=True):
        face.material_index=slot
    obj=bpy.data.objects.new(plan["component_id"],mesh)
    obj.location=origin
    obj[TAG]=True
    obj["component_id"]=plan["component_id"]
    obj["part_id"]="SYSU-SC-DRAFT-PART-000291"
    obj["geometry_revision"]="R171-348-WEST-SOUTH-PLINTH-01"
    obj["environment_role"]="plinth_bearing"
    obj["evidence_status"]="saved_mesh_contacts / inferred_construction"
    new.objects.link(obj)
    return obj


def apply(scene):
    """Apply in the scene containing the signed 348 exterior and current site tiles."""
    plan=_read()
    sites,envelope=_sources(scene)
    if not sites or not envelope:
        return {"passed":False,"status":"source_not_loaded"}
    if _group(scene):
        return {"status":"already_applied",**review(scene)}
    support=_support(scene,plan,sites,envelope)
    if not support["passed"]:
        raise ValueError(f"一教西廊南端场地或承板与原控制不合 {support}")
    try:
        _make(scene,plan)
        report=review(scene)
        if not report["passed"]:
            raise ValueError(f"一教西廊新增承托未过复验 {report}")
        return {"status":"applied",**report}
    except Exception:
        undo(scene)
        raise


def review(scene):
    """Read the actual grade, structural underside, watertight plinth and protected voids."""
    plan=_read()
    group=_group(scene)
    if group is None:
        return {"passed":False,"status":"absent"}
    bpy.context.view_layer.update()
    new=next((o for o in group.objects if o.get("component_id")==plan["component_id"]),None)
    if new is None or new.hide_render:
        return {"passed":False,"status":"missing_or_hidden"}
    sites,env=_sources(scene)
    support=_support(scene,plan,sites,env)
    W=new.matrix_world
    points=[W@v.co for v in new.data.vertices]
    faces=[tuple(f.vertices) for f in new.data.polygons]
    tree=BVHTree.FromPolygons(points,faces)
    covered=[]
    for r in plan["row_checks"]:
        if r["s"]<-4.69 or r["u"]<=plan["u_limits_m"][0]+.04 or r["u"]>=plan["u_limits_m"][1]-.04:
            continue
        u=r["u"]
        z=(r["z"]+plan["slab_underside_m"])*.5
        hit,_,_,dist=tree.ray_cast(_world(plan,-4.45,u,z),Vector((*[-x for x in plan["axis"]["s"]],0.)),.36)
        covered.append({"u":u,"z":round(z,6),"front_distance_m":None if dist is None else round(dist,6),"passed":hit is not None})
    open_routes=[]
    for u in (-7.782,-7.71,-7.60,-7.440,-7.30,-6.95,-6.20,0.):
        levels=(14.58,15.35,16.13,16.9,17.30,17.50) if u>=-7.44 else (14.58,15.35,16.13,16.9,17.25)
        for z in levels:
            hit,_,_,_=tree.ray_cast(_world(plan,-2.2,u,z),Vector((*[-x for x in plan["axis"]["s"]],0.)),5.5)
            open_routes.append({"u":u,"z":z,"passed":hit is None})
    counts=Counter(tuple(sorted(edge)) for face in faces for edge in zip(face,face[1:]+face[:1]))
    watertight=all(n==2 for n in counts.values())
    bounds=[[round(op(p[k] for p in points),6) for k in range(3)] for op in (min,max)]
    u_limit=max(_local(plan,p)[1] for p in points)
    passed=(support["passed"] and watertight and bool(covered) and all(q["passed"] for q in covered+open_routes)
            and u_limit<plan["shaft_start_u"]-.085 and len(faces)==len(plan["faces"]))
    return {"passed":passed,"component_id":plan["component_id"],"support":support,"plinth_section_hits":covered,
            "preserved_lower_void_and_stair_approach":open_routes,"closed_manifold":watertight,
            "length_m":round(plan["u_limits_m"][1]-plan["u_limits_m"][0],4),"bounds_world_m":bounds,
            "faces":len(faces),"materials":[m.name for m in new.data.materials]}


def undo(scene):
    """Undo the local addition while retaining the source assemblies and surfaces."""
    c=_group(scene)
    if c is None:
        return {"removed":[],"status":"already_absent"}
    own=[o for o in c.objects if o.get(TAG)]
    removed=[o.get("component_id",o.name) for o in own]
    scene.collection.children.unlink(c)
    if c.users==0:
        bpy.data.collections.remove(c)
        for obj in own:
            if obj.users==0:
                mesh=obj.data
                bpy.data.objects.remove(obj)
                if mesh.users==0:
                    bpy.data.meshes.remove(mesh)
    bpy.context.view_layer.update()
    return {"removed":removed,"status":"removed"}
