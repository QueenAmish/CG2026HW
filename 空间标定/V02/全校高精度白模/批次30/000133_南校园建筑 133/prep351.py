"""Clip the supplied V01 terrain and triangulate the 351 design in plan."""

import gzip
import json
from math import floor, hypot

import numpy as np
from shapely import constrained_delaunay_triangles, intersection, union_all
from shapely.geometry import GeometryCollection, MultiPolygon, Point, Polygon, box, mapping
from shapely.geometry.polygon import orient
from shapely.ops import transform

import basis351 as b


AREA = Polygon(b.OUTLINE)
B1 = Polygon(b.BASEMENT)
PATCHES = {
    "shop": Polygon([(55, -1.20), (59.8, -1.30), (68.22851, -.75),
                     (68.10759, 7.12), (60, 7.72), (55, 7.46)]),
    "dorm": Polygon([(17.42, b.SOUTH_FACE), (17.47, -4.15), (18.20, -7.0732),
                     (24.60, -7.2011), (25.01, -3.68), (25.01, b.SOUTH_FACE)]),
    "post_approach": Polygon([(-8.48346, 39.65), (0, 36.34), (0, 47.42),
                              (-11.6272, 45.58)]),
}
CORE = AREA.buffer(-b.WALL_CORE_INSET, join_style="mitre")
POST_WALL_RECESS = B1.intersection(box(0, b.POST_APRON_WALL_Y[0], b.WALL_CORE_INSET, b.POST_APRON_WALL_Y[1]))
FOUNDATION_MASK = CORE.union(POST_WALL_RECESS)
PADS = union_all(list(PATCHES.values()))
RIM = AREA.buffer(.59, join_style="mitre").difference(FOUNDATION_MASK.union(PADS))
TERRAIN_MASK = union_all([FOUNDATION_MASK, PADS, RIM])
SUNK_MASK = union_all([Polygon(b.rect(bounds)) for bounds in b.SUNKS])


