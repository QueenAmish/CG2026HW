"""Read the saved lakeside supports, arched dining-room glazing and cut-glass leaf."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT = Path(__file__).resolve().parent


def main():
    model_path = ROOT / "model.blend"
    model = json.loads((ROOT / "model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(model_path), load_ui=False, use_scripts=False)
    collection = bpy.data.collections[model["collection"]]
    objects = {obj.get("component_id", "").rsplit(":", 1)[-1]: obj for obj in collection.all_objects}
    frame = model["model_transform"]

    def lookup(key):
        hits = [obj for name, obj in objects.items() if name.endswith(key)]
        if len(hits) != 1:
            hits = [o for o in collection.all_objects if o.name.endswith(key)]
        assert len(hits) == 1, key
        return hits[0]

    def world(x, y, z):
        tx, ty = frame["translation"]
        ux, uy = frame["u"]
        vx, vy = frame["v"]
        return Vector((tx + x * ux + y * vx, ty + x * uy + y * vy, z))

    def bvh(obj):
        return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                                   [tuple(p.vertices) for p in obj.data.polygons])

    pier_obj = lookup("bank-raised-deck-and-real-column-supports")
    bank_obj = lookup("shore-side-continuous-display-bank-under-column-feet")
    piers = bvh(pier_obj)
    bank = bvh(bank_obj)
    receipts = []
    for x, y in [(2.14, 13.27), (7.1, 13.2), (12.08, 13.2), (17.05, 13.16), (22.1, 13.16)]:
        point = world(x, y, 14)
        foot, _, _, _ = piers.ray_cast(world(x, y, 11.23), Vector((0, 0, 1)), 0.20)
        shore, _, _, _ = bank.ray_cast(point, Vector((0, 0, -1)), 3)
        head, _, _, _ = piers.ray_cast(point, Vector((0, 0, -1)), 3)
        assert foot and shore and head and foot.z < shore.z < head.z
        assert 0 < shore.z - foot.z < .45
        receipts.append({"local_xy_m":[x,y],"column_bottom_z_m":round(foot.z,6),
                         "display_bank_top_z_m":round(shore.z,6),"bearing_overlap_m":round(shore.z-foot.z,6),
                         "column_cap_z_m":round(head.z,6)})
    door = lookup("L2-lake-room-colonial-glass-door-door-open-with-glass-and-hardware")
    glass = [p for p in door.data.polygons if door.data.materials[p.material_index].name.endswith("/glass_light")]
    detail = [p for p in door.data.polygons if door.data.materials[p.material_index].name.endswith("/post")]
    assert glass and len(detail) > 1500
    glazing = bvh(lookup("banquet-arc-twelve-real-window-segments"))
    plot = []
    for i in range(12):
        u = .14 + (i + .36) * (12.42 - .14) / 12
        origin = world(u, 15.5, 18.72)
        hit, _, _, _ = glazing.ray_cast(origin, (world(u, 12.5, 18.72) - origin).normalized(), 3)
        assert hit, i
        lateral = (hit - world(u, 0, 18.72)).dot(Vector((*frame["v"], 0)))
        plot.append(round(lateral, 6))
    assert max(plot) - min(plot) > .54
    with model_path.open("rb") as handle:
        sha = hashlib.file_digest(handle,"sha256").hexdigest()
    report = json.dumps({"passed":True,"part_id":model["part_id"],"sha256":sha,
        "lakeside_columns":receipts,"insert_with_double_sided_scroll_faces":len(detail),
        "glass_faces":len(glass),"bowed_window_segments":len(plot),"arc_local_y_m":plot,
        "vertical_scope":"display_bank_inferred_water_elevation_unknown"}, ensure_ascii=False, indent=2)
    if "--" in sys.argv:
        destination = Path(sys.argv[sys.argv.index("--") + 1])
        destination.write_text(report + "\n", encoding="utf8")
    print(report)


main()
