"""Read the fixed R10 file and test the independent R11 Shansi display pieces."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R10 = V02/"M3-松园湖精修R10"/"松园湖_实景样板R10.blend"
MANIFEST = V02/"全校高精度白模"/"批次19"/"000287_善思堂"/"model.json"
EXPECTED = "974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"
sys.path.insert(0,str(HERE))
from hall_repair import LOCAL, PART, PREFIX, LEVELS, WORLD, key, local_bounds, apply


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def mesh_hash(objects):
    out = {}
    for obj in objects:
        signature = hashlib.sha256()
        for group,field,components,dtype in (
            (obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
            (obj.data.polygons,"loop_total",1,np.int32)
        ):
            values = np.empty(len(group)*components,dtype=dtype)
            group.foreach_get(field,values)
            signature.update(memoryview(values))
        signature.update(np.asarray(obj.matrix_world,dtype=np.float32).tobytes())
        out[key(obj)] = signature.hexdigest()
    return out


def tree(objects):
    coords,polys,keys = [],[],[]
    for obj in objects:
        count = len(coords)
        coords.extend(tuple(obj.matrix_world@v.co) for v in obj.data.vertices)
        polys.extend(tuple(count+i for i in face.vertices) for face in obj.data.polygons)
        keys.extend([key(obj)]*len(obj.data.polygons))
    return BVHTree.FromPolygons(coords,polys),keys


def path_clear(new_objects):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    probe,index = tree(new_objects)
    wanted = {"campus_arc_to_l2","main_foyer_to_M203","level1_lake_platform"}
    measurements = {}
    for row in manifest["paths"]:
        ident = row["id"]
        if ident not in wanted and not ident.startswith("east_secondary."):
            continue
        hits = []
        count = 0
        route = [Vector(p) for p in row["points"]]
        for i,(a,b) in enumerate(zip(route,route[1:])):
            direction = b-a
            perpendicular = Vector((-direction.y,direction.x,0)).normalized()
            if direction.length<1e-6:
                continue
            for width in (-.249,0,.249):
                for height in (.30,.92,1.46,1.92):
                    start = a+perpendicular*width+Vector((0,0,height))
                    h,_,j,_ = probe.ray_cast(start,direction.normalized(),direction.length)
                    count += 1
                    if h is not None:
                        hits.append({"segment":i,"component":index[j],"world_xyz":list(h)})
        measurements[ident] = {"test_rays":count,"new_obstacles":hits}
    return measurements


def support_checks(by):
    arc_low,_ = tree([by["lake.arc.round_landing"]])
    arc_high,_ = tree([by["lake.arc.supporting_deck"]])
    result = {"V_brace_connections":[],"east_stair_fascia":[]}
    for i in (1,2):
        ob = by[PREFIX+f"lake.brace.plate-{i}"]
        low = Vector(ob["lower_anchor_local"])
        high = Vector(ob["upper_anchor_local"])
        floor,_,_,_ = arc_low.ray_cast(WORLD@(low+Vector((0,0,.47))),(0,0,-1),.9)
        under,_,_,_ = arc_high.ray_cast(WORLD@(high-Vector((0,0,.53))),(0,0,1),.9)
        plate,_ = tree([ob])
        bottom_inset = low.lerp(high,.015)
        pad_hit,_,_,_ = plate.ray_cast(WORLD@(bottom_inset-Vector((0,0,.55))),(0,0,1),.80)
        head_hit,_,_,_ = plate.ray_cast(WORLD@(high+Vector((0,0,.75))),(0,0,-1),.85)
        result["V_brace_connections"].append({
            "id":key(ob),"lower_local_xyz":list(low),"upper_local_xyz":list(high),
            "member_to_floor_datum_gap_m":abs(low.z-floor.z) if floor else None,
            "lower_section_embeds_in_floor_m":round(floor.z-pad_hit.z,5) if floor and pad_hit else None,
            "upper_anchor_inside_slab_m":round(high.z-under.z,5) if under else None,
            "visible_member_bears_on_slab_m":round(head_hit.z-under.z,5) if head_hit and under else None,
        })
    for i,(level,_) in enumerate(LEVELS[:-1],1):
        new = by[PREFIX+f"east.folded-stair-opaque-fascia.{i}"]
        local_min,_ = local_bounds(new)
        supports = [obj for ident,obj in by.items() if ident.startswith(f"stairs.east.{level}.run1.step")]
        overlap = [local_bounds(obj)[1][0]-local_min[0] for obj in supports]
        side,_ = tree([new])
        seats = []
        for obj in supports:
            low,high = local_bounds(obj)
            x,y,z = 41.62,(low[1]+high[1])*.5,high[2]
            underside,_,_,_ = side.ray_cast(WORLD@Vector((x,y,z-.61)),(0,0,1),.615)
            if underside is not None:
                seats.append(z-underside.z)
        result["east_stair_fascia"].append({"id":key(new),"checked_treads":len(supports),
               "continuous_footprint_overlap_m":min(overlap),"all_intersect_outer_rim":all(v>0 for v in overlap),
               "seat_rays":len(seats),"min_vertical_overlap_m":min(seats,default=None)})
    return result


def preview(scene, selected, output):
    for obj in scene.objects:
        if obj.type=="MESH" and obj.get("part_id")!=PART:
            obj.hide_render=True
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x,scene.render.resolution_y=720,450
    scene.render.resolution_percentage=100
    output.mkdir(exist_ok=True)
    for name in selected:
        scene.camera=bpy.data.objects[name]
        scene.render.filepath=str(output/f"{name}.png")
        bpy.ops.render.render(write_still=True)


def orthogonal_sheets(scene, output):
    output.mkdir(exist_ok=True)
    for obj in scene.objects:
        if obj.type=="MESH" and obj.get("part_id")!=PART:
            obj.hide_render=True
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    if "paint.sl" in bpy.context.preferences.studio_lights:
        scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (.83,.84,.82)
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (.80,.82,.81)
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 1.24
    scene.display.shading.curvature_valley_factor = .90
    scene.display.shading.show_shadows = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x,scene.render.resolution_y=780,515
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    mesh_camera = bpy.data.cameras.new("386 exterior check")
    camera = bpy.data.objects.new("386 exterior check",mesh_camera)
    scene.collection.objects.link(camera)
    scene.camera = camera
    mesh_camera.type="ORTHO"
    mesh_camera.ortho_scale=83.0
    mesh_camera.clip_end=300
    for mark,position in {
        "南":(25,-100,21.0),"东":(133,17,21.0),"北":(25,114,21.0),"西":(-98,17,21.0),
    }.items():
        camera.location=WORLD@Vector(position)
        camera.rotation_euler=((WORLD@Vector((25,17,21.0)))-camera.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(output/f"立面_{mark}.png")
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    saved = digest(R10)
    if saved!=EXPECTED:
        raise ValueError(f"R10 input hash differs: {saved}")
    bpy.ops.wm.open_mainfile(filepath=str(R10))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    original = [obj for obj in scene.objects if obj.type=="MESH" and obj.get("part_id")==PART]
    fingerprint = mesh_hash(original)
    lighting = {obj.name:tuple(tuple(row) for row in obj.matrix_world) for obj in scene.objects if obj.type=="LIGHT"}
    result = apply(scene)
    current = {key(obj):obj for obj in scene.objects if obj.type=="MESH" and obj.get("part_id")==PART}
    extension = [current[ident] for ident in result["new_components"]]
    result["source_sha256"] = saved
    result["source_sha256_after"] = digest(R10)
    result["saved_source_mesh_and_transform_unchanged"] = fingerprint == mesh_hash(original)
    result["light_transform_unchanged"] = lighting=={obj.name:tuple(tuple(row) for row in obj.matrix_world)
                                                     for obj in scene.objects if obj.type=="LIGHT"}
    result["approved_routes"] = path_clear(extension)
    result["new_supports"] = support_checks(current)
    if "--reopen" in args:
        work = HERE/"取证暂存"
        work.mkdir(exist_ok=True)
        target = work/"386_外壳独立复核.blend"
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(target))
        bpy.context.view_layer.update()
        scene = bpy.context.scene
        reread = {key(obj):obj for obj in scene.objects if obj.type=="MESH" and obj.get("part_id")==PART}
        result["reopened_sha256"] = digest(target)
        originals = [reread[k] for k in result["hidden_originals"]]
        states = {obj:obj.hide_get() for obj in originals}
        try:
            for obj in originals:
                obj.hide_set(False)
            bpy.context.view_layer.update()
            result["reopened_frozen_source_matches"] = fingerprint == mesh_hash([reread[k] for k in fingerprint])
        finally:
            for obj,visible in states.items():
                obj.hide_set(visible)
            bpy.context.view_layer.update()
        result["reopened_routes"] = path_clear([reread[ident] for ident in result["new_components"]])
        result["reopened_supports"] = support_checks(reread)
    (HERE/"善思堂外壳回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SHANSI",len(result["new_components"]),result["north_roof_upper_finish_faces"],
          {k:len(v["new_obstacles"]) for k,v in result["approved_routes"].items()},
          result["new_supports"],flush=True)
    if not result["saved_source_mesh_and_transform_unchanged"] or not result["light_transform_unchanged"]:
        raise RuntimeError("The hall display changed an original mesh or the lighting")
    if any(row["new_obstacles"] for row in result["approved_routes"].values()):
        raise RuntimeError("A new display element intersects an existing walking envelope")
    if "--reopen" in args and not result["reopened_frozen_source_matches"]:
        raise RuntimeError("A source hall transform or mesh changed after round trip")
    if "--preview" in args:
        preview(scene,["04_善思堂南门","01_松园湖与善思堂","16_善思堂湖岸俯视"],HERE/"取证暂存")
    if "--orthogonal" in args:
        orthogonal_sheets(scene,HERE/"四向白模复验")


if __name__=="__main__":
    main()
