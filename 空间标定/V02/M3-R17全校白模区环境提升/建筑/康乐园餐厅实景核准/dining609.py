"""609 restaurant finish for the editable library or an independently appended packed model."""

from array import array
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
import json
from math import pi, sin
from pathlib import Path
import re
import sys

import bpy

HERE = Path(__file__).resolve().parent
R17 = HERE.parents[1]
sys.path.insert(0,str(R17/"建筑"))
import shader17

CODE = "000218"
ORIGINAL = "r171_609_original_material"
APPLIED = "r171_609_finish"
PREFIX = "R17 609"
CURTAIN_ID = "R171/000218/LAKE-WINDOW/CURTAIN-2026"
INDEX = R17/"实景精修/装配/构件定位/000218.json.gz"
T = (-450.9128579800017,-421.42935415543616)
U = (.9218371786621296,.387577367807055)
V = (-.387577367807055,.9218371786621296)

LAKE = re.compile(r"^L([12])-lake-4-(wall|edge-fascia-seam-and-drip|casement-\d+)$")
OTHER = re.compile(r"^L([12])-(road_front|south_dining|return|west_end|north_main|east_end)-(\d+)-(wall|edge-fascia-seam-and-drip|casement-\d+)$")
EXACT = {
    "banquet-arc-twelve-real-window-segments": {"frame":"banquet-frame","glass_light":"lake-upper-glass","stone":"lake-sill"},
    "banquet-arc-low-wall-and-return": {"mortar":"lake-band","lining":"lake-frame"},
    "banquet-arc-ceiling-join": {"stone":"lake-band"},
    "banquet-arc-mullion-reinforcement": {"frame":"banquet-frame"},
    "arc-banquet-tables-round-column-and-silver-ring": {"panelling":"banquet-veneer"},
    "lake-visible-ac-cassettes-grilles-and-wall-lines": {"light":"ac-enamel","stone":"ac-face","frame":"ac-grille",
                                                        "iron":"ac-hub","lining":"ac-wrap"},
    "bank-raised-deck-and-real-column-supports": {"stone":"pier-and-stone","stone_light":"pier-and-stone"},
    "south-door-open-glazed-pair": {"frame":"entrance-frame","glass_mid":"entrance-glass","stone":"threshold",
                                    "stone_light":"lintel","iron":"handle"},
    "south-primary-canopy-and-posts": {"stone":"lintel","roof":"roof-neutral","stone_light":"lintel",
                                      "stone_dark":"recess-trim","post":"south-walls-low","lining":"canopy-soffit"},
    "south-primary-paved-landing": {"floor":"threshold"},
    "flat-roof-parapet-with-flat-coping": {"roof":"conditional-parapet","stone":"conditional-roof-cap"},
    "roof-deck-with-two-dining-wings": {"roof":"roof-neutral"},
    "roof-expansion-joints-and-overlap-caps": {"joint":"roof-seam","lining":"roof-seam"},
    "roof-service-cabin-ducts-and-plant": {"roof":"roof-neutral","brick":"plant-brick","metal":"ac-enamel",
                                          "stone_dark":"ac-hub","lining":"ac-wrap"},
    "roof-light-toned-raised-panel-and-borders": {"stone":"lintel","ivory":"raised-roof"},
    "L2-lake-room-colonial-glass-door-door-open-with-glass-and-hardware": {"panelling":"entrance-wood","glass_light":"decor-glass",
                                                                         "iron":"handle","post":"scrollwork"},
}


@dataclass(frozen=True)
class Finish:
    tint: str
    kind: str
    roughness: float
    variation: float
    relief_m: float
    micro_scale: float
    metal: float = .0
    wet: float = .0
    wet_limit_m: float = .0
    polish: float = .0


