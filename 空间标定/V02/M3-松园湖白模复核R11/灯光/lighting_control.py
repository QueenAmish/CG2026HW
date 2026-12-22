"""Attach persistent, script-free time-of-day and local lighting controls."""

from collections import Counter
import json
import math
import re

import bpy
from mathutils import Vector
import numpy as np


REVISION="R11-LIGHTING-01"
PHASE="照明 · 00 时段"
DAY,EVENING,NIGHT=0,1,2
INDOOR={
    "386-L1":("386 一层公共区",(0.,.40,.05)),
    "386-L2":("386 二层课室",(0.,.42,0.)),
    "386-L3":("386 三层课室",(0.,.26,0.)),
    "386-L4":("386 四层教室",(0.,.21,0.)),
    "386-L5":("386 五层课室",(0.,0.,0.)),
    "386-L6":("386 六层用房",(0.,0.,0.)),
    "386-M203":("386 国际会议厅",(0.,.46,0.)),
    "371-foyer":("371 接待门厅",(0.,.46,.31)),
    "371-gallery":("371 展室",(0.,.28,0.)),
    "371-salon":("371 沙龙厅",(0.,.45,.20)),
    "359-B1":("359 负一层后勤",(0.,.31,0.)),
    "359-L1":("359 一层候餐和服务",(0.,.52,.14)),
    "359-L2":("359 二层就餐",(0.,.37,0.)),
    "359-L3":("359 三层就餐",(0.,.26,0.)),
    "359-L4":("359 四层餐厅及服务",(0.,.52,.06)),
    "359-L5":("359 五层后勤",(0.,0.,0.)),
    "359-atrium":("359 开敞中庭",(0.,.50,.13)),
    "359-western":("359 四层西餐区",(0.,.54,.16)),
}
OUTDOOR={
    "wall":("室外壁灯与廊灯",(0.,.57,1.0)),
    "pole":("校园杆灯",(0.,.63,1.0)),
    "369-adjacent":("369 邻接外部灯",(0.,.32,.20)),
}
GROUPS=OUTDOOR|INDOOR
KEYS={key:"照明 · "+label for key,(label,_) in GROUPS.items()}
WALL_ID="west-wall-lanterns"
POLE_PREFIX="R10.GARDEN.songtao.south.lamp."
LENS_386="R10 Building 386 | Warm white luminaire diffuser"
LENS_371="R10 Building 371 | Warm opal luminaire face"
LENS_359="R10 Building 359 | Neutral white luminaire diffuser"
LENS_LAMP="R10 园林 · 灯罩磨砂透片"
LANTERN_ANGLE=math.radians(20.45)
WEST=Vector((-math.cos(LANTERN_ANGLE),-math.sin(LANTERN_ANGLE),0.))
SOUTH=Vector((math.sin(LANTERN_ANGLE),-math.cos(LANTERN_ANGLE),0.))
ATTIC_LEVELS={2:(1.,1.,1.),3:(1.,.67,0.),4:(1.,.46,0.),5:(1.,0.,0.)}


def _scale(source,multipliers):
    return tuple(round(float(a)*float(b),8) for a,b in zip(source,multipliers,strict=True))


def _profile(zone,variation=(1.,1.,1.)):
    return _scale(GROUPS[zone][1],variation)


def _scene_property(scene,name,value,max_value,description):
    scene[name]=int(value)
    scene.id_properties_ui(name).update(min=0,max=max_value,soft_min=0,soft_max=max_value,
                                       default=value,description=description)


def _formula(values):
    first,second,third=values
    return f"({first:.9g}+({second-first:.9g})*(p>=1)+({third-second:.9g})*(p>=2))"


