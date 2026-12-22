"""Trace the central walk through the two linked building interiors."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import blender_m31 as r08
from blender_campus_environment import EAST, PAVING, PILOT, SURFACE, read, write, sha, overlap
from 检查步行路线 import bvh, nearby, route_samples, sweep


CAMERA = "R09 · 图书馆西门大厅至一教201"


def eye_track(review):
    vertices = []
    for row in review["sections"]:
        if row["chain"] == "main":
            for sample in row["samples"]:
                value = [*sample["xy"], sample["eye_z"]]
                if not vertices or np.linalg.norm(np.subtract(vertices[-1][:2],value[:2])) > .0001:
                    vertices.append(value)
    points = np.asarray(vertices)
    chainage = np.insert(np.cumsum(np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1)),0,0.)
    # Smooth eye height across adjacent stone nosings while leaving the walked ground intact.
    heights = points[:,2].copy()
    for i, position in enumerate(chainage):
        window = abs(chainage-position) < .60
        weights = np.exp(-.5*((chainage[window]-position)/.23)**2)
        points[i,2] = np.average(heights[window],weights=weights)
    return chainage,points


def at_station(stations, points, distance):
    return Vector(tuple(float(np.interp(distance,stations,column)) for column in points.T))


def install_walk_camera(root, scene, collection):
    review = check_spine(root)
    if not review["through_walk_passed"]:
        write(root / "主线装配诊断.json",review)
        raise ValueError("主路未走通，先检查主线装配诊断")
    stations,points = eye_track(review)
    data = bpy.data.cameras.new(CAMERA)
    data.lens, data.clip_start, data.clip_end = 23.,.055,2600.
    obj = bpy.data.objects.new(CAMERA,data)
    collection.objects.link(obj)
    obj.rotation_mode = "QUATERNION"
    speed = 1.35
    fps = 24
    end = 1+round(stations[-1]*fps/speed)
    obj["total_walk_length_m"] = float(stations[-1])
    obj["walk_finish_frame"] = end
    obj["eye_height_m"] = 1.65
    previous = None
    for frame in [*range(1,end,4),end]:
        dist = (frame-1)*stations[-1]/(end-1)
        pos = at_station(stations,points,dist)
        view = at_station(stations,points,dist+1.55)-at_station(stations,points,dist-.5)
        view.z = view.z*.75 - .08*view.xy.length
        rotation = view.to_track_quat("-Z","Y")
        if previous is not None:
            rotation.make_compatible(previous)
        obj.location, obj.rotation_quaternion = pos,rotation
        obj.keyframe_insert("location",frame=frame)
        obj.keyframe_insert("rotation_quaternion",frame=frame)
        previous = rotation
    scene.render.fps = fps
    scene.frame_start,scene.frame_end = 1,end
    scene.camera = obj
    scene.frame_set(1)
    shots = []
    for title,station,indoor in (("图书馆西门大厅",0.,True),("图书馆西侧台阶",11.,False),
                                 ("逸仙路东侧",170.,False),("南草坪至一教",252.,False),
                                 ("一教西门",284.,False),("一教西廊",302.,True),("一教201教室",stations[-1],True)):
        frame = 1+round(station*(end-1)/stations[-1])
        scene.timeline_markers.new(title,frame=frame)
        p = at_station(stations,points,station)
        shots.append({"id":title,"station_m":float(station),"frame":frame,"show_interior":indoor,
                      "bounds":[p.x-65,p.y-88,p.x+72,p.y+105]})
    write(root / "主线机位.json", {"camera":CAMERA,"frames":end,"fps":fps,"shots":shots})


def camera_check(root, review):
    scene = bpy.context.scene
    plan = read(root / "主线机位.json")
    camera = scene.camera
    if not camera or camera.name != CAMERA or scene.frame_end != plan["frames"] or not camera.animation_data:
        raise ValueError("连续体验机位或关键帧缺失")
    stations,points = eye_track(review)
    frame_now = scene.frame_current
    errors = []
    for shot in plan["shots"]:
        scene.frame_set(shot["frame"])
        s = (shot["frame"]-1)*stations[-1]/(plan["frames"]-1)
        errors.append((camera.matrix_world.translation-at_station(stations,points,s)).length)
    scene.frame_set(frame_now)
    if max(errors) > .05:
        raise ValueError(f"导览相机偏离已验收路线 {max(errors):.3f} m")
    return {"frames":plan["frames"],"fps":plan["fps"],"checked_shots":len(errors),
            "maximum_eye_error_m":round(max(errors),6)}


def check_spine(root):
    _, facades = r08.active_buildings()
    layers = bpy.data.collections["已加载室内"].children
    interior = {part: layers[f"Interior_{part}"] for part in ("000288","000291")}
    area = read(root / "R09场景装配索引.json")["local_exterior_overrides"]
    bounds = {}
    for key in facades:
        lo,hi = read(root / "装配记录" / f"{key}.json")["bounds_xyz"]
        bounds[key] = area[key]["bounds"] if key in area else [*lo[:2], *hi[:2]]
    layout = read(root / "中轴主线.json")
    source = {key: len(layer.all_objects) for key,layer in interior.items()}
    for key, count in source.items():
        expected = read(root / "装配记录" / f"{key}.json")["interior_objects"]
        if count != expected or interior[key]["part_id"] != facades[key]["part_id"]:
            raise ValueError(f"室内外部件登记不一致 {key}")
    fixed = [obj for label in (EAST,PILOT,PAVING,"Building_Massing") for obj in bpy.data.collections[label].objects]
    trees = bpy.data.collections[r08.r06.r05.prior.R04_TREES]
    sections, joints = [], []
    previous_end = None
    for review in layout["sections"]:
        path = route_samples(review["points"],review["spacing_m"])
        low,high = path.min(axis=0),path.max(axis=0)
        extent = (*list(low[:2]-1.), *list(high[:2]+1.))
        selected = [obj for tile in bpy.data.collections[SURFACE].children if overlap(tile["bounds_xy"],extent)
                    for obj in tile.objects]
        selected.extend(nearby(fixed,extent))
        selected.extend(nearby(trees.all_objects,extent))
        for key, group in facades.items():
            if not overlap(bounds[key], extent):
                continue
            selected.extend(nearby(group.all_objects, extent))
            if key in interior:
                selected.extend(nearby(interior[key].all_objects, extent))
        world = bvh(selected,extent,low[2]-1.,high[2]+2.25)
        samples, flags = sweep((world,world),path,review)
        if review["chain"] == "main":
            start = samples[0]
            if previous_end is not None:
                a, b = previous_end["visible_feet_z"][1],start["visible_feet_z"][1]
                distance = float(np.linalg.norm(np.asarray(start["xy"])-previous_end["xy"]))
                dz = abs(a-b) if a is not None and b is not None else None
                joints.append({"at":review["id"],"xy_gap_m":distance,"z_gap_m":dz,
                               "passed":distance < .01 and dz is not None and dz < .03})
            previous_end = samples[-1]
        sections.append({"id":review["id"],"chain":review["chain"],"title":review["title"],
                         "distance_m":samples[-1]["station_m"],"stations":len(samples),"flag_count":len(flags),
                         "passed":not flags,"flags":flags,"samples":samples})
        print("CORE",review["id"],len(samples),len(flags),flags[:2],flush=True)
    return {"scene_sha256":sha(Path(bpy.data.filepath)), "interior_loaded":source,
            "main_distance_m":sum(s["distance_m"] for s in sections if s["chain"]=="main"),
            "main_stations":sum(s["stations"] for s in sections if s["chain"]=="main"),
            "joints":joints, "sections":sections,
            "through_walk_passed":all(s["passed"] for s in sections if s["chain"]=="main") and all(j["passed"] for j in joints),
            "stair_branches_passed":all(s["passed"] for s in sections if s["chain"]=="branch")}


if __name__ == "__main__":
    from blender_walk import BLEND
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / BLEND),load_ui=False,use_scripts=False)
    write(ROOT / "中轴主线保存版复核.json",check_spine(ROOT))
