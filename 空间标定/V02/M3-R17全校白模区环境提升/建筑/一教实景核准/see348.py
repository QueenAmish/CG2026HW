"""Controlled L02 stills from the complete 348 library and saved nearby campus geometry."""

import gzip
import json
from pathlib import Path
import sys
import time

import bmesh
import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
sys.path[:0] = [str(HERE), str(STAGE)]
from audit348 import SOURCE, sha
import director17 as director
from teaching348 import ARCHIVE, CODE, NEUTRAL, PROFILE, apply

LOCAL_XY = (95., 222., 173., 337.)
TREE_XY = (113., 247., 143., 322.)
GROUND = STAGE / "实景精修/装配/南校园地表与景观.blend"
STATION = STAGE / "工作/精修/站位初样/L02_实景初检.json"
NEARBY = STAGE / "实景精修/装配/实网格/000051.blend"
OUT = HERE / "同机位"


def json_file(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def within(bounds, area=LOCAL_XY):
    x1,y1,x2,y2 = area
    a,b = bounds
    return a[0] <= x2 and b[0] >= x1 and a[1] <= y2 and b[1] >= y1


def selectors(scene, path, names=None, predicate=None):
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        selected.objects = [name for name in available.objects if (name in names if names is not None else predicate(name))]
    for obj in selected.objects:
        if obj:
            scene.collection.objects.link(obj)
    return [obj for obj in selected.objects if obj]


def saved_trees(scene):
    proposals = json_file(STAGE/"园林/接地复筛/tree_candidates.json")["proposed"]
    rows = [row for row in proposals if within([row["xy_z_m"],row["xy_z_m"]],TREE_XY)]
    hosts = {f"R17 · {row['district']} · {row['form']} · " for row in rows if row["visual_band"] != "hero"}
    heroes = {f"R17 · {row['label']}" for row in rows if row["visual_band"] == "hero" and row.get("label")}
    loaded = selectors(scene,GROUND,predicate=lambda name: name in heroes or any(name.startswith(s) for s in hosts))
    tree_ids = []
    for obj in loaded:
        identities = list(obj.get("r17_tree_ids", ()))
        if obj.type == "EMPTY" and obj.get("r17_tree_id"):
            tree_ids.append(obj["r17_tree_id"])
            continue
        if obj.type != "MESH" or len(identities) != len(obj.data.vertices):
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        extras = [i for i,v in enumerate(obj.data.vertices) if not within([v.co,v.co],TREE_XY)]
        excepted = set(extras)
        remaining = [key for i,key in enumerate(identities) if i not in excepted]
        if not remaining:
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        if extras:
            edit = bmesh.new()
            edit.from_mesh(obj.data)
            edit.verts.ensure_lookup_table()
            bmesh.ops.delete(edit,geom=[edit.verts[i] for i in extras],context="VERTS")
            edit.to_mesh(obj.data)
            edit.free()
            obj.data.update()
        obj["r17_tree_ids"] = remaining
        tree_ids.extend(remaining)
    assert tree_ids, [obj for obj in loaded if obj]
    return tree_ids


def context(scene):
    ground_rows = json_file(STAGE / "工作/环境构件索引.json.gz")
    special = ("CAMPUS/R05/PAVING/", "CAMPUS/R06/ENTRY/000291")
    indexed = {r["name"] for r in ground_rows if r["visible"] and r.get("bounds") and within(r["bounds"])
               and (r["id"].startswith("CAMPUS/TERRAIN/") or r["id"].startswith(special))}
    local = selectors(scene, GROUND, names=indexed)
    tile_names = {r["name"] for r in ground_rows if r["id"].startswith("CAMPUS/TERRAIN/")}
    assert sum(o.name in tile_names for o in local) >= 2, [o.name for o in local]

    with bpy.data.libraries.load(str(NEARBY), link=True) as (available, selected):
        assert "R17_Out_000051" in available.collections
        selected.collections = ["R17_Out_000051"]
    scene.collection.children.link(selected.collections[0])

    records = json_file(director.ASSET.parent / "现场落位.json")["objects"]
    nearby_points = [row for row in records if within([row["position"],row["position"]])]
    tail = {row["id"][-8:] for row in nearby_points}
    furniture = selectors(scene, director.ASSET, predicate=lambda name: name.rsplit(" ",1)[-1] in tail)
    tree_ids = saved_trees(scene)
    return {"ground_components": [str(o.get("component_id") or o.name) for o in local], "saved_local_tree_ids":tree_ids,
            "public_object_ids": [str(o.get("component_id") or o.name) for o in furniture],
            "nearby_051_sha256": sha(NEARBY), "grounds_sha256": sha(GROUND)}


def setup(scene, station):
    data = bpy.data.cameras.new("原L02工程镜头")
    camera = bpy.data.objects.new("西阶L02同向材料复核", data)
    scene.collection.objects.link(camera)
    camera.matrix_world = Matrix(station["projection"])
    data.lens = station["lens"]
    data.clip_start = .05
    data.clip_end = 1000.
    scene.camera = camera
    for graph in bpy.data.node_groups:
        if graph.bl_idname != "GeometryNodeTree":
            continue
        node = graph.nodes.get("R17_ACTIVE_VIEW")
        if node and not graph.library:
            view_socket = node.inputs.get("Object")
            if view_socket:
                view_socket.default_value = camera

    director.sky17.install(scene)
    director.import_groups(scene, director.SKY, [director.GROUP], world=True)
    director.sky17.exposure(scene)
    scene[director.indoor17.CAMERA_SWITCH] = 1
    result = director.indoor17.apply(scene,[CODE])
    solar = director.sky17.look(scene, station["phase"], station["cloud"])
    scene["场地 · 铺面湿润"] = .13
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 9
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .045
    scene.cycles.max_bounces = 6
    scene.cycles.transmission_bounces = 5
    scene.cycles.sample_clamp_indirect = 7.
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x,scene.render.resolution_y = 640,400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.render.use_persistent_data = False
    scene.view_layers[0].update()
    return camera, result, solar


def main():
    start = time.monotonic()
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    station = json_file(STATION)
    surroundings = context(scene)
    camera, lighting, solar = setup(scene, station)
    matrix = [list(row) for row in camera.matrix_world]
    context_ids = sorted((obj.name, obj.hide_render) for obj in scene.objects)
    print("L02 ready",len(context_ids),surroundings,director.mem(),flush=True)
    images = []
    for profile, filename in ((None,"L02-现用签名.png"), (ARCHIVE,"L02-同址早期资料柱色.png"),
                              (NEUTRAL,"L02-现状待核灰面.png")):
        assert [list(row) for row in camera.matrix_world] == matrix
        assert sorted((obj.name,obj.hide_render) for obj in scene.objects) == context_ids
        if profile:
            scene[PROFILE] = profile
            assert apply(scene,CODE)["passed"]
        scene.render.filepath = str(OUT/filename)
        bpy.ops.render.render(write_still=True)
        images.append({"name": filename, "profile": profile, "sha256": sha(OUT/filename)})
    note = {"passed": True, "station": "L02", "original_station_sha256": sha(STATION),
            "projection": matrix, "lens_mm": camera.data.lens,"image_size":[640,400],
            "source_sha256": sha(SOURCE), "entry_sha256": sha(HERE/"teaching348.py"),
            "shared_nearby_context": surroundings, "context_objects_in_view_scene": len(context_ids),
            "cloud": station["cloud"], "solar": solar, "interior": lighting,
            "note": "保留原 L02 镜头、完整一教室内外、实际公共地表、西阶铺面及邻栋。所有样张只改变一教的有效材质绑定。原站位含远景全部分区与更广植被。",
            "images": images, "seconds": round(time.monotonic()-start,2)}
    (OUT/"L02-样张来源和相机.json").write_text(json.dumps(note,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()
