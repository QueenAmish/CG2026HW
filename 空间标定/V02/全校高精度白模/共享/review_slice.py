"""Reconnect an approved white-model slice to frozen display terrain and review the saved meshes."""

import argparse
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
SEAM_LIMIT_M = .03


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def load_scene(config, folder):
    import bpy

    sys.path.insert(0, str(HERE))
    from check_link import test

    buildings = [folder / row["directory"] for row in config["buildings"]]
    checks = test(buildings)
    site_meshes = []
    for building, part in zip(buildings, checks["parts"], strict=True):
        keys = set(read(building / "model.json")["site_surface_component_ids"])
        root = bpy.data.collections[part["part_id"]]
        objects = [obj for obj in root.all_objects if obj.type == "MESH" and obj.get("component_id") in keys]
        if not keys or keys != {obj["component_id"] for obj in objects}:
            raise ValueError(f"保存版场地替换网格缺失 {building}")
        site_meshes.append(objects)
    return checks, site_meshes


def export_sites(config, folder, output):
    checks, meshes = load_scene(config, folder)
    sites = []
    for part, objects in zip(checks["parts"], meshes, strict=True):
        vertices, faces = [], []
        for obj in objects:
            offset = len(vertices)
            vertices.extend(list(obj.matrix_world @ v.co) for v in obj.data.vertices)
            obj.data.calc_loop_triangles()
            faces.extend([offset + index for index in tri.vertices] for tri in obj.data.loop_triangles)
        sites.append({"part_id": part["part_id"], "vertices": vertices, "faces": faces})
    write(output, sites)


