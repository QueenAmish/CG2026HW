"""Editable-library surface update of SYSU South Campus 301, before mesh packing."""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import sys

import bpy

BUILDINGS = Path(__file__).resolve().parents[1]
if str(BUILDINGS) not in sys.path:
    sys.path.insert(0,str(BUILDINGS))
import shader17


CODE = "000295"
ORIGINAL = "r171_301_original_material"
APPLIED = "r171_301_finish"
EXACT = {
    "site.south.lake-rail": {"steel":"lake-rail", "tile":"low-rail-base"},
    "site.south.terrace-piers": {"concrete":"pier"},
    "site.south_terrace.base.00": {"concrete":"arc-floor"},
    "site.west_terrace.base.00": {"concrete":"arc-floor"},
    "south.hip-cap": {"tower_tile":"south-hip-tile"},
    "east.portico.soffit": {"beam":"east-soffit", "coping":"east-trim"},
    "east.signband": {"tile":"east-glazed-band", "letter":"east-red-letter", "beam":"east-soffit"},
    "east.signband-joints": {"sill":"band-joints", "joint":"band-joints"},
    "east.entry.glass-portal": {"shadow":"door-reveal", "steel":"portal-frame", "glass":"portal-glass"},
    "east.entry.open-leaves": {"steel":"portal-frame", "glass":"portal-glass"},
    "L1-105.frames": {"glass":"internal-glass"},
}
ARC = re.compile(r"^L([1-3])\.south\.(curved-wall|curved-window|belt|drip)$")
WING = re.compile(r"^L([1-3])\.facade\.(edge(?:09|10|11|12|13)|lake)\.(wall|frames)$")
RETREAT = re.compile(r"^L(?:4\.upper\.00\.0[5-9]|5\.upper\.00\.0[3-6])\.(wall|frames)$")
EAST_ROAD_WING = re.compile(r"^L[1-3]\.east\.(road-wing|north-return|high-gallery)\.(wall|frames)$")
EAST_COLUMN = re.compile(r"^L[12]\.east\.entry-column-0[1-4]$")


@dataclass(frozen=True)
class Surface:
    color: str
    roughness: float
    color_variation: float
    color_scale: float
    micro_scale: float
    relief_m: float
    metal: float = 0.
    coat: float = 0.
    wet: float = 0.
    wet_z_m: float = 0.
    runoff_z_m: float = 0.


FINISHES = {
    "arc-wall-l1": Surface("bebfb4", .48, .132, 7.3, 245., .00027, coat=.08, wet=.24, wet_z_m=16.15, runoff_z_m=19.15),
    "arc-wall-l2": Surface("c9c8bb", .46, .092, 9.2, 262., .00019, coat=.08, runoff_z_m=22.86),
    "arc-wall-l3": Surface("ccc8ba", .50, .106, 10.2, 263., .00022, coat=.06),
    "wing-lower": Surface("c0c0b7", .55, .154, 8.3, 248., .00027, coat=.045, wet=.18, wet_z_m=16.10),
    "wing-upper": Surface("cbc9bd", .51, .114, 11.2, 254., .00021, coat=.055),
    "arc-belt": Surface("c6c2b4", .56, .140, 15.4, 226., .00034, coat=.042),
    "arc-drip": Surface("a3a296", .71, .134, 14.1, 221., .00038),
    "sill": Surface("a8a99e", .58, .170, 19.3, 261., .00028),
    "arc-frame": Surface("656961", .34, .105, 22.7, 370., .00006, metal=.62),
    "wing-frame": Surface("7e837b", .39, .081, 24.8, 380., .00007, metal=.62),
    "lake-rail": Surface("646a65", .39, .132, 14.6, 310., .00011, metal=.59),
    "low-rail-base": Surface("a7a59a", .64, .152, 17.1, 220., .00039, wet=.18, wet_z_m=16.05),
    "pier": Surface("87877c", .77, .212, 21.7, 198., .00053),
    "arc-floor": Surface("aaa89a", .73, .199, 28.1, 188., .00057),
    "south-hip-tile": Surface("ac7751", .53, .184, 17.3, 219., .00030, coat=.10),
    "east-soffit": Surface("c1bbb0", .66, .090, 14.2, 231., .00022),
    "east-trim": Surface("d4d0c3", .49, .102, 16.2, 241., .00021),
    "east-glazed-band": Surface("dedbd1", .33, .068, 15.3, 305., .00008, coat=.14),
    "east-red-letter": Surface("913e37", .46, .084, 22.0, 286., .00010, coat=.10),
    "band-joints": Surface("bcb6a6", .71, .110, 39.0, 300., .00017),
    "column-ceramic": Surface("af8071", .42, .137, 24.0, 280., .00014, coat=.14),
    "column-joint": Surface("be9e90", .71, .090, 28.0, 296., .00022),
    "door-reveal": Surface("64635c", .58, .127, 14.5, 250., .00016),
    "portal-frame": Surface("a7aaa4", .31, .092, 28.2, 393., .00008, metal=.74),
}
GLASS = {
    "arc-lower-glass": ((.949,.972,.954,1.), .122, .975),
    "arc-upper-glass": ((.926,.953,.943,1.), .187, .955),
    "wing-glass": ((.947,.966,.963,1.), .157, .966),
    "portal-glass": ((.974,.986,.975,1.), .106, .988),
    "internal-glass": ((.980,.988,.979,1.), .108, .989),
}


