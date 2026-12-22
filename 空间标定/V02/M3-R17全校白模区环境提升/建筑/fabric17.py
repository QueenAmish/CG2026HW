"""R17 单栋衍生库的表面设计、应用与保存版回读接口。"""

from array import array
from collections import Counter
from dataclasses import astuple, dataclass, replace
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

import bpy
from mathutils import Vector

from r16217 import FAMILY_KIND, PARTS as NORTH_LAKE_PARTS, PROTECTED_FAMILIES, RECIPE_KIND, calibrated_slots, weather_for
from shader17 import architectural_glass, interior_face_coating, layer, lintel_runoff, principled, scholar_glass, surface_node


HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent / "预审" / "分区放行.json"
REVISION = "R17-building-surfaces-01"
RECEIPT = "r17_building_surface_receipt"
SOURCE_MAT = "r17_source_surface"

WALL_KINDS = {
    "brick": ("brick", "a1624b"),
    "light_tile": ("tile", "dedbd0"),
    "warm_tile": ("tile", "ba8c72"),
    "stone_coat": ("stone_coat", "b7b1a5"),
}
WALL_COLORS = {
    "000002": "9a5e4a", "000003": "a45c48", "000004": "8e503d",
    "000009": "a9604c", "000010": "e8dfcf", "000011": "a56850",
    "000012": "a75b46", "000037": "b9aa98", "000040": "a65e50",
    "000049": "9f7061", "000051": "a45f4c", "000052": "a0614d",
    "000067": "a26651", "000068": "9b604e", "000071": "a56951", "000074": "994839",
    "000091": "8a5045", "000096": "a4634e", "000098": "a06350",
    "000106": "a65f47", "000113": "c6c2b9", "000114": "a56850",
    "000129": "ae6951", "000136": "a45e50", "000139": "a5614d", "000268": "805044",
    "000271": "e6e2da", "000273": "e1d8ce", "000274": "a35e4c",
    "000276": "a96750", "000277": "a25b48", "000278": "9a5444",
    "000282": "a95c4c", "000283": "a0554a", "000284": "a66050",
    "000287": "a87e69", "000288": "ad6954",
}
ROOF_COLORS = {
    "000003": "365a44", "000004": "3b5b48", "000047": "3c6148",
    "000051": "466751", "000052": "30614b", "000074": "3d6548", "000114": "386759", "000129": "3b6750", "000136": "3d6851", "000140": "37624d",
    "000266": "3f654e", "000274": "716961", "000277": "315542", "000278": "315b47",
}

GLASS_OR_SIGN = re.compile(
    r"glaz|glass|^pane$|screen|text|paper|logo|^light$|fixture.light|emiss|lamp|lens|display|water|"
    r"^sign$|标本|玻璃|图标|题字|发光|灯具", re.I
)
SKIP_ROLES = re.compile(r"^(landscape|site|site_detail|sign|signage|inscription|exhibit|exhibit_glazing)$", re.I)
SITE_COMPONENTS = re.compile(r"^(terrain|vegetation|planting|ground|earth|context)|street|terrain|frozen|land-display", re.I)
SITE_MATERIALS = re.compile(r"^(soil|land|site|terrain|plant(ed)?|grade|leaf)$", re.I)
STRUCTURAL_ROLES = {"wall", "wall_base", "trim", "column", "pilaster", "roof", "roof_tile", "roof_trim",
                    "structure", "canopy", "canopy_structure", "spandrel", "foundation", "roof_deck", "flashing",
                    "masonry", "wall_panel", "porch", "column_foot"}
FLOOR_ROLES = {"floor", "stair", "tread", "landing", "paving", "ramp", "threshold", "tread_edge", "step_nosing"}
CONTACT_NAME = re.compile(r"handle|handrail|grabrail|door.pull|push.bar|拉手|把手|扶手|门拉", re.I)
WOOD_VERTICAL = re.compile(r"joinery|shelf|bookcase|cabinet|arches|wood.frame|door|panel|木门|柜", re.I)
SLOT_KIND = (
    (r"mortar|joint|缝|灰浆", "joint"),
    (r"granite|stone|marbl|coping|precast|concrete|石|混凝土", "stone"),
    (r"timber|wood|laminate|oak|desk|panelling|木|板桌", "wood"),
    (r"fabric|cloth|linen|upholster|curtain|软包|织|布", "cloth"),
    (r"alumin|metal|steel|iron|frame|sash|stainless|钣金|铝|钢|铁", "metal"),
    (r"brick|masonry|砖", "brick"),
    (r"tile|ceramic|terrazzo|瓷|瓦", "tile"),
    (r"roof|membrane|roofing|防水", "roof"),
    (r"chalk|blackboard|^board$|黑板", "board"),
    (r"plaster|paint|cream|ivory|^wall$|^white$|涂料|抹灰", "paint"),
    (r"ceiling|acoustic|lining|interior|吊顶", "lining"),
    (r"vinyl|seat|rubber|plastic|equipment|polymer|胶|塑料", "polymer"),
    (r"^floor$|paving|^walk$|slab|地坪|铺装", "stone"),
)
SLOT_KIND = tuple((re.compile(pattern, re.I), category) for pattern, category in SLOT_KIND)
NEUTRAL_FINISH = {
    "wood": ("a98b69", .66), "cloth": ("716b62", .62), "tread": ("b4ada0", .42),
    "metal": ("83857e", .41), "board": ("43534b", .55),
}

