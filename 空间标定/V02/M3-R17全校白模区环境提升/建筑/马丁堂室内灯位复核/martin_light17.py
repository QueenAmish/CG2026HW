"""Selective, fitted source lighting for the Martin Hall interior after assembly."""

from math import cos, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[1]),str(HERE.parents[1]/"建筑/室内照明")]
import indoor17
from public17 import CLOCK
from martin_mounts import CODE, INDEX, OPTIONAL, PRIMARY, STAIR, U, UP, V, component_index, local, simple, stair_support, tube_support, tubes, world


GROUP = "R17.1 · 马丁堂室内灯位"
CODE_PREFIX = "R171/000004/LIGHT/"
MARK = "r171_martin_lighting_piece"
ACTIVITY = "照明 · 马丁堂中厅活动"
STAIR_USE = "照明 · 马丁堂西梯白天通行"
RESEARCH = "照明 · 马丁堂展示调阅"
STAIR_PROFILE = "saved-tread-direction"
CONFIG = {
    "L1.S04": {"rows": (1,2),"watts":((0.,5.15,1.65),(0.,3.85,0.)),"kind":"entry"},
    "L1.N04": {"rows": (1,2),"watts":((7.4,12.8,0.),(6.6,12.8,0.)),"kind":"hall","activity":1},
    "L2.N04": {"rows": (0,1,2,3),"watts":((9.1,15.6,12.4),(8.2,15.6,12.4),(6.9,14.9,11.8),(5.8,13.9,11.4)),"kind":"teaching","activity":2},
    "L1.S03": {"watts":(3.70,7.05,6.35),"kind":"corridor"},
    "L2.S03": {"watts":(3.15,6.55,5.65),"kind":"corridor"},
    "L1.N01": {"rows":(0,1),"watts":((6.6,9.4,0.),(5.4,8.8,0.)),"kind":"display","research":True},
    "L3.N02": {"rows":(0,1),"watts":((7.5,9.4,0.),(6.4,8.7,0.)),"kind":"display","research":True},
    "L3.N03": {"rows":(0,),"watts":((6.4,8.9,0.),),"kind":"display","research":True},
    "L3.N05": {"rows":(0,),"watts":((6.4,9.1,0.),),"kind":"display","research":True},
}


def timing_properties(scene):
    indoor17.phase(scene,initialize=True)
    for key,maximum in ((ACTIVITY,3),(STAIR_USE,1),(RESEARCH,1)):
        if key not in scene:
            scene[key] = 0
            scene.id_properties_ui(key).update(min=0,max=maximum,default=0,description="分区独立马丁堂照明试显")


def driver_for(driver,scene,room,watts,emitter=False):
    driver.type = "SCRIPTED"
    info = CONFIG[room]
    keys = {"period":CLOCK}
    day,dusk,night = watts
    if emitter:
        day,dusk,night = (min(1.14,r*.083) for r in watts)
    prefix = ""
    if "activity" in info:
        keys["act"] = ACTIVITY
        i = info["activity"]
        prefix = f"(1 if act=={i} or act==3 else 0)*"
    elif info.get("research"):
        keys["show"] = RESEARCH
        prefix = "show*"
    if room in STAIR:
        keys["walk"] = STAIR_USE
        day = f"{day:.5g}*walk"
    else:
        day = f"{day:.5g}"
    for label,key in keys.items():
        var = driver.variables.new()
        var.name = label
        var.type = "SINGLE_PROP"
        target = var.targets[0]
        target.id_type = "SCENE"
        target.id = scene
        target.data_path = f'["{key}"]'
    driver.expression = f"{prefix}({day} if period<0.5 else ({dusk:.5g} if period<1.5 else {night:.5g}))"
    if not driver.is_simple_expression:
        raise ValueError(f"Require a native driver for the Martin Hall fixture: {room}")


def new_piece(scene, group, key, role, room, points, polygons, material, grade):
    name = f"马丁堂 {room} · {role} {key.rsplit('/',1)[-1]}"
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(p) for p in points],[],polygons)
    data.update()
    data.materials.append(material)
    obj = bpy.data.objects.new(name,data)
    group.objects.link(obj)
    mark(obj,key,role,room,grade)
    return obj


def mark(obj,key,role,room,grade):
    obj[MARK] = True
    obj["component_id"] = CODE_PREFIX+key
    obj["part_id"] = "SYSU-SC-DRAFT-PART-000004"
    obj["entity_id"] = "SYSU-SC-DRAFT-BLDG-000004"
    obj["geometry_revision"] = "SYSU-SC-DRAFT-GEOM-000004-R001-R171-LIGHT"
    obj["role"] = role
    obj["room_id"] = room
    obj["evidence_state"] = grade


