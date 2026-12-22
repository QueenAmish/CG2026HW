"""Removable public-circulation fixtures and a representative two-person room in 488."""

from dataclasses import dataclass
from math import cos, hypot, pi, radians, sin
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT/"建筑/室内照明")]
from public17 import CLOCK
import indoor17
from inspect488 import O,U,V,UP,FRAME,FAN,PART,Saved,xyz,local,rounded

ZONE="heritage_axis"
MARK="r171_488_room_light"
PUBLIC="照明 · 000137 公共通行"
DORM="照明 · 000137 宿舍使用"
ROOM="L02-ES-01"
LOBBY="L01-LOBBY"
GROUND_PATH="L01-HALL-E"
HEIGHTS=[FRAME["first_floor_z"]+h for h in FRAME["levels_relative"]]
FAN_CENTER=Vector((28.,8.69))


@dataclass(frozen=True)
class Unit:
    key: str
    room: str
    floor: int
    u: float
    v: float
    substrate: str
    underside: float
    shape: str
    length: float
    width: float
    along_v: bool
    watts: tuple

    @property
    def offset(self):
        return .045 if self.shape=="disc" else .051

    @property
    def light_origin(self):
        return xyz(self.u,self.v,self.underside-self.offset-.016)


def layout():
    units=[]
    for room, positions, watts, diameter in (
        (LOBBY,((27.15,.70),(27.15,2.38),(27.06,3.50)),(5.,11.5,3.6),.226),
        (GROUND_PATH,((25.65,4.95),(24.97,6.26),(24.98,8.67),(24.94,10.37)),(5.5,10.8,3.7),.189),
    ):
        for j,(u,v) in enumerate(positions,1):
            rate=(2.9,9.6,3.2) if room==LOBBY and j==1 else watts
            units.append(Unit(f"{room}-{j:02d}",room,1,u,v,"L02-main-floor-slab",HEIGHTS[1]-.175,"disc",diameter,diameter,False,rate))
    for level in range(2,13):
        substrate=f"L{level+1:02d}-main-floor-slab" if level<12 else "RF-main-floor-slab"
        underside=HEIGHTS[level]-(.175 if level<12 else .215)
        east=(f"L{level:02d}-HALL-E",((24.89,7.61,True),(24.91,10.12,True),(25.95,12.31,False),
                                    (28.14,12.35,False),(32.12,12.35,False),(36.18,12.35,False),(40.24,12.34,False)))
        west=(f"L{level:02d}-HALL-W",((7.25,5.73,False),(11.65,5.73,False),(16.04,5.74,False),(20.72,5.74,False)))
        for room,positions in (east,west):
            for j,(u,v,along_v) in enumerate(positions,1):
                units.append(Unit(f"{room}-{j:02d}",room,level,u,v,substrate,underside,"batten",.68,.112,along_v,(3.9,8.5,3.2)))
    units.append(Unit("L02-ES-01-BATTEN",ROOM,2,28.00,10.24,"L03-main-floor-slab",HEIGHTS[2]-.175,"batten",1.03,.134,False,(8.2,19.5,0.)))
    return units


def footprint(unit):
    a,b=unit.length*.43,unit.width*.42
    axes=((b,0.),(-b,0.),(0.,a),(0.,-a),(b,a),(b,-a),(-b,a),(-b,-a)) if unit.along_v else \
         ((a,0.),(-a,0.),(0.,b),(0.,-b),(a,b),(a,-b),(-a,b),(-a,-b))
    if unit.shape=="disc":
        axes=tuple((unit.length*.40*cos(j*pi/4.),unit.width*.40*sin(j*pi/4.)) for j in range(8))
    return ((0.,0.),*axes)


