"""Join the saved dormitory models on their actual site surfaces and check the shared roads."""

import argparse
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parent
V02 = PROGRAM.parent
BUILDINGS = ("000065_东区173", "000066_东区180")
ROAD_IDS = {"way/301016542", "way/301016439", "way/301016458", "way/301016478"}
SEAM_LIMIT_M = .03


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def load_saved():
    import bpy

    sys.path.insert(0, str(PROGRAM / "共享"))
    from check_link import test

    directories = [HERE / name for name in BUILDINGS]
    locked = test(directories)
    roots = [bpy.data.collections[row["part_id"]] for row in locked["parts"]]
    selections = []
    for root, folder in zip(roots, directories, strict=True):
        required = set(read(folder / "model.json")["site_surface_component_ids"])
        site_objects = [obj for obj in root.all_objects if obj.get("component_id") in required]
        if not required or {obj["component_id"] for obj in site_objects} != required:
            raise ValueError(f"保存网格找不到场地替换面 {folder}")
        selections.append(site_objects)
    return locked, roots, selections


def export_sites(path):
    _, roots, selections = load_saved()
    sites = []
    for root, objects in zip(roots, selections, strict=True):
        vertices, triangles = [], []
        for obj in objects:
            obj.data.calc_loop_triangles()
            offset = len(vertices)
            vertices.extend(list(obj.matrix_world @ vert.co) for vert in obj.data.vertices)
            triangles.extend([offset + index for index in tri.vertices] for tri in obj.data.loop_triangles)
        sites.append({"part_id": root.name, "vertices": vertices, "triangles": triangles})
    write(path, sites)


def prepare(sites):
    import numpy as np
    from shapely.geometry import Point, Polygon, box, shape
    from shapely.ops import unary_union

    sys.path.insert(0, str(V02 / "M2-B3-B1"))
    from terrain_surface import HeightField, mesh_on_ground, parts

    campus = V02 / "M2-全校园体量"
    with gzip.open(campus / "校园场景数据.json.gz", "rt", encoding="utf-8") as stream:
        recorded = json.load(stream)
    outlines = read(campus / "校内空间数据.json")
    polygons = []
    for site in sites:
        xy = np.asarray(site["vertices"])[:, :2]
        pieces = [Polygon(xy[face]) for face in site["triangles"]]
        merged = unary_union([piece for piece in pieces if piece.area > 1e-8])
        if merged.is_empty or not merged.is_valid:
            raise ValueError(f"场地投影无可用面 {site['part_id']}")
        polygons.append(merged)
    overlap_area = polygons[0].intersection(polygons[1]).area
    if overlap_area > .01:
        raise ValueError(f"两栋显示场地重复覆盖 {overlap_area:.2f} 平方米")

    union = unary_union(polygons)
    context = union.buffer(14).envelope
    x0, y0, x1, y1 = context.bounds
    frozen = recorded["terrain_mesh"]
    nodes = np.asarray(frozen["vertices"])
    faces = np.asarray(frozen["faces"])
    coords = nodes[faces, :2]
    extent = (coords[:, :, 0].max(axis=1) >= x0) & (coords[:, :, 0].min(axis=1) <= x1)
    extent &= (coords[:, :, 1].max(axis=1) >= y0) & (coords[:, :, 1].min(axis=1) <= y1)
    kept = faces[extent]
    ids = np.unique(kept)
    field = HeightField(nodes[ids], [], np.searchsorted(ids, kept), {})
    terrain = mesh_on_ground(field, [context.difference(union)])
    shade = np.asarray(frozen["face_material"])[extent]
    surface = np.asarray(terrain["vertices"])
    face_shades = []
    for cell in terrain["faces"]:
        xy = surface[cell, :2].mean(axis=0)
        match = field.tree.query(Point(xy), predicate="intersects")
        face_shades.append(int(shade[int(min(match))]))

    seams = []
    for mesh, polygon in zip(sites, polygons, strict=True):
        boundary = polygon.boundary
        samples = [row for row in mesh["vertices"] if boundary.distance(Point(row[:2])) <= .0005]
        if len(samples) < 4:
            raise ValueError(f"场地边界测点不足 {mesh['part_id']}")
        maximum = max(abs(z - field.z_mapping((x, y))[0]) for x, y, z in samples)
        if maximum > SEAM_LIMIT_M:
            raise ValueError(f"{mesh['part_id']} 场地边界高差 {maximum:.3f} m")
        seams.append({"part_id": mesh["part_id"], "samples": len(samples), "maximum_difference_m": maximum,
                      "replacement_area_m2": polygon.area})

    road_groups = []
    for row in outlines["roads"]:
        if row["osm_id"] not in ROAD_IDS:
            continue
        geometry = shape(row["geometry_local"]).intersection(box(x0 + .15, y0 + .15, x1 - .15, y1 - .15))
        segments = [field.line(line, max_step=.80) for line in parts(geometry, "LineString") if line.length > .3]
        if segments:
            road_groups.append({"osm_id": row["osm_id"], "name": row.get("name"), "paths": segments})
    if "way/301016458" not in {row["osm_id"] for row in road_groups}:
        raise ValueError("楼间道路缺少检查范围")
    return {"vertices": terrain["vertices"], "faces": terrain["faces"], "face_shades": face_shades,
            "roads": road_groups, "bounds": list(context.bounds), "seams": seams,
            "site_overlap_m2": overlap_area, "coordinates": recorded["coordinates"]}


