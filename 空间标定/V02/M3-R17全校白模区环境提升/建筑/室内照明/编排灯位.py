"""将已读出实物灯面的逐栋清单整理为房间落位和分时数据。"""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import dist
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
CATALOG = HERE / "灯具清单"
PLACEMENTS = HERE / "灯位"
ROOM_PREFIX = re.compile(r"^(?:L|B|A|C|F|K|M|S|N)\d+", re.I)
PORTICO = re.compile(r"downlights?|portico|coff.*soffit|arcade|canopy|檐下|门廊", re.I)
CORRIDOR = re.compile(r"corridor|circulation|aisle|stair|concourse|passage|走廊|走道|通道|梯间|环廊", re.I)
UNRELATED = re.compile(r"projector|display|sign|bulletin|logo|digital.screen|exit.board|board.fixture|投影|标志|导向|铭牌|展签", re.I)
STRUCTURE = re.compile(r"floor|slab|deck|roof|skylight|site|ground|terrain|ceiling|canopy|paving|stair|楼板|地表|踏步|檐|屋面", re.I)
DAYLIT = {"window_direct": .50, "window_recess": .63, "unknown_opening": .61, "no_clear_window_ray": .77}
PRIORITY = {"porch": 0, "entry": 1, "reading": 2, "teaching": 3, "exhibit": 4, "hall": 5,
            "corridor": 6, "daily": 7, "office": 8, "support": 9}
ROOM_BUDGET = {"porch": 10, "entry": 7, "reading": 8, "teaching": 8, "exhibit": 5,
               "hall": 8, "corridor": 5, "daily": 3, "office": 2, "support": 2}
PORTICO_IDS = {
    "000288": {"W-COFFERED-SOFFIT": "west", "W-RECESS-SOFFIT": "west", "E-GRID-UNDERCROFT": "east"},
    "000291": {"west_portico_recess_lights": "west"}, "000011": {"entry-canopy-downlights": "east"},
}
PINNED_ROOMS = {
    "000288": {"L1-ELECTRONIC-CEILING-LIGHT-VENT": "L1-E-READ", "L1-REFERENCE-CEILING-LIGHT-VENT": "L1-REFERENCE",
               "L1-SCH-W-SALON": "L1-SCH-W", "L1-SCH-E-LONG-READING": "L1-SCH-E"},
    "000129": {"l1-hall-coffer": "l1-hall", "l1-stage-av": "l1-hall", "b1-light-coffers": "B1 现有内室通道"},
    "000277": {"369-lighting-truss": "L1-ARENA"},
}
PUBLIC_SOURCES = {
    "000288": "https://library.sysu.edu.cn/opentime",
    "000291": "https://jwb.sysu.edu.cn/node/4194",
    "000037": "https://jwb.sysu.edu.cn/node/4194",
    "000271": "https://bwgxsg.sysu.edu.cn/zh-hans/service/open-guide",
    "000129": "https://www.sysu.edu.cn/news/info/1881/1396611.htm",
    "000011": "https://www.lhymss.edu.hk/2026/05/29/20260430/",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, result):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def normalized(key):
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", str(key).lower()).strip("-")


def level_mark(raw):
    return str(raw or "").upper().strip()


def floor_levels(data):
    result = {}
    rows = data["levels"]
    if isinstance(rows, dict):
        rows = [dict(value, id=key) if isinstance(value, dict) else {"id": key, "z": value} for key, value in rows.items()]
    for row in rows:
        if not isinstance(row, dict):
            continue
        label = level_mark(next((row[k] for k in ("id", "level_id", "level", "label", "name") if k in row), ""))
        z = next((row[k] for k in ("floor_z_m", "display_floor_z_m", "finish_z_m", "floor_display_z_m", "z_m", "z")
                  if isinstance(row.get(k), (float, int))), None)
        if label and z is not None:
            result[label] = float(z)
    return result


def local_coordinates(data, point):
    for frame in data["frames"].values():
        if not isinstance(frame, dict):
            continue
        origin = next((frame[k] for k in ("origin_xy", "origin", "origin_xy_m", "center_xy") if k in frame), None)
        axes = next((frame[k] for k in ("axes",) if k in frame), None)
        if not axes:
            for first, second in (("x_hat", "y_hat"), ("u", "v"), ("u_east", "v_north"), ("u_world", "v_world")):
                if first in frame and second in frame:
                    axes = [frame[first], frame[second]]
                    break
        if origin and axes and len(axes) == 2 and all(len(v) >= 2 for v in axes):
            delta = [point[i] - origin[i] for i in (0, 1)]
            return [sum(axis[i] * delta[i] for i in (0, 1)) for axis in axes]
    return None