def plain(name,color,metal=0.,rough=.54):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = color
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = color
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    return m


def opal(scene, room,watts):
    for material in bpy.data.materials:
        if material.get("r171_martin_lens_scene")==scene and material.get("r171_martin_lens_room")==room and list(material.get("r171_martin_lens_watts",()))==list(watts):
            return material
    m = bpy.data.materials.new(f"马丁堂 {room} · 分时乳白灯面")
    m.use_nodes = True
    m.diffuse_color = (.773,.767,.735,1.)
    m["r171_martin_lens_scene"] = scene
    m["r171_martin_lens_room"] = room
    m["r171_martin_lens_watts"] = watts
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Roughness"].default_value = .46
    p.inputs["Emission Color"].default_value = (1.,.943,.865,1.)
    nodes,links = m.node_tree.nodes,m.node_tree.links
    value = nodes.new("ShaderNodeValue")
    value.label = "灯罩可见的分时亮度"
    driver_for(value.outputs[0].driver_add("default_value").driver,scene,room,watts,emitter=True)
    view = nodes.new("ShaderNodeLightPath")
    choose = nodes.new("ShaderNodeMath")
    choose.operation = "MAXIMUM"
    links.new(view.outputs["Is Camera Ray"],choose.inputs[0])
    links.new(view.outputs["Is Glossy Ray"],choose.inputs[1])
    mask = nodes.new("ShaderNodeMath")
    mask.operation = "MULTIPLY"
    links.new(choose.outputs[0],mask.inputs[0])
    links.new(value.outputs[0],mask.inputs[1])
    links.new(mask.outputs[0],p.inputs["Emission Strength"])
    return m


def axial_assembly(first,last,outer,inner,num,start,end,angle1,angle2,orient):
    points = []
    for pos in (first,last):
        for radius in (outer,inner):
            for i in range(num+1):
                angle = angle1+(angle2-angle1)*i/num
                h = start+radius*cos(angle)
                k = end+radius*sin(angle)
                points.append(orient(pos,h,k))
    edge = num+1
    faces = []
    for i in range(num):
        j=i+1
        faces.extend(((i,j,2*edge+j,2*edge+i),(edge+i,3*edge+i,3*edge+j,edge+j),
                      (i,edge+i,edge+j,j),(2*edge+i,2*edge+j,3*edge+j,3*edge+i)))
    faces.extend(((0,2*edge,3*edge,edge),(num,edge+num,3*edge+num,2*edge+num)))
    return points,faces


def tube_lenses(scene,group,key,room,watts,pair,grade):
    points,faces = [],[]
    for tube in pair:
        lo,hi = tube["bounds"]
        center = tube["center"]
        out = max((hi.y-lo.y)*.5,(hi.z-lo.z)*.5)+.00065
        pts,f = axial_assembly(lo.x+.018,hi.x-.018,out,out-.0014,10,center.y,center.z,
                               radians(195.),radians(345.),world)
        offset = len(points)
        points.extend(pts)
        faces.extend(tuple(i+offset for i in poly) for poly in f)
    label = new_piece(scene,group,key+"/lens","原双管漫射面",room,points,faces,opal(scene,room,watts),grade)
    label.data.polygons.foreach_set("use_smooth",[True]*len(faces))


def fasteners(scene,group,key,room,supports):
    points,faces = [],[]
    for row in supports:
        x,y = row["local_xy"]
        base,head = row["housing_top"],row["structural_underside"]
        if not .003<head-base<.18:
            raise ValueError(f"Unexpected ceiling mount gap in {room}: {head-base:.4f} m")
        offset = len(points)
        num = 12
        for z in (base-.006,head+.003):
            for j in range(num):
                theta = tau*j/num
                points.append(world(x+.009*cos(theta),y+.009*sin(theta),z))
        faces.append(tuple(offset+j for j in reversed(range(num))))
        faces.append(tuple(offset+num+j for j in range(num)))
        faces.extend((offset+j,offset+(j+1)%num,offset+num+(j+1)%num,offset+num+j) for j in range(num))
    new_piece(scene,group,key+"/supports","灯座与原顶板短接",room,points,faces,
              plain("马丁堂 · 藏入灯座的固定件",(.34,.33,.296,1.),.56),"inferred_mount_geometry")


def casing_piece(scene,group,key,room,center,normal,extent,depth,material,label):
    axis = normal.cross(UP).normalized()
    x,z = extent[0]*.5,extent[1]*.5
    bevel = min(x,z)*.28
    outline = [(-x+bevel,-z),(x-bevel,-z),(x,-z+bevel),(x,z-bevel),(x-bevel,z),
               (-x+bevel,z),(-x,z-bevel),(-x,-z+bevel)]
    verts = [center+axis*a+UP*b+normal*q for q in depth for a,b in outline]
    edges = [tuple(reversed(range(8))),tuple(range(8,16))]
    edges.extend((j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8))
    return new_piece(scene,group,key,label,room,verts,edges,material,"inferred_wall_fitting")