def seat(survey, unit):
    points=[]
    views=[]
    for a,b in footprint(unit):
        u,v=unit.u+a,unit.v+b
        hit=survey.ray(xyz(u,v,unit.underside-.16),UP,.21)
        if not hit or hit[0]!=unit.substrate or abs(hit[1].z-unit.underside)>.007 or hit[2].z>-.95:
            return {"fixture":unit.key,"passed":False,"bounds_local_m":[u,v,unit.underside],
                    "expected_support":unit.substrate,"surface":None if not hit else [hit[0],rounded(local(hit[1]))]}
        points.append({"mesh_component":hit[0],"face":hit[3],"xyz_m":rounded(hit[1])})
        floor=survey.ray(xyz(u,v,unit.light_origin.z),-UP,4.5)
        if not floor or unit.light_origin.z-floor[1].z<1.85:
            return {"fixture":unit.key,"passed":False,"reason":"head clearance",
                    "floor":None if not floor else [floor[0],rounded(local(floor[1]))]}
        views.append({"below_component":floor[0],"clear_m":round(unit.light_origin.z-floor[1].z,6)})
    extras={}
    if unit.room==ROOM:
        originals,_=survey.geometry(FAN)
        points_xy=[p.xy for p in map(local,originals) if (p.xy-FAN_CENTER).length<.65]
        fan_radius=max((point-FAN_CENTER).length for point in points_xy)
        dx=max(abs(unit.u-FAN_CENTER.x)-unit.length*.5,0.)
        dy=max(abs(unit.v-FAN_CENTER.y)-unit.width*.5,0.)
        clearance=hypot(dx,dy)-fan_radius
        near,_,_,distance=survey.tree(FAN).find_nearest(unit.light_origin)
        if clearance<.35 or near is None or distance<.35:
            return {"fixture":unit.key,"passed":False,"reason":"too close to saved fan or air conditioning"}
        extras={"fan_and_ac_component":FAN,"saved_fan_swept_radius_m":round(fan_radius,6),
                "fixture_edge_to_fan_sweep_m":round(clearance,6),"closest_saved_equipment_m":round(distance,6)}
    return {"fixture":unit.key,"passed":True,"room":unit.room,"support_xyz_m":points,"below":views,
            "local_light_origin_m":rounded(local(unit.light_origin)),"mount_evidence":"inferred",**extras}


def choices(scene, rooms, units):
    available={u.room for u in units}
    if rooms is not None:
        values=(rooms,) if isinstance(rooms,str) else rooms
    else:
        values=str(scene.get(indoor17.ROOM_FILTER,"")).split(",")
    selected={label.strip().removeprefix("000137/") for label in values if label.strip()}
    if selected or rooms is not None:
        return selected & available
    if not scene.camera or not scene.get(indoor17.CAMERA_SWITCH,1):
        return {LOBBY,GROUND_PATH,"L02-HALL-E","L02-HALL-W"}
    eye=local(scene.camera.matrix_world.translation)
    level=min(range(1,13),key=lambda n:abs(eye.z-(HEIGHTS[n-1]+1.58)))
    inside_room=25.90<eye.x<30.10 and 6.60<eye.y<11.50 and 19.22<eye.z<21.92
    return {u.room for u in units if u.floor==level and (u.room!=ROOM or inside_room) and
            indoor17.camera_order(scene,{"origin_m":u.light_origin,"purpose":"entry" if u.room==LOBBY else "corridor"}) is not None}


def set_controls(scene):
    indoor17.phase(scene,initialize=True)
    for key in (PUBLIC,DORM):
        if key not in scene:
            scene[key]=0
            scene.id_properties_ui(key).update(min=0,max=1,default=0)


def key_for(room):
    return DORM if room==ROOM else PUBLIC


def wire(curve,scene,key,values):
    drive=curve.driver
    drive.type="SCRIPTED"
    for name,prop in (("phase",CLOCK),("lived",key)):
        variable=drive.variables.new()
        variable.name=name
        variable.type="SINGLE_PROP"
        target=variable.targets[0]
        target.id_type="SCENE"
        target.id=scene
        target.data_path=f'["{prop}"]'
    a,b,c=values
    drive.expression=f"lived*({a:g} if phase<0.5 else ({b:g} if phase<1.5 else {c:g}))"
    if not drive.is_simple_expression:
        raise ValueError("488 requires native script-free drivers")


def finish(name,color,rough,metal=0.):
    m=bpy.data.materials.get(name)
    if not m:
        m=bpy.data.materials.new(name)
        m.diffuse_color=(*color,1.)
        m.use_nodes=True
        shade=m.node_tree.nodes.get("Principled BSDF")
        shade.inputs["Base Color"].default_value=m.diffuse_color
        shade.inputs["Roughness"].default_value=rough
        shade.inputs["Metallic"].default_value=metal
    return m


