"""Read selected scene meshes and cast a plan grid without opening the campus."""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT.parent / "M3-R16北湖西岸岭南学院连续景观" / "北湖西侧岭南学院_西廊近景R16.1.blend"
NORTH_WHITE = ROOT.parent / "M3-园北路北门滨江衔接R15" / "北门" / "北门广场与牌坊_R15白模.blend"
KNOWN_TIN = {"R11/SITE/GROUND/359-BASEMENT-CLIP", "R15/CONTEXT/GROUND", "R16/SITE/NATIVE",
             "R15/NORTH/PLAZA-BEARING-DECK", "R15/ROAD/NATIVE-GROUND", "site-ground",
             "site-locally-graded", "site/world_display_surface/site"}


def read_json(path):
    return path.read_text(encoding="utf-8-sig")


def append_meshes(path, rows):
    names = {row["name"] for row in rows}
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        missing = names.difference(source.objects)
        if missing:
            raise ValueError(f"Objects absent from {path.name}: {sorted(missing)}")
        target.objects = sorted(names)
    scene = bpy.context.scene
    for obj in target.objects:
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return {obj.name: obj for obj in target.objects}


def ray(obj, inverse, x, y, top, bottom, depsgraph):
    origin = inverse @ Vector((float(x), float(y), float(top)))
    end = inverse @ Vector((float(x), float(y), float(bottom)))
    direction = end - origin
    found, pos, normal, face = obj.ray_cast(
        origin, direction, distance=direction.length, depsgraph=depsgraph
    )
    if found:
        return (obj.matrix_world @ pos).z
    return None


OUT = {
    "north": ((142, 630, 216, 701), (.8, 5.5), .4, (
        "R15/NORTH/R07-PAVING-UNITS", "R15/NORTH/PLAZA-BEARING-DECK",
        "R15/NORTH/SOUTH-R07-PLANTING-EDGES", "R15/CONTEXT/GROUND",
    )),
    "alumni": ((323, 359, 357, 385), (8, 11), .20, (
        "R11/SITE/GROUND/359-BASEMENT-CLIP", "R11/PAVING/P0", "R10.GARDEN.alumni",
        "west-deck-boards", "west-step", "south-porch-slab", "south-entry-step",
        "local-frozen-land-display-contact-and-entry-transition", "R12/ROAD/N01",
    )),
    "song": ((302, 322, 343, 370), (7.8, 13.7), .34, (
        "R11/SITE/GROUND/359-BASEMENT-CLIP", "R11/PAVING/P0", "R10.GARDEN.alumni",
        "R10.GARDEN.pavilion.terrace.body", "R10.GARDEN.pavilion.south.low_pot",
        "R10.GARDEN.shore.north.retaining_tread", "R12/ROAD/",
    )),
    "ling": ((44, 405, 102, 467), (6.05, 11.8), .27, (
        "site-locally-graded", "site-ground", "R16/SITE/NATIVE", "R16/WALK/",
        "R16/BUILDING/000011/ENTRY/SUPPORT-", "R16/ROAD/", "R16/ESTATE/",
    )),
    "library": ((86, 343, 108, 382), (10.2, 14.14), .28, (
        "site/world_display_surface/site", "R16/SITE/NATIVE", "R16/WALK/",
        "R16/ROAD/", "R16/ESTATE/", "site/",
    )),
    "gym": ((374, 388.8, 396.5, 396.5), (8.23, 9.62), .11, (
        "369-south-square-pavers", "369-S-planting-beds", "R14/APPROACH/369-S-WEST",
    )),
}