def plot_plans(payload):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.lines import Line2D
    from shapely.geometry import Point, shape

    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    color_ink = "#253338"
    fig, axes = plt.subplots(figsize=(12.0, 7.8), facecolor="#f5f4ee")
    fig.subplots_adjust(left=.095, right=.965, bottom=.13, top=.825)
    axes.set_facecolor("#f8f7f2")
    axes.set_axisbelow(True)
    axes.grid(color="#e1e0d8", linewidth=.55)
    axes.set_aspect("equal")
    x0, y0, x1, y1 = payload["bounds"]
    axes.set(xlim=(x0, x1), ylim=(y0, y1), xlabel="V01 东向 X（米）", ylabel="V01 北向 Y（米）")
    for group in payload["roads"]:
        for segment in group["paths"]:
            xs, ys, _ = zip(*segment, strict=True)
            axes.plot(xs, ys, color="#9a9b92", linewidth=1.25, zorder=2)
    stats, outlines = [], []
    for index, folder_name in enumerate(BUILDINGS):
        folder = HERE / folder_name
        source = read(folder / "campus_input.json")
        model = read(folder / "model.json")
        original = shape(source["frozen_plan"])
        design = shape(model["design_ground_outline"])
        if design.geom_type != "Polygon" or not design.is_valid:
            raise ValueError(f"设计脚线几何异常 {folder_name}")
        outlines.append((original, design))
        color = ("#245969", "#9a5535")[index]
        x, y = design.exterior.xy
        axes.fill(x, y, facecolor=color, alpha=.13, zorder=3)
        axes.plot(x, y, color=color, linewidth=1.9, zorder=4)
        axes.plot(*original.exterior.xy, color="#595f5b", linewidth=1.15, linestyle="--", zorder=5)
        center = original.centroid
        axes.text(center.x, center.y, ("173 栋 · 四人间", "180 栋 · 五人间")[index],
                  color=color, fontsize=13, ha="center", va="center", weight="bold", zorder=7)
        approach = model["entry_approach"]
        foot = Point(*approach["outer_foot_xyz_m"][:2])
        road = Point(*approach["road_center_xy_m"])
        axes.scatter([foot.x], [foot.y], facecolor=color, edgecolor="white", linewidth=.85, s=48, zorder=8)
        axes.plot([foot.x, road.x], [foot.y, road.y], color=color, linestyle=":", linewidth=1.1, zorder=6)
        stats.append({"part_id": source["part_id"], "geometry_revision": source["geometry_revision"],
                      "reference_area_m2": original.area, "model_design_area_m2": design.area,
                      "added_area_m2": design.difference(original).area,
                      "removed_area_m2": original.difference(design).area,
                      "entry_road": approach["road_id"], "approach_distance_to_road_xy_m": foot.distance(road)})
    axes.annotate("格网北", (x1 - 8, y1 - 8), (x1 - 8, y1 - 18), ha="center", color=color_ink,
                  arrowprops={"arrowstyle": "-|>", "color": color_ink, "lw": 1.05})
    axes.plot((x1 - 30, x1 - 10), (y0 + 6, y0 + 6), color=color_ink, linewidth=1.4)
    axes.text(x1 - 20, y0 + 7.3, "20 米", color=color_ink, ha="center", fontsize=9)
    legend = [
        Line2D([], [], linestyle="--", color="#595f5b", label="冻结 R001"),
        Line2D([], [], color="#245969", label="173 设计脚线"),
        Line2D([], [], color="#9a5535", label="180 设计脚线"),
        Line2D([], [], color="#9a9b92", label="道路中心线"),
        Line2D([], [], linestyle=":", marker="o", color="#566d6a", label="入口场地外端至邻路"),
    ]
    axes.legend(handles=legend, loc="upper center", bbox_to_anchor=(.5, -.083), ncol=5, frameon=False)
    fig.text(.095, .925, "东区宿舍 · 白模脚线与冻结来源", fontsize=24, color=color_ink, weight="bold")
    fig.text(.095, .880, "173 栋北凸体参考 2020 规划总平。180 栋附属体和两处入口均为显示方案。",
             fontsize=11.5, color="#535f60")
    fig.savefig(HERE / "白模脚线与冻线对照.png", dpi=170)
    plt.close(fig)
    return {"parts": stats, "frozen_plan_separation_m": outlines[0][0].distance(outlines[1][0]),
            "model_design_separation_m": outlines[0][1].distance(outlines[1][1]),
            "design_outline_overlap_m2": outlines[0][1].intersection(outlines[1][1]).area}