LOCAL_HARD_SURFACES = {
    "000010": {"site/world_display_surface/paving"}, "000024": {"D117-site-paving"},
    "000064": {"D116-site-paving"}, "000094": {"258-west-forecourt"},
    "000135": {"site.east.cut_stone_forecourt"}, "000271": {"COURTYARD-DISPLAY"},
    "000284": {"SITE.N_ENTRY_TREADS"}, "000291": {"continuous_stone_paving_at_both_stair_toes"},
    "000292": {"FL-SITE_PAVING"},
}
GYM_PHOTO_FINISHES = {"court_wood", "gym_court_line", "gym_seat", "gym_aisle", "gym_concourse", "gym_rail", "gym_frame", "gym_acoustic"}
# Native building axes from the approved 369 model in EPSG:32649.
GYM_WALL_INWARD = {"e": (-.99739419, .07214446, 0.), "w": (.99739419, -.07214446, 0.),
                   "s": (.07214446, .99739419, 0.), "n": (-.07214446, -.99739419, 0.)}


@dataclass(frozen=True)
class Finish:
    kind: str
    tint: str | tuple | None = None
    tint_strength: float = 0.0
    polish: float = 0.0
    upward: bool = False
    moisture: float = 0.0
    ceiling_z: float = 0.0
    stretch: tuple = (1.0, 1.0, 1.0)
    islands: float = 0.0
    calibration: tuple = ()
    room_facing: tuple = ()


@lru_cache(maxsize=1)
def controls():
    data = json.loads((HERE / "逐栋资料与母件.json").read_text(encoding="utf-8-sig"))
    return {row["part_id"][-6:]: row for row in data["parts"]}


def component_id(obj):
    return str(obj.get("component_id", obj.name))


def building_groups(code):
    if code not in controls():
        raise ValueError(f"{code} 不在 R09 建筑库范围内")
    groups = [bpy.data.collections.get(name) for name in controls()[code]["building_collection_names"]]
    if any(group is None for group in groups):
        raise ValueError(f"{code} 须带原库室内和室外集合")
    return groups


def require_release(code):
    if not RELEASE.is_file():
        raise ValueError(f"分区放行文件尚未生成 {RELEASE}")
    eligible = json.loads(RELEASE.read_text(encoding="utf-8-sig")).get("eligible_parts", ())
    if code not in {str(part)[-6:] for part in eligible}:
        raise ValueError(f"{code} 未列入分区白模预审放行部件")


def local_objects(group):
    return [obj for obj in group.all_objects if obj.library is None and obj.type == "MESH"]


def visibility(scene, code, objects):
    layer = scene.view_layers[0]
    states = []
    hidden_patch = None
    for obj in sorted(objects, key=lambda x: (component_id(x), x.name)):
        viewport = obj.hide_get(view_layer=layer) if obj.name in layer.objects else None
        flags = [obj.hide_render, obj.hide_viewport, viewport]
        token = component_id(obj)
        states.append([token, obj.name, flags])
        if code == "000218" and token == "site-local-display-patch-native-fit":
            hidden_patch = dict(zip(("hide_render", "hide_viewport", "hide_get"), flags, strict=True))
    if code == "000218" and (hidden_patch is None or not hidden_patch["hide_render"]):
        raise ValueError("000218 的原场地补片缺失或在保存场景中可渲染")
    return {"sha256": sha256(describe(states)).hexdigest(), "pinned_hidden_patch": hidden_patch}


def stable_value(value):
    if isinstance(value, bpy.types.ID):
        return (type(value).__name__, value.name_full)
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if hasattr(value, "to_list"):
        return value.to_list()
    return value


def describe(value):
    return json.dumps(value, ensure_ascii=True, default=stable_value, sort_keys=True).encode()


def slot_summary(obj):
    return [(slot.link, slot.material.name_full if slot.material else None) for slot in obj.material_slots]


def signature(objects):
    geometry = sha256()
    assignments = sha256()
    meshes = {}
    for obj in sorted(objects, key=lambda o: (component_id(o), o.name)):
        mesh = obj.data
        ptr = mesh.as_pointer()
        if ptr not in meshes:
            digest = sha256(describe([mesh.name, len(mesh.vertices), len(mesh.edges), len(mesh.polygons),
                                      [source.name_full if source else None for source in mesh.materials]]))
            for seq, attr, stride, dtype in ((mesh.vertices, "co", 3, "f"), (mesh.edges, "vertices", 2, "i"),
                                            (mesh.loops, "vertex_index", 1, "i"),
                                            (mesh.polygons, "loop_total", 1, "i"),
                                            (mesh.polygons, "material_index", 1, "i")):
                buffer = array(dtype, [0]) * (len(seq) * stride)
                seq.foreach_get(attr, buffer)
                digest.update(buffer.tobytes())
            meshes[ptr] = digest.digest()
        geometry.update(meshes[ptr])
        geometry.update(describe([obj.name, obj.parent.name if obj.parent else "", list(map(list, obj.matrix_world)),
                                   [(key, stable_value(obj[key])) for key in sorted(obj.keys())],
                                   sorted(group.name for group in obj.users_collection)]))
        assignments.update(describe([obj.name, slot_summary(obj)]))
    return geometry.hexdigest(), assignments.hexdigest()


