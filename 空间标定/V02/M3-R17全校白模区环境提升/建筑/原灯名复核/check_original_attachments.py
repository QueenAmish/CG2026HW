"""Read the mounting above the original 496 and 408 luminaires, without adding objects."""

import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_recovered import open_file, signature
from original_fixture_inventory import digest, exported_cache, signed_source, source_material, write
from recovered_lights17 import ROOT, Piece, cast, known_faces

DINING_COMPONENTS = (
    "496.B1.HallCeilingLightBatten",
    "496.L1.HallLightPanels",
    "496.North.SoffitLightsAndJointCovers",
)
AUDITORIUM_AV = "L1.124.AV_AND_ACOUSTICS"
UP = Vector((0., 0., 1.))


def inventory(data, code, packed):
    if not packed:
        return [Piece(o["component_id"], o, 0, len(o.data.polygons), 0, len(o.data.vertices))
                for o in data.objects if o.type == "MESH" and o.get("component_id")]
    index = ROOT / "实景精修/装配/构件定位" / (code + ".json.gz")
    with gzip.open(index, "rt", encoding="utf8") as stream:
        table = json.load(stream)
    result = []
    for rows in table["parts"].values():
        for row in rows:
            record = dict(zip(table["columns"], row, strict=True))
            obj = data.objects.get(record["mesh"])
            if obj:
                result.append(Piece(record["component_id"], obj, record["face_start"], record["face_count"],
                                    record["vertex_start"], record["vertex_count"]))
    return result


def name(hit, by_mesh):
    if not hit:
        return None
    obj, _, _, face = hit
    for r in by_mesh.get(obj.name, []):
        if r.first <= face < r.first + r.face_count:
            return r.component
    return obj.get("component_id") or obj.name


def surface_type(hit):
    if not hit:
        return None
    obj, _, _, face = hit
    polygon = obj.data.polygons[face]
    return source_material(obj.material_slots[polygon.material_index].material)


def surface_clearance(scene, source, face, by_mesh):
    samples = [face["center"]]
    samples += [face["center"].lerp(point, .8) for point in face["points"][::max(1, len(face["points"]) // 4)]]
    values = []
    for point in samples:
        cap = cast(scene, point + UP * .002, UP, .12)
        cap_name = name(cap, by_mesh)
        if not cap:
            values.append({"cap": None, "next_surface": None, "gap_m": None})
            continue
        pos = cap[1]
        following = []
        seed = pos + UP * .002
        for _ in range(6):
            hits = cast(scene, seed, UP, 1.6 - (seed.z - pos.z))
            if not hits:
                break
            following.append({"component": name(hits, by_mesh), "material": surface_type(hits),
                              "gap_m": round(hits[1].z - pos.z, 5)})
            seed = hits[1] + UP * .002
            if seed.z - pos.z >= 1.6:
                break
        above = following[0] if following and cap_name == source.component else {}
        values.append({"cap": cap_name, "cap_material": surface_type(cap), "cap_m": round(pos.z-point.z, 5),
                       "next_surface": above.get("component"), "gap_m": above.get("gap_m"), "above_ray": following})
    point = face["center"] - UP * .005
    floor = cast(scene, point, -UP, 9.)
    return {"face": face["original_face"], "center_m": [round(v, 6) for v in face["center"]],
            "tops": values, "below": name(floor, by_mesh),
            "clear_below_m": round(point.z - floor[1].z, 5) if floor else None}


def candidate_faces(code, piece):
    if code == "000272":
        if piece.component in DINING_COMPONENTS:
            return known_faces(piece, {"lens_material": "496 porcelain"})
        return None
    component = piece.component
    if component == AUDITORIUM_AV:
        return [f for f in known_faces(piece, {"lens_material": "white"}) if 1.75 < f["area"] < 1.79]
    if component.startswith("L") and component.endswith(".EQUIP"):
        levels = {"L1": 15.90, "L2": 20.35, "L3": 24.80, "L4": 29.15}
        level = component.split(".", 1)[0]
        height = levels[level] + (3.19 if "LOBBY" in component else 3.09)
        return [f for f in known_faces(piece, {"lens_material": "white"}) if abs(f["center"].z-height)<.02]
    return None


def inspect(path, code, packed):
    scene = open_file(path)
    before = signature(scene)
    pieces = inventory(scene, code, packed)
    by_mesh = {}
    for record in pieces:
        by_mesh.setdefault(record.obj.name, []).append(record)
    report = {}
    for piece in pieces:
        lenses = candidate_faces(code, piece)
        if lenses is not None:
            report[piece.component] = [surface_clearance(scene, piece, face, by_mesh) for face in lenses]
    assert signature(scene) == before
    return {"source_sha256": digest(path), "fixtures": report}


def main(code):
    native = inspect(signed_source(code), code, False)
    packed = inspect(exported_cache(code), code, True)
    assert native["fixtures"].keys() == packed["fixtures"].keys()
    for component in native["fixtures"]:
        left, right = [report["fixtures"][component] for report in (native, packed)]
        assert [r["face"] for r in left] == [r["face"] for r in right], component
        gaps = sorted({s["gap_m"] for row in left for s in row["tops"] if s["gap_m"] is not None})
        print(component, len(left), gaps, sorted({r["below"] or "none" for r in left}), flush=True)
    if code == "000272":
        assert [len(native["fixtures"][c]) for c in DINING_COMPONENTS] == [15, 32, 6]
    else:
        assert len(native["fixtures"][AUDITORIUM_AV]) == 5
    write(HERE / (code + "-顶棚接点.json"), {"code": code, "editable": native, "packed": packed})


if __name__ == "__main__":
    inputs = sys.argv[sys.argv.index("--") + 1:]
    if len(inputs) != 1 or inputs[0] not in {"000272", "000284"}:
        raise SystemExit("Pass either 000272 or 000284 to inspect one local library")
    main(inputs[0])
