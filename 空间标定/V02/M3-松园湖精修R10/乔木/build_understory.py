"""Build a local supplementary crown layer and a close-trimmed leaf hedge."""

from dataclasses import replace
import json
from math import ceil, pi, sin
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build_trees import R09_GRID, SOIL_CODES, initial_view
from surface import Ground
from tree_geometry import Geometry, HABITS, UP, bark_material, make_shoots, point_on, shoots_on_points, wood_path
from tree_growth import canopy_tree


GROUP_PREFIX = "R10 U"
HABITS["clip shade"] = replace(HABITS["hedge"], green=(.054, .120, .019), leaf_length=.039, leaf_width=.019)
HABITS["clip sun"] = replace(HABITS["hedge"], green=(.147, .258, .023), leaf_length=.040, leaf_width=.0195)
HABITS["clip tips"] = replace(HABITS["hedge"], green=(.224, .351, .029), leaf_length=.036, leaf_width=.016)


def clipped_shoot(name, habit, variant, materials):
    rng = random.Random(323717 + variant * 9364)
    geo = Geometry()
    length = rng.uniform(.091, .117)
    stem = [Vector((t * length, 0.010 * sin(t * pi), .019 * t)) for t in (0, .33, .67, 1)]
    geo.tube(stem, [.0017, .0013, .00089, .00052], 4, rng)
    for i in range(7):
        base = point_on(stem, .13 + .8 * i / 7)
        fly = Vector((rng.uniform(-.03, .85), (1 if i % 2 else -1) * rng.uniform(.60, .98), rng.uniform(-.41, .52)))
        stick = [base, base + fly.normalized() * .016]
        geo.tube(stick, [.00082, .00047], 3, rng)
        for j in range(3):
            leaf_anchor = point_on(stick, .40 + .27 * j)
            vector = (fly + Vector((rng.uniform(-.65, .83), rng.uniform(-.32, .31), rng.uniform(-.46, .67)))).normalized()
            length_leaf = habit.leaf_length * rng.uniform(.71, 1.29)
            width_leaf = habit.leaf_width * rng.uniform(.76, 1.25)
            geo.blade(leaf_anchor, vector, length_leaf, width_leaf, rng, rng.betavariate(2.9, 2.9), roll=.68)
    for j in range(4):
        direction = Vector((.72, rng.uniform(-.84, .84), rng.uniform(-.45, .45))).normalized()
        geo.blade(point_on(stem, .66 + .112 * j), direction, habit.leaf_length * rng.uniform(.85, 1.11),
                  habit.leaf_width, rng, rng.uniform(.31, .79))
    return geo.mesh(name, materials, with_tone=True)


class Arc:
    def __init__(self, coordinates):
        self.coordinates = [Vector((x, y, 0)) for x, y in coordinates]
        self.stations = [0]
        for a, b in zip(self.coordinates, self.coordinates[1:]):
            self.stations.append(self.stations[-1] + (a - b).length)

    def at(self, distance):
        d = min(max(0, distance), self.stations[-1])
        for i, end in enumerate(self.stations[1:]):
            if d <= end:
                start = self.stations[i]
                return self.coordinates[i].lerp(self.coordinates[i + 1], (d - start) / (end - start))
        return self.coordinates[-1]

    def basis(self, distance):
        middle = self.at(distance)
        tangent = (self.at(distance + .05) - self.at(distance - .05)).normalized()
        return middle, tangent, tangent.cross(UP)


def tag(obj, entity, suffix, sector, keys):
    obj["component_id"] = f"{entity}.{suffix}"
    obj["entity_id"] = entity
    obj["part_id"] = f"R10-UNDERSTORY-{sector}"
    obj["geometry_revision"] = "R10-U-R02"
    obj["sources"] = " ".join(keys)


def attach(label, mesh, root, leaf_group, entity, role, sector, keys):
    obj = bpy.data.objects.new(label, mesh)
    obj.parent = root
    tag(obj, entity, role, sector, keys)
    leaf_group.objects.link(obj)
    return obj


def shade(layer, plants):
    ground = Ground.load(R09_GRID, (184, 303, 307, 414))
    groups = {}
    counts = {"forest_specimens": 0, "wood_faces": 0, "forest_shoots": 0}
    for record in plants:
        x, y, z = record["xy_z_m"]

        def support(dx, dy):
            hit = ground.sample(x + dx, y + dy)
            return hit[0] - z if hit is not None and hit[1] in SOIL_CODES else None

        key = record["id"]
        sector = record["sector"]
        kind = record["form"]
        root = bpy.data.objects.new(key, None)
        root.empty_display_size = .14
        root.empty_display_type = "PLAIN_AXES"
        root.location = (x, y, z)
        root["role"] = "site rooted supplementary tree"
        root["position_status"] = record["position_status"]
        root["species_status"] = record["species_status"]
        tag(root, key, "root", sector, record["sources"])
        layer[sector].objects.link(root)
        wood, points = canopy_tree(record, support)
        mesh = wood.mesh(f"{key} · wood", [bark_material(HABITS[kind].bark)])
        obj = attach(mesh.name, mesh, root, layer[sector], key, "wood", sector, record["sources"])
        counts["wood_faces"] += len(obj.data.polygons)
        if kind not in groups:
            groups[kind] = make_shoots(kind, prefix=GROUP_PREFIX)
        shoots = shoots_on_points(f"{key} · leaves", points, groups[kind])
        shoots.parent = root
        tag(shoots, key, "shoots", sector, record["sources"])
        layer[sector].objects.link(shoots)
        counts["forest_specimens"] += 1
        counts["forest_shoots"] += len(points)
    return counts