def simple_name(material):
    return re.split(r"[/·]", material.name)[-1].strip().lower()


def climate(obj, code, cid, name, exterior, kind):
    if not exterior:
        return (0.0, 0.0)
    # Register only the wet wall-foot zones visible in the building record.
    enabled = ((code == "000274" and any(tag in cid for tag in ("plinth", "sill", "墙脚", "wall-base"))) or
               (code == "000129" and ("north-tower-" in cid or "north-portico-plinth" in cid) and "stone" in name))
    if not enabled or kind not in {"brick", "tile", "stone", "paint"}:
        return (0.0, 0.0)
    bottom = min((obj.matrix_world @ Vector(pt)).z for pt in obj.bound_box)
    return (.13 if code == "000274" else .085, round(bottom + .32, 2))


def glazing_exception(obj, code, material, exterior):
    if not exterior:
        return None
    cid = component_id(obj).lower()
    name = simple_name(material)
    if code == "000004" and cid.startswith("ext.") and ("glazing" in cid or "sidelight_glass" in cid or "transom" in cid) and name == "frost":
        return Finish("martin_glass", "899394")
    if code == "000271" and cid == "arc-glazing":
        palette = {"glass_mid": "648fa6", "glass": "517a96", "glass_light": "7399ad"}
        if name in palette:
            return Finish("museum_glass", palette[name])
    return None


def renovated_room_finish(code, cid, role, room, name, exterior):
    if code == "000002" and not exterior:
        south = room.startswith("s") or cid.startswith(("int.s.", "floor.s.", "stairs.s."))
        if south and role in {"wall", "ceiling"} and name in {"wall", "ceiling"}:
            return Finish("paint" if role == "wall" else "lining", "e5ded4", .72)
        if room == "s131" or cid.startswith("s131."):
            if "acoustic_panel" in cid and name in {"panel", "edge"}:
                return Finish("wood" if name == "panel" else "joint", "a98a67" if name == "panel" else "766653", .85)
            if any(tag in cid for tag in ("chair_", ".stage.", "decorated_podium")):
                selected = {"seat": ("cloth", "625850"), "desk": ("wood", "956b4b"),
                            "edge": ("polymer", "514d45"), "metal": ("metal", "5b5d5a")}
                if name in selected:
                    return Finish(*selected[name], .77)
        if room in {"s109", "s201"} and name in {"desk", "seat"}:
            palette = {"desk": ("wood", "9e7650" if room == "s109" else "b39975"),
                       "seat": ("cloth", "605a54" if room == "s109" else "777469")}
            return Finish(*palette[name], .72)
    if code == "000277":
        return gym_finish(cid, role, room, name)
    return None


def gym_finish(cid, role, room, name):
    if cid == "369-court-hardwood" and name in {"gym369_court", "gym369_floor"}:
        tone = "c9ad87" if name == "gym369_court" else "ceb28c"
        return Finish("court_wood", tone, .99, .037, True, stretch=(5.4, .21, 2.8))
    if cid == "369-playing-court-lines":
        color = {"gym369_line": "e7e3d7", "gym369_alternate": "3f795d", "gym369_alternate2": "ad4044"}.get(name)
        if color:
            return Finish("gym_court_line", color, .96)
    if cid.startswith("369-zone-") and cid.endswith("-seats"):
        if name == "gym369_metal":
            return Finish("metal", "52595d", .91)
        if name == "gym369_seat_high":
            return Finish("gym_seat", "c62937", .98)
        if name == "gym369_seat_mid":
            return Finish("gym_seat", "c62937" if room.endswith("-s") else "1e4aa5", .98)
        if name == "gym369_seat_low":
            return Finish("gym_seat", "c62937" if room.endswith("-s") else "e0b637", .98)
    if cid == "369-folded-seating" and name == "gym369_seat_temp":
        return Finish("gym_seat", "bf2936", .97)
    if cid.startswith("369-zone-") and cid.endswith("-risers") and name == "gym369_plinth":
        return Finish("gym_aisle", "9da8ab", .91, .038, True)
    if role == "railing" and (cid.startswith("369-zone-") or cid.endswith("-l2-l3-rails")) and name == "gym369_metal":
        return Finish("gym_rail", "aab2b6", .93, .045)
    if cid == "369-l1-main-slab" and name == "gym369_floor":
        return Finish("gym_concourse", "b1ada2", .85, .036, True)
    if cid == "369-l2-ring-concourse" and name == "gym369_floor":
        return Finish("gym_aisle", "a5afb1", .85, .028, True)
    if cid in {"369-e-grade-door", "369-w-grade-door"} and name == "gym369_metal":
        return Finish("gym_frame", "676d6e", .91, .035)
    if cid == "369-bowl-front-acoustic-walls" and name == "gym369_wall_inside":
        return Finish("gym_acoustic", "cbbc9a", .92, stretch=(1.7, 1.7, .22))
    if cid == "369-north-screen-acoustic-wall" and name in {"gym369_wall_inside", "gym369_floor"}:
        return Finish("gym_acoustic", "caba92" if name == "gym369_wall_inside" else "cec0a0",
                      .94, stretch=(1.7, 1.7, .22))
    if cid == "369-acoustic-tile-canopy" and name == "gym369_wall_inside":
        return Finish("lining", "cbc3b3", .62)
    if cid == "369-soft-ducts" and name == "gym369_fabric":
        return Finish("cloth", "aeab9f", .71)
    return None