def as_room(key, *fields):
    return {"id": key, "name": fields[0] if fields else key, "use": fields[1] if len(fields) > 1 else ""}


def pick_room(data, source, position, room_by_key, fitted, floors):
    code = data["code"]
    cid = source["component"]
    meta = source["metadata"]
    local = local_coordinates(data, position)
    if cid in PORTICO_IDS.get(code, {}):
        side = PORTICO_IDS[code][cid]
        return as_room(f"porch-{side}", f"{side} 门廊或檐下", "porch"), "实景与既有灯槽"
    if code == "000288" and cid == "SCH-CLOSED-SKY" and local:
        key = "L1-SCH-W" if local[0] < 16.8 else "L1-SCH-E"
        return room_by_key[normalized(key)], "现有吊灯与两厢实体范围"
    if cid in PINNED_ROOMS.get(code, {}):
        key = PINNED_ROOMS[code][cid]
        default_kind = "corridor" if key.startswith("B1 ") else "reading"
        return room_by_key.get(normalized(key), as_room(key, key, default_kind)), "同栋灯面与用途定位"
    if code == "000283" and cid.endswith("-OVERHEAD-STRIP-LIGHTS"):
        key = cid.split("-", 1)[0] + "-CORRIDOR"
        return room_by_key[normalized(key)], "实体楼板与具名走廊灯列"
    for key in (meta.get("room_id"), meta.get("room")):
        if key:
            return room_by_key.get(normalized(key), as_room(key)), "保存灯具的房间属性"
    if cid in fitted and len(fitted[cid]) == 1:
        return fitted[cid][0], "模型台账的灯具所属"
    tag = level_mark(meta.get("level_id") or meta.get("level"))
    prefix = ROOM_PREFIX.search(cid)
    if tag not in floors and prefix and level_mark(prefix.group()) in floors:
        tag = level_mark(prefix.group())
    if tag not in floors:
        near = [(z, key) for key, z in floors.items() if 0.81 < position[2] - z < 5.5]
        tag = max(near, default=(0., ""))[1]
    prefix_key = re.sub(r"^lights?-", "", normalized(cid))
    matches = [value for key, value in room_by_key.items() if len(key) > 3 and
               (prefix_key == key or prefix_key.startswith(key + "-")) and
               (not tag or level_mark(value.get("level") or value.get("level_id")) in ("", tag))]
    if matches:
        return max(matches, key=lambda room: len(str(room.get("id")))), "构件编号与房间编号"

    if local and tag:
        contained = []
        for room in room_by_key.values():
            if level_mark(room.get("level") or room.get("level_id")) != tag:
                continue
            bounds = next((room[k] for k in ("bounds_local_m", "local_bounds_m", "local_room_bounds_m", "local_limits_xy_m")
                           if isinstance(room.get(k), list) and len(room[k]) == 4), None)
            if bounds and all(isinstance(v, (int, float)) for v in bounds):
                x, y = local
                a, b, c, d = bounds
                if a + .035 <= x <= c - .035 and b + .035 <= y <= d - .035:
                    contained.append(((c - a) * (d - b), room))
        if contained:
            return min(contained, key=lambda row: row[0])[1], "现有平面范围与所在层"
    if CORRIDOR.search(cid) or (PORTICO.search(cid) and source.get("keyword") and source["binding"] == "lens_face"):
        kind = "corridor" if CORRIDOR.search(cid) else "porch"
        return dict(as_room(f"{tag or 'local'}-{kind}", "原灯列所属通道", kind), level=tag), "具名现有灯列和楼板"
    if source.get("keyword") and tag and source["binding"] == "lens_face":
        return dict(as_room(f"{tag}-fixture-zone", f"{tag} 已建灯具所在房间待核", "support"), level=tag), "有实物和楼层，房间编号待核"
    return None, "房间和通道尚未核实"


