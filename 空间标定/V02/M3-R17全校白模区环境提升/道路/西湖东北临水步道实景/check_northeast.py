"""Build the small supported walk and verify it with the actual local West Lake site."""

from hashlib import file_digest
import json
from math import radians
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import northeast_walk171 as walk


STAGE = HERE.parents[1]
FIELD = STAGE / "实景精修/装配/南校园地表与景观.blend"
SOURCE = "df346c903e913a778dd8f3d05d8f4e6a5c7843766e941e40869f94fe580e288d"
SHOT = STAGE / "实景精修/检查图/场景实景复核/W10_日间复核.json"
REGISTER = STAGE / "工作/精修/分栋查地/下沉梯回读/场地索引.json"
KNOWN = STAGE / "工作/精修/显示计算/西湖园林周边地表.json"
REPORT = HERE / "西湖北岸实网挂接与材质复验.json"
FIXTURE = HERE / "工作" / "W10挂接回读临时.blend"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def asset(scene):
    source = walk.read(walk.RAW_PLAN)
    group = bpy.data.collections.new(walk.GROUP)
    group[walk.TAG] = walk.REV
    scene.collection.children.link(group)
    mesh = bpy.data.meshes.new("园西湖北侧 · 顺原地表旧灰铺面")
    origin = (-470., -351., 13.)
    pts = [tuple(v[i] - origin[i] for i in range(3)) for v in source["vertices"]]
    mesh.from_pydata(pts, [], source["faces"])
    m = walk.walk_material()
    mesh.materials.append(m)
    for face in mesh.polygons[:source["top_face_count"]]:
        face.use_smooth = True
    attr = mesh.attributes.new(walk.EDGE, "FLOAT", "POINT")
    attr.data.foreach_set("value", source["edge_distance"])
    model = bmesh.new()
    model.from_mesh(mesh)
    if invalid := [edge.index for edge in model.edges if not edge.is_manifold]:
        raise ValueError(f"Unexpected open footing faces: {invalid[:14]}")
    bmesh.ops.recalc_face_normals(model, faces=list(model.faces))
    model.to_mesh(mesh)
    model.free()
    mesh.update()
    obj = bpy.data.objects.new(walk.WALK, mesh)
    obj.location = origin
    group.objects.link(obj)
    obj["component_id"] = walk.WALK
    obj["geometry_revision"] = walk.REV
    obj["entity_id"] = "SYSU-SC-DISPLAY-WEST-LAKE"
    obj["part_id"] = "SYSU-SC-DISPLAY-WESTLAKE-NORTHEAST-FOOTWAY"
    obj["source_scope"] = "W10 signed 142 upper edge, West Lake 2026 016/022, original bridge landing"
    obj["geometry_evidence_state"] = "photo estimated material and route, inferred dimensions"
    bpy.data.libraries.write(str(walk.ASSET), {group}, fake_user=True, compress=True)


def scenery(scene, include_backdrop):
    current_signature = digest(FIELD)
    options = walk.read(REGISTER)["objects"]
    equivalent = {"comparison_environment": current_signature, "same_as_W10_source": current_signature == SOURCE}
    if current_signature != SOURCE:
        inherited = walk.read(STAGE / "实景精修/复核/公共实面与灯位接点保持.json")
        origin = next(r for r in options if r["key"] == walk.RECEIVER)
        exact = inherited["unchanged_objects"].get(walk.RECEIVER)
        if not (inherited["passed"] and inherited["before"] == SOURCE and inherited["now"] == current_signature
                and exact and exact[0] == digest(REGISTER.parent / (origin["file"] + ".npz"))):
            raise ValueError("The saved W10 surface has no matching independent equivalence proof")
        equivalent["identical_signed_receiver_triangles"] = exact[1]
    receivers = {walk.RECEIVER}
    if include_backdrop:
        receivers.update({"CAMPUS/TERRAIN/-3/-2/0", "CAMPUS/TERRAIN/-2/-2/1", "CAMPUS/TERRAIN/-3/-2/1"})
    named = {row["name"] for row in options if row["key"] in receivers}
    if include_backdrop:
        known = walk.read(KNOWN)["objects"]
        named.update(row[1] for row in known if row[0].startswith(("R171/609/WESTLAKE/FRONTAGE-WATER", "R171/BRIDGE/609/", "CAMPUS/R17/BRIDGE/WESTLAKE/")))
    with bpy.data.libraries.load(str(FIELD), link=False) as (available, selection):
        selection.objects = [name for name in available.objects if name in named or "东北短接" in name
                             or (include_backdrop and "西南站坪" in name)]
    for obj in selection.objects:
        scene.collection.objects.link(obj)
    if not include_backdrop:
        scene.view_layers[0].update()
        return equivalent
    recorded = walk.read(SHOT)["model_signatures"]
    for identifier in ("000218", "000267"):
        path = STAGE / "实景精修/装配/实网格" / f"{identifier}.blend"
        if digest(path) != recorded[identifier]:
            raise ValueError(f"The original {identifier} exterior was refreshed")
        with bpy.data.libraries.load(str(path), link=False) as (available, selection):
            selection.collections = [f"R17_Out_{identifier}"]
        scene.collection.children.link(selection.collections[0])
    scene.view_layers[0].update()
    return equivalent


