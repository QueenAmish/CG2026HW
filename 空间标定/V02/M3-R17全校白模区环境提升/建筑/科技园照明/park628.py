"""Reversible public-room light for the packed west_lake_gate 628 building."""

from dataclasses import dataclass
import gzip
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "建筑/室内照明")]
from public17 import CLOCK
import indoor17

CODE = "000102"
ZONE = "west_lake_gate"
GROUP = "R17.1 · 628 西门室内照明"
MARK = "r171_628_entry_light"
MEETING = "照明 · 000102 报告厅会议"
PUBLIC = "照明 · 000102 公共交通使用"
HALL = "L2-N01"
LOBBY = "L1-W-HALL"
L1_PATH = "L1-W-FIRST-PASSAGE"
L2_PATH = "L2-W-REPORT-APPROACH"
BAND = "L2-N01-soft-corner-ceiling-surround"
DUCTS = "L2-N01-ceiling-ducts-tracks-and-cassettes"
MEMBERS = (BAND, DUCTS, "L2-continuous-concrete-slab", "L3-continuous-concrete-slab")
PACKED = ROOT / "实景精修/装配/实网格/000102.blend"
INDEX = ROOT / "实景精修/装配/构件定位/000102.json.gz"
DESIGN = ROOT.parent / "全校高精度白模/批次23/000102_中大科技园一期/预审骨架.json"
frame = json.loads(DESIGN.read_text(encoding="utf-8"))["transform"]
O = Vector((*frame["v01_origin_of_local_grid"], 0.))
U = Vector((*frame["east_along_long_axis"], 0.))
V = Vector((*frame["north_inward_axis"], 0.))
UP = Vector((0., 0., 1.))


def xyz(x, y, z):
    return O+x*U+y*V+z*UP


def rounded(coords):
    return [round(float(value), 6) for value in coords]


@dataclass(frozen=True)
class Fixture:
    key: str
    room: str
    x: float
    y: float
    seat: float
    radius: float
    substrate: str
    rates: tuple
    bias: float = 0.

    @property
    def lens(self):
        return self.seat-(.017 if self.room==HALL else .041)

    @property
    def source(self):
        return xyz(self.x,self.y,self.lens-.010)


def rim_points(row):
    first=row["face_start"]
    obj=row["object"]
    points=[]
    for f in obj.data.polygons[first:first+row["face_count"]]:
        if len(f.vertices)!=14 or not .0084<f.area<.0093:
            continue
        normal=obj.matrix_world.to_3x3().inverted().transposed()@f.normal
        if normal.z>-.85:
            continue
        center=obj.matrix_world@f.center
        if abs(center.z-21.711)>.008:
            continue
        local=center-O
        points.append((local.dot(U),local.dot(V),center.z))
    if len(points)!=20:
        raise ValueError(f"628's original perimeter survey needs 20 circular trim bottoms, found {len(points)}")
    return points


def layout(rim_row):
    items=[]
    rim=rim_points(rim_row)
    for side,direction,half in (("S",.29,lambda y:y<20.),("N",-.29,lambda y:y>20.)):
        row=sorted(point for point in rim if half(point[1]))
        if len(row)!=10:
            raise ValueError(f"Unexpected composition of the two 628 light rows on side {side}")
        for index,(x,y,z) in enumerate(row):
            day=(18.5 if direction>0 else 12.5) if index>1 else (15.5 if direction>0 else 11.0)
            evening=25. if index>1 else 21.
            items.append(Fixture(f"H-{side}-{index+1:02d}",HALL,x,y,z,.062,BAND,(day,evening,0.),direction))
    for room, ceiling, fixtures, radius, power in (
        (LOBBY,18.23,((1.27,13.16),(3.36,12.37),(5.04,13.35),(1.29,15.64)),.122,(12.,22.,6.)),
        (L1_PATH,18.23,((1.29,18.08),(1.34,20.30)),.097,(12.5,18.,8.)),
        (L2_PATH,22.23,((1.31,19.96),(1.32,16.25),(2.59,13.38),(6.23,13.41),(10.63,13.36)),.096,(12.,18.,7.)),
    ):
        source="L2-continuous-concrete-slab" if ceiling<20. else "L3-continuous-concrete-slab"
        for i,(x,y) in enumerate(fixtures,1):
            items.append(Fixture(f"{room}-{i:02d}",room,x,y,ceiling,radius,source,power))
    return items


