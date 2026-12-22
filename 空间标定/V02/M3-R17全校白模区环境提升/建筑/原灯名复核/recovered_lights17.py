"""Recover existing fixture surfaces only; publish a separate, gated room overlay."""

from collections import defaultdict
from dataclasses import dataclass
from math import atan2, pi, radians
from pathlib import Path
import gzip
import json
import re
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(ROOT),str(ROOT/"建筑/室内照明")]
import indoor17
from public17 import CLOCK
from original_fixture_inventory import source_material,read

REGISTRY = HERE/"registered_fixtures.json"
MARK = "r171_recovered_original_fittings"
PREFIX = "R171/ORIGINAL-FIXTURE/"


@dataclass(frozen=True)
class Piece:
    component: str
    obj: object
    first: int
    face_count: int
    first_vertex: int
    vertex_count: int


def fixture_groups(scene, code, override=None):
    packed = bpy.data.collections.get(f"R17_In_{code}")
    raw = bpy.data.collections.get(f"Interior_{code}")
    in_scene = {obj.name for obj in scene.objects}
    if packed and any(obj.name in in_scene for obj in packed.all_objects):
        path = override or ROOT/"实景精修/装配/构件定位"/(code+".json.gz")
        with gzip.open(path,"rt",encoding="utf8") as stream:
            data = json.load(stream)
        if not data["part_id"].endswith(code):
            raise ValueError("The packed fixture index belongs to a different building")
        result = []
        for row in data["parts"].get(f"R17_In_{code}",[]):
            r = dict(zip(data["columns"],row,strict=True))
            obj = scene.objects.get(r["mesh"])
            if obj and obj.type=="MESH" and not obj.hide_render:
                result.append(Piece(r["component_id"],obj,r["face_start"],r["face_count"],r["vertex_start"],r["vertex_count"]))
        return "packed",result
    if raw and any(obj.name in in_scene for obj in raw.all_objects):
        return "editable",[Piece(str(obj.get("component_id") or obj.name),obj,0,len(obj.data.polygons),0,len(obj.data.vertices))
                           for obj in raw.all_objects if obj.type=="MESH" and not obj.hide_render]
    return "absent",[]


def known_faces(piece, spec):
    obj = piece.obj
    span = piece.first+piece.face_count
    final = piece.first_vertex+piece.vertex_count
    if span>len(obj.data.polygons) or final>len(obj.data.vertices):
        raise ValueError(f"Fixture component range does not match: {piece.component}")
    matrix = obj.matrix_world
    nm = matrix.inverted_safe().to_3x3().transposed()
    lenses = []
    for p in obj.data.polygons[piece.first:span]:
        material = obj.material_slots[p.material_index].material if p.material_index<len(obj.material_slots) else None
        if not material or source_material(material).casefold().split("/")[-1].strip()!=spec["lens_material"]:
            continue
        surface_normal = (nm@p.normal).normalized()
        if surface_normal.z>-.87 or not spec.get("min_area_m2",.001)<=p.area<=spec.get("max_area_m2",float("inf")):
            continue
        if any(not piece.first_vertex<=v<final for v in p.vertices):
            raise ValueError(f"Fixture face escapes original vertex range: {piece.component}")
        lenses.append({"original_face":p.index-piece.first,"absolute_face":p.index,"normal":surface_normal,
                       "center":matrix@p.center,"points":[matrix@obj.data.vertices[k].co for k in p.vertices],"area":p.area})
    if lenses and spec.get("lowest_z_only"):
        lowest=min(f["center"].z for f in lenses)
        lenses=[f for f in lenses if f["center"].z-lowest<.004]
    return lenses


def distribution(faces,geometry):
    if geometry!="ring":
        return faces
    center=sum((row["center"] for row in faces),Vector((0.,0.,0.)))/len(faces)
    sectors = defaultdict(list)
    for row in faces:
        d=row["center"]-center
        sector=int((atan2(d.y,d.x)+pi)/(pi/2.))%4
        sectors[sector].append(row)
    if len(sectors)!=4:
        raise ValueError("A recovered ring no longer has four contiguous light sectors")
    return [max(rows,key=lambda row:row["area"]) for _,rows in sorted(sectors.items())]


