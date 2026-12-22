"""Local pre-packing material treatment for the already repaired south entry of 161."""

from collections import Counter
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path
import re
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))
import shader17

CODE = "000283"
SOURCE = "r171_161_south_original_material"
FINISH = "r171_161_south_finish"
BRICK_AXIS = (cos(radians(6.08)),sin(radians(6.08)),0.)
RETURN_AXIS = (-BRICK_AXIS[1],BRICK_AXIS[0],0.)
ORIGIN = (591.45,315.03,0.)
TREAD_Z = 10.620
PROTECTED = {"161-SOUTH-PORCH-APRON","R171/161/SOUTH/TERRACE-RETURN","R171/161/SOUTH/FLUSH-STONE"}
EXACT = {
    "L1-S-MAIN-PORCH-ENCLOSURE":{"brick":"fired-clay"},
    "L1-S-PORCH-PIERS":{"brick":"fired-clay","brick_detail":"pier-head","masonry":"pier-plinth"},
    "L1-S-PORCH-CANOPY":{"trim":"soffit","frame":"canopy-drip"},
    "L1-S-PORCH-DECK":{"paving":"porch-granite"},
    "L1-S-ENTRY-FRAME":{"frame":"door-frame"},
    "L1-S-ENTRY-PARKED-LEAVES":{"frame":"door-frame"},
    "L1-S-ENTRY-PANES":{"glass":"door-glass"},
    "L1-CENTRAL-STAIR-OUTER":{"wall":"lobby-white"},
    "L1-GROUND-LOBBY-DIV-west":{"wall":"lobby-white"},
    "L1-GROUND-LOBBY-DIV-east":{"wall":"lobby-white"},
    "L1-STRUCTURAL-SLAB":{"floor":"lobby-floor"},
    "L1-S-LOBBY-NOTICE-PANEL":{"porcelain":"notice-paper","equipment":"lobby-panel","wood":"lobby-veneer"},
    "L1-S-LOBBY-WALL-BASE-TRIM":{"masonry":"base-ceramic","trim":"soffit"},
    "L1-S-INFORMATION-DESK-AND-SEATING":{"wood":"lobby-veneer"},
    "L1-S-LOBBY-WAITING-SEATS":{"wood":"lobby-veneer","fabric":"seat-fabric"},
}
PORCH_WALL = re.compile(r"^L1-S-PORCH-(?:RETURN|SHOULDER)-[EW]$")
SIDE_LIGHT = re.compile(r"^L1-S-PORCH-SIDELIGHT-[12](?:-PANE)?$")
FACADE = re.compile(r"^L[23]-S-(?:CENTRAL-FACADE|CORE-SILL-RECESS|CORE-CASING-[1-4](?:-PANE)?)$")


@dataclass(frozen=True)
class Surface:
    color: str
    family: str
    roughness: float
    variation: float
    relief_m: float
    fine_scale: float
    metal: float = 0.
    polish: float = 0.


LOOKS = {
    "fired-clay": Surface("b9614b","brick",.69,.088,.00023,238.),
    "pier-head": Surface("b67059","brick",.67,.083,.00022,253.),
    "pier-plinth": Surface("b09b88","stone",.71,.112,.00043,201.),
    "soffit": Surface("dad6ca","paint",.70,.044,.00011,261.),
    "canopy-drip": Surface("8e8b80","metal",.49,.072,.00008,304.,metal=.41),
    "porch-granite": Surface("a9a597","granite",.68,.241,.00060,181.,polish=.10),
    "door-frame": Surface("4f5350","metal",.385,.063,.000077,300.,metal=.53),
    "side-frame": Surface("5f625c","metal",.405,.051,.000075,305.,metal=.48),
    "lobby-white": Surface("e5dfcf","paint",.73,.044,.00014,230.),
    "lobby-floor": Surface("b3aa98","stone",.59,.173,.00037,211.,polish=.085),
    "notice-paper": Surface("e0dcc9","paint",.82,.052,.000095,296.),
    "lobby-panel": Surface("a4a091","polymer",.66,.103,.00016,228.),
    "base-ceramic": Surface("a79b88","tile",.63,.115,.00022,239.),
    "lobby-veneer": Surface("a98a6a","wood",.46,.156,.00023,202.,polish=.06),
    "seat-fabric": Surface("777974","cloth",.79,.147,.00023,299.),
    "window-sill": Surface("c8c4b7","stone",.62,.114,.00031,212.),
}
GLASS = {
    "door-glass": ((.974,.982,.971,1.),.106,.984,1.48),
    "side-glass": ((.936,.957,.943,1.),.134,.973,1.49),
    "upper-glass": ((.943,.960,.950,1.),.139,.964,1.49),
}