def diffuser(scene, unit):
    name=f"488 · {scene.name} · {key_for(unit.room)} · {unit.watts[1]:g} · 乳白灯罩"
    material=bpy.data.materials.get(name)
    if material:
        return material
    m=finish(name,(.76,.75,.72),.39)
    graph=m.node_tree
    source=graph.nodes.new("ShaderNodeValue")
    source.name="488 · 漫射开关"
    wire(source.outputs[0].driver_add("default_value"),scene,key_for(unit.room),tuple(e*.114 for e in unit.watts))
    ray=graph.nodes.new("ShaderNodeLightPath")
    rays=graph.nodes.new("ShaderNodeMath")
    rays.operation="MAXIMUM"
    graph.links.new(ray.outputs["Is Glossy Ray"],rays.inputs[0])
    graph.links.new(ray.outputs["Is Camera Ray"],rays.inputs[1])
    mask=graph.nodes.new("ShaderNodeMath")
    mask.operation="MULTIPLY"
    graph.links.new(source.outputs[0],mask.inputs[0])
    graph.links.new(rays.outputs[0],mask.inputs[1])
    shade=graph.nodes.get("Principled BSDF")
    shade.inputs["Emission Color"].default_value=(1.,.979,.936,1.)
    graph.links.new(mask.outputs[0],shade.inputs["Emission Strength"])
    return m


def label(obj, unit, mode):
    obj[MARK]=True
    obj["component_id"]=f"488.DormLight.{unit.key}.{mode}"
    obj["part_id"]="SYSU-SC-DRAFT-PART-000137"
    obj["entity_id"]="SYSU-SC-DRAFT-BLDG-000137"
    obj["geometry_revision"]="SYSU-SC-DRAFT-GEOM-000137-R001"
    obj["room_id"]=unit.room
    obj["evidence_state"]="inferred"
    obj["supported_by"]=unit.substrate


def polygon(unit):
    a,b=unit.length/2.,unit.width/2.
    if unit.shape=="disc":
        return [(a*cos(j*pi/16.),b*sin(j*pi/16.)) for j in range(32)]
    radius=.027
    centers=((a-radius,b-radius),(-a+radius,b-radius),(-a+radius,-b+radius),(a-radius,-b+radius))
    return [(x+radius*cos((corner+j/5.)*pi/2.),y+radius*sin((corner+j/5.)*pi/2.))
            for corner,(x,y) in enumerate(centers) for j in range(6)]


def fitting(scene,c,unit):
    outline=polygon(unit)
    n=len(outline)
    bottom=unit.underside-unit.offset
    layers=((.79,unit.underside+.011),(1.,unit.underside-.004),(1.,bottom+.014),(.88,bottom+.003),(.79,bottom))
    vertices=[xyz(unit.u+x*scale,unit.v+y*scale,z) if not unit.along_v else xyz(unit.u-y*scale,unit.v+x*scale,z)
              for scale,z in layers for x,y in outline]
    faces=[]
    for layer in range(len(layers)-1):
        for i in range(n):
            a=layer*n+i
            b=layer*n+(i+1)%n
            faces.append((a+n,b+n,b,a))
    faces.append(tuple(reversed(range((len(layers)-1)*n,len(layers)*n))))
    faces.append(tuple(range(n)))
    name=f"488 · {unit.key} · 贴板灯具"
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(finish("488 · 灰白灯体",(.68,.66,.63),.42,.24))
    mesh.materials.append(diffuser(scene,unit))
    mesh.polygons[-2].material_index=1
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    c.objects.link(obj)
    label(obj,unit,"housing")

    light=bpy.data.lights.new(f"488 · {unit.key} · 配光",type="AREA")
    light.shape="DISK" if unit.shape=="disc" else "RECTANGLE"
    light.size=unit.length*.78
    if unit.shape!="disc":
        light.size_y=unit.width*.72
    light.spread=radians(107 if unit.shape=="disc" else 116)
    light.color=(1.,.974,.925)
    wire(light.driver_add("energy"),scene,key_for(unit.room),unit.watts)
    obj=bpy.data.objects.new(light.name,light)
    obj.location=unit.light_origin
    obj.rotation_euler[2]=U.to_2d().angle_signed(Vector((1.,0.)))+(pi/2. if unit.along_v else 0.)
    c.objects.link(obj)
    label(obj,unit,"area")


