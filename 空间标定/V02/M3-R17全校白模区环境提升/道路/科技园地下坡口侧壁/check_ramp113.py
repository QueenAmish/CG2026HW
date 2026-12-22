"""Exercise the 705 relief on its read-only signed building and actual site carrier."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_ramp113 as audit
import ramp_mouth113 as ramp


REPORT = HERE / "实网挂接与通路复验.json"
FIXTURE = HERE / "705场地挂接复验临时.blend"
SHOTS = {"B2沿坡上行": ((17.47,19.26,8.50), (25.9,19.51,9.25), 26.),
         "B1从高端下行": ((40.55,19.26,11.97), (28.,19.65,9.40), 26.)}


def report(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stills(scene, post):
    if scene.camera is None:
        camera = bpy.data.cameras.new("705口部实网复验")
        scene.camera = bpy.data.objects.new(camera.name, camera)
        scene.collection.objects.link(scene.camera)
        for i, (uvz, energy) in enumerate((((16.5,19.92,10.01), 260.), ((22.5,19.7,12.71), 330.),
                                            ((32.3,19.70,12.99), 420.), ((41.4,19.05,13.45), 420.))):
            data = bpy.data.lights.new(f"Point {i+1}", "POINT")
            data.energy, data.shadow_soft_size = energy, .78
            lamp = bpy.data.objects.new(data.name, data)
            lamp.location = audit.world(uvz)
            scene.collection.objects.link(lamp)
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 8
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.render.resolution_x, scene.render.resolution_y = 680, 420
        scene.render.resolution_percentage = 100
        scene.render.use_persistent_data = True
    for name, (eye, aim, lens) in SHOTS.items():
        scene.camera.location = audit.world(eye)
        scene.camera.rotation_euler = Vector(audit.world(aim) - audit.world(eye)).to_track_quat("-Z", "Y").to_euler()
        scene.camera.data.lens = lens
        scene.render.filepath = str(HERE / (name + ("_修后" if post else "_原况") + ".png"))
        bpy.ops.render.render(write_still=True)


def route_support(scene, building, parts):
    stations = []
    checks = (("B2", 18.5, 7.32, -.045), ("B1", 39.1, 10.72, .045))
    for label, u, floor, offset in checks:
        deck = parts[label + "-STRUCTURAL-SLAB"]
        for v in (17.44, 18.42, 19.26, 20.12, 21.09):
            landing = audit.hit_z(deck,u+offset,v, floor+.22,floor-.22)
            track = audit.hit_z(parts[audit.RAMP],u-offset,v, floor+.22,floor-.22)
            if track is None or landing is None or abs(track-landing) > .013:
                raise ValueError(f"The real original {label} slab support is discontinuous")
            stations.append({"threshold": label, "u": u, "v": v, "deck_z": landing, "ramp_z": track})
    stairs = []
    for label, u0, u1, v, s in (("E",64.48,66.21,14.1,1.), ("W",.46,2.265,8.2,-1.)):
        for u in (u0+.08, (u0+u1)*.5,u1-.08):
            hall = audit.hit_z(parts["B2-STRUCTURAL-SLAB"], u, v - s*.09, 7.41,7.27)
            tread = [h for h in building.column(u,v+s*.08,7.28,7.57) if h["part"]==f"STAIR-{label}-B2-B1" and h["normal_z"]>.8]
            if hall is None or not tread or abs(tread[0]["uvz"][2] - hall - .17) > .006:
                raise ValueError(f"The actual {label} stair tread / B2 slab did not verify at u={u}")
            stairs.append({"side": label, "u": u, "landing_z": hall, "first_tread_z": tread[0]["uvz"][2]})
    fascia_checks = []
    components = {o["component_id"]: o for o in ramp.installed(scene).objects}
    for side, v, key in (("south", 17.249, "SOUTH-FASCIA"), ("north", 21.271, "NORTH-FASCIA")):
        tris, _ = audit.object_tris(components[ramp.PREFIX + key])
        strip = audit.Surface(tris, [side] * len(tris))
        for u in (18.71, 20.35, 24.18, 29.46, 34.82, 38.87):
            actual_ramp_z = audit.hit_z(parts[audit.RAMP],u,v,11.2,7.3)
            joins = strip.column(u,v,7.2,11.2)
            if len(joins) != 2:
                raise ValueError(f"Open edge fascia at {side}, u={u}")
            top, bottom = (q["uvz"][2] for q in joins)
            if not bottom < actual_ramp_z - .065 < actual_ramp_z + .014 < top:
                raise ValueError(f"The fascia is not attached to the real ramp side at {side}, u={u}")
            fascia_checks.append({"side": side, "u": u, "v": v, "actual_ramp_z": actual_ramp_z, "fascia_z": [bottom, top]})
    return {"actual_original_ramp_end_contacts": stations, "actual_first_tread_and_B2_landing": stairs,
            "fascia_overlap_into_actual_ramp": fascia_checks}


def store(scene):
    on = ramp.installed(scene)
    tile = ramp.carrier(scene)
    for obj in list(scene.collection.objects):
        if obj != tile:
            scene.collection.objects.unlink(obj)
    for group in list(scene.collection.children):
        if group != on:
            scene.collection.children.unlink(group)
    for item in list(bpy.data.user_map()):
        if item.library is None and item.use_fake_user:
            item.use_fake_user = False
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    images = [item for item in bpy.data.images if item.packed_file]
    with bpy.data.libraries.load(str(audit.FIELD), link=True) as (available, selected):
        selected.images = [item.name for item in images if item.name in available.images]
    shared = {item.name: item for item in selected.images if item}
    for item in images:
        if item.name in shared:
            item.user_remap(shared[item.name])
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    local_bytes = sum(item.packed_file.size for item in bpy.data.images if not item.library and item.packed_file)
    if local_bytes > 22_000_000:
        raise ValueError("The small verification package still has excess image dependencies")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), check_existing=False, compress=True)


def main(mode):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    building, _actual, _archive, parts = audit.load(scene)
    source = ramp.carrier(scene)
    fingerprint = ramp.mesh_fingerprint(source)
    print("Public carrier", source.name, len(source.data.polygons), [a.name for a in source.data.attributes],
          "modifiers", [m.name for m in source.modifiers], flush=True)
    before = ramp.unresolved(ramp.terrain_bvh([source], scene.view_layers[0].depsgraph))
    if mode == "images":
        stills(scene, False)
    print("Before", {k: v["terrain_hits"] for k, v in before.items()}, flush=True)
    post = ramp.apply(scene)
    print("Apply", post, flush=True)
    if not post["passed"]:
        report(REPORT, {"passed": False, "before": before, "after": post})
        raise ValueError("The active terrain repair did not pass")
    assert ramp.apply(scene)["added"] == 0
    assert ramp.undo(scene)["passed"] and ramp.mesh_fingerprint(source) == fingerprint
    assert ramp.unresolved(ramp.terrain_bvh([source], scene.view_layers[0].depsgraph)) == before
    assert ramp.apply(scene)["passed"]
    support = route_support(scene, building, parts)
    report(REPORT, {"passed": True, "building_sha256": audit.sha(audit.BUILDING),
           "active_public_sha256": audit.sha(audit.FIELD), "terrain_raw_mesh_sha256": fingerprint,
           "local_source_height_use": "only original inward public soil crossing the signed 705 approaches",
           "before": before, "after": post, "unchanged_signed_building_support": support, "undo_and_reapply": True})
    if mode == "images":
        stills(scene, True)
    if mode == "store":
        store(scene)


def check_reopened(scene):
    existing = audit.read(REPORT)
    first = ramp.review(scene)
    assert first["passed"], first
    assert ramp.undo(scene)["passed"] and ramp.apply(scene)["passed"]
    existing["reopened"] = {"passed": True, "bytes": FIXTURE.stat().st_size, "rechecked_support_and_soil": first["tests"]}
    report(REPORT, existing)
    print("705 saved and reopened", existing["reopened"], flush=True)


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "review"
    if mode == "reopen":
        check_reopened(bpy.context.scene)
    else:
        main(mode)
