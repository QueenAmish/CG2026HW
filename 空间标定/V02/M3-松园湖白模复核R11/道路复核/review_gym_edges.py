"""Reopen a local save and verify the 369 west and southeast ground contacts."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gym_edges as edges
import street_detail as street

SOURCE = HERE.parent / "工作" / "试装配.blend"
COPY = HERE / "取证暂存" / "369两夹道复验保存件.blend"
PRESERVED = ("369-W-external-stairs", "369-W-stair-columns", "369-west-athlete-step",
             "369-W-grade-door", "369-W-plinth-wall", "369-L1-main-slab")
CAMERAS = ("49_西夹道横道", "50_东球场过街口")


def finger(obj):
    data = sha256(street.xyz(obj).tobytes())
    data.update(street.triangles(obj).tobytes())
    return data.hexdigest()


def accepted(scene):
    return {cid: finger(edges.pick(scene,cid)) for cid in PRESERVED}


def plan_rays(support):
    x0,y0,x1,y1 = edges.EAST_BOX
    u0,v0,u1,v1 = edges.EAST_RETURN
    xx = np.linspace(x0-.6, x1+.6, 133)
    yy = np.linspace(y0-.6, y1+.6, 59)
    sample = [(float(x), float(y)) for x in xx for y in yy]
    sample.extend((float(x),float(y)) for x in np.linspace(u0-.14,u1+.14,41)
                  for y in np.linspace(v0-.4,v1-.08,55))
    hits = [support.at(x,y) for x,y in sample]
    return sample, hits


def compare_ground(before, after):
    points, a = before
    b = after[1]
    changes = []
    voids = []
    z_error = []
    before_soft = 0
    for (x,y), one,two in zip(points,a,b,strict=True):
        if one is None or two is None:
            voids.append((x,y,one,two))
            continue
        inside = any(x0 < x < x1 and y0 < y < y1 for x0,y0,x1,y1 in (edges.EAST_BOX,edges.EAST_RETURN))
        before_soft += int(inside and one[1] == 10)
        if one[1:] != two[1:]:
            changes.append((x,y,one[1],two[1]))
            assert inside and one[1] == 10 and two[1] == 14 and one[2] == two[2]
        z_error.append(abs(one[0]-two[0]))
    assert not voids and max(z_error) <= .002
    assert 0 < len(changes) <= before_soft
    assert before_soft-len(changes) <= 2
    return {"rays": len(points), "rays_through_void": len(voids), "original_soft_in_window": before_soft,
            "soft_to_hard_hits": len(changes), "soft_hits_remaining_in_window": before_soft-len(changes),
            "max_z_error_m": max(z_error), "unchanged_surroundings_in_ring": True}


def support_check(scene, surface):
    staircase = edges.mesh_bvh(edges.pick(scene, "369-W-external-stairs"))
    test = {}
    for sign, label in [(-1,"SOUTH"), (1,"NORTH")]:
        key = edges.PREFIX+"W-LOWER-FOOTING-"+label
        footing = edges.mesh_bvh(edges.pick(scene,key))
        seat, burial = [], []
        for u in np.linspace(-47.42,-44.84,7):
            for v in sign*np.linspace(8.16,16.0,51):
                ground_z = surface.at(*edges.xy(u,v))[0]
                underside = edges.height(staircase,u,v,0,1)
                bottom = edges.height(footing,u,v,0,1)
                upper = edges.height(footing,u,v,22,-1)
                assert all(z is not None for z in (bottom,upper,underside))
                seat.append(upper-underside)
                burial.append(ground_z-bottom)
        assert min(seat) > .03 and min(burial) > .025
        test[label] = {"measured_support_rays":len(seat), "min_overlap_with_accepted_stair_m":min(seat),
                       "min_embed_in_visible_terrain_m":min(burial), "floating_air_intervals":0}
        approach = edges.mesh_bvh(edges.pick(scene,edges.PREFIX+"W-TOE-TREADS-"+label))
        start,end = edges.APPROACH_V
        centers = [start+(i+.5)*(end-start)/edges.APPROACH_STEPS for i in range(edges.APPROACH_STEPS)]
        max_rise = []
        for u in np.linspace(-47.20,-45.82,11):
            first = surface.at(*edges.xy(u,sign*(start-.035)))[0]
            last = edges.height(staircase,u,sign*8.17,18,-1)
            levels = [edges.height(approach,u,sign*v,18,-1) for v in centers]
            assert all(z is not None for z in levels)
            clean_risers = np.diff([first,*levels,last])
            assert min(clean_risers) > -.006 and max(clean_risers) < .20, (label,u,clean_risers)
            max_rise.append(max(clean_risers))
        test[label]["approach_lines"] = len(max_rise)
        test[label]["approach_max_rise_m"] = max(max_rise)
    return test


def entrance_checks(scene, obstacles):
    top = edges.mesh_bvh(edges.pick(scene, edges.PREFIX+"W-THRESHOLD-REVEAL"))
    check = [edges.height(top, -44.64, v, 9.03, -1) for v in np.linspace(-3.20,3.20,25)]
    assert all(z is not None and abs(z-8.706) < .001 for z in check)
    front = Vector((edges.C, edges.S, 0))
    clear = []
    for a,b in [(-2.99,-1.39), (1.39,3.13)]:
        for v in np.linspace(a,b,17):
            for z in [8.78,9.25,9.8,10.42]:
                start = edges.world(-44.89,v,z)
                for identity,mesh in obstacles.items():
                    p,*_ = mesh.ray_cast(start,front,4.0)
                    if p is not None:
                        raise AssertionError(f"西门走线被挡 V={v}, Z={z}, 构件={identity}")
                clear.append((v,z))
    screen = edges.mesh_bvh(edges.pick(scene, edges.PREFIX+"W-RECESS-SCREEN"))
    blocked = []
    for v in [-1.18,-.65,0.,.65,1.18]:
        for z in [8.96,9.9,10.96]:
            p,*_ = screen.ray_cast(edges.world(-44.86,v,z),front,4.0)
            assert p is not None
            blocked.append(edges.uv(p.x,p.y)[0]-edges.DOOR[0])
    hidden_baffle_ground = [edges.height(screen,-42.61,v,8.1,1)
                            for v in np.linspace(-1.35,1.35,13)]
    slab = edges.mesh_bvh(edges.pick(scene,"369-L1-main-slab"))
    pad = [edges.height(slab,-42.61,v,9.0,-1) for v in np.linspace(-1.35,1.35,13)]
    assert all(a is not None and b is not None and .006 < b-a < .025
               for a,b in zip(hidden_baffle_ground,pad,strict=True))
    return {"stone_threshold_rays":len(check), "two_open_sides_min_tested_width_m":[1.60,1.74],
            "passage_clearance_rays":len(clear), "blocked_center_views":len(blocked),
            "baffle_actual_recess_range_m":[min(blocked),max(blocked)],
            "baffle_existing_floor_support_rays":len(pad)}


def closed_meshes(scene):
    result = {}
    for obj in scene.objects:
        cid = obj.get("component_id","")
        if not cid.startswith(edges.PREFIX):
            continue
        use = Counter(tuple(sorted(key)) for p in obj.data.polygons for key in p.edge_keys)
        assert set(use.values()) == {2}, (cid,Counter(use.values()))
        result[cid] = {"vertices":len(obj.data.vertices), "faces":len(obj.data.polygons),
                       "open_edges":0}
    return result


def render(scene):
    folder = HERE / "预览"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    for name in CAMERAS:
        scene.camera = bpy.data.objects[name]
        scene.render.filepath = str(folder / (name + "接地复验.png"))
        bpy.ops.render.render(write_still=True)


def main():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    before = plan_rays(street.Supports(scene))
    original = accepted(scene)
    source_hash = street.digest(SOURCE)
    receipt = edges.apply(scene)
    assert receipt == edges.apply(scene)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(COPY), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(COPY))
    scene = bpy.context.scene
    after = street.Supports(scene)
    assert accepted(scene) == original
    assert street.digest(SOURCE) == source_hash
    obstacles = {cid:edges.mesh_bvh(edges.pick(scene,cid)) for cid in
                 ("369-W-grade-door", "369-W-plinth-wall", edges.PREFIX+"W-RECESS-SCREEN",
                  edges.PREFIX+"W-THRESHOLD-REVEAL")}
    record = {
        "status":"passed", "source":SOURCE.name, "source_sha256":source_hash,
        "saved_review":COPY.name, "saved_review_sha256":street.digest(COPY),
        "module_sha256":street.digest(HERE/"gym_edges.py"),
        "accepted_geometry_matching":original,
        "append_receipt":receipt, "west_lower_stairs":support_check(scene,after),
        "west_entrance":entrance_checks(scene,obstacles), "east_gap":compare_ground(before,plan_rays(after)),
        "closed_components":closed_meshes(scene),
        "camera_review":list(CAMERAS),
    }
    out = HERE / "体育馆两夹道保存件复验.json"
    out.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    print(json.dumps(record,ensure_ascii=False), flush=True)
    if "--render" in sys.argv:
        render(scene)


if __name__ == "__main__":
    main()
