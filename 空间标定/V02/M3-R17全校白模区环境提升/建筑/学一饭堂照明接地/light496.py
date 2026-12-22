"""Mounted, independently gated interior and north-canopy light for 000272."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT/"建筑/室内照明")]
import mount496 as mounts
from public17 import CLOCK
import indoor17

CODE=mounts.PART
MARK="r171_dining_496_light"
INDOOR_USE="照明 · 000272 食堂使用"
CANOPY_USE="照明 · 000272 北篷使用"
apply_geometry=mounts.apply
review_geometry=mounts.review


def controls(scene):
    indoor17.phase(scene,initialize=True)
    for key, description in ((INDOOR_USE,"食堂本次使用的室内房间"),(CANOPY_USE,"北篷有人通行时的局部灯盘")):
        if key not in scene:
            scene[key]=0
            scene.id_properties_ui(key).update(min=0,max=1,default=0,description=description)


def profile(unit):
    if unit.room==mounts.NORTH:
        return CANOPY_USE,(0.,3.4,2.0),(0.,.85,.51)
    if unit.room==mounts.B1:
        watts=(7.2,11.5,7.) if unit.center[1]<10. else (10.8,13.5,8.4)
    elif unit.room==mounts.MAIN:
        watts=(4.2,13.4,8.) if unit.center[1]>38. else (8.6,13.8,8.7)
    elif unit.room=="L1-WEST-DINING":
        watts=(5.6,12.6,8.)
    else:
        watts=(7.9,13.,8.3)
    return INDOOR_USE,watts,tuple(v*.13 for v in watts)


def driver(source, scene, key, values):
    control=source.driver
    control.type="SCRIPTED"
    for var_name, prop in (("phase",CLOCK),("using",key)):
        variable=control.variables.new()
        variable.name=var_name
        variable.type="SINGLE_PROP"
        target=variable.targets[0]
        target.id_type="SCENE"
        target.id=scene
        target.data_path=f'["{prop}"]'
    day,evening,night=values
    control.expression=f"using*({day:g} if phase<0.5 else ({evening:g} if phase<1.5 else {night:g}))"
    if not control.is_simple_expression:
        raise ValueError("The dining light must work with automatic script execution disabled")


def light_group(scene):
    return next((c for c in scene.collection.children if c.get(MARK)==CODE),None)


def mark(obj, unit, variant):
    obj[MARK]=True
    obj["component_id"]=f"496.Lighting.{unit.uid}.{variant}"
    obj["room_id"]=unit.room
    obj["evidence_state"]=unit.evidence
    obj["mount_component_id"]=f"496.LightingMount.{unit.uid}"


def emission_material(scene, unit, key, level):
    name=f"496 · {scene.name} · {unit.room} {level[0]:.3f} · 有人时灯面"
    material=bpy.data.materials.get(name)
    if material:
        return material
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    nodes=material.node_tree.nodes
    nodes.clear()
    link=material.node_tree.links.new
    out=nodes.new("ShaderNodeOutputMaterial")
    emitter=nodes.new("ShaderNodeEmission")
    emitter.inputs[0].default_value=(1.,.925,.79,1.) if unit.room==mounts.NORTH else (1.,.981,.927,1.)
    value=nodes.new("ShaderNodeValue")
    value.name="496 · 可见光学面时段强度"
    driver(value.outputs[0].driver_add("default_value"),scene,key,level)
    link(value.outputs[0],emitter.inputs[1])
    active=nodes.new("ShaderNodeMath")
    active.operation="GREATER_THAN"
    active.inputs[1].default_value=.001
    link(value.outputs[0],active.inputs[0])
    path=nodes.new("ShaderNodeLightPath")
    visible=nodes.new("ShaderNodeMath")
    visible.operation="MAXIMUM"
    link(path.outputs["Is Camera Ray"],visible.inputs[0])
    link(path.outputs["Is Glossy Ray"],visible.inputs[1])
    select=nodes.new("ShaderNodeMath")
    select.operation="MULTIPLY"
    link(active.outputs[0],select.inputs[0])
    link(visible.outputs[0],select.inputs[1])
    mix=nodes.new("ShaderNodeMixShader")
    link(select.outputs[0],mix.inputs[0])
    link(nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
    link(emitter.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out.inputs[0])
    return material


def quad(mesh, x0,y0,x1,y1,z):
    k=len(mesh.points)
    mesh.points.extend(mounts.xyz(u,v,z) for u,v in ((x0,y0),(x0,y1),(x1,y1),(x1,y0)))
    mesh.faces.append(tuple(range(k,k+4)))
    mesh.indices.append(0)


def luminous_skin(scene,group,unit,key,level):
    mesh=mounts.Mesh()
    u,v=unit.center
    w,h=unit.size
    z=unit.underside
    if unit.fixture_type=="disc":
        mesh.ring(u,v,z,((.074,-.0092),(.049,-.0132),(.001,-.0162)),0,cap=True)
    elif unit.fixture_type=="louver":
        tracks=(-w*.5+.017,-w/6.,w/6.,w*.5-.017)
        cells=(-h*.5+.018,-.190,-.095,0.,.095,.190,h*.5-.018)
        for x0,x1 in zip(tracks,tracks[1:]):
            for y0,y1 in zip(cells,cells[1:]):
                quad(mesh,u+x0+.004,v+y0+.003,u+x1-.004,v+y1-.003,z-.0014)
    else:
        quad(mesh,u-w/2.+.014,v-h/2.+.012,u+w/2.-.014,v+h/2.-.012,z-.0014)
    material=emission_material(scene,unit,key,level)
    obj=mesh.create(f"496 · {unit.uid} · 可见漫面",group,[material])
    mark(obj,unit,"skin")


def beam(scene,group,unit,key,power):
    exterior=unit.room==mounts.NORTH
    light=bpy.data.lights.new(f"496 · {unit.uid} · 实灯配光",type="AREA")
    light.shape="DISK" if exterior else "RECTANGLE"
    light.size=.136 if exterior else unit.size[0]*.84
    if not exterior:
        light.size_y=unit.size[1]*.79
    light.spread=radians(79. if exterior else 109.)
    light.color=(1.,.925,.81) if exterior else (1.,.974,.919)
    driver(light.driver_add("energy"),scene,key,power)
    obj=bpy.data.objects.new(light.name,light)
    group.objects.link(obj)
    obj.location=mounts.xyz(*unit.center,unit.underside-(.023 if exterior else .019))
    obj.rotation_euler=Matrix((mounts.U,mounts.V,mounts.UP)).transposed().to_euler()
    mark(obj,unit,"area")


def selected_rooms(scene, rooms, units):
    known={unit.room for unit in units}
    values=rooms if rooms is not None else str(scene.get(indoor17.ROOM_FILTER,"")).split(",")
    if isinstance(values,str):
        values=(values,)
    chosen={value.strip().removeprefix("000272/") for value in values if value.strip()}
    if chosen or rooms is not None:
        return chosen & known
    if scene.camera and scene.get(indoor17.CAMERA_SWITCH,1):
        return {u.room for u in units if indoor17.camera_order(scene,{"origin_m":mounts.xyz(*u.center,u.underside),
                    "purpose":"entry" if u.room==mounts.NORTH else "circulation"}) is not None}
    return known


def apply_lighting(scene,code=CODE,rooms=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    fixture_review=review_geometry(scene)
    if not fixture_review["passed"]:
        raise ValueError(f"Mount the dining lamp bodies before applying light: {fixture_review['errors']}")
    controls(scene)
    _,pieces=mounts.inventory(scene)
    units=mounts.interior_layout()+mounts.canopy_layout(pieces)
    chosen=selected_rooms(scene,rooms,units)
    group=light_group(scene)
    if not group:
        group=bpy.data.collections.new("R17.1 · 496 分时配光")
        group[MARK]=CODE
        scene.collection.children.link(group)
    groups={c.get("room_id"):c for c in group.children}
    for room, sub in groups.items():
        sub.hide_render=room not in chosen
        sub.hide_viewport=room not in chosen
    for room in sorted(chosen-groups.keys()):
        sub=bpy.data.collections.new(f"496 · {room} · 原灯开关")
        sub["room_id"]=room
        group.children.link(sub)
        for unit in units:
            if unit.room==room:
                control, watts, appearance=profile(unit)
                luminous_skin(scene,sub,unit,control,appearance)
                beam(scene,sub,unit,control,watts)
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    return review_lighting(scene)


def review_lighting(scene,code=CODE):
    group=light_group(scene) if str(code)==CODE else None
    if not group:
        return {"code":str(code),"passed":True,"applicable":False,"areas":0}
    _,pieces=mounts.inventory(scene)
    units={u.uid:u for u in mounts.interior_layout()+mounts.canopy_layout(pieces)}
    states={}
    failures=[]
    for sub in group.children:
        if sub.hide_render:
            continue
        room=sub["room_id"]
        expected={u.uid for u in units.values() if u.room==room}
        used={}
        skins=set()
        for obj in sub.objects:
            if not obj.get(MARK):
                continue
            uid,variant=obj["component_id"].split(".")[-2:]
            u=units[uid]
            key,rates,appearance=profile(u)
            stage=max(0,min(2,int(scene.get(CLOCK,0))))
            gate=int(scene.get(key,0))
            if variant=="skin":
                mat=obj.data.materials[0]
                tree=mat.node_tree
                output=tree.nodes["496 · 可见光学面时段强度"].outputs[0]
                if not tree.animation_data.drivers[0].driver.is_simple_expression or abs(output.default_value-appearance[stage]*gate)>.002:
                    failures.append({"unit":uid,"reason":"incorrect-lens-state"})
                skins.add(uid)
                continue
            exterior=u.room==mounts.NORTH
            origin=mounts.xyz(*u.center,u.underside-(.023 if exterior else .019))
            native=obj.data.animation_data.drivers[0].driver
            nominal=rates[stage]*gate
            energy=obj.data.energy
            direction=obj.matrix_world.to_3x3() @ Vector((0.,0.,-1.))
            if (origin-obj.matrix_world.translation).length>.003 or direction.dot(-mounts.UP)<.999 or not native.is_simple_expression or abs(energy-nominal)>.003:
                failures.append({"unit":uid,"energy":round(energy,5),"expected":nominal})
            used[uid]=round(energy,5)
        if set(used)!=expected or skins!=expected:
            failures.append({"room":room,"missing":sorted(expected-set(used)),"missing_lens":sorted(expected-skins)})
        states[room]={"fixtures":used,"watts":round(sum(used.values()),3)}
    return {"code":CODE,"passed":not failures,"applicable":True,"areas":sum(len(s["fixtures"]) for s in states.values()),
            "rooms":states,"errors":failures}


def apply(scene,code=CODE,rooms=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    geometry=apply_geometry(scene,code)
    lighting=apply_lighting(scene,code,rooms)
    return {"code":CODE,"passed":geometry["passed"] and lighting["passed"],"geometry":geometry,"lighting":lighting}


def review(scene,code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    geometry=review_geometry(scene,code)
    lighting=review_lighting(scene,code)
    return {"code":CODE,"passed":geometry["passed"] and lighting["passed"],"geometry":geometry,"lighting":lighting}


def restore(scene,code=CODE):
    group=light_group(scene) if str(code)==CODE else None
    if group:
        for sub in list(group.children):
            for obj in list(sub.objects):
                if obj.get(MARK):
                    bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.collections.remove(sub)
        bpy.data.collections.remove(group)
    return mounts.restore(scene,code)
