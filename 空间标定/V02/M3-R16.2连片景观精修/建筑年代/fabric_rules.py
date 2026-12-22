"""Material classification by saved component, room and occupied slot."""
from dataclasses import dataclass
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PARAMETERS = json.loads((HERE / "部位参数.json").read_text(encoding="utf-8"))
REVISION = "R16.2-建筑饰面-04"

ROOT_PART = "SYSU-SC-DRAFT-PART-"
GATE_PART = "SYSU-SC-R15-PART-NORTH-GATE"
FLOOR = {"floor", "stair", "threshold", "platform"}
RAIL = {"rail", "railing", "handrail", "guardrail", "door_hardware", "hardware"}
ROOF = {"roof", "roof_tiles", "roof_structure", "roof_flashing", "ridge", "roof_trim", "roof_detail"}
MATERIAL_KEY_FIELDS = ("r16_finish_key", "r15_finish_key", "r10_finish_key")
MATERIAL_FAMILY_FIELDS = ("r16_finish_family", "r15_surface_family", "r10_finish_family", "r12_surface_family")
PLANT_SITE_IDS = re.compile(
    r"(?:^|[/._ -])(?:soil|planting|plant-bed|tree|turf|soft-shore|road|lawn|plaza-paving)(?:$|[/._ -])"
)
LEVEL_ID = re.compile(r"^(?:l|b|s|n|a|c)\d+(?:[./_-]|$)")
PROGRAM_369 = re.compile(r"^369-[bl][1-3]-|zone-\d|bowl-|screen-acoustic|^369-court-|^369-[ew]-l2-l3|upper-core")
ENVELOPE_389 = re.compile(
    r"^f-|^r-|^site-west-approach-decks|^site-west-canopy|"
    r"^l\d+-(?:envelope|west-plaza|court-\d+|upper-\d+|terrace|west-wing)"
)


@dataclass(frozen=True)
class Surface:
    mode: str
    kind: str
    period: str
    wetness: float
    ageing: float
    contact: float
    wear_axis: int


def part_id(props):
    raw = str(props.get("part_id", ""))
    if raw == GATE_PART:
        return "GATE"
    if raw.startswith(ROOT_PART):
        part = raw.removeprefix(ROOT_PART)
        return part if part in PARAMETERS else None
    if props.get("component_id") == "R161/RETURN/FS-C":
        return "000037"
    return None


def eligible(part, cid, role, collections):
    if not part:
        return False
    if part == "GATE":
        return cid.startswith("campus/r07/north/paifang/")
    if cid.startswith(("r162/", "r14/vegetation", "r10/inner386/", "r10-t-", "r11-street-detail/")):
        return False
    if cid == "r161/return/fs-c":
        return True
    if role in {"site_path", "path", "paving_joint", "shore_slope", "clipped_shrub"}:
        return False
    if role == "site":
        return cid.startswith(("plinth-", "east-landing-understructure"))
    if role == "floor" and cid in {"369-outdoor-ring-walk", "north-arcade-platform", "south-entrance-platform"}:
        return True
    if PLANT_SITE_IDS.search(cid) or any(c.startswith("乔木") for c in collections):
        return False
    return not (cid.startswith(("r12/surface/", "r12/road/")) or not role and not cid.startswith("r16/entry038/"))


def location(part, cid, role, room, collections):
    if part == "GATE":
        return "outside"
    if part == "000002":
        return "outside" if cid.startswith(("ext.", "roof.", "site.", "foyer.out", "foyer.west.", "foyer.front.", "foyer.court.", "entry.")) else "inside"
    if part == "000010":
        return "outside" if "Facade" in collections or cid.startswith(("roof/", "entry/")) else "inside"
    if part == "000011":
        return "outside" if (
            any(c in {"Exterior", "Roof", "Site"} for c in collections)
            or cid.startswith(("entry-east", "entry-west", "east-flank", "west-flank", "r16/"))
        ) else "inside"
    if part == "000037":
        exterior = re.match(r"^[abc](?:\d+)?-(?:skin|glazing|elevational-trim|roof|round-(?:walls|joinery|roof)|north-connection|south-connection|court-rail)", cid)
        return "outside" if (
            exterior and not cid.endswith("round-floor") or cid.startswith(
                ("portico-", "east-grand", "east-landing", "east-stair", "site-", "plinth-", "r161/return/")
            ) or any(c.startswith("Roof ") for c in collections)
        ) else "inside"
    if part == "000038":
        return "outside" if cid.startswith(("facade.", "portal.", "roof.", "site.", "guardian.", "r16/entry038/")) else "inside"
    if part == "000049":
        return "outside" if (
            "Architecture" in collections or "east-door-granite" in cid or
            re.search(r"-(?:fascia-|brick-|facade-|envelope-|north-curved-room-glazing|upper-crown|exterior-|balcony-|"
                      r"west-individual-window-reveals|south-return-and-window-heads|deep-recess-returns)", cid)
        ) else "inside"
    if part == "000274":
        return "outside" if "Exterior_000274" in collections else "inside"
    if part == "000277":
        return "inside" if PROGRAM_369.search(cid) or room else "outside"
    if part == "000278":
        return "inside" if (
            room or "Interior_000278" in collections or
            cid.startswith(("room-", "atrium-", "stairs-", "escalator-", "slab-")) and "skylight" not in cid or
            LEVEL_ID.search(cid) or re.search(r"\.slab-l\d+.window_reveal", cid)
        ) else "outside"
    if part == "000287":
        inside = "Interior_000287" in collections or bool(room)
        if any("内院" in c for c in collections) and not inside or cid.startswith(("court.", "r10.386.detail.court")):
            return "court"
        return "inside" if inside else "outside"
    if part == "000289":
        return "outside" if not room and ENVELOPE_389.search(cid) else "inside"
    return "inside"