def slice_terrain(config, sites, folder):
    import numpy as np
    from shapely.geometry import Point, Polygon, box, shape
    from shapely.ops import unary_union

    sys.path.insert(0, str(V02 / "M2-B3-B1"))
    from terrain_surface import HeightField, mesh_on_ground, parts

    campus = V02 / "M2-全校园体量"
    with gzip.open(campus / "校园场景数据.json.gz", "rt", encoding="utf-8") as stream:
        model = json.load(stream)
    projected = []
    for site in sites:
        xy = np.asarray(site["vertices"])[:, :2]
        triangles = [Polygon(xy[face]) for face in site["faces"]]
        # Small faces can close thin TIN wedges at pavement intersections.
        domain = unary_union([tri for tri in triangles if tri.area > 0.0])
        if domain.is_empty or not domain.is_valid:
            raise ValueError(f"场地 XY 投影无有效面 {site['part_id']}")
        projected.append(domain)
    combined = unary_union(projected)
    overlap = max(0.0, sum(g.area for g in projected) - combined.area)
    if overlap > .01:
        raise ValueError(f"场地替换投影发生重复覆盖 {overlap:.5f} m²")
    context = combined.buffer(15).envelope
    x0, y0, x1, y1 = context.bounds
    native = model["terrain_mesh"]
    nodes, faces = np.asarray(native["vertices"]), np.asarray(native["faces"])
    xy = nodes[faces, :2]
    extent = ((xy[:, :, 0].max(axis=1) >= x0) & (xy[:, :, 0].min(axis=1) <= x1) &
              (xy[:, :, 1].max(axis=1) >= y0) & (xy[:, :, 1].min(axis=1) <= y1))
    kept = faces[extent]
    ids = np.unique(kept)
    field = HeightField(nodes[ids], [], np.searchsorted(ids, kept), {})
    terrain = mesh_on_ground(field, [context.difference(combined)])
    shades = np.asarray(native["face_material"])[extent]
    terrain_xy = np.asarray(terrain["vertices"])[:, :2]
    materials = [int(shades[min(field.tree.query(Point(terrain_xy[tri].mean(axis=0)), predicate="intersects"))])
                 for tri in terrain["faces"]]
    seams = []
    for site, domain in zip(sites, projected, strict=True):
        boundary = domain.boundary
        points = [xyz for xyz in site["vertices"] if boundary.distance(Point(xyz[:2])) <= .0005]
        if len(points) < 4:
            raise ValueError(f"场地边缘测点不足 {site['part_id']}")
        maximum = max(abs(z - field.z_mapping((x, y))[0]) for x, y, z in points)
        if maximum > SEAM_LIMIT_M:
            raise ValueError(f"{site['part_id']} 场地边线高差 {maximum:.4f} m")
        seams.append({"part_id": site["part_id"], "samples": len(points), "largest_delta_m": maximum,
                      "area_m2": domain.area})

    visible_roads = box(x0 + .2, y0 + .2, x1 - .2, y1 - .2)
    roads = []
    for record in read(campus / "校内空间数据.json")["roads"]:
        if record["osm_id"] not in config["road_ids"]:
            continue
        clipped = shape(record["geometry_local"]).intersection(visible_roads)
        spans = [field.line(line, max_step=.80) for line in parts(clipped, "LineString") if line.length > .3]
        if spans:
            roads.append({"osm_id": record["osm_id"], "name": record.get("name"), "spans": spans})
    if not roads:
        raise ValueError("联合场景未找到范围内的校道")

    plans = []
    for row in config["buildings"]:
        building = folder / row["directory"]
        inputs, assembly = read(building / "campus_input.json"), read(building / "model.json")
        source, design = shape(inputs["frozen_plan"]), shape(assembly["design_ground_outline"])
        if design.is_empty or not design.is_valid:
            raise ValueError(f"白模设计脚线无效 {building}")
        plans.append({"label": row["label"], "part_id": inputs["part_id"], "geometry_revision": inputs["geometry_revision"],
                      "reference_area_m2": source.area, "model_design_area_m2": design.area,
                      "symmetric_difference_m2": source.symmetric_difference(design).area,
                      "approach": assembly["entry_approach"], "saved_outline": assembly["design_ground_outline"]})
    shapes = [shape(row["saved_outline"]) for row in plans]
    for i, a in enumerate(shapes):
        if any(a.intersection(b).area > .01 for b in shapes[i+1:]):
            raise ValueError("白模设计脚线互相交叠")
    return {"vertices": terrain["vertices"], "faces": terrain["faces"], "materials": materials,
            "bounds": list(context.bounds), "seams": seams, "site_overlap_m2": overlap, "plans": plans,
            "roads": roads, "coordinates": model["coordinates"]}


def add_terrain(scene, payload):
    import bpy

    context = bpy.data.collections.new("冻结参考地形与校路")
    scene.collection.children.link(context)
    mesh = bpy.data.meshes.new("扣除白模场地替换面的冻结地形")
    mesh.from_pydata(payload["vertices"], [], payload["faces"])
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    context.objects.link(obj)
    obj["source"] = "M2-全校园体量/校园场景数据.json.gz"
    for n, shade in enumerate((.54, .60, .63, .65, .66, .59, .58)):
        material = bpy.data.materials.new("地表灰阶 " + str(n))
        material.diffuse_color = (shade, shade, shade, 1)
        mesh.materials.append(material)
    for polygon, index in zip(mesh.polygons, payload["materials"], strict=True):
        polygon.material_index = index
    return obj


def road_checks(ground, records):
    from mathutils import Vector

    output = []
    for road in records:
        deviations, steps = [], []
        for span in road["spans"]:
            hits = []
            for x, y, z in span:
                hit = ground.ray_cast(Vector((x, y, 80)), Vector((0, 0, -1)), 100)[0]
                if hit is None:
                    raise ValueError(f"道路抽样点下无地面 {road['osm_id']} {(x,y)}")
                deviations.append(abs(hit.z-z))
                hits.append(hit.z)
            steps.extend(abs(b-a) for a, b in zip(hits, hits[1:]))
        output.append({"osm_id": road["osm_id"], "name": road["name"], "samples": len(deviations),
                       "largest_delta_from_frozen_m": max(deviations), "largest_sample_step_m": max(steps, default=0)})
    return output