def locate(scene):
    inside=bpy.data.collections.get("R17_In_000102")
    if not inside or not any(scene.objects.get(obj.name) for obj in inside.all_objects):
        return {},{}
    with gzip.open(INDEX,"rt",encoding="utf-8") as handle:
        index=json.load(handle)
    if not index["part_id"].endswith(CODE):
        raise ValueError("000102 localization index belongs to a different part")
    by_name, by_component = {}, {}
    for group in ("R17_In_000102","R17_Out_000102"):
        for values in index["parts"].get(group,[]):
            row=dict(zip(index["columns"],values,strict=True))
            obj=scene.objects.get(row["mesh"])
            if obj and obj.type=="MESH":
                row["object"]=obj
                by_component[row["component_id"]]=row
                by_name.setdefault(obj.name,[]).append(row)
    if not all(part in by_component for part in MEMBERS):
        raise ValueError("The 000102 interior and its supporting outer slab must both be loaded")
    return by_name,by_component


def tree(row):
    obj=row["object"]
    start=row["vertex_start"]
    count=row["vertex_count"]
    first=row["face_start"]
    points=[obj.matrix_world @ vertex.co for vertex in obj.data.vertices[start:start+count]]
    faces=[tuple(v-start for v in polygon.vertices) for polygon in obj.data.polygons[first:first+row["face_count"]]]
    if not faces or any(not 0<=v<count for polygon in faces for v in polygon):
        raise ValueError(f"Invalid original mesh range {row['component_id']}")
    return BVHTree.FromPolygons(points,faces)


def ray(scene, deps, pieces, start, direction, limit):
    seed=start
    for _ in range(16):
        remaining=limit-(seed-start).length
        if remaining<=0:
            return None
        ok,point,normal,face,obj,_=scene.ray_cast(deps,seed,direction,distance=remaining)
        if not ok:
            return None
        if not obj.get(MARK) and not obj.hide_render:
            src=next((p for p in pieces.get(obj.name,()) if p["face_start"]<=face<p["face_start"]+p["face_count"]),None)
            return src["component_id"] if src else obj.name, point, face
        seed=point+direction*.001
    raise ValueError("A local 628 ray cannot exit the lamp overlay")