def stair_lens(scene,group,key,room,watts,mount):
    c,n = Vector(mount["world_center"]),Vector(mount["wall_normal"])
    casing_piece(scene,group,key+"/backplate",room,c,n,(.246,.177),(-.005,.021),
                 plain("马丁堂 · 西梯挂板金属",(.29,.278,.247,1.),.39),"西梯原墙挂板")
    casing_piece(scene,group,key+"/skirt",room,c,n,(.222,.154),(.017,.060),
                 plain("马丁堂 · 西梯浅色灯体",(.69,.666,.605,1.),.16),"西梯壁灯灯体")
    casing_piece(scene,group,key+"/lens",room,c,n,(.185,.118),(.057,.073),opal(scene,room,watts),"西梯乳白罩")
    where = c+n*.091
    return where,(Vector(mount["aim_tread_world"])-where).normalized()


def point_light(obj,direction,axis):
    z = -direction.normalized()
    x = (axis-axis.dot(z)*z).normalized()
    obj.rotation_euler = Matrix((x,z.cross(x),z)).transposed().to_euler()


def add_area(scene,group,key,room,watts,position,direction,axis,width,depth,grade):
    data = bpy.data.lights.new(f"马丁堂 {room} 受控照明",type="AREA")
    data.shape = "RECTANGLE"
    data.size = width
    data.size_y = depth
    data.color = (1.,.939,.835) if room in STAIR else (1.,.956,.902)
    data.spread = radians(109. if room in STAIR else 117.)
    if hasattr(data,"use_custom_distance"):
        data.use_custom_distance = True
        data.cutoff_distance = 5.70 if room in STAIR else 7.65
    driver_for(data.driver_add("energy").driver,scene,room,watts)
    obj = bpy.data.objects.new(f"马丁堂 {room} 配光",data)
    group.objects.link(obj)
    mark(obj,key+"/area","interior_additive_light",room,grade)
    obj.location = position
    point_light(obj,direction,axis)
    return obj


def group_for(scene):
    return next((col for col in scene.collection.children if col.get(MARK)),None)


def requested_rooms(scene,rooms):
    if rooms is None:
        active = set(PRIMARY)
        if scene.get(RESEARCH):
            active.update(OPTIONAL)
    else:
        active = {rooms} if isinstance(rooms,str) else set(rooms)
    filter_rooms = {key.strip().removeprefix(CODE+"/") for key in str(scene.get(indoor17.ROOM_FILTER,"" )).split(",") if key.strip()}
    if filter_rooms:
        active &= filter_rooms
    if active-set(CONFIG):
        raise ValueError(f"Unconfigured rooms in Martin lighting: {sorted(active-set(CONFIG))}")
    return sorted(active)


def build_plan(scene,spans,rooms):
    result = []
    for room in rooms:
        config = CONFIG[room]
        if room in STAIR:
            mount = stair_support(scene,spans,room)
            result.append({"key":f"{room}/wall", "room":room,"watts":config["watts"],"mount":mount,
                           "origin_m":simple(Vector(mount["world_center"])+Vector(mount["wall_normal"])*.091),"purpose":config["kind"]})
            continue
        name = f"interior.{room}.fluorescent_and_fitting."
        pairs = tubes(spans[name+"screen"])
        for i,watts in zip(config["rows"],config["watts"],strict=True):
            pair = pairs[i]
            proof = tube_support(scene,pair,spans[name+"stone"])
            center = (pair[0]["center"]+pair[1]["center"])/2.
            result.append({"key":f"{room}/tube-{i+1:02d}","room":room,"watts":watts,"pair":pair,"proof":proof,"purpose":config["kind"],
                           "origin_m":simple(world(center.x,center.y,center.z-.044))})
    if scene.camera and scene.get(indoor17.CAMERA_SWITCH,1):
        result = [r for r in result if indoor17.camera_order(scene,r) is not None]
    return result


