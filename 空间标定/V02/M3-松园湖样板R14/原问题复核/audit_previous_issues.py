"""Read the signed R11–R13 geometry and inspect the requested building junctions."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R11 = V02 / "M3-松园湖白模复核R11"
R12 = V02 / "M3-松园湖实景深化R12"
R13 = V02 / "M3-松园湖短草R13"
FILES = {
    "R11": (R11 / "松园湖_建筑与场地复核R11.blend", "5e0dcf37e5111f809549be6382dc8a084b479544c30c968790c48c679b48fa54"),
    "R12": (R12 / "松园湖_实景深化R12.blend", "74ad04c194d4d168bfb390a3757480ac6633e43d317de87e248c2989f96e4e8a"),
    "R13": (R13 / "松园湖_短草与林下R13.blend", "2abf0ebdbe6fce027e45db9270f8a99ea5692c21681264b1fb7ea78a80dca538"),
}

sys.path[:0] = [str(HERE), str(R11), str(R12 / "临湖")]
from integration import digest, read, write
import structural_review as structural
import vertical_probe as vertical
import lake_probe as lake
import review_gym_edges as gym_qc
import gym_edges as gym
from street_detail import Supports
from building_touchups import low_edge


def component(obj):
    return obj.get("component_id", obj.name)


def usable(obj):
    return not (obj.hide_render or obj.hide_get())


def objects(scene):
    return {component(o): o for o in scene.objects if o.type == "MESH"}


def geo_index(by, checks):
    result = {}
    for label, names in checks.items():
        result[label] = {k: {"fingerprint": lake.matrix_id(by[k]), "visible": usable(by[k])}
                         for k in names if k in by}
    return result


def compare(first, second):
    result = {}
    for label, old in first.items():
        current = second[label]
        shared = sorted(old.keys() & current.keys())
        result[label] = {
            "same_mesh_and_pose_count": sum(old[k]["fingerprint"] == current[k]["fingerprint"] for k in shared),
            "changed_mesh_or_pose": [k for k in shared if old[k]["fingerprint"] != current[k]["fingerprint"]],
            "changed_visibility": [k for k in shared if old[k]["visible"] != current[k]["visible"]],
            "added": sorted(current.keys() - old.keys()), "missing": sorted(old.keys() - current.keys()),
        }
    return result


def verify_hall(scene, by, receipt):
    controls = receipt["steps"]["lake_front"]
    new = [by[k] for k in controls["new_components"] if usable(by[k])]
    routes = lake.obstacles(new)
    bearing = lake.seating(scene, controls)
    slopes = lake.observed_flights(scene, scene.objects["65_临湖原照方向"], controls["east_folded_stair_routes"])
    upper_bounds = lake.local_bounds(by["R11.386.entry.outer-transom"])
    old_hall = [o for o in by.values() if o.get("part_id") == lake.PART and usable(o)]
    approach_bvh = lake.surface(old_hall)
    north = lake.BASIS.to_3x3() @ Vector((0, 1, 0))
    pass_hits = []
    for x in np.linspace(17.11, 21.83, 19):
        for z in (14.31, 14.96, 15.43, 15.90):
            p, _, _, _ = approach_bvh.ray_cast(lake.BASIS @ Vector((x, -3.20, z)), north, 3.85)
            if p is not None:
                pass_hits.append({"local_xz": [float(x), z], "world_xyz": list(p)})
    target = lake.surface([by["R11.386.entry.outer-transom"]])
    mid = lake.surface([by["R11.386.entry.recessed-inner-frame"]])
    close = []
    for x in np.linspace(13.60, 25.23, 24):
        p, _, _, _ = target.ray_cast(lake.BASIS @ Vector((x, -2.58, 17.698)), north, 0.62)
        close.append(bool(p))
    junctures = []
    for x in np.linspace(16.93, 22.02, 15):
        p, _, _, _ = mid.ray_cast(lake.BASIS @ Vector((x, -0.52, 16.784)), north, 0.64)
        junctures.append(bool(p))
    return {"lake_front_active_components": len(new), "lake_routes": routes, "lake_bearings": bearing,
            "folded_flights_from_65": slopes, "south_outer_transom_local_bounds": upper_bounds,
            "south_clear_door_width_sampled_m": 4.72, "south_clear_door_test_count": 76,
            "south_clear_door_obstacles": pass_hits, "south_transom_upper_field_hits": [sum(close), len(close)],
            "south_recessed_horizontal_frame_hits": [sum(junctures), len(junctures)]}


def front_contact(by, station_x, site, pavers, cid, outward, transform=None):
    obj = by[cid]
    mesh = structural.world_tree(obj)
    edge = low_edge(obj, outward > 0, coordinate_system=gym.uv if transform else None)
    controls = []
    for x in station_x:
        y = edge(x)
        if y is None:
            controls.append({"x_local": x, "missing_edge": True})
            continue
        xy = transform or (lambda x, y: (x,y))
        seat_xy, beyond_xy = xy(x,y-outward*.035), xy(x,y+outward*.065)
        tread_top = structural.height(mesh, seat_xy, 18, -1)
        base = structural.height(mesh, seat_xy, 5, 1)
        earth = site.at(*seat_xy)
        walk = site.at(*beyond_xy)
        paver = structural.height(pavers, beyond_xy, 17, -1)
        approach = max(v for v in (walk[0] if walk else None, paver) if v is not None)
        controls.append({"station_local": [x, y], "first_tread_xy": seat_xy, "next_ground_xy": beyond_xy,
                         "receiving_ground": earth, "outer_ground": walk, "paver_top_m": paver,
                         "stair_base_m": base, "tread_top_m": tread_top,
                         "signed_embed_m": earth[0]-base if earth and base is not None else None,
                         "first_rise_from_visible_ground_m": tread_top-approach if tread_top is not None else None})
    return controls


def inspect_approaches(scene, by):
    site = Supports(scene)
    pavers = lake.surface([o for k,o in by.items() if k.startswith("R12/ROAD/N01") and usable(o)])
    gym_south = list(np.linspace(-11.48, 11.48, 47))
    gym_south += list(np.linspace(-17.15, -14.40, 9)) + list(np.linspace(14.40, 17.15, 9))
    songtao = list(np.linspace(383.0, 421.0, 77))
    west_fixtures = {k: gym.mesh_bvh(o) for k,o in by.items() if k.startswith(gym.PREFIX) and usable(o)
                     and k.endswith(("W-RECESS-SCREEN", "W-THRESHOLD-REVEAL", "W-DOOR-RETURNS"))}
    return {"369_south_stair": front_contact(by,gym_south,site,pavers,"369-S-public-stair",-1,gym.xy),
            "359_north_stair": front_contact(by,songtao,site,pavers,"north-fan-steps",1),
            "369_west_flight_foundations": gym_qc.support_check(scene,site),
            "369_west_entrance": gym_qc.entrance_checks(scene,west_fixtures)}


def main():
    r11=read(R11/"复核/集成记录.json")
    r12=read(R12/"复核/装配记录.json")
    watch={
        "386_south_entrance": [*r11["steps"]["hall_repair"]["new_components"],"entry.brick_portal",
                               "entry.landing","entry.bottom_track","entry.glass_hood.glazing"],
        "386_lakeside": r12["steps"]["lake_front"]["new_components"],
        "359_arcade_and_roof": ["R11.359.arcade.pier7","R11.359.arcade.spandrel","R11.359.arcade.soffit",
                               "R11.359.skylight.flash","R11.359.reformed.eaves","R11.359.tier.gables",
                               "north-arcade-platform","north-fan-steps"],
        "359_four_to_five": ["stairs-L4-L5","L4-lift-doors","L5-lift-doors", "escalator-L3-L4-1-treads",
                              "escalator-L3-L4-2-treads", "R11/SITE/GROUND/359-BASEMENT-CLIP"],
        "369_footings": ["369-S-public-stair","369-W-external-stairs","369-east-flush-ramp",
                         "369-lower-hip-roof","369-upper-hip-roof",gym.PREFIX+"W-LOWER-FOOTING-NORTH",
                         gym.PREFIX+"W-LOWER-FOOTING-SOUTH"],
    }
    hashes = {label: digest(path) for label,(path,_) in FILES.items()}
    if hashes != {label:sig for label,(_,sig) in FILES.items()}:
        raise RuntimeError(f"Different archived source fingerprint: {hashes}")
    editions = {}
    for label,(path,_) in FILES.items():
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        bpy.context.view_layer.update()
        by=objects(scene)
        editions[label]=geo_index(by,watch)
    print("R14 R13 opened and immutable",hashes["R13"],flush=True)
    report={"source_sha256":hashes,"R11_to_R12":compare(editions["R11"],editions["R12"]),
            "R12_to_R13":compare(editions["R12"],editions["R13"]),"saved_watched_meshes":editions["R13"]}
    report["songtao"] = structural.check_master(scene,r11)
    print("R14 Songtao saved geometry checked",flush=True)
    by_songtao=vertical.by_id(scene)
    p=vertical.Probe(scene)
    staircase=vertical.stairs(p,by_songtao)["stairs-L4-L5"]
    report["songtao"]["L4_to_L5_measured_stair"]={k:v for k,v in staircase.items() if k!="stations"}
    report["songtao"]["elevator_display"] = vertical.lifts(p,by_songtao)
    report["shansi"] = verify_hall(scene,by,r12)
    print("R14 Shansi saved geometry checked",flush=True)
    report["approaches"] = inspect_approaches(scene,by)
    print("R14 several approach profiles inspected",flush=True)
    if digest(FILES["R13"][0])!=hashes["R13"]:
        raise RuntimeError("R13 source file changed during audit")
    write(HERE/"原问题_R13保存网格回读.json",report)
    print("R14 completed archived check", flush=True)


if __name__=="__main__":
    main()
