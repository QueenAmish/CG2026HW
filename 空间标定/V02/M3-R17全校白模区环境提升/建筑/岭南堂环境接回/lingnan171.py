"""Append 577's reviewed entry, fountain and southern paving to the live campus ground."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from terrain_lingnan171 import (AXES, BOX_N, CENTER, GROUND, INNER, OCTAGON, ORIGIN, OUTER, PLATFORM, ROAD,
                               TOE, WATER, basin_ratio, cid, linear, local_appearance, mouth, rewrite, world_uv, world_verts)

TAG = "r171_lingnan_scene"
KIT = HERE / "岭南堂局部精细构件.blend"
GROUP = "R17.1 岭南堂南北庭及超泉 · 独立构件"
PREFIX = "R17/LINGNAN/"
WATER_PROP = "超泉 · 显示静水"
JETS_PROP = "超泉 · 水柱演示"
ROLE_POINTS = {"ground_point_instances","tree_point_instances","palms","archived_broadleaf",
               "root_spurs","seated_wood_roots","shore_planting"}
DOWN = Vector((0.,0.,-1.))


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as file:
        return file_digest(file,"sha256").hexdigest()


def native(scene):
    ids = {GROUND,ROAD,WATER}
    data = {}
    for obj in scene.objects:
        key = cid(obj)
        if obj.type == "MESH" and key in ids:
            if key in data:
                raise ValueError(f"岭南堂范围有重复地表 {key}")
            data[key] = obj
    if data.keys() != ids:
        raise ValueError(f"缺少当前地表或原水面。{sorted(ids-data.keys())}")
    return data


def cast(obj, p, top=29.):
    inv = obj.matrix_world.inverted()
    ok, pt, normal, idx = obj.ray_cast(inv @ Vector((*p,top)), inv.to_3x3()@DOWN)
    if not ok or (obj.matrix_world.to_3x3()@normal).z < .35:
        return None
    return (obj.matrix_world@pt).z


def canopy_cast(ground, point):
    return max((z for o in ground if (z:=cast(o,point)) is not None),default=None)


def add_driver(scene, obj, prop):
    for channel in ("hide_viewport","hide_render"):
        drv = obj.driver_add(channel).driver
        var = drv.variables.new()
        var.name = "allowed"
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "SCENE"
        var.targets[0].id = scene
        var.targets[0].data_path = f'["{prop}"]'
        drv.expression = "1-allowed"


def imported(scene):
    active = bpy.data.collections.get(GROUP)
    if active is not None and active.name in scene.collection.children:
        return {cid(o).removeprefix(PREFIX):o for o in active.all_objects}
    with bpy.data.libraries.load(str(KIT),link=False) as (src,dst):
        if GROUP not in src.collections:
            raise ValueError("岭南堂独立包缺少预定集合")
        dst.collections = [GROUP]
    collection = dst.collections[0]
    scene.collection.children.link(collection)
    touch(scene)
    return {cid(o).removeprefix(PREFIX):o for o in collection.all_objects}


def touch(scene):
    scene.view_layers[0].update()


def paving_faces(parts):
    return [o for key,o in parts.items() if key.startswith("south/")]


def terrace_ground(scene, originals):
    # This foreground already had approved hard surfaces. Their exact footprints were excluded during planning.
    return [originals[GROUND], originals[ROAD]]


def regional_ground(land, box):
    pieces = []
    for obj in land:
        mesh = obj.data
        mesh.calc_loop_triangles()
        xyz = world_verts(obj)[linear(mesh.loop_triangles, "vertices", 3, np.int32)]
        low, high = xyz.min(axis=1), xyz.max(axis=1)
        case = (low[:,0]<box[2])&(high[:,0]>box[0])&(low[:,1]<box[3])&(high[:,1]>box[1])
        poles = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        pieces.append(xyz[case & (poles[:,2]>1.e-8)])
    tri = np.concatenate(pieces)
    return BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),
                                np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True)


def drape(obj, land):
    surface = obj.data
    world = world_verts(obj)
    xy, map_to = np.unique(world[:,:2],axis=0,return_inverse=True)
    collected = []
    edges = []
    for x,y in xy:
        hit = land.ray_cast((x,y,29.),DOWN)[0]
        if hit is None:
            # An existing fine ground joint may land directly below a clipped tile corner.
            for dist in (.003,.007,.012,.019):
                nearby = [h for dx,dy in ((dist,0.),(-dist,0.),(0.,dist),(0.,-dist))
                          if (h:=land.ray_cast((x+dx,y+dy,29.),DOWN)[0]) is not None]
                if nearby:
                    hit = min(nearby,key=lambda p:(p.x-x)**2+(p.y-y)**2)
                    edges.append(dist)
                    break
        collected.append(hit.z if hit is not None else None)
    gaps = [p.tolist() for p,z in zip(xy,collected,strict=True) if z is None]
    if gaps:
        raise ValueError(f"岭南堂南门砖板下缺当前地表。{obj.name} {gaps[:5]}")
    z = np.asarray(collected)[map_to]
    world[:,2] = z+.006
    to_local = np.asarray(obj.matrix_world.inverted())
    local = world @ to_local[:3,:3].T + to_local[:3,3]
    surface.vertices.foreach_set("co",np.asarray(local,dtype=np.float32).ravel())
    surface.update()
    obj["r171_lingnan_draped_to_actual"] = True
    return {"points":len(xy),"top_offset_target_m":.006,"edge_joint_pts":len(edges),
            "maximum_joint_sampling_offset_m":max(edges,default=0.),"source_z_range_m":[round(z.min(),5),round(z.max(),5)]}


def in_contact_domain(xy):
    u,v = (xy-ORIGIN)@AXES
    return (BOX_N[0]<u<BOX_N[2] and BOX_N[1]<v<BOX_N[3]) or (
        99.<xy[0]<127. and 320.<xy[1]<349.) or (111.<xy[0]<134. and 345.<xy[1]<386.8)


def affected_points(scene, land):
    out = {}
    for obj in scene.objects:
        role = obj.get("r17_garden_role") or obj.get("r17_north_role")
        if obj.type != "MESH" or obj.hide_render or role not in ROLE_POINTS or obj.data.polygons:
            continue
        points = world_verts(obj)
        window = ((points[:,0]>=99.)&(points[:,0]<=147.)&(points[:,1]>=320.)&(points[:,1]<=429.))
        selected = [int(i) for i in np.flatnonzero(window) if in_contact_domain(points[i,:2])]
        if selected:
            out[obj.name] = {"role":role,"indices":selected,"xyz":points[selected],
                             "base":[canopy_cast(land,p[:2]) for p in points[selected]]}
    return out


def brick_surface(obj):
    m = obj.data
    m.calc_loop_triangles()
    world = world_verts(obj)
    faces = linear(m.loop_triangles,"vertices",3,np.int32)
    return BVHTree.FromPolygons(world.tolist(),faces.tolist(),all_triangles=True)


def reset_roots(scene, point_store, ground, paving):
    slabs = [brick_surface(o) for o in paving]
    moved = 0
    hidden_grass = 0
    woody_conflicts = []
    unsupported = []
    for name,row in point_store.items():
        obj = scene.objects[name]
        remove = []
        relocate = []
        for i, p, before in zip(row["indices"],row["xyz"],row["base"],strict=True):
            u,v = (p[:2]-ORIGIN)@AXES
            stepped = abs(u)<=5.94 and 18.04<=v<=min(23.42,mouth(u)+.02)
            paved = any(t.ray_cast(Vector((*p[:2],29.)),DOWN)[0] for t in slabs)
            protected_placement = basin_ratio(p) <= 1.001 or stepped or paved
            if protected_placement and row["role"]=="ground_point_instances":
                remove.append(i)
                continue
            if protected_placement:
                woody_conflicts.append({"object":name,"root":p.round(6).tolist(),"role":row["role"]})
                continue
            hit = canopy_cast(ground,p[:2])
            if before is None or hit is None:
                unsupported.append({"object":name,"root":p.round(6).tolist()})
            elif abs(hit-before) > .0004:
                relocate.append((i,p+np.array([0.,0.,hit-before])))
        if not (remove or relocate):
            continue
        if obj.library or obj.data.library:
            raise ValueError(f"须对已准入的本地树根点作处理。{name}")
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        inv = obj.matrix_world.inverted()
        for i,v in relocate:
            obj.data.vertices[i].co = inv @ Vector(v)
        if remove:
            edit = bmesh.new()
            edit.from_mesh(obj.data)
            edit.verts.ensure_lookup_table()
            bmesh.ops.delete(edit,geom=[edit.verts[i] for i in remove],context="VERTS")
            edit.to_mesh(obj.data)
            edit.free()
        obj.data.update()
        moved += len(relocate)
        hidden_grass += len(remove)
    return {"reprojected_actual_soft_roots":moved,"removed_grass_from_solid_footprint":hidden_grass,
            "woody_conflicts":woody_conflicts,"roots_no_ground":unsupported}


def apply(scene):
    manifest = read(HERE / "构件源回执.json")
    if KIT.is_file() and sha(KIT)!=manifest["kit_sha256"]:
        raise ValueError("岭南堂旧校准资产指纹不符")
    if scene.get(TAG):
        return review(scene)
    originals = native(scene)
    keys = {r["id"] for r in manifest["components"]}
    if keys & {cid(o) for o in scene.objects}:
        raise ValueError("已追加部分岭南堂接合件，需要从未修改的局部场地重试")
    land = terrace_ground(scene,originals)
    soft = affected_points(scene,land)
    parts = imported(scene)
    print("lingnan selected parts and point carriers", len(parts), len(soft), flush=True)
    if {cid(o) for o in parts.values()} != keys:
        raise ValueError("原入口弧阶、超泉和铺装未完整追加")
    paving = local_appearance(parts["south/brick"].material_slots[0].material)
    reports = []
    for key, plans in ((GROUND,("north","fountain")),(ROAD,("north","fountain")),(WATER,("water",))):
        reports.append(rewrite(originals[key],plans,paving))
        print("lingnan changed", reports[-1], flush=True)
    touch(scene)
    cradle = regional_ground(land,(111.,344.,134.,387.))
    south = {cid(o):drape(o,cradle) for o in paving_faces(parts)}
    touch(scene)
    vegetation = reset_roots(scene,soft,land,paving_faces(parts))
    if WATER_PROP not in scene:
        scene[WATER_PROP] = True
    if JETS_PROP not in scene:
        scene[JETS_PROP] = False
    add_driver(scene,parts["pool/static-water"],WATER_PROP)
    add_driver(scene,parts["pool/demonstration"],JETS_PROP)
    scene[TAG] = manifest["kit_sha256"]
    scene.frame_set(scene.frame_current)
    out = review(scene)
    out.update(mesh_operations=reports, southern_paving=south, tree_and_groundcover=vegetation)
    return out


def review(scene):
    manifest = read(HERE / "构件源回执.json")
    expected = {r["id"] for r in manifest["components"]}
    objects = {cid(o):o for o in scene.objects if cid(o) in expected}
    if expected != objects.keys() or scene.get(TAG) != manifest["kit_sha256"]:
        return {"passed":False,"missing_components":sorted(expected-objects.keys())}
    ground = native(scene)
    o = objects[PREFIX+"north/curved-steps"]
    step_points = [cast(o,world_uv(u,20.40)) for u in (-3.3,-2.7,0.,2.7,3.3)]
    outer_points = [canopy_cast([ground[GROUND],ground[ROAD]],world_uv(u,mouth(u)+.025)) for u in (-4.7,-2.6,0.,2.6,4.7)]
    lake_height = cast(objects[PREFIX+"pool/static-water"],CENTER)
    old_water_cleared = cast(ground[WATER],CENTER) is None
    new_ground_cleared = cast(ground[GROUND],CENTER) is None
    return {"passed":all(z is not None for z in step_points+outer_points) and lake_height is not None
                     and abs(lake_height-13.83352)<.0001 and old_water_cleared and new_ground_cleared,
            "north_stone_top":step_points,"north_outer_approach":outer_points,"fountain_opening_cleared":new_ground_cleared,
            "old_flat_water_cleared":old_water_cleared,"fountain_static_height_m":lake_height,
            "nozzle_count":int(objects[PREFIX+"pool/nozzles"].get("count",0)),
            "component_ids":sorted(objects),"kit_sha256":manifest["kit_sha256"]}