def finish_for(obj, code, material, exterior, allow_site=False):
    code_record = controls()[code]["finish_controls"]
    cid = component_id(obj).lower()
    role = str(obj.get("role", "")).lower()
    room = str(obj.get("room_id", "")).lower()
    name = simple_name(material)
    room_palette = renovated_room_finish(code, cid, role, room, name, exterior)
    if room_palette and not principled(material).inputs["Base Color"].is_linked:
        return room_palette
    permitted_site = allow_site and component_id(obj) in LOCAL_HARD_SURFACES.get(code, ())
    if code == "000004" and exterior and cid == "ext.south.plaque.lettering":
        return Finish("paint", "2a2926", .96)
    if code == "000288" and name == "enamel":
        if cid in {"sch-south-roundel-west", "sch-south-roundel-east"}:
            return Finish("scholar_" + cid.rsplit("-", 1)[-1])
        if cid in {"sch-closed-sky", "l1-sch-w-salon", "l1-sch-e-long-reading"}:
            return Finish("scholar_lamp")
    if code == "000011" and exterior and cid.startswith("east-rain-portico") and name == "stone":
        return Finish("wuzhan_lintel", ceiling_z=round(max((obj.matrix_world @ Vector(p)).z for p in obj.bound_box), 5))
    if code == "000271" and not exterior:
        if cid in {"portrait-ma", "portrait-pu"} and name == "stone":
            return Finish("bronze", "484341" if cid == "portrait-ma" else "564943", .96)
        if cid == "marine-turtle" and name == "stone":
            return Finish("exhibit_skin", "554b3d", .95)
        if cid == "elephant-habitat":
            display = {"stone": ("stone", "9c8e73"), "stone_dark": ("stone", "716754"),
                       "alt": ("stone", "a49a80"), "panelling": ("wood", "9e7850"),
                       "lining": ("stone", "a69c83")}
            if name in display:
                return Finish(*display[name], .93, stretch=(6., 6., .22) if name == "panelling" else (1., 1., 1.))
        if cid.startswith("elephant-") and cid != "elephant-habitat":
            colors = {"stone": "81796e" if cid.endswith("1") else "8e8476", "stone_dark": "564e47", "ivory": "ddcdb0"}
            if name in colors:
                return Finish("exhibit_skin" if name != "ivory" else "tile", colors[name], .97)
    if (GLASS_OR_SIGN.search(name) or SITE_MATERIALS.fullmatch(name) or
        (not permitted_site and (SKIP_ROLES.search(role) or SITE_COMPONENTS.search(cid))) or
        (code == "000271" and re.search(r"portrait|turtle|fossil-panel|animal|elephant|peacock", cid))):
        return None
    if name in {"recess", "binding", "enamel", "sculpture", "sculpture_detail", "alt", "dark", "gray", "seal"}:
        return None

    kind = next((category for regex, category in SLOT_KIND if regex.search(name)), None)
    if code == "000004" and exterior and name == "field" and ("voussoirs" in cid or ".outset." in cid):
        kind = "brick"
    if exterior and code == "000114" and name == "crest" and cid.startswith("roof."):
        kind = "tile"
    if code == "000282" and name == "cladding":
        kind = "brick"
    if permitted_site or kind == "stone" and (role in FLOOR_ROLES or "tread" in cid):
        kind = "tread"
    elif kind is None:
        if role in STRUCTURAL_ROLES:
            kind = "roof" if role.startswith("roof") else "paint"
        elif role in FLOOR_ROLES:
            kind = "tread"
        elif role in {"furniture", "equipment", "door", "railing", "window_frame"}:
            kind = "metal" if role.endswith("frame") or role == "railing" else "polymer"
        else:
            return None

    shade = tuple(material.diffuse_color[:3])
    native_tone = (max(shade) - min(shade)) > .17
    tint, blend = NEUTRAL_FINISH.get(kind, (None, 0.0)) if not native_tone else (None, 0.0)
    wall = code_record["主墙方案"]
    roof = code_record["主屋面方案"]
    if exterior and wall in WALL_KINDS and kind == "brick":
        kind, standard = WALL_KINDS[wall]
        tint = WALL_COLORS.get(code, standard)
        blend = .91 if code_record["资料层级"] in {"r162", "inspected"} else .74
    roof_forms = {"glazed_green": "glazed", "clay_muted": "roof", "painted_green": "coated_roof"}
    roof_zone = ("roof" in role or "tile" in role or "roof" in cid or "tile" in cid)
    flat_deck = any(token in cid for token in ("flat", "parapet", "service-deck", "equipment-spill"))
    if exterior and roof in roof_forms and kind in {"tile", "roof"} and roof_zone and not flat_deck:
        kind = roof_forms[roof]
        tint = ROOF_COLORS.get(code, "72706a" if roof == "clay_muted" else "5b6f5a")
        blend = .88 if code != "000043" else .29

    if code == "000288":
        if exterior and name == "roof" and (cid.startswith("r-") or cid in {"roof-fine-ribs", "roof-hips-ridges"}):
            kind, tint, blend = "roof", "496663", .89
        if exterior and cid == "e-segmental-arch" and name == "joint":
            kind, tint, blend = "brick", "a56550", .87
        if exterior and cid.startswith("w-") and name == "coping":
            kind, tint, blend = "stone", "b6a37e", .64
        if not exterior and kind == "wood" and (room.startswith("l1-sch") or room == "sg-upper"):
            if role == "floor":
                tint, blend = "997d59", .73
            elif "arches" in cid or "shelv" in cid:
                tint, blend = "923826", .82
        if exterior and kind == "metal" and name == "frame":
            tint, blend = "333a39", .86
    elif code == "000291" and room == "l3_308":
        guided = {"board": ("board", "263e32", .82), "oak": ("wood", "b18a64", .68),
                  "cloth": ("cloth", "777572", .63), "floor": ("tread", "bbb1a1", .61)}
        if name in guided:
            kind, tint, blend = guided[name]
    elif code == "000271":
        if exterior and name == "frame" and "glyph" not in cid:
            kind, tint, blend = "metal", "4e5a5d", .68
        if exterior and kind == "tread" and "entry" in cid:
            kind, tint, blend = "granite", "9b9b92", .66
        if exterior and cid == "arc-white-tile" and name in {"mortar", "brick"}:
            kind, tint, blend = ("joint", "c6c3ba", .78) if name == "mortar" else ("tile", "e5e1d7", .91)
        if cid == "plate-l1" and name == "ivory":
            kind, tint, blend = "tread", "c7c1b5", .75
        if not exterior and name == "panelling" and any(tag in cid for tag in ("case", "foyer", "panel", "atrium")):
            kind, tint, blend = "wood", "956e4e", .85
        if not exterior and cid == "atrium-rail-interpretation" and name in {"frame", "iron"}:
            kind, tint, blend = "metal", "646159", .80
    elif code == "000129":
        if exterior and (name == "ceramic" or (kind == "tile" and ("relief" in cid or "portico" in cid))):
            kind, tint, blend = "glazed", "326b52", .83
        if exterior and name in {"wood", "wood_dark"} and any(part in cid for part in ("opening", "sash", "door")):
            kind, tint, blend = "wood", "35312b", .94
        elif exterior and cid.startswith("r17-000129-n-gable-ring") and name == "mortar":
            kind, tint, blend = "brick", "b98362", .90
        elif exterior and name == "mortar":
            kind, tint, blend = "joint", "c7b59c", .72
        if exterior and kind in {"stone", "tread"} and any(token in cid for token in ("north-stone", "north-tower", "plinth")):
            kind, tint, blend = "granite", "a99e89", .76
        if exterior and "portico" in cid and name.startswith("stone") and "plinth" not in cid:
            tint, blend = "a69e86", .64
        if not exterior and room == "l1-hall":
            if "curtains" in cid and name == "fabric":
                kind, tint, blend = "cloth", "777f66", .88
            elif "auditorium" in cid and name in {"wood", "fabric"}:
                tint, blend = ("8e6245" if name == "wood" else "9a825a"), .82
            elif cid in {"l1-stage-deck", "l1-podium-and-mics"} and name in {"wood", "wood_inset", "wood_dark"}:
                kind, tint, blend = "wood", ("78583f" if name == "wood_dark" else "a08061"), .76
    elif code == "000004" and exterior:
        if cid.startswith("r17-000004-s-guard") or name == "frame":
            kind, tint, blend = "metal", "343a3a", .95
        elif cid.startswith("ext.") and ".wall.brick" in cid:
            kind, tint, blend = "joint", "baa384", .82
        elif "voussoirs" in cid and name == "field":
            kind, tint, blend = "brick", "ac6954", .94
        elif name in {"stone", "base"} and ("plinth" in cid or "site.south_main" in cid or "site.north" in cid):
            kind, tint, blend = "granite", "a7987e", .81
    elif code == "000037" and not exterior and kind == "cloth" and "a101" in (cid + room):
        tint, blend = "334870", .75
    elif code == "000011" and not exterior and "214" in (cid + room) and kind == "wood":
        tint, blend = "783c30", .71
    elif code == "000003" and not exterior and kind == "tile" and "floor/" in cid:
        tint, blend = ("555553" if name == "tile_dark" else "b7a68d"), .50
    elif code == "000002" and not exterior and room.startswith("s") and kind in {"paint", "lining"}:
        tint, blend = "e5ded4", .38
    elif code == "000295" and exterior:
        if "east.entry-column-" in cid and name == "column":
            kind, tint, blend = "tile", "ac7969", .89
        elif cid in {"east.signband", "east.upper-fascia", "east.upper-guard"} and name == "tile":
            kind, tint, blend = "glazed", "e6e2d7", .82
        elif cid.startswith("east.entry-splay.") and name == "tile":
            kind, tint, blend = "tile", "b5b2a7", .58
    elif code == "000113" and exterior and name == "stone" and ("-s-grid" in cid or "-n-grid" in cid):
        kind, tint, blend = "stone_coat", "c6c2b9", .65
    elif code == "000282":
        if name == "cladding":
            kind, tint, blend = "brick", "a35143", .92
        elif exterior and name == "joint" and any(key in cid for key in ("brick", "cladding", "masonry")):
            kind, tint, blend = "joint", "676663", .88
        elif not exterior and kind == "wood" and ("-loft-" in cid or "dorm" in cid or "suite" in cid or "bed" in cid):
            tint, blend = ("875832" if name == "wood_dark" else "a6744b"), .88
        elif not exterior and name == "frame" and "-door-frames" in cid:
            kind, tint, blend = "metal", "454843", .83
        elif not exterior and name == "linen" and "-fittings" in cid:
            kind, tint, blend = "tile", "e7e1d7", .75
        elif not exterior and name == "linen":
            kind, tint, blend = "cloth", "e1dbce", .72

    if material.node_tree and principled(material).inputs["Base Color"].is_linked:
        blend = 0.0
        tint = None
    small_contact = CONTACT_NAME.search(cid) is not None and kind in {"metal", "wood", "polymer"}
    step = kind in {"tread", "granite"} and ("stair" in role or role in {"tread_edge", "threshold", "step_nosing"})
    polish = .055 if small_contact else (.048 if step else .0)
    if step and code in {"000004", "000288", "000291", "000129", "000037", "000047"}:
        polish = .085
    moisture, ceiling_z = climate(obj, code, cid, name, exterior, kind)
    stretch = (1.0, 1.0, 1.0)
    if kind == "wood":
        stretch = (7.0, 7.0, .25) if (WOOD_VERTICAL.search(cid) and role != "floor") else (.28, 8.0, 3.0)
    islands = .0
    if kind == "brick" and exterior and code_record["资料层级"] in {"r162", "inspected"}:
        if code in {"000004", "000129"} and any(token in cid for token in ("brick_bond", "north-tower", "voussoirs", "gable-ring")):
            islands = .43
    return Finish(kind, tint, blend, polish, step, moisture, ceiling_z, stretch, islands)


