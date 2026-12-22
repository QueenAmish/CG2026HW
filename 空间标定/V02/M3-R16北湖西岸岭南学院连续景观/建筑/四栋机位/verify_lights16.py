"""Verify the indoor rig in four separate accepted-building fixtures."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
FINISH = HERE.parents[1] / "材质"
FIXTURES = HERE / "工作" / "照明"
VIEWS = HERE / "校核" / "照明"
sys.path.insert(0, str(HERE))
import interior_cameras as cameras
import lights16 as lights


def digest(path):
    with path.open("rb") as obj:
        return file_digest(obj, "sha256").hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def fixture_scope():
    return json.loads((HERE.parent / "完模输入验签.json").read_text(encoding="utf-8"))


def preview_environment(scene):
    """A small independent environment to exercise the indoor energy and exposure."""
    world = bpy.data.worlds.new("室内试片 · 天空")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (.75, .84, 1., 1.)
    bg.inputs["Strength"].default_value = .71
    scene.world = world
    data = bpy.data.lights.new("室内试片 · 太阳", "SUN")
    data.color = (1., .93, .81)
    data.energy = 2.3
    data.angle = .045
    sun = bpy.data.objects.new(data.name, data)
    sun.rotation_euler = (.48, -.26, .58)
    scene.collection.objects.link(sun)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.adaptive_threshold = .115
    scene.cycles.adaptive_min_samples = 4
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 7
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = .12


def real_fixture_finish(scene, part):
    """Use the project OBJECT-bound PBR diffuser without preparing other finishes."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(FINISH))
    from building_pbr16 import Images, make_material, part_angles
    material = make_material(part, "diffuser", part_angles()[part], Images())
    for obj in scene.objects:
        if obj.type != "MESH" or not lights.eligible(part, obj):
            continue
        for index in lights.lens_slots(obj):
            slot = obj.material_slots[index]
            slot.link = "OBJECT"
            slot.material = material


def build(parts):
    for part, row in fixture_scope().items():
        if part not in parts:
            continue
        source = V02 / row["model_path"]
        if digest(source) != row["model_sha256"]:
            raise ValueError(f"原四栋保存件指纹改变 {source}")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        with bpy.data.libraries.load(str(source), link=False) as (existing, requested):
            requested.collections = [row["collection"]]
        scene.collection.children.link(requested.collections[0])
        cameras.apply(scene, (row["part_id"],))
        real_fixture_finish(scene, part)
        if part == "000010":
            sys.dont_write_bytecode = True
            import roof_576
            roof_576.apply(scene)
        result = lights.apply(scene, part)
        if lights.apply(scene, part)["created"]:
            raise ValueError(f"{part} 室内灯组重复装配")
        preview_environment(scene)
        camera = next(r for r in cameras.catalog() if r["part"] == part)
        scene.camera = scene.objects[camera["name"]]
        bpy.context.preferences.filepaths.save_version = 0
        path = FIXTURES / f"{part}_室内灯光.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
        write(FIXTURES / f"{part}_装配.json", result)


def render(parts, phases, width):
    receipt = HERE / "室内灯光独立保存复验.json"
    proof = json.loads(receipt.read_text(encoding="utf-8"))["buildings"] if receipt.exists() else {}
    for part in parts:
        path = FIXTURES / f"{part}_室内灯光.blend"
        fingerprint = digest(path)
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        lamps = lights.review(scene)
        if not lamps["passed"]:
            raise ValueError(f"{part} 独立重开后室内灯具验证失败")
        source = json.loads((FIXTURES / f"{part}_装配.json").read_text(encoding="utf-8"))
        earlier = proof.get(part, {})
        rendered = earlier["renders"] if earlier.get("fixture_sha256") == fingerprint else {}
        for phase in phases:
            bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
            bg.inputs["Strength"].default_value = (.71, .24, .046)[phase]
            scene.objects["室内试片 · 太阳"].data.energy = (2.3, .46, 0.)[phase]
            lights.attach(scene, phase)
            for row in cameras.catalog():
                if row["part"] != part:
                    continue
                camera = scene.objects[row["name"]]
                scene.camera = camera
                scene.render.resolution_x = width
                scene.render.resolution_y = round(width * row["resolution"][1] / row["resolution"][0])
                view = VIEWS / f"{camera.name[:3]}_时段{phase}.png"
                scene.render.filepath = str(view)
                print(f"R16 INDOOR TEST {camera.name[:3]} phase {phase}", flush=True)
                bpy.ops.render.render(write_still=True)
                rendered[view.name] = {"sha256": digest(view), "view": camera.name,
                                       "phase": phase, "width": width}
        proof[part] = {"fixture_sha256": fingerprint, "application": source,
                       "saved_light_review": lamps, "renders": rendered}
    write(receipt, {"passed": True, "blender_version": bpy.app.version_string,
                                  "preview_environment": "single approved Campus_Model, actual OBJECT-linked PBR diffusers and a small fixture sky",
                                  "buildings": proof})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("build", "render"))
    parser.add_argument("--parts", nargs="+", default=list(fixture_scope()))
    parser.add_argument("--phases", type=int, nargs="+", choices=(0, 1, 2), default=[0])
    parser.add_argument("--width", type=int, default=448)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    FIXTURES.mkdir(exist_ok=True, parents=True)
    VIEWS.mkdir(exist_ok=True, parents=True)
    if args.stage == "build":
        build(args.parts)
    else:
        render(args.parts, args.phases, args.width)


if __name__ == "__main__":
    main()