FINISHES = {
    "lake-lower-wall": Finish("d7a777","paint",.57,.147,.00028,198.,wet=.11,wet_limit_m=13.68),
    "lake-upper-wall": Finish("deb282","paint",.55,.143,.00025,214.),
    "lake-band": Finish("d2a071","paint",.57,.162,.00025,205.),
    "lake-drip": Finish("c49160","stone",.65,.215,.00031,199.),
    "lake-sill": Finish("bcb09a","stone",.64,.128,.00033,232.),
    "south-walls-low": Finish("d5d0c2","paint",.64,.135,.00032,213.,wet=.16,wet_limit_m=13.77),
    "south-walls-upper": Finish("dbd7ca","paint",.60,.10,.00026,225.),
    "return-walls": Finish("d6d2c5","paint",.63,.113,.00028,201.,wet=.07,wet_limit_m=13.68),
    "lake-frame": Finish("a7a79a","metal",.36,.133,.000095,265.,metal=.64),
    "banquet-frame": Finish("997957","metal",.36,.115,.000092,274.,metal=.46),
    "south-frame": Finish("9e9f96","metal",.39,.109,.000085,270.,metal=.60),
    "entrance-frame": Finish("76786d","metal",.35,.09,.000065,306.,metal=.64,polish=.06),
    "handle": Finish("77776b","metal",.33,.067,.000068,310.,metal=.74,polish=.08),
    "lintel": Finish("c7c0af","stone",.63,.172,.00040,221.),
    "canopy-soffit": Finish("d2ccbd","paint",.68,.121,.00024,218.),
    "threshold": Finish("a8a296","tread",.66,.221,.00055,176.,polish=.13),
    "recess-trim": Finish("929184","stone",.66,.164,.00042,209.),
    "conditional-parapet": Finish("c9c3b5","roof",.68,.14,.00034,191.),
    "conditional-roof-cap": Finish("b6b1a1","stone",.55,.16,.00040,212.),
    "roof-neutral": Finish("b3b0a4","roof",.76,.219,.00054,172.),
    "roof-seam": Finish("949184","joint",.77,.118,.00029,221.),
    "raised-roof": Finish("cccbbc","glazed",.50,.151,.00024,211.),
    "plant-brick": Finish("a6a293","paint",.72,.151,.00038,230.),
    "pier-and-stone": Finish("a6a088","stone",.72,.198,.00056,197.,wet=.31,wet_limit_m=12.25),
    "ac-enamel": Finish("d7d0bf","paint",.52,.183,.00016,262.),
    "ac-face": Finish("b6b3a7","stone",.56,.167,.00022,245.),
    "ac-grille": Finish("8a8d83","metal",.41,.123,.00010,243.,metal=.52),
    "ac-hub": Finish("5e6156","metal",.53,.15,.00012,217.,metal=.42),
    "ac-wrap": Finish("b2ac96","polymer",.71,.138,.00019,223.),
    "entrance-wood": Finish("ac774c","wood",.42,.132,.00024,198.,polish=.041),
    "banquet-veneer": Finish("ad7948","wood",.43,.131,.00022,215.,polish=.032),
    "scrollwork": Finish("696554","metal",.47,.083,.00012,245.,metal=.53),
    "curtain-face": Finish("aab1a1","cloth",.81,.135,.00020,295.),
}
GLASS = {
    "lake-lower-glass": ((.945,.965,.954,1.),.119,.974,1.49),
    "lake-upper-glass": ((.968,.980,.966,1.),.095,.981,1.49),
    "south-glass": ((.966,.975,.963,1.),.127,.977,1.49),
    "entrance-glass": ((.979,.987,.976,1.),.083,.988,1.485),
    "decor-glass": ((.911,.903,.869,1.),.313,.851,1.49),
}
REQUIRED = {"lake-lower-wall","lake-upper-wall","lake-band","lake-lower-glass","lake-upper-glass","ac-enamel",
            "conditional-parapet","south-walls-low","south-glass","entrance-glass","decor-glass","pier-and-stone"}


def raw_material(material):
    m = material.get(ORIGINAL)
    return m if isinstance(m,bpy.types.Material) else material


def material_kind(material):
    material = raw_material(material)
    source = material.get("r17_source_surface")
    label = source.name if isinstance(source,bpy.types.Material) else material.get("r17_finish_review_source") or material.name
    return label.rsplit("/",1)[-1].strip()


def recipe(component, raw):
    if explicit:=EXACT.get(component,{}).get(raw):
        return explicit
    if m:=LAKE.match(component):
        level,element = m.groups()
        if raw=="mortar":
            return "lake-lower-wall" if level=="1" else "lake-upper-wall"
        if raw=="glass_light":
            return "lake-lower-glass" if level=="1" else "lake-upper-glass"
        if raw in {"stone","stone_light"}:
            return "lake-band" if "fascia" in element else "lake-sill"
        return {"frame":"lake-frame"}.get(raw)
    if m:=OTHER.match(component):
        level,face,index,element = m.groups()
        if face not in {"road_front","south_dining","west_end"} and not (face=="return" and index=="3"):
            return None
        if raw=="mortar" and face=="return":
            return "return-walls"
        if raw=="mortar":
            return "south-walls-low" if level=="1" else "south-walls-upper"
        return {"frame":"south-frame","glass_light":"south-glass","stone":"lintel","stone_light":"lintel"}.get(raw)
    return None