def source_material(material):
    if material.get("r17_revision") == REVISION:
        original = material.get(SOURCE_MAT)
        if original is None:
            raise ValueError(f"着色副本缺少原槽材质 {material.name}")
        return original
    return material


def legacy_finish(obj, code, material, finish, outside, reference):
    original_name, profile, recipe = reference
    family = profile["family"]
    if family in PROTECTED_FAMILIES:
        return finish
    role = str(obj.get("role", "")).lower()
    cid = component_id(obj).lower()
    name = simple_name(material)
    if SKIP_ROLES.search(role) or SITE_COMPONENTS.search(cid) or SITE_MATERIALS.fullmatch(name):
        return finish
    surface = surface_node(material)
    if surface is None or surface.inputs["Base Color"].is_linked:
        return finish

    mode, physical, period, wetness, age, contact, axis = recipe or ("calibrated", "", "既有部件", 1., 1., 0., 0)
    reference_pbr = (original_name, mode, period, wetness, age, contact,
                     profile.get("Roughness"), profile.get("Metallic"))
    color = (*profile["rgba_linear"][:3], 1.0)
    if family == "glass":
        alpha, transmit = (surface.inputs[key] for key in ("Alpha", "Transmission Weight"))
        if not (alpha.is_linked or transmit.is_linked or alpha.default_value < .995 or transmit.default_value > .005):
            return finish
        return Finish("r16_glass", color, 1.0, calibration=reference_pbr)
    if GLASS_OR_SIGN.search(name) or principled(material) is None:
        return finish
    if finish and finish.kind in GYM_PHOTO_FINISHES:
        return weather_for(code, role, cid, replace(finish, calibration=reference_pbr), outside, recipe)

    kind = FAMILY_KIND.get(family)
    kind = RECIPE_KIND.get(physical, kind)
    if mode == "repaint interior":
        kind = "paint"
    if kind is None:
        return finish
    if finish is None:
        finish = Finish(kind)
    if finish.kind in {"wuzhan_lintel", "coated_roof"} or (finish.kind == "tread" and kind == "stone"):
        kind = finish.kind
    stretch = finish.stretch
    if kind == "wood":
        if family in {"wood_rib", "wood_vertical"} or WOOD_VERTICAL.search(cid) and role != "floor":
            stretch = (7.0, 7.0, .25)
        elif axis:
            stretch = (8.0, .28, 3.0)
        else:
            stretch = (.28, 8.0, 3.0)
    updated = replace(finish, kind=kind, tint=color, tint_strength=1.0, stretch=stretch,
                      calibration=reference_pbr)
    return weather_for(code, role, cid, updated, outside, recipe)