def existing(scene):
    return next((c for c in scene.collection.children if c.get(MARK)==ZONE),None)


def selected_units(scene,rooms):
    units=layout()
    selected=choices(scene,rooms,units)
    return [unit for unit in units if unit.room in selected]


def apply(scene,code=PART,*,section=None,rooms=None):
    if str(code)!=PART or section!=ZONE:
        return {"code":str(code),"passed":True,"applicable":False,"areas":0}
    surveyed=Saved(scene)
    if not surveyed.pieces:
        return {"code":PART,"passed":True,"applicable":False,"areas":0}
    picked=selected_units(scene,rooms)
    inspected={unit.key:seat(surveyed,unit) for unit in picked}
    problems=[r for r in inspected.values() if not r["passed"]]
    if problems:
        raise ValueError(json.dumps(problems,ensure_ascii=False))
    set_controls(scene)
    group=existing(scene)
    if group is None:
        group=bpy.data.collections.new("R17.1 · 488 宿舍公共与样板间照明")
        group[MARK]=ZONE
        scene.collection.children.link(group)
    live={u.room for u in picked}
    collections={c["room_id"]:c for c in group.children}
    for room,c in collections.items():
        c.hide_render=room not in live
        c.hide_viewport=c.hide_render
    for room in sorted(live-collections.keys()):
        sub=bpy.data.collections.new(f"488 · {room} · 可独立关灯")
        sub["room_id"]=room
        group.children.link(sub)
        for unit in picked:
            if unit.room==room:
                fitting(scene,sub,unit)
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    return review(scene,code,verified=inspected)


def review(scene,code=PART,*,verified=None):
    group=existing(scene) if str(code)==PART else None
    if not group:
        return {"code":str(code),"passed":True,"applicable":False,"areas":0}
    unit_by_id={u.key:u for u in layout()}
    errors=[]
    result={}
    stage=max(0,min(2,int(scene.get(CLOCK,0))))
    if verified is None:
        surveyed=Saved(scene)
        live={c["room_id"] for c in group.children if not c.hide_render}
        verified={u.key:seat(surveyed,u) for u in unit_by_id.values() if u.room in live}
    for row in verified.values():
        if not row["passed"]:
            errors.append(row)
    for sub in group.children:
        if sub.hide_render:
            continue
        room=sub["room_id"]
        gate=int(scene.get(key_for(room),0))
        seen={}
        bodies=set()
        original={u.key for u in unit_by_id.values() if u.room==room}
        for obj in sub.objects:
            uid,kind=obj["component_id"].split(".")[-2:]
            u=unit_by_id[uid]
            if kind=="area":
                local_energy=obj.data.energy
                native=obj.data.animation_data.drivers[0].driver.is_simple_expression
                if not native or abs(local_energy-u.watts[stage]*gate)>.003 or (obj.matrix_world.translation-u.light_origin).length>.003:
                    errors.append({"fixture":uid,"reason":"off schedule or detached source"})
                seen[uid]=round(local_energy,5)
            else:
                tree=obj.data.materials[1].node_tree
                display=tree.nodes["488 · 漫射开关"].outputs[0].default_value
                body_top=max((obj.matrix_world@v.co).z for v in obj.data.vertices)
                if abs(body_top-(u.underside+.011))>.003 or abs(display-.114*u.watts[stage]*gate)>.003:
                    errors.append({"fixture":uid,"reason":"visible diffuser does not match the slab contact or time"})
                bodies.add(uid)
        if set(seen)!=original or bodies!=original:
            errors.append({"room":room,"reason":"registered fixture count mismatch"})
        result[room]={"area_count":len(seen),"watts":round(sum(seen.values()),5),"fixtures":seen}
    return {"code":PART,"passed":not errors,"applicable":True,"section":ZONE,"areas":sum(v["area_count"] for v in result.values()),
            "rooms":result,"mount_proofs":verified,"errors":errors}


def restore(scene,code=PART):
    group=existing(scene) if str(code)==PART else None
    if group:
        for sub in list(group.children):
            for obj in list(sub.objects):
                if obj.get(MARK):
                    bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.collections.remove(sub)
        bpy.data.collections.remove(group)
        for key in (PUBLIC,DORM):
            if key in scene:
                del scene[key]
    return {"code":str(code),"passed":True,"areas":0}