def purpose(room, cid, code):
    use = f"{room.get('use', '')} {room.get('name', '')} {room.get('id', '')}".lower()
    if "porch" in use:
        return "porch"
    if re.search(r"reception|foyer|entry|entrance|lobby|front.desk|大堂|前厅|门厅|入口|门卫", use):
        return "entry"
    if re.search(r"reading|阅览|自习|书库|文库|service.*借还", use):
        return "reading"
    if re.search(r"classroom|teaching|普通教室|教学|课室|多媒体", use):
        return "teaching"
    if re.search(r"exhibit|museum|gallery|展示|陈列|展厅", use):
        return "exhibit"
    if re.search(r"meeting|lecture|auditorium|conference|sports|讲学|活动厅|学术厅|会议|礼堂|体育", use):
        return "hall"
    if CORRIDOR.search(use) or CORRIDOR.search(cid):
        return "corridor"
    if re.search(r"housing|sleep|residential|bedroom|dorm|寝室|宿舍|客房|dining|餐厅|食堂", use):
        return "daily"
    if re.search(r"office|laboratory|lab|办公室|实验|科研", use):
        return "office"
    return "support"


def timing(code, room, form, ordinal):
    name = normalized(room["id"])
    if code == "000288" and ("sch-" in name or "special" in str(room.get("use"))):
        return (.78, 0., 0.), "开放 8:00–12:00、14:30–17:30，工作日"
    if code == "000288" and form in {"reading", "entry"}:
        values = (.72, .91, .61) if ordinal % 3 else (.58, .82, .0)
        return values, "总馆公开开放至 22:30，电子阅览至 22:00，分区展示"
    if code == "000271" and form in {"entry", "exhibit"}:
        return (.92, .18 if form == "entry" and ordinal % 3 == 0 else 0., 0.), "开放时段按馆方，闭馆后退出展厅"
    if code == "000291" and name == "l3-308":
        return (.95, .68, 0.), "有活动时使用的代表照明，夜间保持关闭"
    if code == "000291" and form == "teaching" and name.startswith(("l2-", "l3-")):
        return (.83, .86, .43 if ordinal % 3 else 0.), "教学楼自习公告支持二三层部分课室，开灯分组为推定"
    if code == "000037" and form == "teaching" and name.startswith("c1-"):
        return (.79, .78, .37 if ordinal % 3 else 0.), "教务公告支持 C 区一层部分空闲课室"
    if form == "porch":
        return (0., .76, .60 if ordinal % 3 else .43), "实体门廊灯，日间关闭，晚间照度为推定"
    if form == "entry":
        return (.48, .72, .24 if ordinal % 2 else 0.), "前厅分区开放展示"
    if form == "corridor":
        return (.54, .71, .28 if ordinal % 2 else 0.), "部分通行动线留灯，活动状态推定"
    if form == "reading":
        return (.74, .80, .36 if ordinal % 3 and code in {"000010"} else 0.), "工作与阅览展示，准确开放时表待核"
    if form in {"teaching", "hall", "exhibit"}:
        return (.82, .64 if ordinal % 3 else .34, 0.), "实物存在，晚间活动状态推定"
    if form == "daily":
        return (.18, .54 if ordinal % 3 else 0., .33 if ordinal % 3 == 1 else 0.), "居住及日常服务的示例占用"
    if form == "office":
        return (.68, .36 if ordinal % 3 == 0 else .12, 0.), "办公时段展示，具体使用待核"
    return (.46, .27 if ordinal % 3 == 0 else 0., 0.), "局部灯具可用，实际管理时段和归属待核"


def source_level(data, room, source, point, floors):
    meta = source["metadata"]
    cand = [room.get("level"), room.get("level_id"), meta.get("level_id"), meta.get("level")]
    cand = next((level_mark(k) for k in cand if level_mark(k) in floors), "")
    z = point["source_center_m"][2]
    hit = point.get("below")
    if not hit:
        return cand, None, "无原网格下方回读"
    below = hit["z_m"]
    if not cand:
        plausible = [(abs(value - below), key) for key, value in floors.items() if abs(value - below) < .24]
        if plausible:
            cand = min(plausible)[1]
    if not cand:
        prefix = ROOM_PREFIX.search(str(room.get("id", ""))) or ROOM_PREFIX.search(source["component"])
        if prefix and level_mark(prefix.group()) in floors:
            cand = level_mark(prefix.group())
    height = z - below
    maximum = 26. if data["code"] == "000277" and source["component"] == "369-lighting-truss" else (
        12.6 if purpose(room, source["component"], data["code"]) in {"porch", "hall"} else 8.8)
    if height < .24 or height > maximum:
        return cand, None, "灯面至邻面间距不足或跨距超限"
    structural = bool(STRUCTURE.search(f"{hit['object']} {hit['role']}"))
    if cand and below < floors[cand] - .44 and purpose(room, source["component"], data["code"]) not in {"porch"}:
        return cand, None, "向下射线落在所属层之下"
    if not cand and not structural:
        return cand, None, "所属层缺铺地、楼板或支承依据"
    return cand or "实网格局部", height, None


