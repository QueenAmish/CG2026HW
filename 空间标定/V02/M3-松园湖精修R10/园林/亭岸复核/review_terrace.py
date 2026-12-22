"""Read the actual R10 save, check the local refit in memory, and compare cameras."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from terrace_refit import (ROOT, TOE_ID, altitude, bvh, ground_mesh, member, refit,
                           triangles, xyz_world)


SOURCE = ROOT / "松园湖_实景样板R10.blend"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def buildings_check(scene):
    hashes = {}
    for obj in scene.objects:
        cid = obj.get("component_id", "")
        if not cid.startswith(("R10.GARDEN.pavilion.", "R10.GARDEN.shore.north.rails", "R10.GARDEN.shore.south.rails")) or cid == TOE_ID:
            continue
        data = sha256(np.ascontiguousarray(xyz_world(obj)).tobytes())
        data.update(np.ascontiguousarray(triangles(obj)).tobytes())
        hashes[cid] = data.hexdigest()
    return hashes


def probe_support(scene, receipt):
    toe = member(scene, TOE_ID)
    _, ground_xyz, ground_faces, dry = ground_mesh(scene)
    bed = member(scene, "R10/LAKE/BED")
    bed_tree = bvh(xyz_world(bed), triangles(bed))
    xyz, tri = xyz_world(toe), triangles(toe)
    n = len(xyz) // 2
    top = tri[(tri < n).all(axis=1)]
    toe_top = bvh(xyz[:n], top)
    toe_solid = bvh(xyz, tri)
    center = xyz[top].mean(axis=1)
    probes = []
    for x, y, z in center:
        d, _ = altitude(dry,(x,y))
        w, _ = altitude(bed_tree,(x,y))
        support = d if w is None else w if d is None else max(w,d)
        p, _, _, _ = toe_solid.ray_cast((x,y,0.), (0.,0.,1.), 20.)
        gap = None if support is None or p is None else float(p.z) - support
        probes.append({"xy": [float(x),float(y)], "toe_top_z_m": float(z), "support_z_m": support,
                       "saved_bottom_z_m": None if p is None else float(p.z), "unsupport_gap_m": gap})
    contacts = []
    for record in receipt["new_toe_surface"]["witnesses_at_the_fixed_waterline"]:
        z, _ = altitude(toe_top, record["rim_xy"])
        contacts.append({"xy": record["rim_xy"], "stone_over_lake_m": None if z is None else z-receipt["water_display_z_m"],
                         "sector": record["sector"]})
    return {"toe_vertices": len(xyz), "toe_faces": len(tri), "toe_support": probes, "fixed_waterline_contacts": contacts,
            "minimum_rim_exposure_m": min(c["stone_over_lake_m"] for c in contacts if c["stone_over_lake_m"] is not None),
            "largest_bedding_gap_m": max(0.,*(p["unsupport_gap_m"] for p in probes if p["unsupport_gap_m"] is not None)),
            "actual_support_failures": sum(p["unsupport_gap_m"] is None or p["unsupport_gap_m"] > .031 for p in probes),
            "actual_waterline_misses": sum(p["stone_over_lake_m"] is None for p in contacts)}


def render(scene, width, samples):
    candidates = [scene.objects["22_廊下观水"], scene.objects["01_松园湖与善思堂"]]
    c = bpy.data.cameras.new("亭岸贴水剖视")
    c.lens = 32.
    extra = bpy.data.objects.new("亭岸贴水剖视", c)
    extra.location = (280.45, 350.10, 10.32)
    extra.rotation_euler = (Vector((290.26, 340.60, 11.68)) - extra.location).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(extra)
    candidates.append(extra)
    dest = HERE / "预览"
    dest.mkdir(exist_ok=True)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    scene.frame_set(1)
    output = []
    for view in candidates:
        scene.camera = view
        path = dest / (view.name + ".png")
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        output.append({"file": path.relative_to(HERE).as_posix(), "sha256": digest(path), "xyz_m": list(view.location)})
    return output


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=SOURCE)
    cli.add_argument("--render", action="store_true")
    cli.add_argument("--samples", type=int, default=8)
    cli.add_argument("--width", type=int, default=700)
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    baseline = digest(opts.source)
    bpy.ops.wm.open_mainfile(filepath=str(opts.source),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    _, points, faces, _ = ground_mesh(scene)
    before = buildings_check(scene)
    receipt = refit(scene)
    protection = buildings_check(scene) == before
    _, fitted, fitted_faces, _ = ground_mesh(scene)
    support = probe_support(scene, receipt)
    checks = {"source_sha256": baseline, "script_sha256": digest(HERE / "terrace_refit.py"), "stone_restore": receipt,
              "protected_objects_same_geometry": protection, "protected_geometry_count": len(before),
              "preserved_terrain_xy": bool(np.array_equal(points[:,:2],fitted[:,:2])), "preserved_terrain_topology": bool(np.array_equal(faces,fitted_faces)),
              "source_readonly_verified": digest(opts.source) == baseline, "readback_stone_support": support}
    good = (protection and checks["preserved_terrain_xy"] and checks["preserved_terrain_topology"] and
            checks["source_readonly_verified"] and not support["actual_support_failures"] and not support["actual_waterline_misses"] and
            all(not p["buried_after"] for p in receipt["original_treads"].values()))
    checks["passed"] = good
    path = HERE / "亭岸保存件复核.json"
    path.write_text(json.dumps(checks,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("toe support",support["toe_vertices"],support["actual_support_failures"],support["largest_bedding_gap_m"],
          "rim",support["actual_waterline_misses"],support["minimum_rim_exposure_m"],"protected",len(before),flush=True)
    if opts.render:
        checks["renders"] = render(scene,opts.width,opts.samples)
        path.write_text(json.dumps(checks,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    if not good:
        raise RuntimeError("亭岸保存件有未通过采样。")


if __name__ == "__main__":
    main()
