"""Independent append/reopen checks and fixed-camera CPU stills for 301."""

from array import array
from hashlib import sha256
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import entry301 as entry
import inspect301 as source

WORK = HERE / "工作"
STILLS = HERE / "同机位"
SAVED = WORK / "301东门独立重开复核.blend"
CHECK = HERE / "独立追加与重开.json"
EAST = ((599., -29.1, 18.), (578.9, -29.5, 20.7), 38.)
SIDE = (entry.world(51.4, 7.8, 16.84), entry.world(50.2, 15.75, 15.36), 27.)
TIE = (entry.world(61.5, 12.9, 16.90), entry.world(55., 17.5, 15.30), 34.)
STAIRS = (entry.world(47.7, 12.0, 17.10), entry.world(40.65, 17.30, 15.52), 27.)


def digest_mesh(obj):
    mesh = obj.data
    values = (
        (mesh.vertices, "co", "f", 3), (mesh.loops, "vertex_index", "i", 1),
        (mesh.polygons, "loop_start", "i", 1), (mesh.polygons, "loop_total", "i", 1),
        (mesh.polygons, "material_index", "i", 1),
    )
    if attribute := mesh.attributes.get("source_surface_code"):
        values += ((attribute.data, "value", "i", 1),)
    digest = sha256()
    for elements, member, dtype, columns in values:
        data = array(dtype, [0]) * (len(elements) * columns)
        elements.foreach_get(member, data)
        digest.update(data.tobytes())
    matrix = array("f", (v for row in obj.matrix_world for v in row))
    digest.update(matrix.tobytes())
    digest.update(repr([slot.material.name if slot.material else None for slot in obj.material_slots]).encode("utf8"))
    return digest.hexdigest()


def snapshot(scene, patch=False):
    return {source.identifier(obj): digest_mesh(obj) for obj in scene.objects if obj.type == "MESH"
            and str(entry.component(obj)).startswith(entry.PREFIX) == patch}


def route(scene, before=False):
    ground, trees = entry.base_inputs(scene)
    paving = [ground] + [obj for obj in scene.objects if entry.component(obj) == "CAMPUS/TERRAIN/2/-1/1" and not obj.hide_render]
    additions = [obj for obj in scene.objects if entry.component(obj) == entry.PREFIX + "APPROACH-TIE"]
    addition = additions[0] if additions and not before else None
    end = []
    for s in (14.71, 15.7, 17.5, 18.8, 19.7, 20.27):
        line = []
        for u in (57.49, 57.525, 57.531, 57.55, 57.59, 57.70, 57.86, 58.03, 58.15, 58.17, 58.29, 58.5, 59.2):
            surfaces = []
            for tile in paving:
                hit = entry.local_vertical(tile, 15.86, u, s)
                if hit is not None:
                    surfaces.append((hit[0], tile.data.attributes["source_surface_code"].data[hit[1]].value))
            if not surfaces:
                raise ValueError(f"No saved road or forecourt at local ({u:.3f}, {s:.3f})")
            grade, code = max(surfaces)
            original = entry.tree_z(trees["site.east.road-approach"], u, s, 15.80)
            patch = entry.local_vertical(addition, 15.80, u, s) if addition is not None else None
            layers = [(grade, f"ground {code}")]
            if original is not None:
                layers.append((original, "original_approach"))
            if patch is not None:
                layers.append((patch[0], "new_tie"))
            z, active = max(layers)
            if active == "new_tie" and code != 40:
                raise ValueError("The new paving entered a vehicle lane")
            line.append([u, round(z, 6), active])
        jump = line[2][1] - line[1][1]
        end.append({"s": s, "z_across_join": line, "jump_at_lip_m": round(jump, 6)})
    return end


def append_and_save(scene):
    initial = snapshot(scene)
    before = route(scene, before=True)
    first = entry.apply(scene)
    if not first["passed"] or first["created"] != 4:
        raise ValueError(f"Append did not pass: {first}")
    pieces = snapshot(scene, patch=True)
    repeated = entry.apply(scene)
    assert repeated["passed"] and repeated["created"] == 0 and pieces == snapshot(scene, patch=True)
    assert entry.rollback(scene)["passed"] and initial == snapshot(scene)
    assert not snapshot(scene, patch=True) and before == route(scene, before=True)
    assert entry.apply(scene)["passed"] and initial == snapshot(scene) and pieces == snapshot(scene, patch=True)
    scene["r171_301_review_scope"] = "Signed exterior meshes and selected saved public patches only"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED), compress=True)
    source.save(WORK / "重开前控制.json", {"source_digests": initial, "asset_digests": pieces, "asset_sha256": source.sha(entry.ASSET),
                                       "staging_sha256": source.sha(SAVED), "before_route": before})


def cut_plane(vertices, faces, s):
    lines = []
    for face in faces:
        points = [vertices[index] for index in face]
        traversed = []
        for one, other in zip(points, points[1:] + points[:1]):
            if (one[1] < s <= other[1]) or (other[1] < s <= one[1]):
                t = (s - one[1]) / (other[1] - one[1])
                traversed.append((one[0] + t * (other[0] - one[0]), one[2] + t * (other[2] - one[2])))
        if len(traversed) >= 2:
            lines.extend(zip(traversed[::2], traversed[1::2]))
    return lines