def set_cameras(scene, payload):
    import bpy
    from mathutils import Vector

    x0, y0, x1, y1 = payload["bounds"]
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    z0 = min(v[2] for v in payload["vertices"])
    z1 = max((obj.matrix_world @ Vector(v)).z for obj in meshes for v in obj.bound_box)
    center = Vector(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    corners = [Vector((x,y,z)) - center for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    views = (("俯视", (0,0,1)), ("南向斜视", (.4,-1,.62)), ("北向斜视", (-.34,1,.62)))
    camera_names = []
    for name, direction in views:
        angle = Vector(direction).to_track_quat("Z", "Y")
        obj = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction).normalized() * 250.0
        obj.rotation_euler = angle.to_euler()
        obj.data.type = "ORTHO"
        frame = [angle.inverted() @ p for p in corners]
        obj.data.ortho_scale = 1.065 * max(2*max(abs(v.x) for v in frame), 3.2*max(abs(v.y) for v in frame))
        camera_names.append(name)
    scene.camera = bpy.data.objects[camera_names[1]]
    return camera_names


def render(config, folder, source):
    import bpy
    from check_model import make_tree

    payload = read(source)
    links, sites = load_scene(config, folder)
    scene = bpy.context.scene
    title = config["title"]
    scene.name = title + " · 白模同坐标合看"
    scene["coordinates_json"] = json.dumps(payload["coordinates"], ensure_ascii=False)
    context = add_terrain(scene, payload)
    bpy.context.view_layer.update()
    ground = make_tree([context, *[obj for group in sites for obj in group]], bpy.context.evaluated_depsgraph_get())
    roads = road_checks(ground, payload["roads"])
    names = set_cameras(scene, payload)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1600, 1000, 100
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    shade = scene.display.shading
    shade.light, shade.color_type, shade.studio_light = "STUDIO", "MATERIAL", "paint.sl"
    shade.show_shadows, shade.show_cavity, shade.cavity_type = True, True, "BOTH"
    shade.background_type = "WORLD"
    scene.world = bpy.data.worlds.new("灰白参考背景")
    scene.world.color = (.82,.82,.82)
    bpy.context.preferences.filepaths.save_version = 0
    path = folder / (title + "同坐标合看.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    for name in names:
        scene = bpy.context.scene
        scene.camera = bpy.data.objects[name]
        scene.render.filepath = str(folder / f"{title}{name}.png")
        bpy.ops.render.render(write_still=True)
    write(folder / (title+"同坐标复核.json"), links | {"scope": "工程显示网格与冻结地面的衔接",
          "site_edges": payload["seams"], "site_overlap_m2": payload["site_overlap_m2"], "roads": roads,
          "plan_comparison": payload["plans"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configuration", type=Path)
    parser.add_argument("group")
    parser.add_argument("--blender", default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args = parser.parse_args()
    project = args.configuration.resolve()
    config = read(project)[args.group]
    command = [args.blender, "--background", "--factory-startup", "--disable-autoexec", "--threads", "4",
               "--python-exit-code", "1", "--python", str(Path(__file__).resolve()), "--"]
    with tempfile.TemporaryDirectory(prefix="sysu-slice-review-") as tmp:
        sites, terrain = Path(tmp) / "sites.json", Path(tmp) / "terrain.json"
        subprocess.run([*command, "sites", str(project), args.group, str(sites)], check=True)
        write(terrain, slice_terrain(config, read(sites), project.parent))
        subprocess.run([*command, "render", str(project), args.group, str(terrain)], check=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        stage, project_path, group, data_path = sys.argv[sys.argv.index("--")+1:]
        project = Path(project_path)
        sys.path.insert(0, str(HERE))
        {"sites": export_sites, "render": render}[stage](read(project)[group], project.parent, Path(data_path))
    else:
        main()