def original(material):
    src = material.get(SOURCE)
    return src if isinstance(src,bpy.types.Material) else material


def kind(material):
    material = original(material)
    previous = material.get("r17_source_surface")
    if isinstance(previous,bpy.types.Material):
        return previous.name.removeprefix("161 ")
    name = material.get("r17_finish_review_source") or material.get("r17_appearance_source") or material.name
    return name.removeprefix("161 ")


def recipe(key,raw):
    if name:=EXACT.get(key,{}).get(raw):
        return name
    if PORCH_WALL.match(key) and raw=="brick":
        return "fired-clay"
    if SIDE_LIGHT.match(key):
        return {"frame":"side-frame","glass":"side-glass"}.get(raw)
    if FACADE.match(key):
        return {"brick":"fired-clay","brick_detail":"pier-head","trim":"window-sill",
                "glass":"upper-glass","frame":"side-frame"}.get(raw)
    return None


def math_node(tree, op,a,b=None):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = op
    for j,v in enumerate((a,b)):
        if v is None:
            continue
        if isinstance(v,bpy.types.NodeSocket):
            tree.links.new(v,node.inputs[j])
        else:
            node.inputs[j].default_value = v
    return node.outputs[0]


def dot(tree,vector,axis,origin=False):
    node = tree.nodes.new("ShaderNodeVectorMath")
    node.operation = "DOT_PRODUCT"
    node.inputs[1].default_value = axis
    tree.links.new(vector,node.inputs[0])
    value = node.outputs["Value"]
    if origin:
        return math_node(tree,"SUBTRACT",value,sum(a*b for a,b in zip(axis,ORIGIN,strict=True)))
    return value


def local_position(tree):
    geometry = tree.nodes.new("ShaderNodeNewGeometry")
    p = geometry.outputs["Position"]
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(p,split.inputs[0])
    return geometry,dot(tree,p,BRICK_AXIS,True),dot(tree,p,RETURN_AXIS,True),split.outputs["Z"]


def bounded(tree,value,lo,hi):
    lower = math_node(tree,"GREATER_THAN",value,lo)
    upper = math_node(tree,"LESS_THAN",value,hi)
    return math_node(tree,"MULTIPLY",lower,upper)


