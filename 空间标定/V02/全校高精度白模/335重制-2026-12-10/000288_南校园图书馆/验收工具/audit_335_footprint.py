"""Read the saved first-floor slab in Blender, then draw its V01-coordinate comparison."""

import argparse
import hashlib
import json
import sys
from pathlib import Path


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def extract(folder, target):
    import bpy

    blend = folder / "model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    collection = bpy.data.collections["Campus_Model"]
    slab = next(obj for obj in collection.all_objects if obj.get("component_id") == "L1-SLAB")
    vertices = [slab.matrix_world @ vert.co for vert in slab.data.vertices]
    top = max(v.z for v in vertices)
    slab.data.calc_loop_triangles()
    surfaces = [[list(vertices[i].xy) for i in face.vertices]
                for face in slab.data.loop_triangles if all(abs(vertices[i].z - top) < .002 for i in face.vertices)]
    if not surfaces:
        raise ValueError("没有读到首层楼板上表面")
    with blend.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    write(target, {"component_id": slab.get("component_id"), "geometry_revision": slab.get("geometry_revision"),
                   "model_sha256": sha, "first_floor_display_z_m": top, "top_triangles_xy_m": surfaces})


def draw(folder, extracted, picture, report):
    from PIL import Image, ImageDraw, ImageFont
    from shapely import set_precision
    from shapely.geometry import Polygon, shape
    from shapely.ops import unary_union

    source = json.loads(extracted.read_text("utf-8"))
    campus = json.loads((folder / "campus_input.json").read_text("utf-8"))
    if source["geometry_revision"] != campus["geometry_revision"]:
        raise ValueError("保存网格的几何版本与冻结图不同")
    raw = set_precision(shape(campus["frozen_plan"]), .0001)
    mesh = unary_union([set_precision(Polygon(tri), .0001) for tri in source.pop("top_triangles_xy_m")])
    added, omitted = mesh.difference(raw), raw.difference(mesh)
    intersection, union = raw.intersection(mesh), raw.union(mesh)
    source.update({"metric_crs": "EPSG:32649 / V01 local metres", "frozen_area_m2": raw.area,
                   "saved_first_floor_top_area_m2": mesh.area, "intersection_area_m2": intersection.area,
                   "intersection_over_union": intersection.area / union.area, "slab_beyond_plan_m2": added.area,
                   "plan_excluded_in_slab_m2": omitted.area, "symmetric_difference_m2": added.area + omitted.area,
                   "scope": "L1 slab top only, including the covered passage extension and core voids; does not measure roof eaves or ground surfaces."})
    write(report, source)

    canvas = Image.new("RGB", (1200, 982), "#f7f6f1")
    pen = ImageDraw.Draw(canvas)
    fonts = Path("C:/Windows/Fonts")
    title = ImageFont.truetype(str(fonts / "msyhbd.ttc"), 37)
    label = ImageFont.truetype(str(fonts / "msyh.ttc"), 23)
    small = ImageFont.truetype(str(fonts / "msyh.ttc"), 16)
    pen.text((50, 29), "335 栋冻结轮廓与首层保存楼板", font=title, fill="#1b3333")
    pen.text((51, 88), "EPSG:32649 · V01 米制平面 · 同一坐标直接叠加", font=label, fill="#496365")
    x0, y0, x1, y1 = union.bounds
    scale = min(690 / (y1 - y0), 640 / (x1 - x0))

    def pixels(coords):
        return [(60 + scale * (x - x0), 824 - scale * (y - y0)) for x, y in coords]

    def polygons(geom):
        if geom.geom_type == "Polygon" and not geom.is_empty:
            yield geom
        elif hasattr(geom, "geoms"):
            for component in geom.geoms:
                yield from polygons(component)

    for x in range(int(x0) // 10 * 10 + 10, int(x1) + 1, 10):
        pen.line(pixels([(x, y0), (x, y1)]), fill="#e1e2db")
    for y in range(int(y0) // 10 * 10 + 10, int(y1) + 1, 10):
        pen.line(pixels([(x0, y), (x1, y)]), fill="#e1e2db")
    for geometries, fill in ((intersection, "#cad6d2"), (added, "#f0b16b"), (omitted, "#b9dceb")):
        for area in polygons(geometries):
            pen.polygon(pixels(area.exterior.coords), fill=fill)
            for ring in area.interiors:
                pen.polygon(pixels(ring.coords), fill="#f7f6f1")
    for geometry, color, width in ((raw, "#143e43", 4), (mesh, "#c16626", 1)):
        for area in polygons(geometry):
            for ring in [area.exterior, *area.interiors]:
                pen.line(pixels(ring.coords), fill=color, width=width)
    pen.line([(65, 164), (65, 135)], width=3, fill="#143e43")
    pen.polygon([(65, 127), (60, 139), (70, 139)], fill="#143e43")
    pen.text((75, 131), "格网北", font=small, fill="#143e43")
    pen.line([(64, 862), (64 + 10 * scale, 862)], width=4, fill="#143e43")
    pen.text((64, 874), "10 m", font=small, fill="#143e43")
    tx, top = 671, 225
    for title, color in (("冻结 R001 边界", "#143e43"), ("保存首层楼板线", "#c16626"),
                         ("冻结与楼板重叠", "#cad6d2"), ("楼板延伸部分", "#f0b16b"), ("冻结面内的楼板开口", "#b9dceb")):
        pen.rounded_rectangle((tx, top, tx + 35, top + 18), radius=3, fill=color)
        pen.text((tx + 48, top - 8), title, font=label, fill="#183333")
        top += 46
    for offset, line in enumerate((f"冻结面积  {raw.area:,.2f} m²", f"保存上表面  {mesh.area:,.2f} m²",
                                   f"重叠比例（IoU）  {source['intersection_over_union']:.4f}",
                                   "西廊首层楼板延伸到冻结凹口，", "首层梯井用楼板实洞留下。",
                                   "屋檐与门前台阶另看立面、剖面。")):
        pen.text((tx, 535 + offset * 35), line, font=label, fill="#244245")
    pen.text((51, 926), "模型来源为 L1-SLAB 保存网格上表面的三角面。剖面开口不计入楼板面积。", font=small, fill="#496365")
    picture.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(picture)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("triangles", type=Path)
    if "--" in sys.argv:
        args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
        extract(args.building, args.triangles)
    else:
        parser.add_argument("picture", type=Path)
        parser.add_argument("report", type=Path)
        args = parser.parse_args()
        draw(args.building, args.triangles, args.picture, args.report)