def cast(scene,origin,vector,limit):
    dep = bpy.context.evaluated_depsgraph_get()
    at=origin
    for _ in range(16):
        length=limit-(at-origin).length
        if length<=0:
            break
        ok,p,n,face,obj,_=scene.ray_cast(dep,at,vector,distance=length)
        if not ok:
            break
        if not obj.hide_render and not obj.get(MARK):
            return obj,p,n,face
        at=p+vector*.001
    return None


def tuple_coords(v):
    return [round(float(s),7) for s in v]


def support_checks(scene,piece,face,body_material=None):
    n=face["normal"]
    origin=face["center"]+n*.019
    under=cast(scene,origin,-n,.080)
    if not under or under[0].name!=piece.obj.name or under[3]!=face["absolute_face"] or abs((under[1]-origin).length-.019)>.004:
        # Some light rings are two coplanar triangles. Accept only a face in the same recorded component.
        valid_same=under and under[0].name==piece.obj.name and piece.first<=under[3]<piece.first+piece.face_count
        if not valid_same:
            raise ValueError(f"The source is detached from its saved fixture face: {piece.component}")
    fixture_body={}
    if body_material:
        body=cast(scene,face["center"]-n*.002,-n,.105)
        if not body or body[0]!=piece.obj or not piece.first<=body[3]<piece.first+piece.face_count:
            raise ValueError(f"The saved fixture channel cannot be traced: {piece.component}")
        poly=piece.obj.data.polygons[body[3]]
        material=piece.obj.material_slots[poly.material_index].material
        depth=(body[1]-face["center"]).length
        if source_material(material).casefold().split("/")[-1].strip()!=body_material or not .030<depth<.085:
            raise ValueError(f"The saved optical face no longer meets its original channel: {piece.component}")
        fixture_body={"channel_material":body_material,"channel_distance_from_face_m":round(depth,6)}
    down=cast(scene,origin,n,9.)
    if not down or (down[1]-origin).length<1.25:
        return {"usable":False,"source_face":face["original_face"],"point_m":tuple_coords(face["center"]),
                "reason":"saved geometry masks this light face",
                "blocking_mesh":down[0].name if down else None,
                "down_clearance_m":round((down[1]-origin).length,6) if down else None}
    behind=cast(scene,origin+n*-.11,-n,.52)
    return {"usable":True,"source_face":face["original_face"],"point_m":tuple_coords(face["center"]),"optical_origin_m":tuple_coords(origin),
            "anchored_on":under[0].name,"floor_or_furniture":down[0].name,"clear_down_m":round((down[1]-origin).length,6),
            "above_surface":behind[0].name if behind else None,
            "above_distance_m":round((behind[1]-origin).length,6) if behind else None,**fixture_body}


def overlay_plan(scene,code,index_path=None):
    registry=read(REGISTRY)
    spec=registry.get(code,{})
    style,contents=fixture_groups(scene,code,index_path)
    if style=="absent" or not spec:
        return style,[]
    rows=[]
    for item in spec["specifications"]:
        matched=[p for p in contents if re.fullmatch(item["pattern"],p.component)]
        if not matched:
            raise ValueError(f"Signed fixture object not found: {item['pattern']}")
        for piece in matched:
            native=known_faces(piece,item)
            if len(native)!=item["lens_faces"]:
                raise ValueError(f"Saved lens inventory mismatch {piece.component}: {len(native)} expected {item['lens_faces']}")
            samples=distribution(native,item["geometry"])
            for f in samples:
                f["proof"]=support_checks(scene,piece,f,item.get("body_material"))
            discarded=[f["proof"] for f in samples if not f["proof"]["usable"]]
            valid=[f for f in samples if f["proof"]["usable"]]
            if not valid:
                raise ValueError(f"None of the individual saved light surfaces can illuminate the room: {piece.component}")
            if item["geometry"]!="ring":
                native=valid
            rows.append({"component":piece.component,"room":item["room"],"geometry":item["geometry"],
                         "watts":item["watts"],"lens":native,"samples":valid,"excluded_builtin_surfaces":discarded,
                         "evidence":item["evidence"]})
    return style,rows