def _add_driver(scene,owner,property_name,values,zone=None,force=None,index=-1):
    curve=owner.driver_add(property_name) if index<0 else owner.driver_add(property_name,index)
    driver=curve.driver
    driver.type="SCRIPTED"
    variable=driver.variables.new()
    variable.name="p"
    variable.type="SINGLE_PROP"
    target=variable.targets[0]
    target.id_type="SCENE"
    target.id=scene
    target.data_path=f'["{PHASE}"]'
    expression=_formula(values)
    if zone is not None:
        variable=driver.variables.new()
        variable.name="g"
        variable.type="SINGLE_PROP"
        target=variable.targets[0]
        target.id_type="SCENE"
        target.id=scene
        target.data_path=f'["{KEYS[zone]}"]'
        if force is None:
            expression+="*(g>=1)"
        else:
            expression+=f"*(g==1)+{force:.9g}*(g>=2)"
    driver.expression=expression
    if not driver.is_simple_expression:
        raise ValueError(f"照明简易驱动校验失败 {curve.data_path}")
    return curve.data_path


def _descriptor(ob):
    data=(ob.get("component_id",ob.name),ob.get("part_id","")[-6:])
    return str(data[0]),str(data[1])


def _teaching_group(component,level=None):
    room=component.split(".")[0]
    if room=="M203":
        return "386-M203",(1.,1.,1.)
    if not level:
        m=re.match(r"(?:L|M)([1-6])",room)
        level="L"+(m.group(1) if m else "1")
    zone="386-"+level
    active_rooms={"L1":{"M101","M105","M106","L1-OPS","L1-MULTI"},"L2":{"M201","M205","L2-BREAKOUT"},
                  "L3":{"M301","M311","L3-LAB"},"L4":{"M403","M413"},"L5":set(),"L6":set()}
    keep_e=1. if room in active_rooms[level] else 0.
    keep_n=1. if room=="L1-OPS" else 0.
    return zone,(1.,keep_e,keep_n)


def _room_light(ob):
    name=ob.name
    src=ob.get("source_component","")
    if name.startswith("386 /"):
        return _teaching_group(src)
    if name.startswith("371 /"):
        i=int(name.rsplit(" ",1)[1])
        if i in (1,2,7,8):
            return "371-salon",(1.,1.,1. if i in (1,7) else .34)
        if i in (3,4):
            return "371-gallery",(1.,1.,1.)
        return "371-foyer",(1.,1.,1.) if i==5 else (1.,.35,0.)
    if name.startswith("359 / 中庭与西餐重点"):
        i=int(name.rsplit(" ",1)[1])
        if i>=5:
            return "359-western",(1.,1.,1.)
        return "359-atrium",ATTIC_LEVELS[{1:2,2:5,3:2,4:3}[i]]
    if name.startswith("359 /"):
        floor=src.split("-")[0]
        live_e=0. if any(key in src for key in ("MACHINE","STORAGE","STORE","ROOM-A","ROOM-B")) else 1.
        live_n=1. if src in {"L1-SHOP","L1-RETURN","L4-RETURN"} else 0.
        return "359-"+floor,(1.,live_e,live_n)
    if _descriptor(ob)[1]=="000277" or name.startswith("369 /"):
        return "369-adjacent",(1.,1.,1.)
    return None


def _emissive_slots(material):
    if not material or not material.node_tree:
        return []
    found=[]
    for node in material.node_tree.nodes:
        if node.type=="BSDF_PRINCIPLED":
            socket=node.inputs.get("Emission Strength")
        elif node.type=="EMISSION":
            socket=node.inputs.get("Strength")
        else:
            socket=None
        if socket and (socket.default_value>1.e-7 or socket.is_linked):
            found.append((node,socket))
    return found


def _lens_group(ob,material):
    key,part=_descriptor(ob)
    name=material.name
    if part=="000287" and name.startswith(LENS_386):
        return _teaching_group(key,ob.get("level_id"))
    if part=="000274" and name.startswith(LENS_371):
        zone="wall" if key==WALL_ID or key.startswith("porch-lamp-") else "371-salon"
        return zone,(1.,1.,1.)
    if part=="000278" and name.startswith(LENS_359):
        if key.startswith("atrium-illumination-L"):
            return "359-atrium",ATTIC_LEVELS[int(key.rsplit("L",1)[1])]
        if key=="L4-restaurant-ceilings":
            return "359-western",(1.,1.,1.)
    if key.startswith(POLE_PREFIX) and name.startswith(LENS_LAMP):
        return "pole",(1.,1.,1.)
    if part=="000277" and _emissive_slots(material):
        return "369-adjacent",(1.,1.,1.)
    return None