def daylight_code(data, point):
    if point.get("window_seen"):
        return "window_direct" if point["window_seen"]["distance_m"] <= 5.6 else "window_recess"
    return "no_clear_window_ray" if data.get("opening_meshes") and data.get("reopened_geometry_scope") != "结构面竖向试射" else "unknown_opening"


def radiant_watts(form, size, height):
    width, length = sorted(size)
    if form == "porch":
        return min(31., 6.5 + 1.35 * height)
    if form == "hall" and height > 5.5:
        return min(95., 6.2 * height + 11. * length)
    return min(44., max(5., 3.40 * min(height, 4.8) + 13.5 * length + 6. * width))


def sorted_points(points, role):
    points = sorted(points, key=lambda p: tuple(p["source_center_m"]))
    taken = []
    for point in points:
        pos = point["source_center_m"]
        if not any(dist(pos, old["source_center_m"]) < (.21 if role == "porch" else .17) for old in taken):
            taken.append(point)
    return taken


def distribute(rows, limit):
    if len(rows) <= limit:
        return rows
    center = [sum(row["origin_m"][i] for row in rows) / len(rows) for i in range(3)]
    points = [min(rows, key=lambda row: dist(row["origin_m"], center))]
    remaining = [row for row in rows if row is not points[0]]
    while len(points) < limit:
        selected = max(remaining, key=lambda row: min(dist(old["origin_m"], row["origin_m"]) for old in points))
        points.append(selected)
        remaining.remove(selected)
    return points