def schedule(objects, code, exterior, allow_site=False):
    recorded = []
    stats = Counter()
    mesh_slots = {}
    material_ok = {}
    for obj in objects:
        data_key = obj.data.as_pointer()
        if data_key not in mesh_slots:
            values = array("i", [0]) * len(obj.data.polygons)
            obj.data.polygons.foreach_get("material_index", values)
            mesh_slots[data_key] = Counter(values)
        calibrated = calibrated_slots(code, obj, mesh_slots[data_key])
        for i in sorted(mesh_slots[data_key]):
            if i >= len(obj.material_slots) or obj.material_slots[i].material is None:
                stats["unused_or_missing"] += 1
                continue
            slot = obj.material_slots[i]
            material = source_material(slot.material)
            pointer = material.as_pointer()
            if pointer not in material_ok:
                material_ok[pointer] = principled(material) is not None
            finish = glazing_exception(obj, code, material, exterior)
            if finish is not None and surface_node(material) is None:
                finish = None
            if finish is None and material_ok[pointer]:
                finish = finish_for(obj, code, material, exterior, allow_site)
            if i in calibrated:
                finish = legacy_finish(obj, code, material, finish, exterior, calibrated[i])
            if finish is not None and code in NORTH_LAKE_PARTS and not finish.calibration:
                finish = weather_for(code, str(obj.get("role", "")).lower(), component_id(obj).lower(), finish, exterior)
            if code == "000277" and finish is not None:
                face_wall = re.fullmatch(r"369-([ewsn])-(envelope|plinth)-wall", component_id(obj).lower())
                if face_wall and simple_name(material) in {"gym369_wall", "gym369_plinth"}:
                    side, height = face_wall.groups()
                    inward = GYM_WALL_INWARD[side]
                    axis = Vector(inward)
                    inset = round(min((obj.matrix_world @ vertex.co).dot(axis) for vertex in obj.data.vertices) + .17, 5)
                    finish = replace(finish, room_facing=(inward, inset, "d0c9b9" if height == "envelope" else "c4beb0"))
            if finish is None:
                stats["preserved"] += 1
                continue
            recorded.append((obj, i, material, finish))
            stats[finish.kind] += 1
    return recorded, stats


