"""Assemble Yin Fong Hall in the V01 metre frame."""

import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box, shape

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path[:0] = [str(V02 / "格兰堂高精度白模"), str(V02 / "M2-B3-B1")]
from model_mesh import cuboid, eased_box, prism
from terrain_surface import HeightField
from yongfang_exterior import make_exterior, make_site
from yongfang_interior import make_interior
from yongfang_portrait import auditorium_monument


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


class Hall:
    def __init__(self):
        self.input = json.loads((HERE / "campus_input.json").read_text(encoding="utf-8"))
        with gzip.open(HERE / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
            self.terrain = json.load(stream)
        outline = np.asarray(self.input["frozen_plan"]["coordinates"][0])
        self.origin = np.mean(outline[1:12], axis=0)
        east = outline[1] - outline[4]
        east /= np.linalg.norm(east)
        self.frame = np.column_stack((east, [-east[1], east[0]]))
        self.main = box(-27.40, -15.05, 36.25, 12.55)
        self.towers = {
            "SW": (-31.7, -17.72, -22.95, -10.90), "NW": (-31.7, 8.60, -22.95, 15.09),
            "SE": (29.25, -17.72, 37.25, -10.90), "NE": (29.25, 8.60, 37.25, 15.09),
        }
        self.plan = self.main.union(shape({"type": "MultiPolygon", "coordinates":
                                     [[list(box(*rect).exterior.coords)] for rect in self.towers.values()]}))
        self.basement = box(19.74, -13.5, 35.95, 11.30)
        self.z = {"B1": 12.30, "L1": 15.80, "L2": 19.80, "L3": 23.60, "L4": 27.50}
        self.rows, self.rooms, self.paths = {}, [], []
        self.contacts, self.control, self.cameras = [], [], {}
        terrain = np.asarray(self.terrain["vertices"])
        self.local_terrain = np.column_stack((self.local(terrain[:, :2]), terrain[:, 2]))
        self.field = HeightField(self.local_terrain, [], self.terrain["faces"], {})
        self.foot = self.input["geometry_revision"]

    def local(self, xy):
        return (np.asarray(xy) - self.origin) @ self.frame

    def xyz(self, x, y, z):
        xx, yy = self.origin + self.frame @ (x, y)
        return [float(xx), float(yy), float(z)]

    def world_polygon(self, polygon):
        return Polygon([self.xyz(x, y, 0)[:2] for x, y in polygon.exterior.coords],
                       [[self.xyz(x, y, 0)[:2] for x, y in ring.coords] for ring in polygon.interiors])

    def group(self, suffix, role, sources, *, state="inferred", level=None, walk=None, room=None):
        def add(material, geo, smooth=False):
            key = f"{suffix}/{material}"
            r = self.rows.setdefault(key, {
                "component_id": key, "role": role, "source_ids": list(sources), "evidence_state": state,
                "level": level, "walk": walk, "room": room, "material": material, "smooth": smooth,
                "vertices": [], "faces": [],
            })
            first = len(r["vertices"])
            r["vertices"].extend(self.xyz(*p) for p in geo["vertices"])
            r["faces"].extend([first + i for i in face] for face in geo["faces"])
            return key
        return add

    def room(self, code, level, name, use, state="inferred", fixtures=()):
        self.rooms.append({"id": code, "level": level, "name": name, "use": use, "state": state,
                           "fixture_ids": sorted(set(fixtures))})

    def path(self, name, level, vertices, half_person=.23):
        self.paths.append({"id": name, "level": level, "points": [self.xyz(*p) for p in vertices],
                           "clearance_m": half_person})

    def contact(self, tag, x, y, z):
        self.contacts.append({"id": tag, "xyz": self.xyz(x, y, z)})

    def anchor(self, component, index=0):
        self.control.append({"component_id": component, "vertex_index": index,
                             "expected_xyz": self.rows[component]["vertices"][index]})

    def camera(self, name, pos, aim, scale, *, level=None, max_z=None, ray=False, lens=40):
        self.cameras[name] = {"location": self.xyz(*pos), "target": self.xyz(*aim), "scale": scale, "lens": lens,
                              "level": level, "max_z": max_z, "ray": ray}


def views(h):
    z = h.z["L1"]
    h.camera("east", (108, -1.2, z + 10), (0, -1.2, z + 10), 55)
    h.camera("west", (-105, -1.2, z + 10), (0, -1.2, z + 10), 55)
    h.camera("south", (2, -111, z + 10), (2, 0, z + 10), 86)
    h.camera("north", (2, 112, z + 10), (2, 0, z + 10), 86)
    h.camera("exterior", (85, -72, z + 37), (4, -1, z + 6), 91, ray=True)
    h.camera("wall_site", (46.0, -14.3, z + 3.8), (35.5, -6.0, z + 1.44), 18.5, ray=True)
    h.camera("south_entry", (6, -23.5, z + 2.5), (2, -14.3, z + 1.85), 15.5, ray=True)
    h.camera("roof", (71, 45, z + 53), (16, -2, z + 15.0), 61)
    h.camera("section", (48, -68, z + 48), (4, 0, z + 4), 88, max_z=z + 12.0)
    h.camera("interior", (35.4, -2.0, z + 1.68), (27.6, .1, z + 2.38), None, ray=True, lens=25)
    h.camera("gallery_1", (23.8, -10.78, z + 1.55), (18.4, -12.78, z + 1.38), None, ray=True, lens=26)
    h.camera("gallery_2", (24.72, -8.46, h.z["L2"] + 1.57), (19.0, -10.2, h.z["L2"] + 1.36), None, ray=True, lens=26)
    h.camera("hall233", (-14.8, -8.45, h.z["L2"] + 1.83), (6.3, -8.2, h.z["L2"] + 1.9), None, ray=True, lens=22)
    h.camera("hall433", (3.1, 5.8, h.z["L4"] + 1.67), (-11.4, 7.1, h.z["L4"] + 1.37), None, ray=True, lens=23)
    h.camera("statue_front", (34, -1.28, z + 1.75), (28.78, -1.25, z + 1.42), 3.30, ray=True)
    h.camera("statue_threequarter", (33.75, 1.40, z + 2), (28.85, -1.15, z + 1.41), 3.10, ray=True)
    h.camera("statue_head", (31.8, -1.24, z + 2.05), (28.58, -1.24, z + 2.02), .94, ray=True)
    for level, elevation in h.z.items():
        center_x, scale = (33, 31) if level == "B1" else (3, 80)
        ceiling = elevation + (2.55 if level == "B1" else 2.65)
        h.camera("floor_" + level, (center_x, -1.5, elevation + 80), (center_x, -1.5, elevation), scale,
                 level=level, max_z=ceiling)


def build():
    hall = Hall()
    make_exterior(hall)
    site = make_site(hall)
    make_interior(hall)
    auditorium_monument(hall)
    views(hall)
    baseline = shape(hall.input["frozen_plan"])
    proposed = hall.world_polygon(hall.plan)
    geom = {
        "source_geometry_revision": hall.foot, "preview_geometry": "YF503_after_2021_v02",
        "design_state": "photo_estimated_and_inferred", "frozen_area_m2": baseline.area,
        "proposed_wall_projection_area_m2": proposed.area,
        "plan_intersection_over_union": proposed.intersection(baseline).area / proposed.union(baseline).area,
        "plan_hausdorff_m": proposed.hausdorff_distance(baseline),
        "frozen_relative_display_height_m": hall.input["nominal_relative_display_height_m"],
        "new_tower_relative_display_ridge_m": 20.40,
        "true_height_m": None, "true_basement_exists": None,
        "cad_footprint_m2": None, "planned_basement_preview_area_m2": hall.basement.area,
        "frozen_outline_world_xy": list(baseline.exterior.coords),
        "preview_outline_world_xy": list(proposed.exterior.coords),
        "photo_evidence_by_facade": {
            "east": ["YF-PLAN18", "YF-FIELD21", "YF-TOUR0"],
            "south": ["YF-PLAN18", "YF-FIELD21"],
            "west": ["YF-PLAN18"],
            "north": ["YF-PLAN18"],
        },
        "proposed_wall_vs_nearby_disjoint": [
            {"name": n["name"], "part_id": n["part_id"], "clearance_m": proposed.distance(shape(n["shape"]))}
            for n in hall.input["nearby_buildings"]],
        "site": site,
    }
    model = {key: hall.input[key] for key in ("part_id", "entity_id", "geometry_revision")}
    model.update({"scene": "永芳堂 503 · 2021 修缮后白模", "collection": "Campus_Model",
                  "levels": [{"id": k, "floor_z_m": v, "state": "inferred"} for k, v in hall.z.items()],
                  "rooms": hall.rooms, "control_points": hall.control, "paths": hall.paths, "site_contacts": hall.contacts,
                  "design_id": geom["preview_geometry"], "source_coordinates": hall.input["coordinates"],
                  "campus_terrain_replace_world_xy": site["clip_world_xy"], "true_base_H_m": None,
                  "basement_status": "planned_location_preview_only"})
    save_json(HERE / "model.json", model)
    save_json(HERE / "几何对照与接地.json", geom)
    with gzip.open(HERE / "model_meshes.json.gz", "wt", encoding="utf-8", compresslevel=4) as f:
        json.dump({"parts": list(hall.rows.values()), "cameras": hall.cameras}, f,
                  ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    print(f"{len(hall.rows)} mesh groups, {len(hall.rooms)} rooms, {len(hall.paths)} checked routes")


if __name__ == "__main__":
    build()