def brick_surface(material, shader, name):
    tree = material.node_tree
    g,u,v,z = local_position(tree)
    side = math_node(tree,"ABSOLUTE",dot(tree,g.outputs["Normal"],RETURN_AXIS))
    n = math_node(tree,"GREATER_THAN",side,.61)
    change_axis = math_node(tree,"MULTIPLY",math_node(tree,"SUBTRACT",u,v),n)
    axis = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(math_node(tree,"ADD",v,change_axis),axis.inputs["X"])
    tree.links.new(math_node(tree,"SUBTRACT",z,TREAD_Z),axis.inputs["Y"])
    brick = tree.nodes.new("ShaderNodeTexBrick")
    brick.name = "161 fired clay and recessed mortar"
    brick.label = "米制温红细面砖与灰米色浆缝"
    brick.offset = .5
    brick.offset_frequency = 2
    brick.squash = 1.
    colors = ("b96b55","a85c49") if name=="pier-head" else ("bd6a50","a65340")
    base = {"Color1":shader17.srgba(colors[0]),"Color2":shader17.srgba(colors[1]),"Mortar":shader17.srgba("aa9081"),
            "Scale":1.0,"Mortar Size":.0044,"Mortar Smooth":.0024,"Brick Width":.226,"Row Height":.064}
    for key,value in base.items():
        brick.inputs[key].default_value = value
    tree.links.new(axis.outputs[0],brick.inputs["Vector"])
    mottling = tree.nodes.new("ShaderNodeTexNoise")
    mottling.inputs["Scale"].default_value = 31.5
    mottling.inputs["Detail"].default_value = 2.
    tree.links.new(g.outputs["Position"],mottling.inputs["Vector"])
    low_contrast = math_node(tree,"ADD",math_node(tree,"MULTIPLY",mottling.outputs["Fac"],.094),.954)
    macro = tree.nodes.new("ShaderNodeMixRGB")
    macro.blend_type = "MULTIPLY"
    macro.inputs[0].default_value = 1.
    macro.label = "低幅烧制色差"
    tree.links.new(brick.outputs["Color"],macro.inputs[1])
    tree.links.new(low_contrast,macro.inputs[2])
    tree.links.new(macro.outputs[0],shader.inputs["Base Color"])

    bump = tree.nodes.new("ShaderNodeBump")
    bump.name = "161 recessed mortar micro relief"
    bump.invert = True
    bump.inputs["Strength"].default_value = .53
    bump.inputs["Distance"].default_value = .0026
    if shader.inputs["Normal"].is_linked:
        tree.links.new(shader.inputs["Normal"].links[0].from_socket,bump.inputs["Normal"])
    tree.links.new(brick.outputs["Fac"],bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    mortar_rough = math_node(tree,"ADD",math_node(tree,"MULTIPLY",brick.outputs["Fac"],.135),.665)
    tree.links.new(mortar_rough,shader.inputs["Roughness"])


def lobby_floor(material, shader, old, group):
    tree = material.node_tree
    _,u,v,_ = local_position(tree)
    mask = math_node(tree,"MULTIPLY",bounded(tree,u,61.8,71.9),bounded(tree,v,-1.9,4.05))
    pick = tree.nodes.new("ShaderNodeMixRGB")
    pick.label = "仅有门厅的完成面"
    tree.links.new(mask,pick.inputs[0])
    tree.links.new(old.outputs["Color"],pick.inputs[1])
    tree.links.new(group.outputs["Color"],pick.inputs[2])
    tree.links.new(pick.outputs[0],shader.inputs["Base Color"])
    varied = math_node(tree,"SUBTRACT",group.outputs["Roughness"],old.outputs["Roughness"])
    rough = math_node(tree,"ADD",old.outputs["Roughness"],math_node(tree,"MULTIPLY",mask,varied))
    tree.links.new(rough,shader.inputs["Roughness"])
    mix_normal = tree.nodes.new("ShaderNodeMix")
    mix_normal.data_type = "VECTOR"
    tree.links.new(mask,mix_normal.inputs[0])
    tree.links.new(old.outputs["Normal"],mix_normal.inputs[4])
    tree.links.new(group.outputs["Normal"],mix_normal.inputs[5])
    tree.links.new(mix_normal.outputs[1],shader.inputs["Normal"])


def configure(material,name):
    surface = shader17.surface_node(material)
    if surface is None:
        raise ValueError(f"No Principled response in 161 active finish {material.name}")
    if name in GLASS:
        color,r,t,ior = GLASS[name]
        for k,v in (("Base Color",color),("Transmission Weight",t),("Roughness",r),("IOR",ior),("Alpha",1.)):
            socket = surface.inputs[k]
            if socket.is_linked:
                raise ValueError(f"Unexpected linked optical control {material.name}: {k}")
            socket.default_value = v
        material.diffuse_color = (*color[:3],.68)
        return

    f = LOOKS[name]
    group = material.node_tree.nodes.get("R17 Surface Finish")
    if group is None:
        shader17.layer(material,f.family,f.color,1.,0.,False,0.,0.,(1.,1.,1.))
        group = material.node_tree.nodes.get("R17 Surface Finish")
    old_group = None
    tree = material.node_tree
    if name=="lobby-floor":
        old_group = tree.nodes.new("ShaderNodeGroup")
        old_group.node_tree = group.node_tree
        for a,b in zip(group.inputs,old_group.inputs,strict=True):
            if a.is_linked:
                tree.links.new(a.links[0].from_socket,b)
            else:
                b.default_value = a.default_value
    color = shader17.srgba(f.color)
    pairs = {"Color Target":color,"Color Mix":1.,"Color Variation":f.variation,"Micro Relief m":f.relief_m,
             "Micro Scale":f.fine_scale,"Material Roughness":f.roughness,"Roughness Mix":.95,
             "Only Upward":1.,"Contact Polish":f.polish,"Individual Brick Variation":0.,
             "Moisture":.09 if name=="pier-plinth" else 0.,"Moisture Ceiling Z":10.81}
    for k,v in pairs.items():
        group.inputs[k].default_value = v
    surface.inputs["Metallic"].default_value = f.metal
    if name in {"fired-clay","pier-head"}:
        brick_surface(material,surface,name)
    if old_group:
        lobby_floor(material,surface,old_group,group)
    material.diffuse_color = color


def variant(material,name):
    if material.get(FINISH)==name:
        return material
    base = original(material)
    label = f"R17 161 {name} {base.name.rsplit(' ',1)[-1]}"
    old = bpy.data.materials.get(label)
    if old and old.get(SOURCE)==base and old.get(FINISH)==name:
        return old
    m = base.copy()
    m.name = label
    configure(m,name)
    m[SOURCE] = base
    m[FINISH] = name
    return m


def collect(scene):
    present = {o.name for o in scene.objects}
    collections = [bpy.data.collections.get(n) for n in (f"Exterior_{CODE}",f"Interior_{CODE}")]
    result,protected = [],{}
    for col in collections:
        if not col:
            continue
        for obj in col.all_objects:
            if obj.name not in present or obj.type!="MESH" or obj.hide_render:
                continue
            key = obj.get("component_id") or obj.name
            if key in PROTECTED:
                protected[key] = {"faces":len(obj.data.polygons),"vertices":len(obj.data.vertices),
                                  "material_slots":[m.material.name for m in obj.material_slots if m.material]}
                continue
            if key not in EXACT and not (PORCH_WALL.match(key) or SIDE_LIGHT.match(key) or FACADE.match(key)):
                continue
            counts = Counter(p.material_index for p in obj.data.polygons)
            for j,slot in enumerate(obj.material_slots):
                if slot.material and counts[j] and (finish:=recipe(key,kind(slot.material))):
                    result.append((key,obj,j,finish,counts[j]))
    return sorted(result,key=lambda row:(row[0],row[1].name,row[2])),protected


REQUIRED = {"fired-clay","pier-plinth","porch-granite","door-glass","side-glass","lobby-white","notice-paper"}


def apply(scene, code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    rows,protected = collect(scene)
    missing = REQUIRED-{r[3] for r in rows}
    if missing or protected.keys()!=PROTECTED:
        raise ValueError(f"Use the signed local 161 derivative with the south step fit. Missing: {sorted(missing)}")
    if any(obj.library or obj.data.library for _,obj,_,_,_ in rows):
        raise ValueError("161 exterior and interior need local editable use before packing")
    pairs = [(obj.material_slots[i],variant(obj.material_slots[i].material,finish)) for _,obj,i,finish,_ in rows]
    for slot,material in pairs:
        slot.link = "OBJECT"
        slot.material = material
    return review(scene,code)


def review(scene, code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    rows,protected = collect(scene)
    missing = sorted(REQUIRED-{r[3] for r in rows})
    bindings = [{"component_id":key,"index":i,"finish":finish,"faces":count,"effective_material":obj.material_slots[i].material.name}
                for key,obj,i,finish,count in rows]
    bad = [key for key,obj,i,finish,_ in rows if obj.material_slots[i].material.get(FINISH)!=finish or obj.material_slots[i].link!="OBJECT"]
    return {"code":CODE,"applicable":True,"passed":bool(not missing and not bad and protected.keys()==PROTECTED),
            "components":len({r["component_id"] for r in bindings}),"slots":len(bindings),
            "faces":sum(r["faces"] for r in bindings),"bindings":bindings,"missing_materials":missing,"errors":bad,
            "protected_door_deck_revisions":protected}
