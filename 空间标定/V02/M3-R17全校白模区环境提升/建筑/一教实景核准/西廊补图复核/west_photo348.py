"""Reversible photographic refinement of 348's west portico on the local, editable library."""

from collections import Counter
from pathlib import Path
import sys

import bmesh
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import teaching348 as previous


CODE = "000291"
GROUP = "R17.1 348 · 西廊补图实体"
KEY = "r171_348_photo_finish"
PREFIX = "R171/000291/WESTPHOTO/"
SOURCE_PHOTO = "4ccb5ae0a60702edf33853e804d36f79e4f757d97f56becec3d82ba799af67c9"
XY = (132.9612274169922,243.7226104736328)
U = (.9844069480895996,-.17590579390525818)
V = (.17590579390525818,.9844069480895996)
POST_V = (11.02410,16.02560,21.06308,26.02860)
BALCONY_V = (3.72,26.015)
N = 12
SLAB_U = 1.005535
FASCIA_U = .930
BALCONY_Z = 21.090
COLUMN_Z = (17.772,18.250,18.980,19.710,20.525)


PALETTE = {
    "shaft": ("d0cec0","paint",.59,.091,.00020),
    "shaft-joint": ("aaa79b","joint",.80,.079,.00018),
    "soffit": ("d6d2c7","paint",.64,.074,.00020),
    "window-dark-frame": ("4c4940","metal",.36,.082,.00008),
    "ridge-frame-joint": ("4e4b43","joint",.75,.054,.00012),
    "fascia-rose": ("ab7566","paint",.61,.113,.00031),
    "balcony-sill": ("9c6658","stone",.66,.119,.00031),
    "red-rail": ("a46656","paint",.55,.111,.00023),
    "sand-panel": ("c6bf9f","stone",.70,.126,.00036),
    "sand-relief": ("c2b99a","stone",.61,.091,.00026),
    "inner-column-red": ("9d5a46","stone",.67,.14,.00030),
    "inner-dark-guard": ("514b43","metal",.44,.09,.00009),
    "inner-treads": ("9d9487","tread",.70,.14,.00038),
}


def xyz(u,v,z):
    return (XY[0]+U[0]*u+V[0]*v,XY[1]+U[1]*u+V[1]*v,z)


def surface(name, original=None):
    signature = f"R17 一教照片 {name}" + (" "+original.name.rsplit(" ",1)[-1] if original else "")
    if exists := bpy.data.materials.get(signature):
        return exists
    tint, kind, roughness, variation, micro = PALETTE[name]
    material = original.copy() if original else bpy.data.materials.new(signature)
    material.name = signature
    material[KEY] = name
    material.use_nodes = True
    shader = previous.shader17.surface_node(material)
    if shader is None:
        raise ValueError(f"Unsupported 348 material {material.name}")
    group = material.node_tree.nodes.get("R17 Surface Finish")
    if group is None:
        previous.shader17.layer(material,kind,tint,1.,0.,False,0.,0.,(1.,1.,1.))
        group = material.node_tree.nodes.get("R17 Surface Finish")
    f = previous.shader17.srgba(tint)
    settings = {"Color Target":f,"Color Mix":1.,"Color Variation":variation,"Micro Relief m":micro,
                "Material Roughness":roughness,"Roughness Mix":.93,"Texture Stretch":(1.,1.,1.),
                "Individual Brick Variation":0.,"Moisture":.075 if name in {"shaft","fascia-rose"} else 0.,
                "Moisture Ceiling Z":18.10 if name=="shaft" else 20.92,
                "Only Upward":1.0,"Contact Polish":.072 if name=="inner-treads" else 0.}
    for key,value in settings.items():
        group.inputs[key].default_value = value
    if name in {"window-dark-frame","inner-dark-guard"}:
        shader.inputs["Metallic"].default_value = .38
    material.diffuse_color = f
    return material


def add_prism(mesh, polygon, heights, axis, finish):
    """Append a closed, editable prism. `polygon` is in the two remaining local axes."""
    vertices, faces, labels = mesh
    axes = [k for k in (0,1,2) if k!=axis]
    offset, n = len(vertices),len(polygon)
    for h in heights:
        for a,b in polygon:
            p = [0.,0.,0.]
            p[axis],p[axes[0]],p[axes[1]] = h,a,b
            vertices.append(xyz(*p))
    wrap = [tuple(offset+i for i in reversed(range(n))),tuple(offset+n+i for i in range(n))]
    wrap.extend((offset+i,offset+(i+1)%n,offset+(i+1)%n+n,offset+i+n) for i in range(n))
    faces.extend(wrap)
    labels.extend([finish]*len(wrap))


def mesh_box(bounds, finish, bevel=.007):
    u,v,z,a,b,c = bounds
    d = min(bevel,(a-u)*.18,(b-v)*.18)
    plan = [(u+d,v),(a-d,v),(a,v+d),(a,b-d),(a-d,b),(u+d,b),(u,b-d),(u,v+d)]
    mesh = ([],[],[])
    add_prism(mesh,plan,(z,c),2,finish)
    return mesh