INSIDE = {
    "I10": ((69, 349, 78, 359), (12.095, 13.12), .07, "000010", (
        "L1/structural_slab/white", "L1-E01/space_specific_contents/",
    )),
    "H10": ((54, 361, 77, 382), (12.09, 13.20), .16, "000010", (
        "L1/structural_slab/white", "L1-E03/space_specific_contents/", "L1/partitions/", "L1/portals/",
    )),
    "I11": ((83, 446, 93, 454), (12.51, 13.23), .055, "000011", ("fit-L2-214",)),
    "H11": ((84.8, 460, 96.2, 471.1), (8.41, 10.08), .07, "000011", (
        "floor-L1", "lobby-fixtures", "wu-stone-pedestal", "wu-memorial-bust",
    )),
    "I37": ((5.5, 396, 30, 420), (8.94, 10.67), .13, "000037", (
        "A101-tiered-floor", "A1-101-fixtures",
    )),
    "H37": ((-19, 408.5, 4.1, 422), (8.94, 10.51), .14, "000037", (
        "B1-slab", "B1-", "B1-atrium", "B1-skin",
    )),
    "H37b": ((-18.5, 409.4, 5.0, 420.5), (12.78, 14.30), .13, "000037", (
        "B2-slab", "B2-atrium-guard", "B2-",
    )),
    "I38": ((114, 382.1, 141.5, 398), (19.93, 21.16), .11, "000038", (
        "lecture.302.visible_fittings", "slab.L3", "room.302.seat.",
    )),
    "H38": ((120.7, 384, 141.3, 407), (12.22, 14.01), .135, "000038", (
        "atrium.columns", "atrium.grand_piano", "atrium.terrazzo_radial_marks", "slab.L1/floor_tile",
        "L1", "foyer", "lobby",
    )),
}


def intersects(row, bounds, height):
    x1, y1, x2, y2 = bounds
    lo, hi = row.get("min"), row.get("max")
    return bool(lo and lo[0] < x2 and hi[0] > x1 and lo[1] < y2 and hi[1] > y1
                and lo[2] < height[1] and hi[2] > height[0])


def selected_rows(key):
    if key in INSIDE:
        bounds, height, step, part, selectors = INSIDE[key]
    else:
        bounds, height, step, selectors = OUT[key]
        part = ""
    candidates = json.loads(read_json(ROOT / "工作" / "全景索引.json"))
    rows = [row for row in candidates if row["active"] and row.get("faces", 0)
            and row["part"].endswith(part) and row["id"].startswith(selectors)
            and intersects(row, bounds, height)]
    return rows, bounds, height, step


def plan(key):
    rows, bounds, height, step = selected_rows(key)
    print(f"{key} {len(rows)} objects, {sum(row['faces'] for row in rows):,} faces", flush=True)
    tin = [row for row in rows if row["id"] in KNOWN_TIN]
    objects = append_meshes(NORTH_WHITE if key=="north" else BASE, [row for row in rows if row not in tin])
    if tin:
        snapshot = np.load(ROOT / "工作" / "场地.npz")
        tokens = {obj["key"]:obj["token"] for obj in json.loads(read_json(ROOT / "工作" / "地表索引.json"))}
        for row in tin:
            arr = snapshot[tokens[row["id"]]]
            low = arr.min(axis=1)
            high = arr.max(axis=1)
            a, b, c, d = bounds
            keep = (low[:, 0] < c+.3) & (high[:, 0] > a-.3) & (low[:, 1] < d+.3) & (high[:, 1] > b-.3)
            mesh = bpy.data.meshes.new(row["name"])
            use = arr[keep]
            mesh.from_pydata(use.reshape(-1,3).tolist(), [], np.arange(len(use)*3).reshape(-1,3).tolist())
            obj = bpy.data.objects.new(row["name"],mesh)
            bpy.context.scene.collection.objects.link(obj)
            objects[obj.name] = obj
        bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    x1, y1, x2, y2 = bounds
    xs = np.arange(x1, x2 + step * .25, step)
    ys = np.arange(y1, y2 + step * .25, step)
    result = np.empty((len(rows), len(ys), len(xs)), dtype=np.float32)
    result.fill(np.nan)
    for i, row in enumerate(rows):
        obj = objects[row["name"]]
        if any(m.type == 'NODES' for m in obj.modifiers):
            print("skip modifiers", row["name"], flush=True)
            continue
        inverse = obj.matrix_world.inverted()
        lo, hi = row["min"], row["max"]
        rx = [(j, x) for j,x in enumerate(xs) if lo[0] <= x <= hi[0]]
        ry = [(j, y) for j,y in enumerate(ys) if lo[1] <= y <= hi[1]]
        for j, y in ry:
            for k, x in rx:
                z = ray(obj, inverse, x, y, height[1], height[0], depsgraph)
                if z is not None:
                    result[i, j, k] = z
        print(row["id"], np.count_nonzero(np.isfinite(result[i])), flush=True)
    output = HERE / "工作"
    output.mkdir(exist_ok=True)
    np.savez_compressed(output / f"{key}_probe.npz", x=xs, y=ys, z=result,
                        ids=[row["id"] for row in rows], names=[row["name"] for row in rows])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("area", choices=(*OUT, *INSIDE))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    plan(args.area)
