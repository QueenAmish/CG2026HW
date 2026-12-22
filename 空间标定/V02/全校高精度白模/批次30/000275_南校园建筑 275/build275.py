"""Build the editable commercial row in the frozen campus coordinate system."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
from mathutils import Vector

from basis275 import (
    CAMPUS, FRONT_TIE, GROUND_UNITS, L2, LENGTH, OUTWARD, PART, POLYGON, REVISION, SCENE,
    SOURCE_IN, SOURCE_OUT, STAIR_UPPER, UPPER_UNITS, xyz, json_write,
)
from exterior275 import build_shell
from fitout275 import furnish
from mesh275 import MeshModel, material
from stairs275 import build_stair, circulation_points, plans


def new_group(name, parent):
    collection = bpy.data.collections.new(name)
    parent.children.link(collection)
    return collection


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = SCENE
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene["coord_crs"] = CAMPUS["coordinates"]["crs"]
    scene["display_height"] = CAMPUS["coordinates"]["vertical_datum"]
    scene["geometry_revision"] = REVISION
    campus = new_group("Campus_Model", scene.collection)
    campus["part_id"] = PART
    campus["entity_id"] = CAMPUS["entity_id"]
    campus["geometry_revision"] = CAMPUS["geometry_revision"]
    exterior = new_group(SOURCE_OUT, campus)
    interior = new_group(SOURCE_IN, campus)
    return scene, campus, MeshModel(exterior, interior)


def opening_camera(scene):
    group = new_group("Review_Camera", scene.collection)
    data = bpy.data.cameras.new("西侧人眼外观与入廊")
    camera = bpy.data.objects.new("西侧人眼外观与入廊", data)
    group.objects.link(camera)
    camera.location = xyz(2.0, -28.1, 20.0)
    aim = Vector(xyz(22.5, 1.4, 17.11))
    camera.rotation_euler = (aim - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 35
    camera.data.clip_end = 500
    scene.camera = camera
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_location = aim
            space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
            space.region_3d.view_distance = 31.0
            space.clip_end = 1000.0
    return group


def apron_samples(record):
    rows = record["surface_local"]
    s = record["entry_along"]
    # The site mesh explicitly contains the entry station along each row.
    edge = [next(point for point in line if abs(point[0] - s) < 1e-6) for line in rows]
    points = []
    for first, second in zip(edge, edge[1:]):
        if second[1] <= first[1]:
            continue
        for t in (.018, .34, .67, .981):
            points.append(tuple((1 - t) * a + t * b for a, b in zip(first, second)))
    return points


def path_row(ident, level, points, clearance=.20):
    return {"id": ident, "level": level, "points": [xyz(*p) for p in points], "clearance_m": clearance,
            "state": "inferred"}


def sections_and_paths(model, grade):
    aprons = {row["id"]: row for row in grade["entry_aprons"]}
    paths = []
    for unit in GROUND_UNITS:
        record = aprons[unit.id]
        floor = record["floor_z_m"]
        samples = apron_samples(record) + [(unit.entry, unit.recess + .198, floor), (unit.entry, 1.693, floor)]
        paths.append(path_row("street_to_" + unit.id, "L1", samples))

    stair = apron_samples(aprons["L1-STAIR"]) + circulation_points(grade)
    paths.append(path_row("street_to_L2_gallery", "L2", stair))
    s0 = sum(STAIR_UPPER) / 2
    for unit in UPPER_UNITS:
        locations = [(s0, .817, L2), (unit.entry, .817, L2),
                     (unit.entry, unit.recess + .068, L2), (unit.entry, unit.recess + .67, L2)]
        paths.append(path_row("gallery_to_" + unit.id, "L2", locations))

    locations = []
    for record in aprons.values():
        foot = apron_samples(record)[0]
        locations.append({"id": "front_" + record["id"], "xyz": xyz(*foot), "state": "inferred"})
    for row in grade["drip_aprons"]:
        inner, outer = row["surface_local"]
        for index in (len(inner) // 3, (len(inner) * 2) // 3):
            sample = [(a + b) * .5 for a, b in zip(inner[index], outer[index])]
            locations.append({"id": f"{row['id']}_{index}", "xyz": xyz(*sample), "state": "inferred"})
    return paths, locations


def make_manifest(model, scene, grade):
    paths, contacts = sections_and_paths(model, grade)
    rooms = [{"id": unit.id, "level": unit.id[:2], "name": unit.name, "use": unit.use, "state": "inferred",
              "fixture_ids": model.fixtures[unit.id], "source_ids": [unit.claim, "DESIGN-275"],
              "door_component_id": unit.id + ".door", "floor_placement_m": grade["unit_floor_z_m"].get(unit.id, L2)}
             for unit in (*GROUND_UNITS, *UPPER_UNITS)]
    rooms += [
        {"id": "L1-STAIR", "level": "L1", "name": "沿街双跑楼梯下口", "use": "stairwell", "state": "inferred",
         "fixture_ids": [], "source_ids": ["GROUND-2023", "DESIGN-275"]},
        {"id": "L2-GALLERY", "level": "L2", "name": "沿街二层外廊", "use": "circulation", "state": "photo_estimated",
         "fixture_ids": [], "source_ids": ["GROUND-2023", "DESIGN-275"]},
    ]

    object_rows = [{"component_id": ident, "collection": ob.users_collection[0].name, "name": ob.name,
                    "role": ob["role"], "state": ob["evidence_state"], "room_id": ob.get("room_id"),
                    "mesh_vertices": len(ob.data.vertices), "mesh_faces": len(ob.data.polygons),
                    "source_ids": json.loads(ob["source_ids_json"])} for ident, ob in model.components.items()]
    flight_description = [
        {"id": f"Stair.{flight.name}.body", "treads": 10, "rise_m": flight.rise, "run_m": abs(flight.pitch),
         "clear_between_rail_axes_m": flight.ends[1] - flight.ends[0] - .112, "state": "inferred"}
        for flight in plans(grade)
    ]
    return {
        "part_id": PART, "entity_id": CAMPUS["entity_id"], "geometry_revision": CAMPUS["geometry_revision"],
        "proposal_geometry_revision": REVISION, "name": "园东路对街商业（工程部件 000275）",
        "possible_campus_number": {"label": "园东区142栋", "state": "inferred", "status": "pending_confirmation"},
        "coordinates": CAMPUS["coordinates"], "scene": scene.name, "collection": "Campus_Model",
        "scene_library": {"file": "scene.blend", "exterior": SOURCE_OUT, "interior": SOURCE_IN},
        "levels": [{"id": "L1", "floor_z_m": grade["stair_floor_z_m"], "state": "inferred",
                    "per_unit_floor_z_m": grade["unit_floor_z_m"]},
                   {"id": "L2", "floor_z_m": L2, "state": "inferred"}],
        "rooms": rooms, "paths": paths, "control_points": model.control_points, "site_contacts": contacts,
        "roof": {"design_high_point_m": 20.793, "frozen_display_roof_z_m": CAMPUS["display_roof_z_m"],
                 "state": "inferred", "main_sloping_top_center_m": 20.53},
        "geometry": {"frozen_polygon": POLYGON, "west_front_length_m": LENGTH, "nominal_wall_depth_m": 6.68,
                     "south_end_world_y_m": POLYGON[1][1], "south_extension_state": "pending_confirmation",
                     "dimension_state": "photo_estimated"},
        "stairs": flight_description,
        "site_display": {"contact_handoff": "site_handoff.geojson", "source_sampling": "site_grade.json",
                         "outward_world_xy": OUTWARD, "public_tie_offset_m": FRONT_TIE,
                         "road_min_clear_m": grade["minimum_clearance_to_east_asphalt_m"],
                         "show_area_inside_building_existing_ground": "保留至楼板下。逐面净空按保存场地复验。"},
        "components": object_rows,
    }


def save_model(scene, group, model, grade):
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1380
    scene.render.resolution_y = 820
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.world = bpy.data.worlds.new("验收预览环境")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.43, .49, .52, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .66
    light = bpy.data.lights.new("预览斜阳", "SUN")
    light.energy = 1.5
    light.angle = .18
    sun = bpy.data.objects.new("预览斜阳", light)
    group.objects.link(sun)
    sun.rotation_euler = (.61, -.54, -.22)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "scene.blend"), compress=True)
    for ob in model.components.values():
        for slot in ob.material_slots:
            slot.material = material(slot.material["surface_key"], white=True)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "model.blend"), compress=True)
    json_write(HERE / "model.json", make_manifest(model, scene, grade))


def main():
    grade = json.loads((HERE / "site_grade.json").read_text(encoding="utf-8"))
    scene, collection, mesh = setup()
    build_shell(mesh, grade)
    build_stair(mesh, grade)
    furnish(mesh, grade)
    camera = opening_camera(scene)
    save_model(scene, camera, mesh, grade)
    print(f"{PART}: {len(collection.all_objects)} mesh components, both saved variants ready", flush=True)


if __name__ == "__main__":
    main()