def controls(scene,code):
    key=f"照明 · {code} 原灯使用"
    indoor17.phase(scene,initialize=True)
    if key not in scene:
        scene[key]=0
        scene.id_properties_ui(key).update(min=0,max=1,default=0,description="仅在分区内实际选择使用此房间时开启")
    return key


def wire(driver,scene,key,watts):
    driver.type="SCRIPTED"
    for label,prop in (("time",CLOCK),("enabled",key)):
        v=driver.variables.new()
        v.name=label
        v.type="SINGLE_PROP"
        target=v.targets[0]
        target.id_type="SCENE"
        target.id=scene
        target.data_path=f'["{prop}"]'
    a,b,c=watts
    driver.expression=f"enabled*({a:g} if time<0.5 else ({b:g} if time<1.5 else {c:g}))"
    if not driver.is_simple_expression:
        raise ValueError("Expected a simple native light driver")


def lens_material(scene,code,key,values):
    m=bpy.data.materials.new(f"{code} · 原灯面分区漫射")
    m.use_nodes=True
    m.diffuse_color=(.72,.714,.68,1.)
    nodes,link=m.node_tree.nodes,m.node_tree.links.new
    p=nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Emission Color"].default_value=(1.,.952,.902,1.)
    view=nodes.new("ShaderNodeLightPath")
    mask=nodes.new("ShaderNodeMath")
    mask.operation="MAXIMUM"
    link(view.outputs["Is Camera Ray"],mask.inputs[0])
    link(view.outputs["Is Glossy Ray"],mask.inputs[1])
    situ=nodes.new("ShaderNodeValue")
    wire(situ.outputs[0].driver_add("default_value").driver,scene,key,[min(1.25,n*.085) for n in values])
    output=nodes.new("ShaderNodeMath")
    output.operation="MULTIPLY"
    link(mask.outputs[0],output.inputs[0])
    link(situ.outputs[0],output.inputs[1])
    link(output.outputs[0],p.inputs["Emission Strength"])
    return m


def mark(obj,code,key,row):
    obj[MARK]=True
    obj["component_id"]=f"{PREFIX}{code}/{key}"
    obj["source_component_id"]=row["component"]
    obj["room_id"]=row["room"]
    obj["source_record_id"]=row["evidence"]
    obj["evidence_state"]="registered_existing_fixture"


def emitter_skin(scene,group,code,key,row):
    coords,faces=[],[]
    for f in row["lens"]:
        a=len(coords)
        coords.extend(tuple(p+f["normal"]*.0011) for p in f["points"])
        faces.append(tuple(a+i for i in range(len(f["points"]))))
    mesh=bpy.data.meshes.new(row["component"]+" · 原贴面复核")
    mesh.from_pydata(coords,[],faces)
    mesh.update()
    mesh.materials.append(lens_material(scene,code,key,row["watts"]))
    obj=bpy.data.objects.new(mesh.name,mesh)
    group.objects.link(obj)
    mark(obj,code,row["component"]+"/lens",row)