def named_position(tree):
    nodes = tree.nodes
    position = nodes.new("ShaderNodeNewGeometry")
    position.label = "609 保留真实世界米位"
    separate = nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(position.outputs["Position"],separate.inputs[0])
    result = [separate.outputs["Z"]]
    for name,axis in (("U",U),("V",V)):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = (*axis,0.)
        offset = nodes.new("ShaderNodeMath")
        offset.operation = "SUBTRACT"
        offset.label = "609 局部米制 "+name
        offset.inputs[1].default_value = sum(a*b for a,b in zip(axis,T,strict=True))
        tree.links.new(position.outputs["Position"],dot.inputs[0])
        tree.links.new(dot.outputs["Value"],offset.inputs[0])
        result.append(offset.outputs[0])
    return tuple(result)


def math_socket(tree, operation, a, b=None):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = operation
    for i,v in enumerate((a,b)):
        if v is None:
            continue
        if isinstance(v,bpy.types.NodeSocket):
            tree.links.new(v,node.inputs[i])
        else:
            node.inputs[i].default_value = v
    return node.outputs[0]


def ramp(tree, data, start, end, low, high):
    node = tree.nodes.new("ShaderNodeMapRange")
    node.interpolation_type = "SMOOTHSTEP"
    for key,value in zip(("From Min","From Max","To Min","To Max"),(start,end,low,high),strict=True):
        node.inputs[key].default_value = value
    tree.links.new(data,node.inputs["Value"])
    return node.outputs[0]


def modulate(tree, shader, base, mask, color, label, operation="MIX"):
    node = tree.nodes.new("ShaderNodeMixRGB")
    node.blend_type = operation
    node.label = label
    node.name = label
    node.inputs[2].default_value = color
    tree.links.new(mask,node.inputs[0])
    tree.links.new(base,node.inputs[1])
    tree.links.new(node.outputs[0],shader.inputs["Base Color"])


def around_ac(tree, shader, base):
    z,u,_ = named_position(tree)
    # Every fourth-metre condensate origin is registered to one of the modeled cassettes.
    offset = math_socket(tree,"SUBTRACT",u,4.17)
    wave = math_socket(tree,"PINGPONG",math_socket(tree,"ADD",offset,40.0*4.215),2.1075)
    drip_columns = ramp(tree,wave,.03,.36,.41,0.)
    near_outlet = ramp(tree,z,15.91,16.49,0.,1.)
    below_unit = math_socket(tree,"LESS_THAN",z,16.48)
    factor = math_socket(tree,"MULTIPLY",drip_columns,math_socket(tree,"MULTIPLY",near_outlet,below_unit))
    modulate(tree,shader,base,factor,(.76,.677,.585,1.),"609 空调排水下方浅迹","MULTIPLY")


def lake_only(tree, shader, base, finish):
    _,u,v = named_position(tree)
    is_west_wing = math_socket(tree,"LESS_THAN",u,29.07)
    on_lake_edge = ramp(tree,v,13.45,13.75,0.,1.)
    near_the_moulding = ramp(tree,v,14.22,14.49,1.,0.)
    mask = math_socket(tree,"MULTIPLY",is_west_wing,math_socket(tree,"MULTIPLY",on_lake_edge,near_the_moulding))
    color = shader17.srgba("d6a575" if finish=="conditional-parapet" else "8d6d58")
    modulate(tree,shader,base,mask,color,"609 临湖窄屋边实际色域")