def emit(group, reference, code, title, mesh, role):
    vertices, faces, labels = mesh
    data = bpy.data.meshes.new(title)
    data.from_pydata(vertices,[],faces)
    data.update()
    used = list(dict.fromkeys(labels))
    for name in used:
        data.materials.append(surface(name))
    data.polygons.foreach_set("material_index",[used.index(name) for name in labels])
    edit = bmesh.new()
    edit.from_mesh(data)
    bmesh.ops.recalc_face_normals(edit,faces=list(edit.faces))
    edit.to_mesh(data)
    edit.free()
    obj = bpy.data.objects.new(title,data)
    group.objects.link(obj)
    obj["component_id"] = PREFIX+code
    for k in ("part_id","entity_id"):
        obj[k] = reference[k]
    obj["geometry_revision"] = str(reference["geometry_revision"])+"-WEST-PHOTO-R171"
    obj["source_record_id"] = "YT-CE-ENTRY; YT-PLAN26; local photograph SHA256 "+SOURCE_PHOTO
    obj["evidence_state"] = "photo_estimated"
    obj["size_state"] = "inferred"
    obj["role"] = role
    return obj


def join(mesh, piece):
    v,f,slots = mesh
    pv,pf,ps = piece
    start = len(v)
    v.extend(pv)
    f.extend(tuple(start+i for i in face) for face in pf)
    slots.extend(ps)


def curved_outline(v, width, z):
    forms = [(-.50,.18),(-.34,.06),(-.18,-.040),(.0,-.077),(.18,-.034),(.34,.08),(.50,.20),
             (.38,.17),(.24,.082),(.105,.045),(-.055,.036),(-.21,.065),(-.36,.13)]
    outline = []
    for i in range(len(forms)):
        pts = [forms[(i+j)%len(forms)] for j in (-1,0,1,2)]
        for k in range(4):
            t = k/4.
            xy = []
            for a,b,c,d in zip(*pts,strict=True):
                xy.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
            outline.append((v+width*xy[0],z+.35*xy[1]))
    return outline


def front_balcony(group, reference):
    v0,v1 = BALCONY_V
    bowl = [(FASCIA_U,20.784),(1.083,20.784),(1.083,20.865),(SLAB_U,20.865),
            (SLAB_U,21.09),(.953,21.09),(FASCIA_U,21.071)]
    # The outer top just meets the saved slab edge. The rear support tail embeds below its visible top.
    fascia = ([],[],[])
    add_prism(fascia,bowl,(v0,v1),1,"fascia-rose")
    # Finish the exposed vertical face of the deeper header across the four original shafts.
    header_edge = [(FASCIA_U,20.585),(.953,20.585),(.953,20.786),(FASCIA_U,20.786)]
    add_prism(fascia,header_edge,(POST_V[0]-.260,v1),1,"fascia-rose")
    emit(group,reference,"fascia","一教西廊 · 原楼板外板带和滴口",fascia,"moulding")
    width = (v1-v0)/N
    for j in range(N+1):
        k = v0+j*width
        post = mesh_box((.948,k-.067,BALCONY_Z-.012,1.134,k+.067,21.608),"red-rail")
        join(post,mesh_box((.932,k-.087,21.598,1.150,k+.087,21.664),"red-rail",.010))
        emit(group,reference,f"post/{j:02d}",f"一教西廊 · 红褐栏柱 {j+1:02d}",post,"railing")
        if j==N:
            continue
        a,b = k+.069,k+width-.069
        center = (a+b)*.5
        infill = mesh_box((.980,a,BALCONY_Z+.015,1.105,b,21.470),"sand-panel",.009)
        join(infill,mesh_box((.947,a+.012,21.088,1.122,b-.012,21.164),"balcony-sill",.008))
        join(infill,mesh_box((.960,a+.021,21.449,1.107,b-.021,21.489),"sand-panel",.008))
        emit(group,reference,f"panel/{j:02d}",f"一教西廊 · 米黄实栏板 {j+1:02d}",infill,"railing")
        relief = ([],[],[])
        add_prism(relief,curved_outline(center,(b-a)*.52,21.313),(.954,.983),0,"sand-relief")
        emit(group,reference,f"relief/{j:02d}",f"一教西廊 · 浅弧浮雕 {j+1:02d}",relief,"ornament")
        rail = mesh_box((.951,k+.063,21.538,1.129,k+width-.063,21.613),"red-rail",.008)
        emit(group,reference,f"rail/{j:02d}",f"一教西廊 · 上口红褐横栏 {j+1:02d}",rail,"railing")


def pillar_joints(group,reference):
    for i,v in enumerate(POST_V,1):
        sections = ([],[],[])
        for a,b in zip(COLUMN_Z,COLUMN_Z[1:]):
            for s in (-1.,1.):
                side = sorted((v+s*.251,v+s*.263))
                join(sections,mesh_box((1.026,side[0],a+.004,1.870,side[1],b-.004),"shaft",.0021))
        emit(group,reference,f"column-joints/{i:02d}",f"一教西廊 · 浅灰柱身分缝收面 {i:02d}",sections,"column_finish")