def check_seats(scene):
    by_name,parts=locate(scene)
    if not parts:
        return {},[]
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    solids={key:tree(parts[key]) for key in MEMBERS}
    notes={}
    units=layout(parts[BAND])
    for f in units:
        zones=[]
        for a,b in ((0.,0.),(.62,0.),(-.62,0.),(0.,.62),(0.,-.62)):
            at=xyz(f.x+a*f.radius,f.y+b*f.radius,f.seat-.13)
            surface,_,face,_=solids[f.substrate].ray_cast(at,UP,.184)
            first=ray(scene,deps,by_name,at,UP,.184)
            if surface is None or abs(surface.z-f.seat)>.005 or not first or first[0]!=f.substrate:
                raise ValueError(f"{f.key} lacks its expected supporting surface: {first}, {surface}")
            zones.append({"point_m":rounded(surface),"source_face":face})
        floor=ray(scene,deps,by_name,f.source,-UP,7.)
        if not floor or f.source.z-floor[1].z<1.65:
            raise ValueError(f"{f.key} is obscured below the optical face: {floor}")
        head_join=None
        if f.room==HALL:
            # Trace the existing ring's rail and its original ceiling hanger independently of the equipment mesh.
            base=xyz(f.x,f.y,22.35)
            hanger,_,_,_=solids[BAND].ray_cast(base,-UP,.23)
            slab,_,_,_=solids["L3-continuous-concrete-slab"].ray_cast(xyz(f.x,f.y,22.11),UP,.27)
            if hanger is None or slab is None or abs(hanger.z-slab.z)>.006:
                raise ValueError(f"{f.key} has no saved hanger-to-slab contact")
            free,_,_,_=solids[DUCTS].find_nearest(f.source,3.)
            if free is not None and (free-f.source).length<.20:
                raise ValueError(f"{f.key} is too close to an existing air or projection fixture")
            head_join={"upper_support_world_m":rounded(hanger),"slab_underside_world_m":rounded(slab),
                       "separation_m":round(slab.z-hanger.z,6),"nearest_equipment_m":round((free-f.source).length,6) if free is not None else None}
        notes[f.key]={"existing_component":f.substrate,"packed_mesh":parts[f.substrate]["mesh"],
                      "face_start":parts[f.substrate]["face_start"],"face_samples":zones,"ceiling_join":head_join,
                      "lens_center_world_m":rounded(xyz(f.x,f.y,f.lens)),"below_world_m":rounded(floor[1]),
                      "below_component":floor[0],"clearance_m":round(f.source.z-floor[1].z,6),
                      "evidence_state":"photo_estimated" if f.room==HALL else "inferred"}
    return notes,units


def watch(scene):
    indoor17.phase(scene,initialize=True)
    for key in (MEETING,PUBLIC):
        if key not in scene:
            scene[key]=0
            scene.id_properties_ui(key).update(min=0,max=1,default=0)


def gate(room):
    return MEETING if room==HALL else PUBLIC


def drive(channel,scene,key,stages):
    driver=channel.driver
    driver.type="SCRIPTED"
    for name,prop in (("phase",CLOCK),("occupied",key)):
        variable=driver.variables.new()
        variable.name=name
        variable.type="SINGLE_PROP"
        target=variable.targets[0]
        target.id_type="SCENE"
        target.id=scene
        target.data_path=f'["{prop}"]'
    work,evening,late=stages
    driver.expression=f"occupied*({work:g} if phase<0.5 else ({evening:g} if phase<1.5 else {late:g}))"
    if not driver.is_simple_expression:
        raise ValueError("Enabling 628 lights must not require script execution")


def shell_materials():
    mats=[]
    for name,color,metallic,roughness in (
        ("628 · 雾白短沿",(.67,.66,.63),.34,.38),
        ("628 · 磨砂反光边",(.39,.389,.37),.61,.34),
    ):
        material=bpy.data.materials.get(name)
        if not material:
            material=bpy.data.materials.new(name)
            material.use_nodes=True
            material.diffuse_color=(*color,1.)
            bsdf=material.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value=material.diffuse_color
            bsdf.inputs["Metallic"].default_value=metallic
            bsdf.inputs["Roughness"].default_value=roughness
        mats.append(material)
    return mats


def opal(scene,unit):
    name=f"628 · {scene.name} · {unit.room} · {unit.rates[0]:g}W 灯面"
    material=bpy.data.materials.get(name)
    if material:
        return material
    material=bpy.data.materials.new(name)
    material.diffuse_color=(.80,.797,.766,1.)
    material.use_nodes=True
    tree=material.node_tree
    shade=tree.nodes.get("Principled BSDF")
    shade.inputs["Base Color"].default_value=material.diffuse_color
    shade.inputs["Roughness"].default_value=.43
    shade.inputs["Emission Color"].default_value=(1.,.97,.91,1.)
    value=tree.nodes.new("ShaderNodeValue")
    value.name="628 · 分时漫面"
    drive(value.outputs[0].driver_add("default_value"),scene,gate(unit.room),tuple(power*.066 for power in unit.rates))
    ray_type=tree.nodes.new("ShaderNodeLightPath")
    visible=tree.nodes.new("ShaderNodeMath")
    visible.operation="MAXIMUM"
    tree.links.new(ray_type.outputs["Is Camera Ray"],visible.inputs[0])
    tree.links.new(ray_type.outputs["Is Glossy Ray"],visible.inputs[1])
    mask=tree.nodes.new("ShaderNodeMath")
    mask.operation="MULTIPLY"
    tree.links.new(value.outputs[0],mask.inputs[0])
    tree.links.new(visible.outputs[0],mask.inputs[1])
    tree.links.new(mask.outputs[0],shade.inputs["Emission Strength"])
    return material