def configure(material,name):
    if not material.use_nodes:
        material.use_nodes = True
    shader = shader17.surface_node(material)
    if shader is None:
        raise ValueError(f"609 material needs its Principled source: {material.name}")
    if name in GLASS:
        color,roughness,transmission,ior = GLASS[name]
        for key,value in {"Base Color":color,"Roughness":roughness,"Transmission Weight":transmission,
                          "IOR":ior,"Alpha":1.,"Coat Weight":0.,"Metallic":0.}.items():
            slot = shader.inputs[key]
            if slot.is_linked:
                raise ValueError(f"Unexpected alternate optical node: {material.name} {key}")
            slot.default_value = value
        material.diffuse_color = (*color[:3],.68)
        return
    f = FINISHES[name]
    if name=="ac-enamel":
        # The original model reused its lamp slot for the opaque condenser housing.
        emission = shader.inputs["Emission Strength"]
        for link in list(emission.links):
            material.node_tree.links.remove(link)
        emission.default_value = 0.
    group = material.node_tree.nodes.get("R17 Surface Finish")
    if group is None:
        shader17.layer(material,f.kind,f.tint,1.,0.,False,0.,0.,(1.,1.,1.))
        group = material.node_tree.nodes.get("R17 Surface Finish")
    target = shader17.srgba(f.tint)
    opts = {"Color Target":target,"Color Mix":1.,"Color Variation":f.variation,"Micro Scale":f.micro_scale,
            "Micro Relief m":f.relief_m,"Material Roughness":f.roughness,"Roughness Mix":.93,
            "Moisture":f.wet,"Moisture Ceiling Z":f.wet_limit_m,"Individual Brick Variation":0.,
            "Contact Polish":f.polish,"Only Upward":1. if name=="threshold" else 0.}
    if name=="banquet-veneer":
        opts["Texture Stretch"]=(4.2,4.2,.27)
    for key,value in opts.items():
        group.inputs[key].default_value = value
    shader.inputs["Metallic"].default_value = f.metal
    if name.startswith("conditional-"):
        lake_only(material.node_tree,shader,group.outputs["Color"],name)
    if name in {"lake-lower-wall","lake-band"}:
        around_ac(material.node_tree,shader,group.outputs["Color"])
    material.diffuse_color = target


def variant(material,name):
    base = raw_material(material) if material else None
    if material and material.get(APPLIED)==name:
        return material
    label = f"{PREFIX} {name} {material_kind(base) if base else 'asset'}"
    if old:=bpy.data.materials.get(label):
        if old.get(APPLIED)==name and old.get(ORIGINAL)==base:
            return old
    copy = base.copy() if base else bpy.data.materials.new(label)
    copy.name = label
    copy[APPLIED] = name
    if base:
        copy[ORIGINAL] = base
    configure(copy,name)
    return copy


def cached_rows(index):
    with gzip.open(index,"rt",encoding="utf8") as stream:
        source = json.load(stream)
    if not source["part_id"].endswith(CODE):
        raise ValueError(f"Packed face index belongs to another part: {index}")
    raw = [dict(zip(source["columns"],row,strict=True)) for rows in source["parts"].values() for row in rows]
    return raw


def plan(scene,index):
    editable = bpy.data.collections.get(f"Exterior_{CODE}")
    compact = bpy.data.collections.get(f"R17_Out_{CODE}")
    in_scene = {o.name for o in scene.objects}
    if editable and any(o.name in in_scene for o in editable.all_objects):
        interior = bpy.data.collections.get(f"Interior_{CODE}")
        collections = [c for c in (editable,interior) if c]
        items = [o for col in collections for o in col.all_objects if o.type=="MESH" and o.name in in_scene and not o.hide_render]
        return "editable",[(str(o.get("component_id") or o.get("feature_id") or o.name),o,0,len(o.data.polygons),0,len(o.data.vertices)) for o in items]
    if not compact or not any(o.name in in_scene for o in compact.all_objects):
        return "absent",[]
    records = cached_rows(index)
    found = []
    for row in records:
        if (obj:=scene.objects.get(row["mesh"])) is None:
            continue
        found.append((row["component_id"],obj,row["face_start"],row["face_count"],row["vertex_start"],row["vertex_count"]))
    return "packed",found


def face_design(scene,index):
    representation,objects = plan(scene,index)
    by_object = {}
    members = []
    for component,obj,first,n,start_vertex,n_vertices in objects:
        possible = EXACT.get(component) or LAKE.match(component) or OTHER.match(component)
        if not possible:
            continue
        if not (n>0 and 0<=first and first+n<=len(obj.data.polygons) and start_vertex+n_vertices<=len(obj.data.vertices)):
            raise ValueError(f"Mismatched packed facade location {component}")
        slots = {j:(m,recipe(component,material_kind(m))) for j,item in enumerate(obj.material_slots) if (m:=item.material)}
        chosen = defaultdict(list)
        last_vertex = start_vertex+n_vertices
        for p in obj.data.polygons[first:first+n]:
            m,target = slots.get(p.material_index,(None,None))
            if not target:
                continue
            if representation=="packed" and any(v<start_vertex or v>=last_vertex for v in p.vertices):
                raise ValueError(f"Packed face range could name a different 609 mesh: {component}")
            chosen[(p.material_index,m,target)].append(p.index)
        if chosen:
            by_object.setdefault(obj,[]).extend(chosen.items())
            for (slot,m,target),indices in chosen.items():
                members.append({"component_id":component,"recipe":target,"count":len(indices),
                                "material":m.name,"registered_slot":slot,"asserted":m.get(APPLIED)==target})
    return representation,by_object,members