def material_kind(name, fields):
    key = next((fields.get(k) for k in MATERIAL_KEY_FIELDS if fields.get(k)), name.rsplit(" | ", 1)[-1]).lower()
    family = next((fields.get(k) for k in MATERIAL_FAMILY_FIELDS if fields.get(k)), "").lower()
    if family in {"glass", "mirror", "light", "diffuser", "screen", "paper", "foliage", "ground"}:
        return key, "preserve"
    if key in {"fixture_opal", "screen_off", "projector_screen", "projection", "writing_board", "whiteboard", "mirror", "parasol"}:
        return key, "preserve"
    if any(word in key for word in ("glass", "glazing", "lens", "diffus", "display", "摄影展", "标牌", "玻璃", "灯罩", "徽", "标识")):
        return key, "preserve"
    if key in {"arch_joint", "matrix_mortar", "warm_mortar", "mortar"}:
        return key, "mortar"
    if key in {"roof_light", "roof", "roof_membrane", "building_roof", "sheet_roof"}:
        return key, "tile" if family in {"glazed_tile", "weathered_tile"} else "roof membrane"
    if family in {"brick", "masonry", "fired"}:
        return key, "brick"
    if family in {"weathered_tile", "glazed_tile", "tile", "floor_tile", "polished", "ceramic", "glaze"}:
        return key, "tile"
    if family in {"stone", "weathered_stone", "granite", "limestone", "veined"}:
        return key, "stone"
    if family in {"wood", "wood_rib", "wood_vertical", "coated_wood", "boards"}:
        return key, "wood"
    if family in {"cloth", "carpet", "woven", "acoustic"}:
        return key, "textile"
    if family in {"metal", "brushed", "bronze", "grooved"}:
        return key, "metal"
    if family in {"render", "paint"}:
        return key, "paint"
    if family in {"painted_metal", "coated", "coating"}:
        if "frame" in key or any(word in key for word in ("louver", "steel", "hardware", "fascia", "metal", "coated")):
            return key, "coated metal"
        return key, "polymer"
    if family == "asphalt":
        return key, "roof membrane" if "roof" in key else "preserve"
    if any(word in key for word in ("court-hardwood", "gym369_court", "木")):
        return key, "wood"
    if any(word in key for word in ("石", "gym369_trim", "gym369_plinth")) and "土" not in key:
        return key, "stone"
    if "坡屋面" in key:
        return key, "roof membrane"
    if any(word in key for word in ("锁缝", "金属", "栏杆")):
        return key, "coated metal"
    if "curtain" in key:
        return key, "textile"
    if "varnished" in key:
        return key, "wood"
    return key, "unknown"


def event_adjustment(part, cid, room, key, mode, where):
    if part == "000037" and cid.startswith(("b-roof-primary", "b-roof-equipment", "b-roof-vent")):
        return "2026_B_招采展示", .39, .47, 1.0
    if part == "000037" and where == "inside" and re.match(r"^b[1-7][-./]", cid):
        return "2021_B_重新启用", .51, .62, .87
    if part == "000010" and cid.startswith("b1/") and any(s in cid + room for s in ("gym", "union", "staff")):
        return "2023_B1_空间优化", .46, .49, .86
    if part == "000002" and where == "inside" and cid.startswith(("int.s", "stairs.s.", "floor.s.")):
        return "2023_南座_招采展示", .48, .54, .91
    if part == "000011" and "214" in cid + room:
        return "214_在用会务", .53, .64, 1.15
    if part == "000011" and cid == "east-rain-portico":
        return "2026_东雨篷_可见水线", 1.28, 1.08, .76
    if part == "000289" and where == "inside" and re.match(r"^l[123]-", cid):
        return "2023_低层公共教学", .48, .52, 1.13
    if part == "000287" and where == "court":
        return "开敞内院_下层湿润", 1.10, .91, .82
    if part == "000287" and ("lake." in cid or "lakeside" in key):
        return "临湖_飞溅及长时阴面", 1.24, 1.06, .69
    if part == "000274" and (cid.startswith("wall-south-recessed") or cid.startswith("wall-south-return")):
        return "2018_原状修缮后_内退廊墙", .27, .56, 1.0
    if part == "000274" and where == "outside" and key in {"brick", "brick_light", "mortar", "joinery"} and mode not in {"roof", "walk exterior"}:
        return "2018_原状修缮后_展示推定", .78, .72, 1.0
    if part == "000274" and where == "inside":
        return "校友活动_在用", .49, .71, .91
    if part == "000049" and where == "inside" and ("guest" in cid or "lobby" in cid or room):
        return "酒店_在营维护", .51, .69, .87
    if part == "000278" and (key in {"kitchen", "hygiene_wall"} or "wash" in room or "prep" in room):
        return "后厨_反复清洗", .34, .50, 1.19
    if part == "GATE" and key in {"arch_panel", "arch_pigment", "arch_rear_recess"}:
        return "2016_重刻题额", .34, .57, .25
    if key in {"library_frame", "glazing_frame", "hardware"}:
        return "框料_独立使用状态", .67, .67, 1.0
    if mode == "service":
        return "设备分件_更新时点待核", .66, .72, 1.0
    return "既有部件", 1.0, 1.0, 1.0