def mark(obj,unit,kind):
    obj[MARK]=True
    obj["component_id"]=f"628.ParkLight.{unit.key}.{kind}"
    obj["part_id"]="SYSU-SC-DRAFT-PART-000102"
    obj["entity_id"]="SYSU-SC-DRAFT-BLDG-000102"
    obj["geometry_revision"]="SYSU-SC-DRAFT-GEOM-000102-R001"
    obj["room_id"]=unit.room
    obj["attached_to"]=unit.substrate
    obj["evidence_state"]="photo_estimated" if unit.room==HALL else "inferred"


def body(scene,group,unit,mats):
    r=unit.radius
    seat=unit.seat
    z=unit.lens
    sections=28
    depths=((r*.83,seat+.009),(r,seat-.004),(r,z-.006),(r*.72,z-.006),(r*.67,z))
    verts=[xyz(unit.x+radius*cos(2*pi*i/sections),unit.y+radius*sin(2*pi*i/sections),h)
           for radius,h in depths for i in range(sections)]
    faces=[]
    for j in range(len(depths)-1):
        for i in range(sections):
            a=j*sections+i
            b=j*sections+(i+1)%sections
            faces.append((a+sections,b+sections,b,a))
    faces.append(tuple(reversed(range((len(depths)-1)*sections,len(depths)*sections))))
    faces.append(tuple(range(sections)))
    name=f"628 · {unit.key} · 灯座、反射口与漫面"
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for mat in (*mats,opal(scene,unit)):
        mesh.materials.append(mat)
    for index,face in enumerate(mesh.polygons):
        face.material_index=2 if index==len(faces)-2 else (1 if 2*sections<=index<4*sections else 0)
        face.use_smooth=index<2*sections
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    mark(obj,unit,"fixture")


def source(scene,group,unit):
    data=bpy.data.lights.new(f"628 · {unit.key} · 配光",type="AREA")
    data.shape="DISK"
    data.size=unit.radius*1.27
    data.spread=radians(111 if unit.room==HALL else 105)
    data.color=(1.,.979,.937) if unit.room==HALL else (1.,.951,.876)
    drive(data.driver_add("energy"),scene,gate(unit.room),unit.rates)
    obj=bpy.data.objects.new(data.name,data)
    group.objects.link(obj)
    obj.location=unit.source
    obj.rotation_euler=(-UP+unit.bias*V).normalized().to_track_quat("-Z","Y").to_euler()
    mark(obj,unit,"area")


def existing(scene):
    return next((c for c in scene.collection.children if c.get(MARK)==ZONE),None)


def rooms_to_use(scene, units, rooms):
    if rooms is None:
        selection=str(scene.get(indoor17.ROOM_FILTER,"")).split(",")
    else:
        selection=(rooms,) if isinstance(rooms,str) else rooms
    selected={room.strip().removeprefix(CODE+"/") for room in selection if room.strip()}
    known={f.room for f in units}
    if selected or rooms is not None:
        return selected & known
    if scene.camera and scene.get(indoor17.CAMERA_SWITCH,1):
        purposes={HALL:"hall",LOBBY:"entry"}
        return {f.room for f in units if indoor17.camera_order(scene,{"origin_m":f.source,
                 "purpose":purposes.get(f.room,"corridor")}) is not None}
    return known