def _copy_lenses(scene):
    records=[]
    material_versions={}
    gym_material_count=0
    for obj in scene.objects:
        if obj.type!="MESH":
            continue
        for slot in obj.material_slots:
            if not slot.material:
                continue
            source=slot.material
            classified=_lens_group(obj,source)
            if classified is None:
                continue
            zone,variation=classified
            key=source.name,zone,variation
            if key not in material_versions:
                new=source.copy()
                new.name=f"R11 发光 · {GROUPS[zone][0]} {len(material_versions)+1:02}"
                input_drivers=[]
                sockets=_emissive_slots(new)
                if zone=="pole" and not sockets:
                    led=next(node for node in new.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
                    base=led.inputs["Emission Strength"]
                    led.inputs["Emission Color"].default_value=(1.,.82,.63,1.)
                    base.default_value=2.25
                    sockets=[(led,base)]
                for node,socket in sockets:
                    if socket.is_linked:
                        # Leave the authored upstream variation and gate the sampled strength afterwards.
                        tree=new.node_tree
                        upstream=socket.links[0].from_socket
                        tree.links.remove(socket.links[0])
                        multiply=tree.nodes.new("ShaderNodeMath")
                        multiply.operation="MULTIPLY"
                        multiply.label="R11 照明时段"
                        multiply.location=(node.location.x-200,node.location.y-175)
                        tree.links.new(upstream,multiply.inputs[0]); tree.links.new(multiply.outputs[0],socket)
                        socket=multiply.inputs[1]
                        strength=1.
                    else:
                        strength=float(socket.default_value)
                    values=_scale((strength,)*3,_profile(zone,variation))
                    socket.default_value=values[0]
                    path=_add_driver(scene,socket,"default_value",values,zone,strength*.65 if zone in INDOOR else None)
                    input_drivers.append({"path":path,"values":list(values)})
                if not input_drivers:
                    raise ValueError(f"灯罩材质失去可控发光面 {source.name}")
                material_versions[key]=(new,len(records))
                records.append({"id":new.name,"source":source.name,"zone":zone,"sockets":input_drivers,"fixtures":[]})
            new,idx=material_versions[key]
            # Object-level material assignment keeps instanced meshes and neighboring slots intact.
            slot.link="OBJECT"
            slot.material=new
            records[idx]["fixtures"].append(_descriptor(obj)[0])
            gym_material_count+=int(zone=="369-adjacent")
    return records,gym_material_count


def _world(scene):
    if not scene.world or not scene.world.node_tree:
        raise ValueError("原 R10 散射天光缺失。")
    if scene.world.users>1:
        scene.world=scene.world.copy()
    tree=scene.world.node_tree
    main=next(node for node in tree.nodes if node.type=="BACKGROUND")
    color=main.inputs["Color"]
    if len(color.links)!=1:
        raise ValueError("R10 应保存原天光的背景颜色链接。")
    upstream=color.links[0].from_socket
    tree.links.remove(color.links[0])
    blend=tree.nodes.new("ShaderNodeMixRGB")
    blend.name="R11 Lighting Stage Sky"
    blend.label="照明时段 · 保留原日间天空"
    blend.blend_type="MIX"
    blend.location=(main.location.x-225,main.location.y-76)
    tree.links.new(upstream,blend.inputs[1]); tree.links.new(blend.outputs[0],color)
    blend.inputs[2].default_value=(.055,.093,.174,1.)
    original=float(main.inputs["Strength"].default_value)
    values=(original,original*.63,original*.56)
    dim=(0.,.39,.95)
    blend.inputs[0].default_value=0.
    strength=_add_driver(scene,main.inputs["Strength"],"default_value",values)
    factor=_add_driver(scene,blend.inputs[0],"default_value",dim)
    return {"id":scene.world.name,"original_background_source":upstream.node.name,"strength_path":strength,
            "strength_values":list(values),"tint_path":factor,"tint_values":list(dim)}


def _existing_sources(scene):
    entries=[]
    for obj in scene.objects:
        if obj.type!="LIGHT":
            continue
        if obj.data.users>1:
            obj.data=obj.data.copy()
        original=float(obj.data.energy)
        if obj.data.type=="SUN":
            watts=_scale((original,)*3,(1.,.17,0.))
            paths=[_add_driver(scene,obj.data,"energy",watts)]
            for i,tint in enumerate(obj.data.color):
                paths.append(_add_driver(scene,obj.data,"color",(float(tint),[1.,.76,.57][i],float(tint)),index=i))
            entries.append({"id":obj.name,"data":obj.data.name,"zone":"daylight_sun","power":list(watts),"paths":paths})
            continue
        if obj.name=="386 / 院口漫射补光":
            values=_scale((original,)*3,(1.,.21,0.))
            _add_driver(scene,obj.data,"energy",values)
            entries.append({"id":obj.name,"data":obj.data.name,"zone":"daylight_court","power":list(values)})
            continue
        spec=_room_light(obj)
        if spec is None:
            raise ValueError(f"R11 有未经分组的额外人工光源 {obj.name}")
        zone,variation=spec
        values=_scale((original,)*3,_profile(zone,variation))
        obj.data.energy=values[0]
        _add_driver(scene,obj.data,"energy",values,zone,original*.65 if zone in INDOOR else None)
        obj["r11_light_zone"]=zone
        entries.append({"id":obj.name,"data":obj.data.name,"zone":zone,"power":list(values)})
    if not any(r["zone"]=="daylight_sun" for r in entries):
        raise ValueError("原 R10 日光缺失。")
    return entries


def _fixture_faces(obj,slot):
    xyz=np.array([obj.matrix_world@v.co for v in obj.data.vertices],dtype=float)
    faces=[xyz[np.array(face.vertices)] for face in obj.data.polygons if face.material_index==slot]
    if not faces:
        raise ValueError(f"灯具在保存网格上缺少灯罩面 {obj.name}")
    centers=np.asarray([p.mean(axis=0) for p in faces])
    near=np.linalg.norm(centers[:,None]-centers[None,:],axis=-1)<.44
    holding=set(range(len(faces)))
    assembly=[]
    while holding:
        seed=min(holding)
        holding.remove(seed)
        group=[seed]
        for chord in group:
            neighbors=holding&set(np.flatnonzero(near[chord]))
            holding.difference_update(neighbors)
            group.extend(sorted(neighbors))
        p=np.concatenate([faces[i] for i in group]); a,b=p.min(axis=0),p.max(axis=0)
        assembly.append(Vector(((a[0]+b[0])*.5,(a[1]+b[1])*.5,a[2])))
    return sorted(assembly,key=lambda p:(p.y,p.x,p.z))


def _lamp_sources(scene):
    fixtures=[]
    for obj in scene.objects:
        key,_=_descriptor(obj)
        if obj.type!="MESH" or not (key==WALL_ID or key.startswith(("porch-lamp-",POLE_PREFIX))):
            continue
        slot=next((i for i,row in enumerate(obj.material_slots) if row.material and any(row.material.name.startswith(s) for s in (LENS_371,LENS_LAMP))),None)
        if slot is None:
            raise ValueError(f"R11 实体灯具没有原灯罩 {key}")
        fixtures.append((obj,key,_fixture_faces(obj,slot)))
    if sum(k.startswith(POLE_PREFIX) for _,k,_ in fixtures)!=2 or not any(k==WALL_ID for _,k,_ in fixtures):
        raise ValueError("R11 找不到两处保存杆灯或 371 外墙灯。")
    collection=bpy.data.collections.new("R11 · 实体灯具配光")
    scene.collection.children.link(collection)
    sources=[]
    for obj,key,targets in fixtures:
        pole=key.startswith(POLE_PREFIX)
        west=key==WALL_ID
        zone="pole" if pole else "wall"
        kelvin=3850 if pole else 3000 if west else 3150
        output=58. if pole else 24. if west else 30.
        shift=Vector((0.,0.,0.)) if pole else WEST*.06 if west else SOUTH*.03
        look=Vector((.08,-.13,-1.)) if pole else WEST*.23+Vector((0.,0.,-1.)) if west else SOUTH*.16+Vector((0.,0.,-1.))
        for i,contact in enumerate(targets,1):
            serial=f"R11/LIGHT/{key}/{i:02}"
            unit=key.split(".")[-1] if pole else str(i) if west else key.removeprefix("porch-lamp-")
            caption=f"R11 · {'南弧杆灯' if pole else '371 西壁灯' if west else '371 南廊灯'} {unit}"
            data=bpy.data.lights.new(caption,"SPOT")
            data.energy=0.
            if hasattr(data,"use_temperature") and hasattr(data,"temperature"):
                data.use_temperature=True
                data.temperature=kelvin
            else:
                data.color=(1.,.83,.68) if pole else (1.,.71,.48)
            data.shadow_soft_size=.093 if pole else .108
            data.spot_size=math.radians(103. if pole else 114.)
            data.spot_blend=.66 if pole else .78
            source=bpy.data.objects.new(caption,data)
            source.location=contact+shift+Vector((0.,0.,-.026 if pole else -.018))
            source.rotation_euler=look.to_track_quat("-Z","Y").to_euler()
            source["component_id"]=serial
            source["source_fixture_id"]=key
            source["r11_light_zone"]=zone
            source["source_status"]="inferred_color_temperature_and_distribution"
            source["temperature_kelvin"]=kelvin
            collection.objects.link(source)
            values=_scale((output,)*3,_profile(zone))
            _add_driver(scene,data,"energy",values,zone)
            sources.append({"id":source.name,"data":data.name,"component_id":serial,"zone":zone,
                            "power":list(values),"fixture":key,"fixture_contact_xyz":list(contact),
                            "source_xyz":list(source.location),"temperature_kelvin":kelvin})
    return sources


def apply(scene):
    """Install native controls on the current assembled scene and return a JSON-safe receipt."""
    if scene.get("r11_lighting_revision")==REVISION:
        return json.loads(scene["r11_lighting_receipt"])
    _scene_property(scene,PHASE,DAY,2,"整区时段：0 白天／1 傍晚／2 夜间。与水波帧无关。")
    for key,name in KEYS.items():
        indoors=key in INDOOR
        description="0 关闭／1 按时段／2 手动点亮" if indoors else "0 关闭／1 按时段。白天熄灯。"
        _scene_property(scene,name,1,2 if indoors else 1,description)
    frame=[scene.frame_start,scene.frame_end,scene.frame_current]
    world=_world(scene)
    lamps=_existing_sources(scene)+_lamp_sources(scene)
    lenses,gym_slots=_copy_lenses(scene)
    bpy.context.view_layer.update()
    receipt={"revision":REVISION,"phase_property":PHASE,"default_phase":DAY,"phase_names":["白天","傍晚","夜间"],
             "frame_range":[frame[0],frame[1]],"frame_when_applied":frame[2],"world":world,
             "group_properties":KEYS,"light_sources":lamps,"mesh_lenses":lenses,
             "sources_by_group":dict(Counter(row["zone"] for row in lamps)),
             "adjacent_gym_369_managed_emissive_object_slots":gym_slots,
             "existing_pole_bodies":2,"additional_pole_bodies":0,
             "evidence_state":"documented_fixture_geometry_photo_estimated / inferred_temperature_and_occupancy"}
    scene["r11_lighting_revision"]=REVISION
    scene["r11_lighting_receipt"]=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return receipt
