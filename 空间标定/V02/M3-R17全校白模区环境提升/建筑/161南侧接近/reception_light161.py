"""Optional reception lights mounted on the three existing 161 overhead fittings."""

import gzip
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
sys.path[:0] = [str(HERE),str(STAGE),str(STAGE/"建筑/室内照明")]
import indoor17
from public17 import CLOCK
from south161 import BRICK_AXIS, CODE

COMPONENT = "L1-S-INFORMATION-DESK-AND-SEATING"
ROOM = "L1-SOUTH-LOBBY"
INDEX = STAGE/"实景精修/装配/构件定位/000283.json.gz"
GROUP = "R17.1 · 161 南门厅局部用灯"
SCOPE = "R171/000283/LOBBY/FIXTURE/"
USE_DAY = "照明 · 161 南门厅白天值守"
WATTS = (10.85,13.40,5.20)


def physical_source(scene, index_path, allow_editable):
    packed = bpy.data.collections.get(f"R17_In_{CODE}")
    if packed and any(obj.name in scene.objects for obj in packed.all_objects):
        with gzip.open(index_path,"rt",encoding="utf8") as stream:
            source = json.load(stream)
        if not source["part_id"].endswith(CODE):
            raise ValueError("The 161 reception needs its own compact component map")
        rows = [dict(zip(source["columns"],r,strict=True)) for r in source["parts"][f"R17_In_{CODE}"] if r[0]==COMPONENT]
        if len(rows)!=1:
            raise ValueError("Expected one registered 161 reception equipment range")
        r = rows[0]
        obj = scene.objects.get(r["mesh"])
        f0,f1 = r["face_start"],r["face_start"]+r["face_count"]
        v0,v1 = r["vertex_start"],r["vertex_start"]+r["vertex_count"]
        if not obj or f1>len(obj.data.polygons) or v1>len(obj.data.vertices):
            raise ValueError("The named 161 reception compact range is absent in this scene")
        return (obj,f0,f1,v0,v1,"packed")
    if allow_editable:
        obj = next((obj for obj in scene.objects if obj.get("component_id")==COMPONENT),None)
        if obj:
            return (obj,0,len(obj.data.polygons),0,len(obj.data.vertices),"editable")
    return None


def fittings(scene,index_path=INDEX,allow_editable=False):
    source = physical_source(scene,index_path,allow_editable)
    if source is None:
        return [],None
    obj,first,last,first_vertex,last_vertex,mode = source
    faces = []
    for p in obj.data.polygons[first:last]:
        center = obj.matrix_world@p.center
        n = (obj.matrix_world.inverted_safe().to_3x3().transposed()@p.normal).normalized()
        if not (14.10<center.z<14.22 and n.z<-.92 and .10<p.area<.34):
            continue
        if any(i<first_vertex or i>=last_vertex for i in p.vertices):
            raise ValueError("Packed 161 equipment has unexpected vertex ownership")
        u = Vector(BRICK_AXIS)
        v = Vector((-u.y,u.x,0.))
        vertices = [obj.matrix_world@obj.data.vertices[i].co for i in p.vertices]
        du,dv = ([p.dot(axis) for p in vertices] for axis in (u,v))
        size = (max(du)-min(du),max(dv)-min(dv))
        if not (.71<size[0]<.84 and .23<size[1]<.31):
            raise ValueError(f"The 161 overhead fitting has unexpected footprint {size}")
        faces.append({"component":COMPONENT,"array_represented_by":obj.name,"source_face":p.index-first,
                      "object_face":p.index,"point_m":[round(x,6) for x in center],"normal":[round(x,7) for x in n],
                      "lens_size_m":[round(x*.85,6) for x in size],"origin_m":[round(x,6) for x in center+n*.032],
                      "spacing_check_m":size,"purpose":"entry","room_id":ROOM,"state":"inferred_use_of_existing_fitting"})
    if len(faces)!=3:
        raise ValueError(f"Expected three saved 161 ceiling fittings, found {len(faces)}")
    return sorted(faces,key=lambda row:row["point_m"][0]),mode


def included(scene, row):
    rooms = {v.strip() for v in str(scene.get(indoor17.ROOM_FILTER,"")).split(",") if v.strip()}
    if rooms and not rooms & {ROOM,f"{CODE}/{ROOM}"}:
        return False
    camera = scene.camera and scene.get(indoor17.CAMERA_SWITCH,1)
    return not camera or indoor17.camera_order(scene,row) is not None