def variant_material(code, original, finish):
    settings = astuple(finish)[:-2]
    variant_key = (*settings, finish.calibration) if finish.calibration else settings
    if finish.room_facing:
        variant_key = (*variant_key, finish.room_facing)
    state = sha256(describe((REVISION, original.name_full, variant_key))).hexdigest()[:11]
    name = f"R17 {code} {finish.kind} {state}"
    child = bpy.data.materials.get(name)
    if child is not None:
        if child.get("r17_revision") != REVISION or child.get(SOURCE_MAT) != original:
            raise ValueError(f"材质副本名已被其他数据占用 {name}")
        return child
    child = original.copy()
    child.name = name
    child["r17_revision"] = REVISION
    child["r17_part"] = code
    child[SOURCE_MAT] = original
    if finish.kind.startswith("scholar_"):
        scholar_glass(child, finish.kind)
    elif finish.kind in {"martin_glass", "museum_glass", "r16_glass"}:
        architectural_glass(child, finish.kind, finish.tint)
    elif finish.kind == "wuzhan_lintel":
        old = HERE.parents[3] / controls()[code]["manifest"]
        basis = json.loads(old.read_text(encoding="utf-8-sig"))["design_representation"]["basis"]
        normal = (-basis["y_hat"][0], -basis["y_hat"][1], 0.0)
        edge = normal[0] * basis["origin"][0] + normal[1] * basis["origin"][1] + 17.28
        layer(child, "stone", *settings[1:])
        lintel_runoff(child, normal, edge, finish.ceiling_z)
    else:
        layer(child, *settings)
    if finish.calibration:
        name, mode, period, wetness, age, contact, roughness, metallic = finish.calibration
        child["r17_r162_reference"] = name
        child["r17_r162_mode"] = mode
        child["r17_r162_period"] = period
        child["r17_r162_inferred_surface_response"] = [wetness, age, contact]
        bsdf = surface_node(child)
        node = child.node_tree.nodes.get("R17 Surface Finish")
        if node:
            # The old wetness and age magnitudes calibrate a portable procedural layer.
            node.inputs["Color Variation"].default_value *= min(1.08, .60 + .40 * age)
            if roughness is not None and finish.kind not in GYM_PHOTO_FINISHES and not node.inputs["Source Roughness"].is_linked:
                node.inputs["Source Roughness"].default_value = roughness
                node.inputs["Material Roughness"].default_value = roughness
            if metallic is not None and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = metallic
        elif roughness is not None and not bsdf.inputs["Roughness"].is_linked:
            bsdf.inputs["Roughness"].default_value = roughness
    if finish.room_facing:
        interior_face_coating(child, *finish.room_facing)
    if finish.kind in {"gym_rail", "gym_frame"}:
        bsdf = surface_node(child)
        if not bsdf.inputs["Metallic"].is_linked:
            bsdf.inputs["Metallic"].default_value = .82 if finish.kind == "gym_rail" else .37
    return child