def dress_hedge(collection, design):
    rng = random.Random(737608)
    stations = Arc(design["centerline_xy_m"])
    id_ = design["id"]
    root = bpy.data.objects.new(id_, None)
    origin = Vector((*design["centerline_xy_m"][0], design["soil_top_m"]))
    root.location = origin
    root.empty_display_size = .16
    root["role"] = "leaf finish spliced to the existing eight rooted stems"
    root["position_status"] = design["position_status"]
    tag(root, id_, "root", "PH", design["sources"])
    collection.objects.link(root)
    wood = Geometry()
    points = {"clip shade": [], "clip sun": [], "clip tips": []}
    older_stems = [(s, Vector((p[0] - origin.x, p[1] - origin.y, 0))) for s, key, p in design["existing_stems"]]

    def cover_shoot(local, angle, light, scale):
        choice = "clip tips" if light and rng.random() < .22 else ("clip sun" if light else "clip shade")
        rotation = angle.to_track_quat("X", "Z").to_euler()
        spread = tuple(scale * rng.uniform(.86, 1.11) for _ in range(3))
        points[choice].append((local, rng.randrange(5), spread, rotation))

    for low, high in design["leafed_intervals_along_arc_m"]:
        count = ceil((high - low) / .038)
        for i in range(count):
            t = (i + .50) / count
            s = low + t * (high - low)
            p, tangent, side = stations.basis(s)
            p -= Vector((origin.x, origin.y, 0))
            old = min(older_stems, key=lambda p: abs(p[0] - s))[1]
            clipped = .535 + .018 * sin(s * 12.5) + .018 * sin(s * 3.7)
            half_width = (.223 + .014 * sin(s * 7.9)) * (.86 + .14 * min(1, t * 10, (1 - t) * 10))
            along = 1 if t < .50 else -1
            for side_sign in (-1, 1):
                spur = p + side * (half_width * .70 * side_sign) + UP * (clipped * .75)
                lower = old + UP * rng.uniform(.15, .24)
                drift = tangent * .015
                wood.tube(wood_path(lower, spur, .034, .042, drift.normalized(), 3),
                          [.0035, .0026, .0018, .0011], 4, rng)
                for zf in (.23, .36, .50, .65, .78, .87, .96):
                    contour = .64 + .36 * sin(zf * pi * .84)
                    mid = p + side * (half_width * contour * side_sign) + UP * (clipped * zf)
                    center = mid + UP * rng.uniform(-.025, .025) + tangent * rng.uniform(-.023, .023)
                    tw = p + (mid - p) * .78
                    wood.tube([tw.lerp(spur, .34), center], [.0018, .00081], 3, rng)
                    delta = tangent * along + side * (.23 * side_sign) + UP * rng.uniform(-.15, .53)
                    cover_shoot(center, delta, zf > .75 or (side_sign == 1 and zf > .58), .92)
            for u in (-.78, -.58, -.33, -.08, .17, .42, .65, .82):
                center = p + side * (half_width * (u + rng.uniform(-.038, .045)))
                center += UP * (clipped - .032 * abs(u) ** 2 + rng.uniform(-.014, .018))
                direction = tangent * along + side * rng.uniform(-.07, .07) + UP * rng.uniform(-.21, .27)
                cover_shoot(center, direction, True, rng.uniform(.86, 1.03))
                wood.tube([p + side * (half_width * u * .61) + UP * (clipped * .42), center],
                          [.0016, .00073], 3, rng)
            for _ in range(4):
                center = p + side * (half_width * rng.uniform(-.51, .55)) + UP * rng.uniform(.16, .42)
                cover_shoot(center, tangent * along + UP * rng.uniform(-.42, .36), False, .95)
    mesh = wood.mesh(f"{id_} · twig bridges", [bark_material("fig")])
    attach(mesh.name, mesh, root, collection, id_, "wood", "PH", design["sources"])
    for habitat, placements in points.items():
        group = make_shoots(habitat, mesh_builder=clipped_shoot, prefix=GROUP_PREFIX)
        shoots = shoots_on_points(f"{id_} · {habitat}", placements, group)
        shoots.parent = root
        tag(shoots, id_, habitat, "PH", design["sources"])
        collection.objects.link(shoots)
    return {"hedge_shoots": sum(len(p) for p in points.values()), "hedge_twig_faces": len(mesh.polygons)}


def main():
    design = json.loads((HERE / "understory_placement.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Songyuan Lake R10 · hedge and woodland edge"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    master = bpy.data.collections.new("R10_Understory")
    scene.collection.children.link(master)
    master["geometry_revision"] = "R10-U-R02"
    master["reference_frame"] = design["coordinate_system"]
    master["base_collection"] = "R10_Trees"
    layers = {}
    for key, name in {
        "WS": "West woodland backdrop", "SW": "Southwestern bank mid and low cover",
        "NB": "North bank behind the palms", "PH": "Trimmed pavilion hedge"
    }.items():
        layers[key] = bpy.data.collections.new(f"R10 U · {name}")
        master.children.link(layers[key])
    stats = shade(layers, design["plants"])
    stats.update(dress_hedge(layers["PH"], design["arc_hedge"]))
    bpy.context.view_layer.update()
    initial_view(scene)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "understory.blend"), compress=True)
    (HERE / "understory_stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(stats)


if __name__ == "__main__":
    main()
