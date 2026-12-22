"""Read the R10 candidate and test only the 386 court support correction."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
R10 = HERE.parents[2]
sys.path.insert(0, str(HERE))
from court_base import COMPONENT, LOCAL, WORLD, _hit, apply


PIXELS = {
    "05_善思堂内院": ((.78,.71), (.85,.77), (.91,.83), (.91,.84), (.98,.88), (.98,.892), (.98,.902)),
    "20_内院棕榈": ((.72,.851), (.75,.853), (.78,.856), (.80,.861), (.84,.868), (.90,.875), (.95,.882), (.98,.888)),
}
ROUTES = {
    "M106": ((206.0079,388.29818), (206.08299,388.73173), (206.15468,389.14556)),
    "M111": ((224.41691,391.28009), (224.492,391.71363), (224.56368,392.12747)),
}


def _digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _cameras(scene):
    result = {}
    graph = bpy.context.evaluated_depsgraph_get()
    scene.render.resolution_x, scene.render.resolution_y = 1024, 640
    for name, pixels in PIXELS.items():
        cam = bpy.data.objects[name]
        frame = sorted(cam.data.view_frame(scene=scene), key=lambda p:p.y)
        left, right = sorted(frame[:2],key=lambda p:p.x)
        top_left, top_right = sorted(frame[2:],key=lambda p:p.x)
        result[name] = []
        for x,y in pixels:
            edge = top_left.lerp(top_right,x).lerp(left.lerp(right,x),y)
            direction = (cam.matrix_world.to_3x3()@edge).normalized()
            hit = scene.ray_cast(graph,cam.matrix_world.translation,direction,distance=50)
            result[name].append({
                "pixel_fraction_xy": [x,y],
                "component": hit[4].get("component_id",hit[4].name) if hit[0] else None,
                "world_xyz": list(hit[1]) if hit[0] else None,
            })
    return result


def _room_entrances(scene):
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for room, anchors in ROUTES.items():
        rows = []
        for i, (a,b) in enumerate(zip(anchors,anchors[1:])):
            for t in (0,.25,.50,.75,1):
                center = Vector(a).lerp(Vector(b),t)
                hit = scene.ray_cast(graph,(center.x,center.y,10.91),(0,0,-1),distance=1.5)
                rows.append([i,t,round(hit[1].z,4),
                             hit[4].get("component_id",hit[4].name) if hit[0] else None])
        a,b = (Vector(p) for p in (anchors[0],anchors[-1]))
        ray = Vector((*(b-a).normalized(),0))
        door_rays = [scene.ray_cast(graph,(a.x,a.y,10.3+z),ray,distance=(b-a).length)[0]
                     for z in (.35,1.15,1.92)]
        result[room] = {"floor": rows, "obstacles_at_heights": door_rays}
    return result


def main():
    source = R10 / "松园湖_实景样板R10.blend"
    digest = _digest(source)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    previous = _cameras(scene)
    door_before = _room_entrances(scene)
    report = apply(scene)
    bpy.context.view_layer.update()
    after = _cameras(scene)
    doors_after = _room_entrances(scene)
    item = next(o for o in scene.objects if o.get("component_id") == COMPONENT)
    slab = next(o for o in scene.objects if o.get("component_id") == "slab.L1.main")
    ground = next(o for o in scene.objects if o.get("component_id") == "R10/SITE/GROUND")
    body = bmesh.new()
    body.from_mesh(item.data)
    manifold = all(e.is_manifold for e in body.edges)
    body.free()
    legs = report.pop("contacts")
    sampled = []
    for i in range(0,len(legs)-2,2):
        front = Vector(legs[i]["world_xy"]).lerp(Vector(legs[i+2]["world_xy"]),.47)
        back = Vector(legs[i+1]["world_xy"]).lerp(Vector(legs[i+3]["world_xy"]),.47)
        for point in (front.lerp(back,.12),front.lerp(back,.85)):
            local = (LOCAL@Vector((*point,0))).xy
            up = _hit(item,item.matrix_world.inverted(),local,8.0,1)
            top = _hit(item,item.matrix_world.inverted(),local,10.5,-1)
            surface = _hit(ground,ground.matrix_world.inverted(),local,10.95,-1)
            underside = _hit(slab,slab.matrix_world.inverted(),local,8.0,1)
            if None in (up,top,surface,underside):
                raise RuntimeError(f"No physical support near {list(point)}")
            sampled.append([*point,up-surface,top-underside])
    max_ground = max(abs(row[-2]) for row in sampled)
    max_slab = max(abs(row[-1]) for row in sampled)
    caught = {key: sum(p["component"]==COMPONENT for p in result) for key,result in after.items()}
    report.update({
        "source_sha256": digest, "source_sha256_after_check": _digest(source),
        "closed_manifold": manifold, "accepted_door_runs_unchanged": door_before==doors_after,
        "door_runs": doors_after, "original_black_edge_rays": previous, "corrected_black_edge_rays": after,
        "plinth_first_hits_by_camera": caught, "support_samples": len(sampled),
        "ground_contact_max_abs_m": max_ground, "slab_contact_max_abs_m": max_slab,
    })
    print(json.dumps({k:v for k,v in report.items() if k not in (
        "door_runs","original_black_edge_rays","corrected_black_edge_rays")},ensure_ascii=False),flush=True)
    (HERE/"独立回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if (not manifold or door_before!=doors_after or not all(caught.values()) or max(max_ground,max_slab)>.03
            or digest != report["source_sha256_after_check"]):
        raise RuntimeError("An independent support, entrance or image-ray criterion failed")


if __name__ == "__main__":
    main()
