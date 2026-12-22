"""Build the R10_Trees collection. Run with Blender --background --threads 3."""

import argparse
from collections import Counter
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from surface import Ground, load_court
from tree_geometry import HABITS, bark_material, make_shoots, shoots_on_points
from tree_growth import canopy_tree, fan_palm, palm_materials


ZONE_LABELS = {
    "AH": "371 Alumni House",
    "CT": "386 Open court",
    "EB": "East bank",
    "FR": "Outer plantings",
    "NB": "North bank",
    "PH": "Pavilion hedge",
    "SE": "386 Front steps",
    "ST": "359 Food hall",
    "SW": "South bank",
}
SOIL_CODES = {0, 10, 13, 31, 46, 52, 99, 120, 130, 142}
R09_GRID = HERE.parents[1] / "M3-核心区步行接合R09/接地网格/精修后连续地表.npz"


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=HERE / "placement.json")
    parser.add_argument("--output", type=Path, default=HERE / "trees.blend")
    parser.add_argument("--only", nargs="*", metavar="ID")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def named(parent, collection, item, name, part):
    item.name = f"{parent.name} · {name}"
    item.parent = parent
    item["component_id"] = f"{part['id']}-{name}"
    for key in ("zone", "form", "entity_id", "part_id", "geometry_revision"):
        item[key] = part[key]
    collection.objects.link(item)


def initial_view(scene):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    scene["scope"] = "Sun Yat-sen University South Campus, Songyuan Lake R10"
    scene["coordinate_frame"] = "V01 / EPSG:32649 / metres / +X east / +Y north / +Z up / EGM2008 display"
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                space.clip_end = 650
                space.region_3d.view_location = Vector((318, 357, 10))
                space.region_3d.view_distance = 209
                space.region_3d.view_rotation = Euler((radians(58), 0, radians(22))).to_quaternion()
                space.shading.color_type = "MATERIAL"
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False


def main():
    args = cli()
    payload = json.loads(args.plan.read_text(encoding="utf-8"))
    plants = [r for r in payload["plants"] if not args.only or r["id"] in args.only]
    if not plants:
        raise ValueError("No plants match this build")
    ground = Ground.load(R09_GRID, payload["bounds_xyxy_m"])
    court, _ = load_court(HERE / "court_support.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Songyuan Lake R10 · editable planting"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    initial_view(scene)
    master = bpy.data.collections.new("R10_Trees")
    master["geometry_revision"] = "R10-TREE-R02"
    master["reference_frame"] = scene["coordinate_frame"]
    master["species_registration"] = "All site-specific species identities are inferred"
    master["plants"] = len(plants)
    scene.collection.children.link(master)
    zones = {}
    shoot_groups = {}
    count = Counter()
    for i, row in enumerate(plants):
        kind = row["form"]
        code = row["zone"]
        if code not in zones:
            zones[code] = bpy.data.collections.new(f"R10 · {code} · {ZONE_LABELS[code]}")
            master.children.link(zones[code])
        zone = zones[code]
        root = bpy.data.objects.new(row["id"], None)
        zone.objects.link(root)
        root.location = row["xy_z_m"]
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = min(.35, row["dbh_m"] * .60)
        for key in ("id", "entity_id", "part_id", "geometry_revision", "zone", "form", "feature", "height_m",
                    "dbh_m", "position_status", "size_status", "species_status"):
            root[key] = row[key]
        root["evidence"] = " ".join(row["sources"])
        root["support"] = row["support"]["material_or_component"]
        root["root_z_display"] = row["support"]["z_display_m"]
        count["root_objects"] += 1
        if kind == "fan":
            wood, fronds = fan_palm(row)
            fan_mesh = fronds.mesh(f"{row['id']} · fans", palm_materials(), with_tone=True)
            obj = bpy.data.objects.new(fan_mesh.name, fan_mesh)
            named(root, zone, obj, "fronds", row)
            count["frond_blade_faces"] += len(fan_mesh.polygons)
        else:
            x, y, z = row["xy_z_m"]
            def support(dx, dy):
                if code == "PH":
                    return 0
                sampled = (court if code == "CT" else ground).sample(x + dx, y + dy)
                if sampled is None or (code != "CT" and sampled[1] not in SOIL_CODES):
                    return None
                return sampled[0] - z
            wood, points = canopy_tree(row, support)
            if kind not in shoot_groups:
                shoot_groups[kind] = make_shoots(kind)
            obj = shoots_on_points(f"{row['id']} · distal shoot points", points, shoot_groups[kind])
            named(root, zone, obj, "shoots", row)
            count["shoot_instances"] += len(points)
        mesh = wood.mesh(f"{row['id']} · connected wood", [bark_material(HABITS[kind].bark)])
        wood_obj = bpy.data.objects.new(mesh.name, mesh)
        named(root, zone, wood_obj, "wood", row)
        count["wood_mesh_faces"] += len(mesh.polygons)
        if i % 10 == 0:
            print("Plant", i + 1, "/", len(plants), row["id"], flush=True)
    bpy.context.view_layer.update()
    initial_view(scene)
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), compress=True)
    count["instanced_shoot_form_groups"] = len(shoot_groups)
    count["instanced_shoot_variants"] = len(shoot_groups) * 5
    args.output.with_suffix(".stats.json").write_text(json.dumps(count, indent=2) + "\n", encoding="utf-8")
    print(dict(count))


if __name__ == "__main__":
    main()
