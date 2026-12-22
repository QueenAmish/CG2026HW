"""Take the three actual R09 buildings, including interiors and active site revisions."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_io import BASE, CONFIG, DATA, ORIGINAL, ROOT, SOURCE, WORK, digest, read, write


def load_collection(file, name):
    with bpy.data.libraries.load(str(file), link=False) as (src,dst):
        if name not in src.collections:
            raise ValueError(f"{file.name} 缺少 {name}")
        dst.collections = [name]
    return dst.collections[0]


def attach(parent, name):
    col = bpy.data.collections.new(name)
    parent.children.link(col)
    return col


def main():
    WORK.mkdir(exist_ok=True)
    receipt = read(SOURCE/"R09交付位置.json")
    if digest(ORIGINAL) != receipt["scene_sha256"] or not receipt["unpacked_and_reopened"]:
        raise ValueError("R09 场景偏离交付指纹")
    index = read(SOURCE/"R09场景装配索引.json")
    records = {r["part_id"][-6:]: r for r in read(SOURCE/"建筑装配清单.json")["detailed"]}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    campus = attach(scene.collection, "01 · 建筑与室内")
    scope = {}
    for part, (number, label) in CONFIG["parts"].items():
        row = records[part]
        data = read(SOURCE/"装配记录"/f"{part}.json")
        asset = SOURCE/row["asset"]
        if digest(asset) != data["asset_sha256"]:
            raise ValueError(f"建筑库指纹错误 {part}")
        stamp = ROOT.parents[2] / row["manifest"]
        original = read(stamp)
        wrapper = attach(campus, f"{number} · {label}")
        wrapper["part_id"] = row["part_id"]
        wrapper["entity_id"] = row["entity_id"]
        wrapper["geometry_revision"] = row["geometry_revision"]
        edit = index["local_exterior_overrides"].get(part)
        exterior = load_collection(ORIGINAL,edit["name"]) if edit else load_collection(asset, data["exterior"])
        interior = load_collection(asset, data["interior"])
        for group in (exterior, interior):
            if group.get("part_id") != row["part_id"]:
                raise ValueError(f"室外内身份不同 {group.name}")
            group.hide_render = False
            group.hide_viewport = False
            wrapper.children.link(group)
        if any(obj.get("component_id") == "site.lake_surface_near_386" for obj in exterior.all_objects):
            raise ValueError("旧近岸水面仍然存在")
        scope[part] = {"number":number,"name":label,"part_id":row["part_id"],"entity_id":row["entity_id"],
                       "geometry_revision":row["geometry_revision"],"wrapper":wrapper.name,
                       "exterior_name":exterior.name,"interior_name":interior.name,"source_footprint_revision":edit,
                       "asset_sha256":data["asset_sha256"],"original_model_sha256":data["source_sha256"],
                       "interior_objects":len(interior.all_objects),"exterior_objects":len(exterior.all_objects),
                       "rooms":len(original["rooms"]),"levels":original["levels"],
                       "room_records":[{k:r[k] for k in ("id","name","use","state","level","bounds_xy_m","bounds_uv","polygon_uv","placement_state") if k in r}
                                       for r in original["rooms"]],"manifest_sha256":digest(stamp)}
        print("SOURCE",part,"exterior",len(exterior.all_objects),"interior",len(interior.all_objects),flush=True)
    road = attach(scene.collection, "02 · 松园路原铺石")
    west,south,east,north = CONFIG["terrain_context_bounds"]
    road_names = [name for name, bounds in index["render_spatial_index"]["environment_objects"].items()
                  if name.startswith("松园路 · 石板") and bounds[2]>=west and bounds[0]<=east
                  and bounds[3]>=south and bounds[1]<=north]
    with bpy.data.libraries.load(str(ORIGINAL),link=False) as (src,dst):
        dst.objects = road_names
    selected = []
    for item in dst.objects:
        road.objects.link(item)
        selected.append({"name":item.name,"feature_id":item.get("feature_id"),"materials":[slot.name for slot in item.material_slots]})
    bpy.context.view_layer.update()
    bpy.ops.object.make_local(type="ALL")
    bpy.context.view_layer.update()
    for part, rec in scope.items():
        col = bpy.data.collections[rec["wrapper"]]
        meshes = [o for o in col.all_objects if o.type=="MESH"]
        if not meshes or any(o.library or o.data.library for o in meshes):
            raise ValueError(f"仍有外链建筑几何 {part}")
        rec["object_count"] = len(col.all_objects)
        rec["vertices"] = sum(len(o.data.vertices) for o in meshes)
        rec["mesh_count"] = len(meshes)
        rec["controls"] = []
        for obj in sorted(meshes,key=lambda o:o.name)[::max(1,len(meshes)//62)]:
            rec["controls"].append({"component":obj.get("component_id",obj.name),
                                    "world_xyz":list(obj.matrix_world @ obj.data.vertices[0].co)})
        rec["light_candidates"] = []
        for obj in meshes:
            code = obj.get("component_id","")
            if any(t in code.casefold() for t in ("light","pendant","lamp","downlight","luminaire")) or any(
                    t in slot.name.lower() for t in ("light","opal") for slot in obj.material_slots):
                v = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
                rec["light_candidates"].append({"id":code,"materials":[slot.name for slot in obj.material_slots],
                                                "bounds":[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]]})
        print("GEOMETRY",part,rec["mesh_count"],rec["vertices"],"light cues",len(rec["light_candidates"]),flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    scene.name = "松园湖 R10 · 三栋原几何"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE),compress=True,relative_remap=False)
    write(DATA/"建筑与场地输入.json",{"r09_scene":receipt["scene_sha256"],"r09_archive":receipt["sha256"],
                                      "geometry":scope,"road_objects":selected,"raw_scene_sha256":digest(BASE)})
    print("CAMPUS",len(scene.objects),"links",len(bpy.data.libraries),"paving",selected,flush=True)


if __name__ == "__main__":
    main()