def wire(data, scene):
    driver = data.driver_add("energy").driver
    driver.type = "SCRIPTED"
    for label,key in (("period",CLOCK),("dayuse",USE_DAY)):
        var = driver.variables.new()
        var.name = label
        var.type = "SINGLE_PROP"
        target = var.targets[0]
        target.id_type = "SCENE"
        target.id = scene
        target.data_path = f'["{key}"]'
    driver.expression = f"{WATTS[0]:g}*dayuse if period<0.5 else ({WATTS[1]:g} if period<1.5 else {WATTS[2]:g})"
    assert driver.is_simple_expression


def group_in(scene):
    return next((col for col in scene.collection.children if col.get("r171_161_reception_lights")),None)


def apply(scene, code=CODE, index_path=None, allow_editable=False):
    if str(code)!=CODE:
        return {"applicable":False,"passed":True,"code":str(code)}
    rows,mode = fittings(scene,index_path or INDEX,allow_editable)
    group = group_in(scene)
    if not rows or not included(scene,rows[1]):
        if group:
            group.hide_render = True
        return {"applicable":False,"passed":True,"code":CODE,"lighting_instances":0,
                "reason":"The selected scene has no 161 interior in show scope"}
    indoor17.phase(scene,initialize=True)
    if USE_DAY not in scene:
        scene[USE_DAY] = 0
        scene.id_properties_ui(USE_DAY).update(min=0,max=1,default=0,description="日间实际有人值守时由分区显式打开")
    if group is None:
        group = bpy.data.collections.new(GROUP)
        group["r171_161_reception_lights"] = True
        scene.collection.children.link(group)
    group.hide_render = False
    existing = {obj.get("component_id"):obj for obj in group.objects}
    for i,row in enumerate(rows,1):
        identity = SCOPE+str(i)
        obj = existing.get(identity)
        if obj is None:
            light = bpy.data.lights.new(f"161 南门厅已建顶盒 {i}","AREA")
            light.shape = "RECTANGLE"
            light.color = (1.,.943,.842)
            light.spread = radians(112.)
            if hasattr(light,"use_custom_distance"):
                light.use_custom_distance = True
                light.cutoff_distance = 7.0
            wire(light,scene)
            obj = bpy.data.objects.new(f"161 南门厅顶盒配光 {i}",light)
            group.objects.link(obj)
        obj["component_id"] = identity
        obj["evidence_state"] = row["state"]
        obj["source_component_id"] = COMPONENT
        obj["source_face"] = row["source_face"]
        obj["room_id"] = ROOM
        obj.location = row["origin_m"]
        z = -Vector(row["normal"])
        x = Vector(BRICK_AXIS)
        x = (x-x.dot(z)*z).normalized()
        obj.rotation_euler = Matrix((x,z.cross(x),z)).transposed().to_euler()
        obj.data.size,obj.data.size_y = row["lens_size_m"]
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    return review(scene,code,index_path,allow_editable)


def review(scene,code=CODE,index_path=None,allow_editable=False):
    if str(code)!=CODE:
        return {"applicable":False,"passed":True,"code":str(code)}
    group = group_in(scene)
    rows,mode = fittings(scene,index_path or INDEX,allow_editable)
    if not rows or not group or group.hide_render:
        return {"applicable":False,"passed":True,"code":CODE,"lighting_instances":0}
    scene.view_layers[0].update()
    deps = bpy.context.evaluated_depsgraph_get()
    checks = []
    for i,row in enumerate(rows,1):
        identity = SCOPE+str(i)
        o = next((item for item in group.objects if item.get("component_id")==identity),None)
        if o is None:
            return {"applicable":True,"passed":False,"code":CODE,"missing":identity}
        position = o.matrix_world.translation
        n = Vector(row["normal"])
        yes,p,_,i_face,source,_ = scene.ray_cast(deps,position,-n,distance=.062)
        below,landing,_,_,ground,_ = scene.ray_cast(deps,position,n,distance=6.)
        actual = yes and source.name==row["array_represented_by"] and i_face==row["object_face"]
        beam_clearance = (position-landing).length if below else None
        driver = o.data.animation_data.drivers[0].driver
        ok = actual and abs((p-position).length-.032)<.005 and beam_clearance is not None and beam_clearance>1.1 and driver.is_simple_expression
        checks.append({"id":identity,"passed":bool(ok),"source_face":row["source_face"],"source_z":row["point_m"][2],
                       "down_clearance_m":round(beam_clearance,6) if beam_clearance is not None else None,
                       "below":ground.get("component_id",ground.name) if below else None,
                       "watts_in_active_phase":round(o.data.energy,5),"simple_native_driver":driver.is_simple_expression})
    return {"applicable":True,"passed":len(checks)==3 and all(x["passed"] for x in checks),"code":CODE,
            "library_mode":mode,"lighting_instances":len(checks),"room":ROOM,"mounts":checks,
            "daytime_gate":scene.get(USE_DAY,0),"absolute_real_world_lux_confirmed":False}