def apply(scene,code=CODE,*,section=None,rooms=None):
    if str(code)!=CODE or section!=ZONE:
        return {"code":str(code),"applicable":False,"passed":True,"areas":0}
    mounts,units=check_seats(scene)
    if not units:
        return {"code":str(code),"applicable":False,"passed":True,"areas":0}
    watch(scene)
    chosen=rooms_to_use(scene,units,rooms)
    group=existing(scene)
    if not group:
        group=bpy.data.collections.new(GROUP)
        group[MARK]=ZONE
        scene.collection.children.link(group)
    subjects={c.get("room_id"):c for c in group.children}
    for room,c in subjects.items():
        c.hide_render=room not in chosen
        c.hide_viewport=c.hide_render
    for room in sorted(chosen-subjects.keys()):
        section_node=bpy.data.collections.new(f"628 · {room}")
        section_node["room_id"]=room
        group.children.link(section_node)
        materials=shell_materials()
        for fixture in units:
            if fixture.room==room:
                body(scene,section_node,fixture,materials)
                source(scene,section_node,fixture)
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    return review(scene,code,section=section,verified=(mounts,units))


def review(scene,code=CODE,*,section=None,verified=None):
    group=existing(scene) if str(code)==CODE and section in (None,ZONE) else None
    if not group:
        return {"code":str(code),"applicable":False,"passed":True,"areas":0}
    mounts,units=verified if verified is not None else check_seats(scene)
    by_key={f.key:f for f in units}
    stages=max(0,min(2,int(scene.get(CLOCK,0))))
    rooms, errors = {}, []
    for c in group.children:
        if c.hide_render:
            continue
        room=c["room_id"]
        active=int(scene.get(gate(room),0))
        emitters, shells = {}, set()
        expected={u.key for u in units if u.room==room}
        for obj in c.objects:
            key,kind=obj["component_id"].split(".")[-2:]
            unit=by_key[key]
            if kind=="area":
                energy=obj.data.energy
                direction=(obj.matrix_world.to_3x3()@-UP).normalized()
                if ((unit.source-obj.matrix_world.translation).length>.003 or direction.dot(-UP)<.95 or
                    abs(energy-active*unit.rates[stages])>.003 or not obj.data.animation_data.drivers[0].driver.is_simple_expression):
                    errors.append({"fixture":key,"reason":"source out of position or wrong schedule"})
                emitters[key]=round(energy,6)
            else:
                mesh=obj.data
                top=max((obj.matrix_world@v.co).z for v in mesh.vertices)
                lens_material=mesh.materials[2]
                value=lens_material.node_tree.nodes["628 · 分时漫面"].outputs[0].default_value
                if abs(top-(unit.seat+.009))>.003 or abs(value-active*unit.rates[stages]*.066)>.002:
                    errors.append({"fixture":key,"reason":"incorrect ceiling joint or visible lens state"})
                shells.add(key)
        if expected!=set(emitters) or expected!=shells:
            errors.append({"room":room,"reason":"incomplete registered fixtures"})
        rooms[room]={"area_count":len(emitters),"watts":round(sum(emitters.values()),4),"emitters":emitters}
    return {"code":CODE,"passed":not errors,"section":ZONE,"applicable":True,"areas":sum(row["area_count"] for row in rooms.values()),
            "rooms":rooms,"errors":errors,"original_support":{k:v for k,v in mounts.items() if by_key[k].room in rooms}}


def restore(scene,code=CODE):
    group=existing(scene) if str(code)==CODE else None
    if group:
        for sub in list(group.children):
            for obj in list(sub.objects):
                if obj.get(MARK):
                    bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.collections.remove(sub)
        bpy.data.collections.remove(group)
        for prop in (MEETING,PUBLIC):
            if prop in scene:
                del scene[prop]
    return {"passed":True,"code":str(code),"areas":0}