def grade_rear_material(key, original):
    if key==previous.COLUMNS:
        return {"gray":"shaft","seal":"shaft-joint","masonry":"shaft"}.get(original)
    if key=="west_portico_reinforced_soffit_and_header" and original in {"cream","precast"}:
        return "soffit"
    if key.startswith("L3_west_low_310_311_312_front_") and key.endswith("sliding_frames"):
        return {"aluminum":"window-dark-frame","seal":"ridge-frame-joint"}.get(original)
    if key.startswith(("L2_west_lightwell_stair_","L2_west_annex_stair_")):
        if key.endswith("landing_supports") and original in {"masonry","precast","cream"}:
            return "inner-column-red"
        if key.endswith("pipe_rails_and_bolted_shoes") and original in {"metal","aluminum"}:
            return "inner-dark-guard"
        if "tread" in key and original in {"precast","granite"}:
            return "inner-treads"
    return None


def original_kind(material):
    source = material.get("r171_348_photo_source")
    return previous.source(source if isinstance(source,bpy.types.Material) else material)


def visible_components(scene):
    out = bpy.data.collections.get(f"Exterior_{CODE}")
    if not out:
        return {}
    scene_meshes = {obj.name for obj in scene.objects if obj.type=="MESH" and not obj.hide_render}
    selected = {}
    for obj in scene.objects:
        component = obj.get("component_id")
        if component and obj.name in scene_meshes and not component.startswith(PREFIX):
            selected[component] = obj
    return selected


def materials(scene, edit):
    updated, bad = [],[]
    for key,obj in sorted(visible_components(scene).items()):
        if obj.type!="MESH" or not any(x in key for x in ("portico","west_low","west_lightwell_stair","west_annex_stair")):
            continue
        counts = Counter(p.material_index for p in obj.data.polygons)
        for j,slot in enumerate(obj.material_slots):
            old = slot.material
            if not old or not counts[j] or not (name:=grade_rear_material(key,original_kind(old))):
                continue
            if edit and old.get(KEY)!=name:
                mat = surface(name,old)
                if "r171_348_photo_source" not in mat:
                    mat["r171_348_photo_source"] = old
                slot.link = "OBJECT"
                slot.material = mat
            if slot.material.get(KEY)!=name or slot.link!="OBJECT":
                bad.append((key,j))
            updated.append({"component_id":key,"slot":j,"finish":name,"faces":counts[j]})
    return updated,bad


def apply(scene, code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    exposed = bpy.data.collections.get(f"Exterior_{CODE}")
    index = visible_components(scene)
    if exposed is None or previous.COLUMNS not in index or previous.RISERS not in index:
        raise ValueError("000291 needs its local editable exterior with the original west stair fit")
    if not index[previous.RISERS].get(previous.CONTACT):
        raise ValueError("000291 input is missing its earlier west stair fit")
    if not exposed.children.get(GROUP):
        scene[previous.PROFILE] = previous.NEUTRAL
        prior = previous.apply(scene,CODE)
        if not prior["passed"]:
            raise ValueError("000291 failed the inherited neutral material and original stair checks")
        group = bpy.data.collections.new(GROUP)
        exposed.children.link(group)
        front_balcony(group,index[previous.COLUMNS])
        pillar_joints(group,index[previous.COLUMNS])
    materials(scene,edit=True)
    return review(scene,code)


def review(scene, code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    exterior = bpy.data.collections.get(f"Exterior_{CODE}")
    group = exterior.children.get(GROUP) if exterior else None
    objects = sorted(group.all_objects,key=lambda obj:obj.get("component_id", "")) if group else []
    ids = [obj.get("component_id") for obj in objects]
    counts = Counter(obj.get("role") for obj in objects)
    changed,bad = materials(scene,edit=False)
    index = visible_components(scene)
    stair = index.get(previous.RISERS)
    known = {item["finish"] for item in changed}
    return {"code":CODE,"applicable":True,"passed":bool(stair and stair.get(previous.CONTACT) and scene.get(previous.PROFILE)==previous.NEUTRAL and
                len(ids)==4*N+6 and len(ids)==len(set(ids)) and counts=={"railing":3*N+1,"ornament":N,"moulding":1,"column_finish":4}
                and not bad and {"shaft","soffit","window-dark-frame","inner-treads"}<=known),
            "photo_sha256":SOURCE_PHOTO,"profile":scene.get(previous.PROFILE),"original_stair_fit":stair.get(previous.CONTACT) if stair else None,
            "editable_pieces":len(objects),"piece_roles":dict(counts),"ids":ids,
            "physical_sizes":"inferred from photo ratios and the matching saved deck face, no field dimension assigned",
            "updated_source_bindings":changed,"binding_errors":bad}