def exercise(scene, candidate_signature):
    target = next(obj for obj in scene.objects if walk.cid(obj) == walk.RECEIVER)
    if target.get(walk.TAG) == walk.REV:
        walk.rollback(scene)
    original = walk.fingerprint(target)
    slots = [(p.link, p.material.name if p.material else None) for p in target.material_slots]
    start = walk.apply(scene)
    if not start["passed"]:
        raise ValueError(start)
    assert walk.apply(scene)["added"] == 0
    assert walk.rollback(scene)["passed"]
    assert [(p.link, p.material.name if p.material else None) for p in target.material_slots] == slots
    assert walk.fingerprint(target) == original
    assert walk.apply(scene)["passed"] and walk.fingerprint(target) == original
    save(REPORT, {"passed": True, "signed_input": SOURCE, "local_environment": candidate_signature, "walk_small_library_sha256": digest(walk.ASSET),
                  "geometry_sha256_held": original, "reentrant_rollback": True, "joined_public_site_checks": start})
    print("W10 localized review", len(start["existing_bridge_contacts"]), start["ground_probes"], start["mounting_z_minmax_m"], flush=True)


def save_applied(scene):
    for obj in list(scene.collection.objects):
        identifier = walk.cid(obj)
        if identifier != walk.RECEIVER and not identifier.startswith(walk.BRIDGE):
            scene.collection.objects.unlink(obj)
    for item in list(bpy.data.user_map()):
        if item.library is None and item.use_fake_user:
            item.use_fake_user = False
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    images = [item for item in bpy.data.images if item.packed_file]
    if sum(item.packed_file.size for item in images) > 25_000_000:
        with bpy.data.libraries.load(str(FIELD), link=True) as (available, selected):
            selected.images = [item.name for item in images if item.name in available.images]
        original = {item.name: item for item in selected.images if item}
        for item in images:
            if item.name in original:
                item.user_remap(original[item.name])
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    packed_bytes = sum(item.packed_file.size for item in bpy.data.images if item.library is None and item.packed_file)
    if packed_bytes > 30_000_000:
        raise ValueError("Review fixture has more texture payload than allowed")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), check_existing=False, compress=True)


def verify_saved(scene):
    receipt = walk.read(REPORT)
    scene.view_layers[0].update()
    checked = walk.review(scene)
    assert checked["passed"] and walk.apply(scene)["added"] == 0, checked
    assert walk.rollback(scene)["restored"] == 2
    assert walk.fingerprint(walk.base(scene)) == receipt["geometry_sha256_held"]
    assert walk.apply(scene)["passed"]
    receipt["post_save_reopen"] = {"passed": True, "sampled_paving": checked["ground_probes"],
                                   "bridge_contacts": len(checked["existing_bridge_contacts"]),
                                   "shore_style": checked["shore_style"], "fixture_bytes": FIXTURE.stat().st_size}
    save(REPORT, receipt)
    print("W10 saved roundtrip", receipt["post_save_reopen"], flush=True)


def light_and_camera(scene):
    world = bpy.data.worlds.new("Original W10 local material audit daylight")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.50, .55, .61, 1.)
    bg.inputs["Strength"].default_value = .60
    scene.world = world
    data = bpy.data.lights.new("W10 overhead soft sun", "SUN")
    data.energy, data.angle = 1.60, radians(20.)
    bulb = bpy.data.objects.new(data.name, data)
    bulb.rotation_euler = (radians(15.), radians(40.), radians(29.))
    scene.collection.objects.link(bulb)
    data = bpy.data.cameras.new("W10 local test")
    obj = bpy.data.objects.new(data.name, data)
    data.clip_end = 185.
    scene.collection.objects.link(obj)
    scene.camera = obj
    camera = walk.read(SHOT)
    obj.data.lens = camera["lens"]
    obj.matrix_world = Matrix(camera["projection"])
    scene.render.engine = "CYCLES"
    scene.render.threads, scene.render.threads_mode = 2, "FIXED"
    scene.render.resolution_x, scene.render.resolution_y = 720, 450
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.device, scene.cycles.samples = "CPU", 8
    scene.render.use_persistent_data = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    return obj


def still(scene, title):
    scene.render.filepath = str(HERE / (title + ".png"))
    bpy.ops.render.render(write_still=True)


def render(scene):
    eye = light_and_camera(scene)
    assert walk.rollback(scene)["passed"]
    still(scene, "W10原机位_原岸")
    assert walk.apply(scene)["passed"]
    still(scene, "W10原机位_上缘步路与原护岸")
    eye.location = (-471.79, -351.37, 14.82)
    aim = Vector((-466.58, -358.82, 13.23))
    eye.rotation_euler = (aim - eye.location).to_track_quat("-Z", "Y").to_euler()
    eye.data.lens = 34.
    still(scene, "贴岸眼高_步路与护岸")


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1]
    if mode != "roundtrip_read":
        bpy.ops.wm.read_factory_settings(use_empty=True)
    host = bpy.context.scene
    host.render.threads_mode, host.render.threads = "FIXED", 2
    if mode == "asset":
        asset(host)
    elif mode == "roundtrip_read":
        verify_saved(host)
    else:
        provenance = scenery(host, include_backdrop=mode == "images")
        exercise(host, provenance)
        if mode == "images":
            render(host)
        elif mode == "roundtrip_store":
            save_applied(host)