def world(u,v,z):
    return (T[0]+U[0]*u+V[0]*v,T[1]+U[1]*u+V[1]*v,z)


def room_collection(scene,representation):
    target = bpy.data.collections.get("Interior_000218" if representation=="editable" else "R17_In_000218")
    return target if target and any(obj.name in scene.objects for obj in target.all_objects) else None


def curtain(scene, representation):
    if (target:=room_collection(scene,representation)) is None:
        return None
    existing = next((o for o in target.objects if o.get("component_id")==CURTAIN_ID),None)
    if existing:
        return existing
    # One drape clearly visible inside the western lower glass in the supplied 2026 footage.
    columns, levels = 64,11
    geometry = []
    for row in range(levels+1):
        fraction = row/levels
        z = 13.62+2.40*fraction
        for i in range(columns+1):
            t = i/columns
            u = 1.42+2.26*t
            wave = .030*sin(2*pi*(10*t+.08*fraction))+.007*sin(2*pi*(20*t+.14*fraction))
            geometry.append(world(u,13.673+wave,z+.011*(1.-fraction)*sin(16*pi*t)))
    faces = []
    for row in range(levels):
        for j in range(columns):
            k = row*(columns+1)+j
            faces.append((k,k+1,k+1+columns+1,k+columns+1))
    name = "609 湖侧玻璃内 · 实拍可辨的西端浅布帘"
    data = bpy.data.meshes.new(name)
    data.from_pydata(geometry,[],faces)
    data.materials.append(variant(None,"curtain-face"))
    data.polygons.foreach_set("use_smooth",[True]*len(faces))
    data.update()
    result = bpy.data.objects.new(name,data)
    target.objects.link(result)
    result["component_id"] = CURTAIN_ID
    result["part_id"] = "SYSU-SC-DRAFT-PART-000218"
    result["entity_id"] = "SYSU-SC-DRAFT-BLDG-000218"
    result["geometry_revision"] = "SYSU-SC-DRAFT-GEOM-000218-R001-R171-CURTAIN"
    result["role"] = "furnishing"
    result["room_id"] = "L1-WEST"
    result["evidence_state"] = "photo_estimated"
    result["source_record_id"] = "K609-LAKE-2026: 00:19 and 00:52; estimated lower west end opening"
    return result


def apply(scene,code=CODE,index_path=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    index = index_path or INDEX
    representation,assignments,rows = face_design(scene,index)
    needed = REQUIRED if room_collection(scene,representation) else REQUIRED-{"ac-enamel"}
    if missed:=needed-{row["recipe"] for row in rows}:
        raise ValueError(f"609 native or full local packed art with 2026 glazing required. Missing: {sorted(missed)}")
    if any(obj.library is not None or obj.data.library is not None for obj in assignments):
        raise ValueError("Apply 609 to a local editable/packed append, before publishing or linking the scene")
    prepared = {key:[(j,variant(original,name),indices) for (j,original,name),indices in group] for key,group in assignments.items()}
    for obj,work in prepared.items():
        if representation=="editable":
            for j,material,_ in work:
                slot = obj.material_slots[j]
                slot.link = "OBJECT"
                slot.material = material
            continue
        faces = array("i",[0])*len(obj.data.polygons)
        obj.data.polygons.foreach_get("material_index",faces)
        for _,material,indices in work:
            slot = next((j for j,m in enumerate(obj.material_slots) if m.material==material),None)
            if slot is None:
                slot = len(obj.data.materials)
                obj.data.materials.append(material)
            for i in indices:
                faces[i] = slot
        obj.data.polygons.foreach_set("material_index",faces)
        obj.data.update()
    curtain(scene,representation)
    return review(scene,code,index)


def review(scene,code=CODE,index_path=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    representation,_,rows = face_design(scene,index_path or INDEX)
    interior = room_collection(scene,representation) is not None
    needed = REQUIRED if interior else REQUIRED-{"ac-enamel"}
    missing = sorted(needed-{r["recipe"] for r in rows})
    unbound = [row for row in rows if not row["asserted"]]
    panel = next((o for o in scene.objects if o.get("component_id")==CURTAIN_ID),None)
    return {"code":CODE,"applicable":True,"representation":representation,"full_interior_present":interior,
            "passed":not (missing or unbound or (interior and panel is None)),
            "components":len({r["component_id"] for r in rows}),"effective_bindings":len(rows),"faces":sum(r["count"] for r in rows),
            "opening_curtain":panel.name if panel else None,"missing_recipes":missing,"unbound":unbound,"binding_receipt":rows}