def original(material):
    other = material.get(ORIGINAL)
    return other if isinstance(other,bpy.types.Material) else material


def source(material):
    material = original(material)
    other = material.get("r17_source_surface")
    if isinstance(other,bpy.types.Material):
        return other.name
    return material.get("r17_finish_review_source") or material.name


def recipe(component, kind):
    explicit = EXACT.get(component, {}).get(kind)
    if explicit:
        return explicit
    if arc := ARC.match(component):
        level, feature = arc.groups()
        if feature == "curved-wall" and kind == "tile":
            return f"arc-wall-l{level}"
        if feature == "curved-window" and kind == "glass":
            return "arc-lower-glass" if level == "1" else "arc-upper-glass"
        return {"steel":"arc-frame", "coping":"arc-belt", "sill":"arc-drip" if feature=="drip" else "sill"}.get(kind)
    if WING.match(component) or RETREAT.match(component) or EAST_ROAD_WING.match(component):
        return {"tile":"wing-lower" if component.startswith("L1.") else "wing-upper", "sill":"sill",
                "glass":"wing-glass", "steel":"wing-frame"}.get(kind)
    if EAST_COLUMN.match(component):
        return {"column":"column-ceramic", "joint":"column-joint"}.get(kind)
    if component.startswith("east.sign.") and kind == "letter":
        return "east-red-letter"
    return None


def choice(scene):
    external = bpy.data.collections.get(f"Exterior_{CODE}")
    interior = bpy.data.collections.get(f"Interior_{CODE}")
    if not external or not interior:
        return []
    scene_ids = {o.name for o in scene.objects}
    tested = list(external.all_objects) + [obj for obj in interior.all_objects if obj.get("component_id") == "L1-105.frames"]
    rows = []
    for obj in tested:
        if obj.type != "MESH" or obj.name not in scene_ids or obj.hide_render:
            continue
        component = obj.get("component_id") or obj.get("feature_id")
        if not component:
            continue
        counts = Counter(p.material_index for p in obj.data.polygons)
        for i,slot in enumerate(obj.material_slots):
            if not (slot.material and counts[i]):
                continue
            raw = source(slot.material)
            name = recipe(component, raw)
            if name:
                rows.append((component,obj,i,raw,name,counts[i]))
    return sorted(rows,key=lambda p:(p[0],p[1].name,p[2]))