def calibration_receipt(outside, inside):
    result = {}
    for label, group in (("exterior", outside), ("interior", inside)):
        by_period = Counter()
        materials = set()
        for obj in group:
            for slot in obj.material_slots:
                child = slot.material
                if child is not None and "r17_r162_reference" in child:
                    by_period[child["r17_r162_period"]] += 1
                    materials.add(child["r17_r162_reference"])
        result[label] = {"slots": sum(by_period.values()), "by_archived_period": dict(by_period),
                         "source_materials": sorted(materials)}
    return result


def assign(code, scheduled):
    # The mesh's shared data slots and every polygon index remain the same.
    variants = {}
    for _, _, original, finish in scheduled:
        key = (original.as_pointer(), finish)
        if key not in variants:
            variants[key] = variant_material(code, original, finish)
    for obj, index, original, finish in scheduled:
        key = (original.as_pointer(), finish)
        slot = obj.material_slots[index]
        slot.link = "OBJECT"
        slot.material = variants[key]
    return sorted({v.name_full for v in variants.values()})


def plan(scene, code):
    """按原库网格的真实槽位出清单。此入口可用于片区白模预审。"""
    exterior, interior = building_groups(code)
    result = {}
    for group, outside in ((exterior, True), (interior, False)):
        objects = local_objects(group)
        work, summary = schedule(objects, code, outside)
        result[group.name] = {"objects": len(objects), "scheduled_slots": len(work), "by_surface": dict(summary)}
    return result


def apply(scene, code):
    """在总装已放行的单栋衍生工作副本中应用。调用方负责保存与片区放行。"""
    require_release(code)
    exterior, interior = building_groups(code)
    if exterior.library is not None or interior.library is not None:
        raise ValueError(f"{code} 材质应用需要衍生库中的本地集合")
    if RECEIPT in exterior:
        return review(scene, code)
    outside, inside = local_objects(exterior), local_objects(interior)
    objects = outside + inside
    before_visibility = visibility(scene, code, objects)
    before_geometry, before_assignments = signature(objects)
    schedule_out, out_stats = schedule(outside, code, True)
    schedule_in, in_stats = schedule(inside, code, False)
    if not schedule_out or not schedule_in:
        return {"passed": False, "code": code, "reason": "可应用的原有室内或室外槽位为空",
                "exterior_surfaces": dict(out_stats), "interior_surfaces": dict(in_stats)}
    variants = assign(code, schedule_out + schedule_in)
    after_geometry, after_assignments = signature(objects)
    after_visibility = visibility(scene, code, objects)
    receipt = {
        "passed": before_geometry == after_geometry and before_visibility == after_visibility,
        "revision": REVISION,
        "code": code,
        "groups": [exterior.name, interior.name],
        "source_sha256": controls()[code]["r09_asset_sha256"],
        "mesh_objects": len(objects),
        "geometry_before": before_geometry,
        "geometry_after": after_geometry,
        "slots_before": before_assignments,
        "slots_after": after_assignments,
        "visibility_before": before_visibility,
        "visibility_after": after_visibility,
        "exterior_slots": len(schedule_out),
        "interior_slots": len(schedule_in),
        "exterior_surfaces": dict(out_stats),
        "interior_surfaces": dict(in_stats),
        "materials": variants,
    }
    if code in NORTH_LAKE_PARTS:
        receipt["r162_migration"] = calibration_receipt(outside, inside)
    exterior[RECEIPT] = json.dumps(receipt, ensure_ascii=False)
    return receipt


def review(scene, code):
    """从重新打开的衍生库核对几何、原数据槽、对象识别、实际着色槽。"""
    exterior, interior = building_groups(code)
    if RECEIPT not in exterior:
        return {"passed": False, "code": code, "reason": "当前库没有 R17 材质记录"}
    result = json.loads(exterior[RECEIPT])
    outside, inside = local_objects(exterior), local_objects(interior)
    objects = outside + inside
    geom, slots = signature(objects)
    result["geometry_reopened"] = geom
    result["slots_reopened"] = slots
    vis = visibility(scene, code, objects)
    result["visibility_reopened"] = vis
    result["passed"] = bool(result["passed"] and result["revision"] == REVISION and
                            geom == result["geometry_before"] and slots == result["slots_after"] and
                            vis == result.get("visibility_before", vis))
    if "r162_migration" in result:
        reopened = calibration_receipt(outside, inside)
        result["r162_migration_reopened"] = reopened
        result["passed"] &= result["r162_migration"] == reopened
    return result


def apply_local(scene, code, objects):
    """同步场景本地生效的建筑副本，场地硬铺沿用既有组件及材质位。"""
    require_release(code)
    owner = controls()[code]["part_id"]
    selected = [obj for obj in objects if obj.library is None and obj.type == "MESH" and
                owner in {obj.get("part_id"), obj.get("source_part_id")}]
    geometry_before, slots_before = signature(selected)
    rows, stats = schedule(selected, code, True, allow_site=True)
    variants = assign(code, rows)
    geometry_after, slots_after = signature(selected)
    return {"passed": geometry_before == geometry_after, "code": code, "objects": len(selected),
            "slots": len(rows), "materials": variants, "surfaces": dict(stats),
            "geometry_before": geometry_before, "geometry_after": geometry_after,
            "slots_before": slots_before, "slots_after": slots_after}