def dump(name, data):
    path = b.HERE / name
    temporary = path.with_suffix(path.suffix + ".r03.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    temporary.replace(path)


def polygons(g):
    if isinstance(g, Polygon):
        if g.area > 1e-10:
            yield g
    elif isinstance(g, (MultiPolygon, GeometryCollection)):
        for piece in g.geoms:
            yield from polygons(piece)


def triangles(g):
    for polygon in polygons(g):
        result = constrained_delaunay_triangles(polygon)
        for piece in result.geoms:
            if piece.area > 1e-10:
                yield list(orient(piece, sign=1).exterior.coords)[:3]


class Terrain:
    """Use actual frozen triangle planes for each sampled XY."""

    def __init__(self):
        with gzip.open(b.HERE / "terrain_input.json.gz", "rt", encoding="utf-8") as f:
            terrain = json.load(f)
        points = [(*b.local(x, y), z) for x, y, z in terrain["vertices"]]
        self.tiles = []
        for face in terrain["faces"]:
            coords = [points[i] for i in face]
            polygon = Polygon([v[:2] for v in coords])
            if polygon.area < 1e-9:
                continue
            plane = np.linalg.solve([[x, y, 1] for x, y, _ in coords], [z for _, _, z in coords]).tolist()
            self.tiles.append((polygon, plane))
        from shapely import STRtree

        self.index = STRtree([tile[0] for tile in self.tiles])

    def height(self, x, y):
        point = Point(x, y)
        for i in self.index.query(point.buffer(1e-6)):
            p, (a, c, d) = self.tiles[i]
            if p.covers(point) or p.distance(point) < 1e-7:
                return a*x + c*y + d
        raise ValueError(f"Outside frozen terrain {(x, y)}")

    def adjacent(self, g, exclude=False, offset=0.0):
        output = []
        for polygon, (a, c, d) in self.tiles:
            tile = polygon.difference(g) if exclude else polygon.intersection(g)
            output.extend([[(x, y, a*x + c*y + d + offset) for x, y in triangle]
                           for triangle in triangles(tile)])
        return output


def engineered(polygon, height, pitch=.34):
    x0, y0, x1, y1 = polygon.bounds
    result = []
    for i in range(floor(x0/pitch), floor(x1/pitch) + 1):
        for j in range(floor(y0/pitch), floor(y1/pitch) + 1):
            cut = intersection(polygon, box(i*pitch, j*pitch, (i+1)*pitch, (j+1)*pitch))
            result.extend([[(x, y, height(x, y)) for x, y in triangle] for triangle in triangles(cut)])
    return result


def clamp(x):
    return min(1.0, max(x, 0.0))


def slab_triangles():
    main = Polygon(b.rect(b.MAIN_HOLE))
    west = Polygon(b.rect(b.WEST_HOLE))
    return {
        "B1": list(triangles(B1)),
        "L1": list(triangles(AREA.difference(main))),
        "upper": list(triangles(AREA.difference(main.union(west)))),
        "roof": list(triangles(AREA.difference(SUNK_MASK.union(main)))),
    }


def world_geometry(local_geometry):
    return mapping(transform(lambda x, y: b.world(x, y), local_geometry))


def grade_summary(terrain, ground):
    """Integrate elevation differences as an engineering estimate from TIN areas."""
    table = {}
    for name, data in ground.items():
        if name == "rim":
            continue
        fill = cut = error = 0.
        for tri in data:
            d = [z-terrain.height(x,y) for x,y,z in tri]
            area = Polygon([point[:2] for point in tri]).area
            fill += sum(max(v,0.) for v in d)*area/3
            cut += sum(max(-v,0.) for v in d)*area/3
            error = max(error,max(map(abs,d)))
        table[name] = {"fill_m3_approx":round(fill,4), "cut_m3_approx":round(cut,4),
                       "maximum_abs_grade_change_m":round(error,4)}

    under_b1 = B1
    invert = b.LEVELS["B1"]-.235
    volume = 0.
    difference = 0.
    for tri in terrain.adjacent(under_b1):
        area = Polygon([point[:2] for point in tri]).area
        thickness = [max(0.,z-invert) for _,_,z in tri]
        volume += area * sum(thickness)/3
        difference = max(difference,*thickness)
    table["building_and_post_structural_excavation"] = {"area_m2":round(under_b1.area,4),
        "cut_to_under_slab_m3_approx":round(volume,4),"maximum_depth_m":round(difference,4),"reference_invert_z_m":invert}
    return table


def make():
    terrain = Terrain()
    top = b.LEVELS["B1"]

    def shop_grade(x, y):
        pavement_edge = 68.22851 - (y + .75) * (68.22851 - 68.10759) / (7.12 + .75)
        weight = clamp((pavement_edge - x) / 8.6) * clamp((y + .85) / 1.55) * clamp((7.25 - y) / 1.31)
        base = terrain.height(x, y)
        return base + (14.64 - base) * weight

    def dorm_grade(x, y):
        base = terrain.height(x, y)
        pavement_edge = -7.0732 - (x - 18.2) * (7.2011 - 7.0732) / (24.60 - 18.20)
        u = clamp((y - pavement_edge) / (b.SOUTH_FACE - pavement_edge))
        weight = clamp((x - 17.90) / 1.70) * clamp((24.91 - x) / 1.65)
        return base + (b.LEVELS["L1"] - base) * u * weight

    def post_grade(x, y):
        base = terrain.height(x, y)
        pavement_edge = -8.48346 - (y - 39.65) * (11.6272 - 8.48346) / (45.58 - 39.65)
        u = clamp((x - pavement_edge) / -pavement_edge)
        low_y, high_y = 39.65-3.31*u, 45.58+1.84*u
        lateral = min(clamp((y-low_y)/.88),clamp((high_y-y)/1.18))
        # The final 0.68 m is the level part of the door landing. Preserve the
        # original lateral edge blend and the elevation at the roadside seam.
        landing = clamp((x - pavement_edge) / (-.68 - pavement_edge))
        return base + (top - base) * landing * lateral

    ground = {
        "rim": terrain.adjacent(RIM, offset=.008),
        "shop": engineered(PATCHES["shop"], shop_grade),
        "dorm": engineered(PATCHES["dorm"], dorm_grade),
        "post_approach": engineered(PATCHES["post_approach"], post_grade),
    }
    dump("mesh_preparation.json", {
        "context": terrain.adjacent(TERRAIN_MASK, exclude=True),
        "ground": ground,
        "slabs": slab_triangles(),
    })
    zone_rows = [("building_wall_core_cut", FOUNDATION_MASK, "Remove existing ground within the wall core and the 0.13 m threshold recess of the postal west facade; the terrace pavement reaches the actual slab edge at x=0."),
                 ("rim", RIM, "Replace the narrow V01 wall-foot perimeter with its same-height apron mesh.")]
    zone_rows.extend((key, g, "Replace this local entrance pavement with the corresponding saved support mesh.")
                     for key, g in PATCHES.items())
    features = [dict(type="Feature", geometry=world_geometry(g), properties=dict(
        id=key, part_id=b.CAMPUS["part_id"], frame="EPSG:32649 offsets from V01", usage=note, area_m2=round(g.area, 4)))
                for key, g, note in zone_rows]
    features.extend(dict(type="Feature", geometry={"type": "Point", "coordinates": b.world(*xy, terrain.height(*xy))},
                         properties={"id": key, "frame": "V01 offsets, EGM2008 display", "relation": "roadside tie-in"})
                    for key, xy in (("post_to_Songyuan", b.POST_ROAD), ("dorm_to_Songyuan", b.DORM_ROAD),
                                    ("shop_to_Yuandong", b.SHOP_ROAD)))
    dump("site_handoff.geojson", {"type": "FeatureCollection", "features": features})
    dump("site_grade.json", {"part_id":b.CAMPUS["part_id"],"field":"V01 EGM2008 display",
                             "source":"terrain_input.json.gz", "design_scope":grade_summary(terrain,ground),
                             "postal_threshold_recess": {
        "local_x_range_m": [0.0, b.WALL_CORE_INSET], "local_y_range_m": b.POST_APRON_WALL_Y,
        "actual_wall_y_range_m": [POST_WALL_RECESS.bounds[1], POST_WALL_RECESS.bounds[3]],
        "prepared_grade_approx_area_m2": round(POST_WALL_RECESS.area, 5),
        "terrace_shared_edge_x_m": 0.0, "entry_finished_floor_z_m": b.LEVELS["B1"],
        "notes": "Post paving and the B1 slab meet at their shared edge. The former V01 strip is removed from both rim and frozen display context. The retained wall foot supports the solid wall portions.",
    },
                             "sections":{
        "post_west": [(*b.world(x,b.POST_DOOR_Y),terrain.height(x,b.POST_DOOR_Y)) for x in
                      (b.POST_ROAD[0],-7.25,-4.64,-2.30,0.,2.5,9.38,17.42)],
        "dorm_south": [(*b.world(b.DORM_DOOR_X,y),terrain.height(b.DORM_DOOR_X,y)) for y in
                       (-9.0,b.DORM_ROAD[1],-5.5,-3.76,b.SOUTH_FACE,.5,2.0)],
        "shop_east": [(*b.world(x,b.SHOP_DOOR_Y),terrain.height(x,b.SHOP_DOOR_Y)) for x in
                      (b.SHOP_ROAD[0],65.,61.6,57.8,56.12,55.,53.5)],
    }})
    return terrain


def plot(terrain):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Polygon as Patch

    font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 11.2), layout="constrained")
    a, c, north, south = axes.ravel()
    for axis, title in ((a, "同坐标投影及四周路接"), (c, "上层骨架和竖向联系"),
                        (north, "北翼与西侧进门竖向示意"), (south, "松园路南翼竖向示意")):
        axis.set_title(title, loc="left", fontproperties=font, fontsize=15)
        axis.grid(alpha=.16)

    def patch(axis, geometry, face="none", edge="#344756", alpha=1.0, style="-"):
        axis.add_patch(Patch(geometry, facecolor=face, edgecolor=edge, alpha=alpha, linestyle=style,
                             linewidth=1.4, zorder=2))

    a.set_aspect("equal")
    a.set(xlim=(-24, 77), ylim=(-13, 74), xlabel="m", ylabel="m")
    for nearby in b.CAMPUS["nearby_buildings"]:
        patch(a, [b.local(*xy) for xy in nearby["shape"]["coordinates"][0]], "#bfc5c8", "#909a9d", .56)
    for road in b.CAMPUS["nearby_roads"]:
        coordinates = [b.local(*xy) for xy in road["geometry_local"]["coordinates"]]
        a.plot(*zip(*coordinates), color="#778388", linewidth=2.75 if road["name"] else 1.15)
    patch(a, list(AREA.exterior.coords), "#25878a", "#326470", .23)
    patch(a, [b.local(*xy) for xy in b.FROZEN], "none", "#315865", .9, "--")
    for shape in PATCHES.values():
        patch(a, list(shape.exterior.coords), "#d5be81", "#997c41", .65)
    for name, (x, y), align in (("快递", b.POST_ROAD, "right"), ("宿舍", b.DORM_ROAD, "left"),
                                ("超市", b.SHOP_ROAD, "left")):
        a.scatter(x, y, c="#802a16", s=22, zorder=4)
        a.text(x, y + .8, name, fontproperties=font, ha=align, fontsize=11)
    xe, ye = 68, 62
    a.annotate("N", xy=(xe + b.AXIS[1]*8, ye + b.AXIS[0]*8), xytext=(xe, ye), ha="center",
               arrowprops={"arrowstyle": "->", "color": "#28383f", "lw": 1.8})

    c.set_aspect("equal")
    c.set(xlim=(-4, 60), ylim=(-6, 63), xlabel="m", ylabel="m")
    patch(c, list(AREA.exterior.coords), "#edf4f3")
    for bay in b.UPPER_DORMS:
        patch(c, b.rect((bay.x0, bay.x1, min(bay.corridor_wall, bay.facade),
                         max(bay.corridor_wall, bay.facade))), "#d8e5d8", "#6b8b7c", .78)
    for hole in (b.MAIN_HOLE, b.WEST_HOLE):
        patch(c, b.rect(hole), "#efcb8a", "#b68342", 1.)
    c.plot([1.8, 52.5], [47.4, 47.4], color="#b26745", linewidth=3.8)
    c.plot([b.CORRIDOR_X, b.CORRIDOR_X, 53.85], [47.4, 6.14, 6.14], color="#b26745", linewidth=3.8)
    c.plot([14.5, 25.85], [23.3, 23.3], color="#b26745", linewidth=3.8)
    for g in polygons(SUNK_MASK):
        patch(c, list(g.exterior.coords), "none", "#806ba2", .8, ":")
    c.text(3.6, 60.4, "北宽翼两处屋面内凹投影", color="#493665", fontproperties=font)

    for axis, length, sample_y in ((north, (0, 55), 43.0), (south, (17.42, 55), -1.42)):
        axis.set(xlim=(-10, 68), ylim=(10, 57), xlabel="m", ylabel="Z m")
        xs = np.linspace(-9, 65, 90)
        axis.plot(xs, [terrain.height(x, sample_y) for x in xs], color="#728364", linewidth=2)
        axis.fill_between(length, b.LEVELS["L1"], b.COPING, color="#dce9e9", alpha=.9)
        for label, z in b.LEVELS.items():
            if label == "B1" and axis is south:
                continue
            axis.plot(length, [z, z], color="#65828b", linewidth=1.)
            axis.text(length[1]+.7, z+.17, label, color="#344756", fontsize=8)
        axis.plot(length, [b.COPING, b.COPING], color="#306b72", linewidth=1.7)
        axis.plot(length, [b.CAMPUS["display_roof_z_m"]]*2, "--", color="#a45745")
    north.plot([b.POST_ROAD[0], -4.64, 0],
               [terrain.height(*b.POST_ROAD), b.LEVELS["B1"], b.LEVELS["B1"]], color="#9c542d", linewidth=2.3)
    south.text(22, 54.75, "冻结体块屋面 Z54.215", fontproperties=font, color="#a45745")
    image = b.HERE / "同坐标轮廓及通行草图.png"
    temp = image.with_suffix(".r03.tmp.png")
    fig.savefig(temp, dpi=130, facecolor="white")
    temp.replace(image)
    plt.close(fig)


if __name__ == "__main__":
    plot(make())
