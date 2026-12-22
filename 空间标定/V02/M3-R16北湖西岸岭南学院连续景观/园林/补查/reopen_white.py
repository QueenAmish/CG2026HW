"""Open the R16 white-model file read-only and identify visible fixed geometry."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
R16=HERE.parents[1]
WHITE=R16/"北湖西侧岭南学院_连续白模R16.blend"
WINDOWS={"北草地":(120,432,149,478), "北阶庭":(116,415,148,432),
         "伍沾德西":(53,439,73,489), "蓝白顶待核区":(43,474,58,488), "超泉往北":(103,338,139,386)}
FIXED=re.compile(r"lamp|lantern|statue|marker|sign|bench|plinth|guardian|light|curb|pillar|steps|"
                 r"灯|狮|石刻|雕塑|雕像|碑|铭|座椅|牌|花坛|台阶|界桩",re.I)
VEGETATION=re.compile(r"tree|crown|grass|shrub|palm|leaf|canopy|草|棕|树|叶|灌",re.I)
CONTROLS={
    "北庭暗斑候选":(134.1,432.6), "北草地低地A":(132,447), "北草地低地B":(135,458),
    "北草地低地C":(135,471), "北草地东边":(145,449), "北湖横路":(139,484),
    "西纵廊中段":(57.0,447.35), "西纵廊西门岔口":(61.15,467.1), "西纵廊北段":(64.33,482.15),
    "西门承托区":(65.8,467.6), "西门阶外":(69.93,469.15),
    "蓝白顶核心":(49,481), "蓝白顶东边":(54,483),
    "南步道A":(120.5,354.5), "南步道B":(121.5,361), "南步道C":(122.6,367.4),
    "南步道D":(124.6,376.7), "超泉中心":(113.633195,334.663726),
}


def digest(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def obj_id(obj):
    return next((obj[key] for key in ("component_id", "r16_component_id", "role", "asset_id") if obj.get(key)),None)


def footprint(obj):
    all_points=[obj.matrix_world @ Vector(p) for p in obj.bound_box]
    mins=[min(p[i] for p in all_points) for i in range(3)]
    maxs=[max(p[i] for p in all_points) for i in range(3)]
    return mins,maxs


def in_region(bounds, xy):
    return bounds[0]<=xy[0]<=bounds[2] and bounds[1]<=xy[1]<=bounds[3]


def model_inventory(scene):
    hits={k:[] for k in WINDOWS}
    other={k:Counter() for k in WINDOWS}
    for obj in scene.objects:
        if obj.type not in {"MESH","LIGHT","CURVE"} or obj.hide_render or not obj.visible_get():
            continue
        if obj.type=="MESH":
            if not obj.data.polygons:
                continue
            low,high=footprint(obj)
        else:
            low,high=list(obj.matrix_world.translation),list(obj.matrix_world.translation)
        center=[.5*(a+b) for a,b in zip(low,high,strict=True)]
        dims=[b-a for a,b in zip(low,high,strict=True)]
        names=f"{obj.name} {obj_id(obj)}"
        if VEGETATION.search(names) and not FIXED.search(names):
            kind="vegetation"
        elif FIXED.search(names) or obj.type=="LIGHT":
            kind="named_fixed_geometry_or_light"
        elif dims[0]<=14 and dims[1]<=14 and .15<=dims[2]<=9:
            kind="unnamed_local_mesh"
        else:
            continue
        for region,bounds in WINDOWS.items():
            if not in_region(bounds,center):
                continue
            other[region][kind] += 1
            if kind=="vegetation" or obj.type=="LIGHT":
                continue
            hits[region].append({"name":obj.name,"id":obj_id(obj),"part_id":obj.get("part_id"),
                                 "classification":kind,"bbox_min":low,"bbox_max":high,
                                 "collections":[c.name for c in obj.users_collection]})
    return hits,other


def rays(scene):
    graph=bpy.context.evaluated_depsgraph_get()
    result={}
    for name,(x,y) in CONTROLS.items():
        hit, xyz, normal, face, obj, matrix=scene.ray_cast(graph,Vector((x,y,80)),Vector((0,0,-1)),distance=100.)
        row={"xy_m":[x,y],"hit":bool(hit)}
        if hit:
            row.update({"display_z_m":float(xyz.z),"hit_object":obj.name,"component_id":obj_id(obj),
                        "face_index":face,"normal_z":float(normal.z)})
        result[name]=row
    return result


if __name__=="__main__":
    if Path(bpy.data.filepath).resolve()!=WHITE.resolve():
        raise ValueError("Expected the named R16 white model as process input.")
    scene=bpy.context.scene
    objects, counts=model_inventory(scene)
    metadata={"file":WHITE.name,"sha256":digest(WHITE),"blender":bpy.app.version_string,
              "windows_xy_m":WINDOWS,"object_centres_by_class":counts,"small_objects":objects,
              "vertical_scene_rays":rays(scene),
              "method":"Read current view-layer visible mesh bounds and point rays without writing the scene."}
    (HERE/"保存件小品与地表回读.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Audited white model",metadata["sha256"],counts,flush=True)