def render(payload_path):
    import bpy
    from mathutils import Vector

    locked, roots, selections = load_saved()
    from check_model import make_tree

    payload = read(payload_path)
    scene = bpy.context.scene
    scene.name = "东区 173、180 栋 · 同坐标复核"
    scene["coordinates_json"] = json.dumps(payload["coordinates"], ensure_ascii=False)
    mesh = bpy.data.meshes.new("冻结连续地面裁片")
    mesh.from_pydata(payload["vertices"], [], payload["faces"])
    mesh.update()
    layer = bpy.data.collections.new("冻结地形与道路显示")
    scene.collection.children.link(layer)
    context = bpy.data.objects.new(mesh.name, mesh)
    layer.objects.link(context)
    context["source"] = "M2 全校园体量 / 冻结地面，扣除保存场地投影"
    for i in range(7):
        shade = (.53, .60, .63, .65, .66, .59, .58)[i]
        material = bpy.data.materials.new("道路与地表 " + str(i))
        material.diffuse_color = (shade, shade, shade, 1)
        mesh.materials.append(material)
    for face, shade in zip(mesh.polygons, payload["face_shades"], strict=True):
        face.material_index = shade
    bpy.context.view_layer.update()
    surface = make_tree([context, *[obj for items in selections for obj in items]],
                        bpy.context.evaluated_depsgraph_get())
    roads = []
    for group in payload["roads"]:
        measured = []
        change = []
        for path in group["paths"]:
            prior = None
            for x, y, z in path:
                hit = surface.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)), 100)[0]
                if hit is None:
                    raise ValueError(f"联合场地路面无支承 {group['osm_id']} {(x, y)}")
                measured.append(abs(hit.z - z))
                if prior is not None:
                    change.append(abs(hit.z - prior))
                prior = hit.z
        roads.append({k: group[k] for k in ("osm_id", "name")} |
                     {"checkpoints": len(measured), "maximum_difference_from_frozen_display_m": max(measured),
                      "maximum_sample_elevation_step_m": max(change, default=0)})

    images = (("同坐标俯视", (0, 0, 1)), ("同坐标南侧斜视", (.31, -.91, .58)),
              ("同坐标北侧斜视", (-.27, .85, .60)))
    x0, y0, x1, y1 = payload["bounds"]
    z0, z1 = min(v[2] for v in payload["vertices"]), max(v[2] for v in payload["vertices"])
    for root in roots:
        for obj in root.all_objects:
            if obj.type == "MESH":
                z1 = max(z1, *(float((obj.matrix_world @ Vector(v)).z) for v in obj.bound_box))
    center = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    framing = [Vector((x, y, z)) - center for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    cameras = []
    for name, direction in images:
        orientation = Vector(direction).to_track_quat("Z", "Y")
        camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(camera)
        camera.location = center + Vector(direction).normalized() * 250
        camera.rotation_euler = orientation.to_euler()
        camera.data.type = "ORTHO"
        projected = [orientation.inverted() @ corner for corner in framing]
        camera.data.ortho_scale = 1.07 * max(2 * max(abs(v.x) for v in projected),
                                             3.2 * max(abs(v.y) for v in projected))
        cameras.append(camera)

    lane = next(row for row in payload["roads"] if row["osm_id"] == "way/301016458")["paths"][0]
    eastward = Vector((lane[-1][0] - lane[0][0], lane[-1][1] - lane[0][1], 0)).normalized()
    if eastward.x < 0:
        eastward.negate()
    addresses = [read(HERE / building / "model.json")["entry_approach"]["road_center_xy_m"]
                 for building in BUILDINGS]
    approach_center = sum((Vector((*xy, 0)) for xy in addresses), Vector((0, 0, 0))) / len(addresses)
    street_camera = bpy.data.objects.new("楼间入口与道路", bpy.data.cameras.new("楼间入口与道路"))
    scene.collection.objects.link(street_camera)
    street_camera.data.lens = 23
    position = approach_center - 23 * eastward
    ground = surface.ray_cast(Vector((position.x, position.y, 60)), Vector((0, 0, -1)), 100)[0]
    if ground is None:
        raise ValueError("栋间道路相机脚点超出有效地面")
    street_camera.location = ground + Vector((0, 0, 1.70))
    street_camera.rotation_euler = (approach_center + Vector((0, 0, ground.z + 3.7)) -
                                    street_camera.location).to_track_quat("-Z", "Y").to_euler()
    cameras.append(street_camera)
    scene.camera = cameras[1]
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.resolution_percentage = 100
    display = scene.display.shading
    display.light, display.color_type = "STUDIO", "MATERIAL"
    display.studio_light = "paint.sl"
    display.show_shadows, display.show_cavity = True, True
    display.cavity_type = "BOTH"
    display.background_type = "WORLD"
    scene.world = bpy.data.worlds.new("灰白参考背景")
    scene.world.color = (.82, .82, .82)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    bpy.context.preferences.filepaths.save_version = 0
    output = HERE / "东区宿舍同坐标合看.blend"
    camera_names = [camera.name for camera in cameras]
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(output), load_ui=False)
    scene = bpy.context.scene
    for name in camera_names:
        scene.camera = bpy.data.objects[name]
        scene.render.filepath = str(HERE / (name + ".png"))
        bpy.ops.render.render(write_still=True)
    write(HERE / "同坐标接地复核.json", locked | {"site_edge_runs": payload["seams"],
          "overlapping_site_area_m2": payload["site_overlap_m2"], "roads": roads, "plan_comparison": payload["plan_comparison"],
          "scope": "已保存白模接边、冻结显示路面抽样与坐标复现"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args = parser.parse_args()
    command = [args.blender, "--background", "--factory-startup", "--disable-autoexec", "--threads", "4",
               "--python-exit-code", "1", "--python", str(Path(__file__).resolve()), "--"]
    with tempfile.TemporaryDirectory(prefix="sysu-east-dorm-review-") as directory:
        sites = Path(directory) / "sites.json"
        payload = Path(directory) / "terrain.json"
        subprocess.run([*command, "sites", str(sites)], check=True)
        comparison = prepare(read(sites))
        comparison["plan_comparison"] = plot_plans(comparison)
        write(payload, comparison)
        subprocess.run([*command, "render", str(payload)], check=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        stage, path = sys.argv[sys.argv.index("--") + 1:]
        {"sites": export_sites, "render": render}[stage](Path(path))
    else:
        main()