def add_drip_response(material, group, shader, ceiling):
    """Wet response immediately below the saved arc drip line, in world metres."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    position = nodes.new("ShaderNodeNewGeometry")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    link(position.outputs["Position"],separate.inputs[0])
    below = nodes.new("ShaderNodeMapRange")
    below.label = "现有下沿正下方 0.72 m 的衰减"
    for key,val in zip(("From Min","From Max","To Min","To Max"),(ceiling-.72,ceiling-.025,0.,1.),strict=True):
        below.inputs[key].default_value = val
    link(separate.outputs["Z"],below.inputs["Value"])
    mask = nodes.new("ShaderNodeMath")
    mask.operation = "LESS_THAN"
    mask.inputs[1].default_value = ceiling
    link(separate.outputs["Z"],mask.inputs[0])
    plan = nodes.new("ShaderNodeVectorMath")
    plan.operation = "MULTIPLY"
    plan.inputs[1].default_value = (2.83,2.83,.24)
    link(position.outputs["Position"],plan.inputs[0])
    runoff = nodes.new("ShaderNodeTexNoise")
    runoff.inputs["Scale"].default_value = 1.0
    runoff.inputs["Detail"].default_value = 2.0
    link(plan.outputs[0],runoff.inputs["Vector"])
    blend = nodes.new("ShaderNodeMath")
    blend.operation = "MULTIPLY_ADD"
    blend.inputs[2].default_value = 0.
    link(below.outputs[0],blend.inputs[0])
    link(mask.outputs[0],blend.inputs[1])
    factor = nodes.new("ShaderNodeMath")
    factor.operation = "MULTIPLY"
    link(blend.outputs[0],factor.inputs[0])
    link(runoff.outputs["Fac"],factor.inputs[1])
    tint = nodes.new("ShaderNodeMixRGB")
    tint.name = "R17 301 Existing Drip Response"
    tint.label = "浅水迹 · 原弧檐实体线脚下"
    tint.blend_type = "MULTIPLY"
    tint.inputs[2].default_value = (.78,.80,.752,1.)
    link(factor.outputs[0],tint.inputs[0])
    link(group.outputs["Color"],tint.inputs[1])
    link(tint.outputs[0],shader.inputs["Base Color"])


def configure(material, name):
    shader = shader17.surface_node(material)
    if shader is None:
        raise ValueError(f"000295 unsupported base surface {material.name}")
    if name in GLASS:
        c,r,t = GLASS[name]
        values = {"Base Color":c,"Roughness":r,"Transmission Weight":t,"Alpha":1.,
                  "Metallic":0.,"IOR":1.48,"Coat Weight":0.0}
        for key,val in values.items():
            setting = shader.inputs[key]
            if setting.is_linked:
                raise ValueError(f"000295 unexpected glazing connection {material.name}:{key}")
            setting.default_value = val
        material.diffuse_color = (*c[:3],.58)
        return
    f = FINISHES[name]
    group = material.node_tree.nodes.get("R17 Surface Finish")
    if group is None:
        shader17.layer(material,"stone",f.color,1.,0.,False,0.,0.,(1.,1.,1.))
        group = material.node_tree.nodes.get("R17 Surface Finish")
    values = {"Color Target":shader17.srgba(f.color), "Color Mix":1., "Color Scale":f.color_scale,
              "Color Variation":f.color_variation, "Micro Scale":f.micro_scale, "Micro Relief m":f.relief_m,
              "Material Roughness":f.roughness, "Roughness Mix":.91, "Contact Polish":0.,
              "Moisture":f.wet, "Moisture Ceiling Z":f.wet_z_m, "Individual Brick Variation":0.}
    for key,val in values.items():
        group.inputs[key].default_value = val
    shader.inputs["Metallic"].default_value = f.metal
    shader.inputs["Coat Weight"].default_value = f.coat
    shader.inputs["Coat Roughness"].default_value = .35
    material.diffuse_color = values["Color Target"]
    if f.runoff_z_m:
        add_drip_response(material,group,shader,f.runoff_z_m)


def variant(material, name):
    base = original(material)
    if material.get(APPLIED) == name:
        return material
    label = f"R17 301 {name} {base.name.split(' ')[-1]}"
    exists = bpy.data.materials.get(label)
    if exists and exists.get(ORIGINAL) == base and exists.get(APPLIED) == name:
        return exists
    new = base.copy()
    new.name = label
    configure(new,name)
    new[ORIGINAL] = base
    new[APPLIED] = name
    return new


REQUIRED = {"arc-wall-l1","arc-wall-l2","arc-wall-l3","arc-lower-glass","arc-upper-glass","arc-belt",
            "lake-rail","wing-glass","portal-glass","internal-glass","east-red-letter","column-ceramic"}


def apply(scene, code):
    if str(code) != CODE:
        return {"code":str(code),"passed":True,"applicable":False,"bindings":[]}
    plan = choice(scene)
    if missing := REQUIRED - {row[4] for row in plan}:
        raise ValueError(f"000295 exterior and interior editable collections required. Missing finishes: {sorted(missing)}")
    prepared = [(obj.material_slots[i],variant(obj.material_slots[i].material,name)) for _,obj,i,_,name,_ in plan]
    for slot,material in prepared:
        slot.link = "OBJECT"
        slot.material = material
    return review(scene,code)


def review(scene, code=CODE):
    if str(code) != CODE:
        return {"code":str(code),"passed":True,"applicable":False,"bindings":[]}
    rows, failures = [], []
    for component,obj,i,raw,name,count in choice(scene):
        slot = obj.material_slots[i]
        m = slot.material
        verified = slot.link=="OBJECT" and m.get(APPLIED)==name and isinstance(m.get(ORIGINAL),bpy.types.Material)
        if verified:
            shader = shader17.surface_node(m)
            if name in GLASS:
                _,rough,transmission = GLASS[name]
                checks = {"Alpha":1.,"Transmission Weight":transmission,"Roughness":rough}
                verified = shader and all(abs(shader.inputs[k].default_value-v)<.00001 for k,v in checks.items())
            else:
                group = m.node_tree.nodes.get("R17 Surface Finish")
                verified = shader and group and shader.inputs["Base Color"].is_linked and abs(group.inputs["Color Mix"].default_value-1.)<.00001
        if not verified:
            failures.append([component,i])
        rows.append({"component_id":component,"effective_slot":i,"source_surface":raw,"finish":name,"faces":count,"material":m.name})
    missing = REQUIRED - {row["finish"] for row in rows}
    return {"code":CODE,"applicable":True,"passed":not (missing or failures),"missing_finishes":sorted(missing),
            "binding_failures":failures,"objects":len({r["component_id"] for r in rows}),"slots":len(rows),
            "faces":sum(row["faces"] for row in rows),"bindings":rows}