def add_areas(scene,group,code,key,row):
    for j,face in enumerate(row["samples"],1):
        pts=face["points"]
        axis=max((b-a for a,b in zip(pts,pts[1:]+pts[:1])),key=lambda k:k.length).normalized()
        z=-face["normal"]
        y=z.cross(axis).normalized()
        across=[p.dot(y) for p in pts]
        along=[p.dot(axis) for p in pts]
        light=bpy.data.lights.new(f"{code} {row['room']} · 既有配光",type="AREA")
        light.shape="DISK" if row["geometry"]=="disc" else "RECTANGLE"
        width=max(along)-min(along)
        depth=max(across)-min(across)
        light.size=width*.76
        if light.shape=="RECTANGLE":
            light.size_y=depth*.70
        light.spread=radians(113.)
        light.color=(1.,.96,.885)
        wire(light.driver_add("energy").driver,scene,key,row["watts"])
        obj=bpy.data.objects.new(light.name,light)
        group.objects.link(obj)
        mark(obj,code,f"{row['component']}/area-{j}",row)
        obj.location=face["center"]+face["normal"]*.019
        obj.rotation_euler=Matrix((axis,y,z)).transposed().to_euler()
        obj["source_face"]=face["original_face"]


def overlay_group(scene,code):
    return next((col for col in scene.collection.children if col.get(MARK)==code),None)


def apply(scene,code,index_path=None):
    code=str(code)
    mode,rows=overlay_plan(scene,code,index_path)
    if not rows:
        return {"code":code,"passed":True,"applicable":False,"areas":0}
    roomset={s.strip().removeprefix(code+"/") for s in str(scene.get(indoor17.ROOM_FILTER,"")).split(",") if s.strip()}
    if roomset:
        rows=[r for r in rows if r["room"] in roomset]
    if scene.camera and scene.get(indoor17.CAMERA_SWITCH,1):
        rows=[r for r in rows if indoor17.camera_order(scene,{"origin_m":tuple_coords(r["samples"][0]["center"]),"purpose":"teaching"}) is not None]
    key=controls(scene,code)
    group=overlay_group(scene,code)
    if not group:
        group=bpy.data.collections.new(f"R17.1 · {code} 原灯复核")
        group[MARK]=code
        scene.collection.children.link(group)
    for child in group.children:
        child.hide_render=True
        child.hide_viewport=True
    for row in rows:
        component=row["component"]
        sub=next((c for c in group.children if c.get("r171_original_component")==component),None)
        if not sub:
            sub=bpy.data.collections.new(component+" · 原件配光")
            sub["r171_original_component"]=component
            group.children.link(sub)
            emitter_skin(scene,sub,code,key,row)
            add_areas(scene,sub,code,key,row)
        sub.hide_render=False
        sub.hide_viewport=False
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    return review(scene,code,index_path)


def review(scene,code,index_path=None):
    code=str(code)
    group=overlay_group(scene,code)
    if not group:
        return {"code":code,"passed":True,"applicable":False,"areas":0}
    mode,source=overlay_plan(scene,code,index_path)
    plans={r["component"]:r for r in source}
    rows=[]
    for sub in group.children:
        if sub.hide_render:
            continue
        key=sub["r171_original_component"]
        r=plans.get(key)
        assert r is not None,key
        emitters=[o for o in sub.objects if o.type=="LIGHT"]
        face_map={f["original_face"]:f for f in r["samples"]}
        if len(emitters)!=len(face_map):
            raise ValueError(f"Missing original-face area lights: {key}")
        for obj in emitters:
            f=face_map[obj["source_face"]]
            if (obj.matrix_world.translation-Vector(f["proof"]["optical_origin_m"])).length>.009:
                raise ValueError(f"Moved source mount for {key}")
            flow=obj.data.animation_data.drivers[0].driver
            assert flow.is_simple_expression
        rows.append({"component_id":key,"room":r["room"],"lens_faces":len(r["lens"]),"area_lights":len(emitters),
                     "current_watts":round(sum(o.data.energy for o in emitters),6),"source_checks":[f["proof"] for f in r["samples"]],
                     "excluded_builtin_surfaces":r["excluded_builtin_surfaces"],"watts_each_by_active_phase":r["watts"]})
    return {"code":code,"passed":True,"applicable":True,"mode":mode,"fixture_components":len(rows),
            "areas":sum(r["area_lights"] for r in rows),"registrations":rows,"site_light_count_claimed":False}