def apply(scene,code=CODE,rooms=None,index_path=None):
    if str(code)!=CODE:
        return {"code":str(code),"applicable":False,"passed":True}
    representation,spans = component_index(scene,index_path or INDEX)
    if not spans:
        return {"code":CODE,"applicable":False,"passed":True,"reason":"Martin Hall interior is not loaded"}
    timing_properties(scene)
    selected = build_plan(scene,spans,requested_rooms(scene,rooms))
    parent = group_for(scene)
    if not parent:
        parent = bpy.data.collections.new(GROUP)
        parent[MARK] = True
        scene.collection.children.link(parent)
    for child in parent.children:
        child.hide_render = True
        child.hide_viewport = True
    for row in selected:
        room,key,watts = (row[n] for n in ("room","key","watts"))
        sub = next((c for c in parent.children if c.get("r171_martin_pair_key")==key),None)
        if sub is None:
            sub = bpy.data.collections.new(f"马丁堂 · {key}")
            sub["r171_martin_pair_key"] = key
            sub["room_id"] = room
            sub["r171_fixture_world"] = row["origin_m"]
            parent.children.link(sub)
            if room in STAIR:
                where,direction = stair_lens(scene,sub,key,room,watts,row["mount"])
                grade = "inferred_wall_fitting"
                add_area(scene,sub,key,room,watts,where,direction,V,.184,.114,grade)
                sub["r171_martin_stair_profile"] = STAIR_PROFILE
            else:
                pair = row["pair"]
                grade = "photo_estimated" if room=="L2.N04" else "registered_inferred_fixture"
                tube_lenses(scene,sub,key,room,watts,pair,grade)
                fasteners(scene,sub,key,room,row["proof"]["supports"])
                lo,hi = pair[0]["bounds"]
                add_area(scene,sub,key,room,watts,Vector(row["origin_m"]),-UP,U,(hi.x-lo.x)*.92,.112,grade)
        elif (Vector(sub["r171_fixture_world"])-Vector(row["origin_m"])).length>.012:
            raise ValueError(f"A saved Martin fixture moved before the light kit was installed: {key}")
        if room in STAIR and sub.get("r171_martin_stair_profile")!=STAIR_PROFILE:
            source = next(o for o in sub.objects if o.type=="LIGHT")
            direction = Vector(row["mount"]["aim_tread_world"])-source.location
            point_light(source,direction,V)
            if source.data.animation_data:
                source.data.driver_remove("energy")
            driver_for(source.data.driver_add("energy").driver,scene,room,watts)
            shade = next(o for o in sub.objects if o.get("component_id")==CODE_PREFIX+key+"/lens")
            shade.data.materials[0] = opal(scene,room,watts)
            sub["r171_martin_stair_profile"] = STAIR_PROFILE
        sub.hide_render = False
        sub.hide_viewport = False
    parent["presentation_library"] = representation
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    return review(scene,code,index_path)


def review(scene,code=CODE,index_path=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    parent = group_for(scene)
    if parent is None:
        return {"code":CODE,"passed":True,"applicable":False}
    representation,spans = component_index(scene,index_path or INDEX)
    if not spans:
        return {"code":CODE,"passed":False,"applicable":True,"reason":"base fixtures absent"}
    checks = []
    issues = []
    scene.view_layers[0].update()
    for sub in parent.children:
        if sub.hide_render:
            continue
        key,room = sub.get("r171_martin_pair_key"),sub.get("room_id")
        source = [o for o in sub.objects if o.type=="LIGHT"]
        shells = [o for o in sub.objects if o.type=="MESH"]
        if len(source)!=1 or len(shells)!=(3 if room in STAIR else 2):
            issues.append({"key":key,"error":"missing geometric fixture or finite area source"})
            continue
        light = source[0]
        if (Vector(sub["r171_fixture_world"])-light.matrix_world.translation).length>.006:
            issues.append({"key":key,"error":"drift from saved contact"})
        flow = light.data.animation_data.drivers[0].driver
        if not flow.is_simple_expression:
            issues.append({"key":key,"error":"requires automatic scripts"})
        mount = stair_support(scene,spans,room) if room in STAIR else None
        signature = {"key":key,"room":room,"watts":round(light.data.energy,5),"source_world":simple(light.matrix_world.translation),
                     "native_driver":flow.is_simple_expression,"added_meshes":len(shells),"qualification":light.get("evidence_state")}
        if mount:
            signature.update({"wall":mount["wall"],"landing_z":round(mount["landing_z"],6),"target_tread_world":mount["aim_tread_world"]})
        else:
            i = int(key.rsplit("-",1)[-1])-1
            stem = f"interior.{room}.fluorescent_and_fitting."
            pair = tubes(spans[stem+"screen"])[i]
            proof = tube_support(scene,pair,spans[stem+"stone"])
            signature.update({"above_gap_mm":[round((x["structural_underside"]-x["housing_top"])*1000.,3) for x in proof["supports"]],
                              "down_clear_m":round(proof["clear_down_m"],6)})
        checks.append(signature)
    return {"code":CODE,"passed":not issues,"applicable":True,"representation":representation,
            "lighting_instances":len(checks),"registered":checks,"errors":issues,
            "authoritative_as_built_count":False,"selected_activity":scene.get(ACTIVITY,0)}