def map_building(data):
    code = data["code"]
    floors = floor_levels(data)
    rooms = {normalized(row.get("id", "")): dict(row, id=str(row["id"])) for row in data["rooms"] if row.get("id")}
    fitted = defaultdict(list)
    for room in rooms.values():
        for ident in room.get("fixture_ids", []):
            if isinstance(ident, str):
                fitted[ident].append(room)
    candidates = defaultdict(list)
    omitted = Counter()
    existing = []
    for source in data["records"]:
        cid = source["component"]
        binding = source["binding"]
        if binding == "existing_light":
            existing.append(cid)
            continue
        proven_part_of_mixed_object = binding == "documented_lens_slot" and code in {"000138", "000140"}
        if (UNRELATED.search(cid) and not proven_part_of_mixed_object) or (binding == "named_fixture_body" and not source.get("keyword")):
            omitted["标牌、显示面或未确认发光构件"] += len(source.get("points", ()))
            continue
        if binding == "named_fixture_body":
            low, high = source["world_bounds_m"]
            footprint = max(high[i] - low[i] for i in (0, 1))
            if footprint > 2.45 or high[2] - low[2] > .83:
                omitted["灯具与其他设备在同一未分材质网格"] += len(source.get("points", ()))
                continue
        points = sorted_points(source.get("points", []), "porch" if source.get("outside_hint") else "room")
        for point in points:
            center = point["source_center_m"]
            room, owner_basis = pick_room(data, source, center, rooms, fitted, floors)
            if room is None:
                omitted[owner_basis] += 1
                continue
            form = purpose(room, cid, code)
            level, height, reason = source_level(data, room, source, point, floors)
            if reason:
                omitted[reason] += 1
                continue
            daylight = daylight_code(data, point)
            significant = (binding == "documented_lens_slot" or bool(source.get("keyword")) or
                           (source["metadata"].get("room_id") and binding == "lens_face"))
            if not significant and owner_basis == "有实物和楼层，房间编号待核":
                omitted["未定房号的混合设备面"] += 1
                continue
            size = [round(min(max(value * .81, .039), 2.10), 4) for value in point["size_m"]]
            face = point["face"]
            unique = sha256(f"{cid}:{face}".encode()).hexdigest()[:16]
            source_key = f"R17/INDOOR/{code}/{unique}"
            row = {"id": source_key, "component": cid, "object": source["object"], "source_face": face,
                   "source_center_m": center, "face_center_m": point.get("face_center_m"), "source_surface_normal": point["surface_normal"],
                   "origin_m": [center[0], center[1], round(center[2] - .026, 5)], "axis": point["axis"], "size_m": size,
                   "level": level, "room_id": room["id"], "room_name": room.get("name", room["id"]), "purpose": form,
                   "room_binding": owner_basis, "fixture_binding": binding, "window": point.get("window_seen"), "daylight_grade": daylight,
                   "support_below": point.get("below"), "structure_above": point.get("above"), "height_to_first_surface_m": round(height, 3),
                   "source_evidence": source["metadata"].get("evidence_state") or "inferred",
                   "light_level_evidence": "inferred", "fixture_source_ids": source["metadata"].get("source_ids_json", "")}
            candidates[(room["id"], form)].append(row)

    available = []
    for (key, form), rows in sorted(candidates.items(), key=lambda case: (PRIORITY[case[0][1]], case[0][0])):
        cap = ROOM_BUDGET[form]
        if code == "000288" and form == "porch":
            cap = 18 if "west" in key else 12
        if code == "000288" and key in {"L1-E-READ", "L1-REFERENCE"}:
            cap = 24 if key == "L1-E-READ" else 15
        if code == "000291" and key == "L3_308":
            cap = 12
        rows = distribute(rows, cap)
        for i, row in enumerate(rows):
            watts = radiant_watts(form, row["size_m"], row["height_to_first_surface_m"])
            if code == "000288" and key == "L1-E-READ":
                watts *= 1.42
            if code == "000291" and key == "L3_308":
                watts *= 1.19
            schedule, basis = timing(code, {"id": key, "name": row["room_name"]}, form, i)
            row["watts"] = [round(watts * schedule[0] * DAYLIT[row["daylight_grade"]], 2),
                            round(watts * schedule[1], 2), round(watts * schedule[2], 2)]
            row["schedule_basis"] = basis
            row["schedule_reference"] = PUBLIC_SOURCES.get(code)
            row["tint"] = [1., .83, .66] if form in {"porch", "hall"} else [1., .93, .83]
            if code == "000288" and "SCH-" in key:
                row["tint"] = [1., .73, .47]
            if code == "000288" and key == "L1-E-READ" and max(row["size_m"]) > .31:
                row["tint"] = [.93, .98, 1.]
            if code == "000291" and key == "L3_308":
                row["tint"] = [.93, .97, 1.]
            available.append(row)
    return {"code": code, "building": data["building"], "part_id": data["part_id"], "geometry_revision": data["geometry_revision"],
            "source_sha256": data["source_sha256"], "recorded_meshes": len(data["records"]), "opening_meshes": data.get("opening_meshes", 0),
            "existing_lights": existing, "candidate_mesh_points": sum(len(x.get("points", ())) for x in data["records"]),
            "modelled_rooms": len(rooms), "room_sources_by_type": dict(Counter(r["purpose"] for r in available)),
            "omissions": dict(omitted), "lights": available}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--code", nargs="+")
    args = cli.parse_args()
    selected = [CATALOG / f"{k}.json" for k in args.code] if args.code else sorted(CATALOG.glob("*.json"))
    rows = []
    for path in selected:
        part = map_building(load(path))
        write(PLACEMENTS / path.name, part)
        rows.append(part)
        print(f"{part['code']} 已登记 {len(part['lights'])} 组可用落位，模型房间 {part['modelled_rooms']}")
    if args.code is None:
        signed = load(HERE.parent / "材质库" / "完整索引.json")["libraries"]
        stat = {}
        for row in rows:
            code = row["code"]
            stat[code] = {k: v for k, v in row.items() if k not in {"lights", "geometry_revision"}}
            stat[code]["registered_lights"] = len(row["lights"])
            stat[code]["room_count_with_positions"] = len({p["room_id"] for p in row["lights"]})
            stat[code]["daylight_grades"] = dict(Counter(p["daylight_grade"] for p in row["lights"]))
        write(HERE / "全校灯具与房间索引.json", {
            "complete": set(stat) == set(signed) and all(signed[k]["library_sha256"] == v["source_sha256"] for k, v in stat.items()),
            "signed_buildings": len(signed), "surveyed_buildings": len(stat),
            "with_registered_lighting": sum(bool(v["registered_lights"]) for v in stat.values()),
            "registered_positions": sum(v["registered_lights"] for v in stat.values()),
            "supported_room_groups": sum(v["room_count_with_positions"] for v in stat.values()),
            "modelled_room_records": sum(v["modelled_rooms"] for v in stat.values()),
            "fixture_mesh_records": sum(v["recorded_meshes"] for v in stat.values()),
            "stored_candidate_faces": sum(v["candidate_mesh_points"] for v in stat.values()),
            "still_without_supported_positions": sorted(k for k, v in stat.items() if not v["registered_lights"]),
            "missing_signed_buildings": sorted(set(signed) - set(stat)), "parts": stat})


if __name__ == "__main__":
    main()