def sections(scene):
    exterior = scene.collection.children[source.OUT]
    components = source.read_components(exterior)
    sources = {key: (values[0], values[1]) for key, values in components.items()
               if key in entry.ORIGINALS or key == "site.foundation.shoe"}
    for obj in scene.objects:
        cid = source.identifier(obj)
        if cid.startswith(entry.PREFIX):
            sources[cid] = ([obj.matrix_world @ v.co for v in obj.data.vertices], [tuple(p.vertices) for p in obj.data.polygons])
        elif cid in source.EAST_TILES:
            clip = source.cut_public(obj, source.GROUND_BOUNDS)
            sources[cid] = clip[:2]
    transformed = {key: ([[*source.us(v.x, v.y), v.z] for v in values[0]], values[1]) for key, values in sources.items()}
    return {str(s): {key: cut_plane(*shape, s) for key, shape in transformed.items()} for s in (10.7, 23., 14.74, 17.5)}


def reopen(scene):
    report = entry.review(scene)
    expected = json.loads((WORK / "重开前控制.json").read_text(encoding="utf8"))
    original_ok = expected["source_digests"] == snapshot(scene)
    local_ok = expected["asset_digests"] == snapshot(scene, patch=True)
    after = route(scene)
    joint_ok = max(abs(record["jump_at_lip_m"]) for record in after) < .012
    patch_bounds = {}
    for obj in scene.objects:
        cid = source.identifier(obj)
        if cid.startswith(entry.PREFIX):
            vertices = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
            box = [[f(v[i] for v in vertices) for i in range(3)] for f in (min, max)]
            patch_bounds[cid] = [[round(value, 5) for value in vec] for vec in box]
    raw = {"review": report, "source_meshes_unchanged": original_ok, "saved_asset_roundtrip_exact": local_ok,
           "sources": expected["source_digests"], "asset_sha256": expected["asset_sha256"],
           "local_scene_sha256": expected["staging_sha256"], "repeat_rollback_reapply": True,
           "connected_forecourt": joint_ok, "approach_joins_before": expected["before_route"], "approach_joins_after": after,
           "addition_world_bounds": patch_bounds,
           "passed": report["passed"] and original_ok and local_ok and joint_ok}
    source.save(CHECK, raw)
    source.save(WORK / "保存版实际剖线.json", sections(scene))
    if not raw["passed"]:
        raise ValueError("The local saved scene did not pass independent mesh reread")


def lighting(scene):
    world = bpy.data.worlds.new("301 local overcast light")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.48, .55, .64, 1.)
    background.inputs["Strength"].default_value = .52
    scene.world = world
    sun = bpy.data.lights.new("301 overcast key", "SUN")
    sun.energy, sun.angle = 1.6, radians(19.)
    light = bpy.data.objects.new(sun.name, sun)
    light.rotation_euler = (radians(18.), radians(35.), radians(-16.))
    scene.collection.objects.link(light)
    camera = bpy.data.cameras.new("301 verification camera")
    camera.clip_start, camera.clip_end = .055, 165.
    eye = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.render.engine = "CYCLES"
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    scene.render.resolution_x, scene.render.resolution_y = 800, 500
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    return eye


def render(scene, eye, name, pose):
    location, target, lens = pose
    eye.location = Vector(location)
    eye.rotation_euler = (Vector(target) - eye.location).to_track_quat("-Z", "Y").to_euler()
    eye.data.lens = lens
    scene.render.filepath = str(STILLS / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def images(scene):
    STILLS.mkdir(exist_ok=True)
    eye = lighting(scene)
    clay = bpy.data.materials.new("301 光照中性白模")
    clay.use_nodes = True
    neutral_in = clay.node_tree.nodes.get("Principled BSDF").inputs
    neutral_in["Base Color"].default_value = (.53, .53, .53, 1.)
    neutral_in["Roughness"].default_value = .78
    scene.view_layers[0].material_override = clay
    assert entry.rollback(scene)["passed"]
    render(scene, eye, "东门原机位-原网格", EAST)
    render(scene, eye, "引坡侧向眼高-原网格", SIDE)
    assert entry.apply(scene)["passed"]
    render(scene, eye, "东门原机位-承托白模", EAST)
    render(scene, eye, "引坡侧向眼高-承托白模", SIDE)
    scene.view_layers[0].material_override = None
    render(scene, eye, "东门两翼-人眼", STAIRS)
    render(scene, eye, "引坡同向-侧边材质", SIDE)
    render(scene, eye, "引坡接路-人眼", TIE)
    source.save(STILLS / "相机位姿.json", {name: [list(pose[0]), list(pose[1]), pose[2]] for name, pose in (
        ("东门原机位", EAST), ("引坡侧向眼高", SIDE), ("引坡接路", TIE), ("东门两翼", STAIRS))})


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1]
    {"save": append_and_save, "reopen": reopen, "images": images}[mode](bpy.context.scene)
