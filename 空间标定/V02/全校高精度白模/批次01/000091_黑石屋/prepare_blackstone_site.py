"""Prepare one local display site and quantify contact with the frozen campus."""

from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape

from 取证几何核验 import mesh_sampler


FOLDER = Path(__file__).resolve().parent
TOWER_XY = (-8.00, -5.35)
TOWER_R = 1.86
L_RAW = ((-8.6, -10), (-.4, -10), (-.4, 2.6), (8.6, 2.6), (8.6, 10), (-8.6, 10))
NORTH_X = -5.88
SCOPE = (-16.5, -15.2, 14.9, 17.4)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def tower_points(radius=TOWER_R):
    return [(TOWER_XY[0] + radius*math.cos(math.pi/8 + n*math.pi/4),
             TOWER_XY[1] + radius*math.sin(math.pi/8 + n*math.pi/4)) for n in range(8)]


def main():
    basis = read(FOLDER / "候选轮廓与地势核验.json")
    anchor = np.asarray(basis["anchor"]["world_center_m"])
    offset = np.asarray(basis["design_raw_reference_center_uv_m"])
    u = np.asarray(basis["anchor"]["u_east_along_osm_axis"])
    v = np.asarray(basis["anchor"]["v_north_along_osm_axis"])
    translation = anchor - offset[0]*u - offset[1]*v

    def world(p):
        return np.asarray(p[0]*u+p[1]*v+translation)

    def local(poly):
        return affinity.affine_transform(poly, [*u, *v, -u.dot(translation), -v.dot(translation)])

    def to_world(poly):
        return affinity.affine_transform(poly, [u[0], v[0], u[1], v[1], *translation])

    host = Polygon(L_RAW).union(Polygon(tower_points()))
    with gzip.open(FOLDER / "terrain_input.json.gz", "rt", encoding="utf-8") as file:
        terrain = json.load(file)
    sample = mesh_sampler(terrain, anchor-34, anchor+34)
    north_z = sample(world((NORTH_X, 12.35)))
    west_z = sample(world((-12.0,-1.0)))
    sites = {
        "west_low":(-12.42,-2.45), "north_low":(-2.8,11.5),
        "east_low":(10.0,6.1), "south_low":(-2.0,-11.0),
        "recess_low":(1.25,1.43), "west_entry":(-12.0,-1.0),
        "north_entry":(NORTH_X,12.49),
    }
    context = box(*SCOPE)
    raw_vertices = np.asarray(terrain["vertices"])
    delta = raw_vertices[:,:2] - translation
    local_vertices = np.column_stack((delta@u,delta@v,raw_vertices[:,2]))
    context_minus_building = context.difference(host)

    # The west approach is sampled on the unfrozen display surface.  The
    # tread foot plane is independent and is handled with the stairs in Blender.
    mesh = {"vertices":[], "faces": []}
    lookup = {}
    for face in terrain["faces"]:
        a,b,c = local_vertices[face]
        tri = Polygon((a[:2],b[:2],c[:2]))
        if tri.area < 1e-10 or not tri.intersects(context_minus_building):
            continue
        clipped = tri.intersection(context_minus_building)
        for poly in shapely.get_parts(clipped):
            if poly.geom_type != "Polygon":
                continue
            for tile in shapely.constrained_delaunay_triangles(poly).geoms:
                if tile.area < 1e-10:
                    continue
                refs = []
                for x,y in list(tile.exterior.coords)[:-1]:
                    xyz = (x,y,sample(world((x,y))))
                    key = tuple(round(i,7) for i in xyz)
                    if key not in lookup:
                        lookup[key] = len(mesh["vertices"])
                        mesh["vertices"].append(xyz)
                    refs.append(lookup[key])
                if len(set(refs)) == 3:
                    xy = np.asarray([mesh["vertices"][i][:2] for i in refs])
                    if np.linalg.det((xy[1:]-xy[0]).T) < 0:
                        refs.reverse()
                    mesh["faces"].append(refs)
    master_path = FOLDER.parents[2]/"M2-全校园体量"/"校内空间数据.json"
    master = read(master_path)
    plan = to_world(host)
    def neighbor_samples(items, shape_key, id_key):
        records=[]
        for row in items:
            if row.get("part_id")==basis["part_id"]:
                continue
            geom=shape(row[shape_key])
            records.append({"id":row[id_key],"name":row.get("name"),
                            "minimum_separation_m":plan.distance(geom),
                            "intersects":plan.intersects(geom)})
        return sorted(records,key=lambda row:row["minimum_separation_m"])[:4]
    closest = neighbor_samples(master["mass_outlines"],"shape","part_id")
    roads = neighbor_samples(master["roads"],"geometry_local","osm_id")
    plat = next(row for row in master["site_platforms"] if row["part_id"]==basis["part_id"])
    reference = shape(basis["frozen_xy_outline"])
    geometries = {
        "study_body_without_façade_detail_m2":plan.area,
        "includes_octagonal_base":True,
        "footprint_with_octagonal_base":mapping(plan),
        "comparison": {
            "frozen_m2":reference.area,
            "intersection_m2":reference.intersection(plan).area,
            "symmetric_difference_m2":reference.symmetric_difference(plan).area,
            "iou":reference.intersection(plan).area/reference.union(plan).area,
            "maximum_edge_distance_m":reference.hausdorff_distance(plan),
            "area_outside_prior_platform_limit_m2":plan.difference(shape(plat["limit"])).area,
        },
        "closest_registered_buildings":closest,
        "closest_registered_road_centerlines":roads,
        "classification":"white_model_display_candidate",
        "source":"BS-FUND, BS-WGB-W, BS-WGB-N, BS-RED26-S, frozen R001",
    }
    out = {
        "mesh":mesh, "transformation":{"u":u.tolist(),"v":v.tolist(),"translation":translation.tolist()},
        "site_targets":[{"id":k,"xyz":[*p,sample(world(p))]} for k,p in sites.items()],
        "west_stair_foot_z":west_z, "north_stair_foot_z":north_z,
        "building_outer_ring":list(host.exterior.coords),
        "site_bounds_local": list(SCOPE),
        "direct_ground_range_m": [min(p[2] for p in mesh["vertices"]),max(p[2] for p in mesh["vertices"])],
        "geometry_validation":geometries,
    }
    (FOLDER/"白模轮廓与相邻关系.json").write_text(json.dumps(geometries,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (FOLDER/"site_model_input.json.gz").write_bytes(gzip.compress(json.dumps(out,ensure_ascii=False).encode(),mtime=0))
    print(json.dumps({"surface_faces":len(mesh["faces"]),"comparison":geometries["comparison"],
                      "nearest_buildings":closest,"nearest_roads":roads},ensure_ascii=False))


if __name__ == "__main__":
    main()