def choose(part, cid, role, room, where, name, fields, spans):
    key, kind = material_kind(name, fields)
    if kind in {"preserve", "unknown"}:
        return None
    p = PARAMETERS[part]
    ext = where in {"outside", "court"}
    walking = key not in {"paving", "path", "court_ground"} or role in {"stair", "threshold"}
    on_floor = (role in FLOOR or key in {"stone_nosing", "main_floor", "aisle", "atrium-square-pavers", "ln_terrazzo"}) and walking
    equipment = role in {"equipment", "roof_equipment", "vent", "drain", "louver", "bracket"}
    part_contact = role in RAIL or bool(re.search(r"handle|pull|hand.?rail|lever|nosing|grip|baluster.?cap", cid))
    on_roof = role in ROOF or cid.startswith(("roof", "r-roof")) or key == "building_roof"
    long_y = int(spans[1] > spans[0])
    if part == "GATE":
        mode = "facade" if key.startswith("arch_") and key != "arch_pigment" else "mark"
        kind = "stone" if kind == "polymer" else kind
    elif part == "000011" and cid == "east-rain-portico" and key in {"wz_ashlar", "wz_cylinder_stone"}:
        mode = "portico fascia"
    elif on_floor and kind in {"tile", "stone", "textile", "wood", "metal", "polymer", "coated metal"}:
        if role in {"stair", "threshold"} or "nosing" in key:
            mode = "tread exterior" if ext else "tread interior"
        else:
            mode = "walk exterior" if ext else "walk interior"
    elif equipment and ext and kind in {"metal", "polymer", "coated metal", "paint", "wood"}:
        mode = "service"
    elif part_contact and kind in {"wood", "metal", "polymer", "coated metal", "stone"}:
        mode = "grip exterior" if ext else "grip interior"
    elif on_roof and ext:
        mode = "roof"
    elif part == "000002" and where == "inside" and role == "wall" and kind == "brick":
        mode, kind = "repaint interior", "paint"
    elif (ext or key in {"terracotta_court", "teach_court_brick"} or "gallery exposed" in key) and kind in {
        "brick", "mortar", "stone", "tile", "paint", "coated metal", "metal", "wood"
    }:
        mode = "facade" if kind in {"brick", "mortar", "stone", "tile", "paint"} else "joinery"
    elif role == "ceiling":
        return None
    elif kind == "paint" and role in {"wall", "detail", "trim", "column"} and spans[2] > .4:
        mode = "interior base"
    elif "skirting" in cid or "baseboard" in cid:
        mode = "interior base"
    elif role == "door" and kind in {"wood", "polymer", "coated metal", "metal"}:
        mode = "door leaf" if kind in {"wood", "polymer", "coated metal"} else "hardware"
    elif kind in {"textile", "wood", "metal", "coated metal", "polymer", "stone", "tile"} and role in {
        "furniture", "equipment", "exhibit", "detail", "wall",
    }:
        if role == "furniture" and kind in {"textile", "wood", "polymer", "coated metal"}:
            mode = "seat or table"
        elif role == "equipment" and kind == "metal":
            mode = "hardware"
        else:
            mode = "interior finish"
    else:
        return None
    period, wet, age, wear = event_adjustment(part, cid, room, key, mode, where)
    if mode == "roof":
        age *= p["roof"]
    if mode == "interior base" and spans[2] < .45:
        age *= .63
    if mode == "service":
        # Replacement time is unknown. Plausible adjacent casing states share the same recipe.
        age *= (.58, .86, 1.0)[sum(cid.encode()) % 3]
    if mode == "seat or table" and (spans[0] > 3.0 or spans[1] > 3.0):
        wear *= .63
    return Surface(mode, kind, period, round(wet, 3), round(age, 3), round(wear*p["touch"], 3), long_y)
