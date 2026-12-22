"""Local, removable room-side soffit closure and mounted light channels for hall 124."""

from dataclasses import dataclass
import json
from math import cos,pi,sin
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect408 import CAP,CODE,LAMPS,PATCH,RIG,ROOM,Saved,U,UP,local,source_slot,traced,xyz

GROUP="R17.1 · 408 124 线槽吊装与东顶收口"
STRIPS=(("SOUTH",44.30,28.66,39.19),("NORTH",43.70,40.61,51.18))
LAMP_X=(29.08,31.48,33.82,36.34,38.74,41.20,43.31)
PALETTE={"fabric":"408-124 · 灰色座席面","panel":"408-124 · 暖灰褐吸声板"}


@dataclass(frozen=True)
class Hanger:
    face: int
    at: int
    x: float
    y: float
    channel: float
    deck: float
    channel_face: int
    deck_face: int


def plan(survey):
    if any(k not in survey.parts for k in (CAP,RIG,ROOM)):
        return [],[]
    cap=survey.tree(CAP)
    rig=survey.tree(RIG)
    strips=[]
    for key,x0,y0,y1 in STRIPS:
        probes=[]
        for t in (.035,.25,.50,.75,.965):
            y=y0+t*(y1-y0)
            near,_,edge,_=cap.ray_cast(xyz(x0-.036,y,22.04),UP,.3)
            beyond,_,upper,_=cap.ray_cast(xyz(x0+.035,y,22.04),UP,3.)
            room_side=survey.ray(xyz(x0+.07,y,22.184),U,1.35)
            if near is None or beyond is None or abs(near.z-22.15)>.003 or beyond.z<24.48:
                raise ValueError(f"Original soffit edge changed at {key}, Y {y:g}")
            if not room_side or room_side["component"]!=ROOM or not 44.752<room_side["point_m"][0]<44.758:
                raise ValueError(f"Original hall closure wall changed at {key}, Y {y:g}")
            probes.append({"local_y":round(y,6),"cap_face":edge,"edge_height_m":round(near.z,6),
                           "open_side_first_face":upper,"open_side_height_m":round(beyond.z,6),
                           "wall_face":room_side["face"],"wall_x":room_side["point_m"][0]})
        # The dropped inner lining laps the old deck above its exposed face and ends inside the standing wall.
        strips.append({"key":key,"source_edge_x":x0,"local_x":[x0-.019,44.774],
                       "local_y":[y0-.017,y1+.017],"local_z":[22.157,22.217],
                       "open_region_width_m":round(44.755-x0,3),"original_surface_probes":probes})
    hangers=[]
    for face,registration in survey.lamp_faces().items():
        y=registration["y"]
        for i,x in enumerate(LAMP_X,1):
            anchors=[]
            for dx,dy in ((0.,0.),(.018,.013),(.018,-.013),(-.018,.013),(-.018,-.013)):
                lower,_,lower_id,_=rig.ray_cast(xyz(x+dx,y+dy,22.045),-UP,.128)
                upper,_,upper_id,_=cap.ray_cast(xyz(x+dx,y+dy,22.055),UP,.20)
                if lower is None or upper is None or abs(lower.z-21.98)>.003 or abs(upper.z-22.15)>.003:
                    raise ValueError(f"Original light channel {face} has lost the lower or upper bearing at {i}")
                anchors.append((lower,upper,lower_id,upper_id))
            lower,upper,lower_id,upper_id=anchors[0]
            hangers.append(Hanger(face,i,x,y,lower.z,upper.z,lower_id,upper_id))
    return strips,hangers


class Mesh:
    def __init__(self):
        self.vertices=[]
        self.faces=[]

    def box(self,x0,y0,z0,x1,y1,z1):
        n=len(self.vertices)
        self.vertices.extend(xyz(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)))
        self.faces.extend(tuple(n+j for j in f) for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),
                                                          (1,2,6,5),(2,3,7,6),(3,0,4,7)))

    def tube(self,x,y,z0,z1,radius,sides):
        n=len(self.vertices)
        self.vertices.extend(xyz(x+radius*cos(j*2*pi/sides),y+radius*sin(j*2*pi/sides),z)
                             for z in (z0,z1) for j in range(sides))
        self.faces.append(tuple(n+j for j in reversed(range(sides))))
        self.faces.append(tuple(n+sides+j for j in range(sides)))
        for j in range(sides):
            k=(j+1)%sides
            self.faces.append((n+j,n+k,n+k+sides,n+j+sides))

    def build(self,collection,name,material,kind):
        data=bpy.data.meshes.new(name)
        data.from_pydata(self.vertices,[],self.faces)
        data.materials.append(material)
        data.update()
        obj=bpy.data.objects.new(name,data)
        collection.objects.link(obj)
        obj[PATCH]=True
        obj["component_id"]=name
        obj["part_id"]="SYSU-SC-DRAFT-PART-000284"
        obj["entity_id"]="SYSU-SC-DRAFT-BLDG-000284"
        obj["geometry_revision"]="SYSU-SC-DRAFT-GEOM-000284-R001"
        obj["room_id"]="L1.124"
        obj["evidence_state"]="inferred"
        obj["detail_type"]=kind
        return obj


def material(name,color,roughness,metallic=0.,source=None):
    mat=bpy.data.materials.get(name)
    if mat:
        return mat
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1.)
    if source:
        mat["r17_source_surface"]=source
        mat["r171_408_finish"]=True
    mat.use_nodes=True
    p=mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=mat.diffuse_color
    p.inputs["Roughness"].default_value=roughness
    p.inputs["Metallic"].default_value=metallic
    if source=="soft":
        tex=mat.node_tree.nodes.new("ShaderNodeTexCoord")
        fibers=mat.node_tree.nodes.new("ShaderNodeTexNoise")
        fibers.inputs["Scale"].default_value=510.
        fibers.inputs["Detail"].default_value=1.0
        relief=mat.node_tree.nodes.new("ShaderNodeBump")
        relief.inputs["Strength"].default_value=.18
        relief.inputs["Distance"].default_value=.00065
        mat.node_tree.links.new(tex.outputs["Object"],fibers.inputs["Vector"])
        mat.node_tree.links.new(fibers.outputs["Fac"],relief.inputs["Height"])
        mat.node_tree.links.new(relief.outputs["Normal"],p.inputs["Normal"])
    return mat


def create_geometry(group,strips,hangers):
    white=material("408-124 · 顶边哑光白",(.59,.575,.545),.68)
    steel=material("408-124 · 细杆镀锌灰",(.29,.31,.33),.35,.68)
    for strip in strips:
        mesh=Mesh()
        a,b=strip["local_x"]
        c,d=strip["local_y"]
        e,f=strip["local_z"]
        mesh.box(a,c,e,b,d,f)
        obj=mesh.build(group,f"408.L1.124.EAST-CEILING-RETURN.{strip['key']}",white,"room_side_closure")
        obj["supported_by"]=f"{CAP} · {ROOM}"
    for face in LAMPS:
        assembly=Mesh()
        count=0
        for h in hangers:
            if h.face!=face:
                continue
            x,y,lo,hi=h.x,h.y,h.channel,h.deck
            assembly.box(x-.030,y-.024,lo-.009,x+.030,y+.024,lo+.009)
            assembly.box(x-.029,y-.022,hi-.009,x+.029,y+.022,hi+.009)
            assembly.tube(x,y,lo+.006,hi-.005,.006,12)
            assembly.tube(x,y,lo+.008,lo+.022,.009,6)
            assembly.tube(x,y,hi-.023,hi-.008,.009,6)
            count+=1
        obj=assembly.build(group,f"408.L1.124.LIGHT-CHANNEL-HANGERS.{face:02d}",steel,"suspension")
        obj["count"]=count
        obj["signed_light_face"]=face
        obj["supported_by"]=CAP
        obj["seat_on"]=RIG


def finish_plan(survey):
    result={}
    for key,row in survey.parts.items():
        if key!=RIG and not key.startswith("L1.124.SEATS_"):
            continue
        obj=row["object"]
        start=row["face_start"]
        for p in obj.data.polygons[start:start+row["face_count"]]:
            m=obj.material_slots[p.material_index].material
            name=source_slot(m) if m else None
            role=None
            if key!=RIG and name=="soft":
                role="fabric"
            if key==RIG and name=="furn":
                c=local(obj.matrix_world @ p.center)
                if min(abs(c.x-27.45),abs(c.x-44.70))<.055 and 29.04<c.y<50.94 and 16.68<=c.z<=21.10:
                    role="panel"
            if role:
                result.setdefault(obj.name,{})[p.index]=role
    if set(role for data in result.values() for role in data.values())!={"fabric","panel"}:
        raise ValueError("The exact seat-cover and side-panel ranges must both be present")
    return result


def finish_apply(scene,group,selection):
    if "original_finishes" in group:
        return
    for name in selection:
        obj=scene.objects[name]
        if obj.library or obj.data.library:
            raise ValueError("Load a local 408 derivative before changing the optional hall face bindings")
    finishes={"fabric":material(PALETTE["fabric"],(.112,.116,.124),.76,source="soft"),
              "panel":material(PALETTE["panel"],(.335,.220,.151),.63,source="furn")}
    originals={}
    for name,faces in selection.items():
        obj=scene.objects[name]
        if obj.data.users>1:
            obj.data=obj.data.copy()
        mesh=obj.data
        mapping={k:mesh.materials.find(m.name) for k,m in finishes.items() if k in faces.values()}
        added=[]
        for role,index in mapping.items():
            if index<0:
                mapping[role]=len(mesh.materials)
                added.append(mapping[role])
                mesh.materials.append(finishes[role])
        originals[name]={"original_indices":{str(i):mesh.polygons[i].material_index for i in faces},
                         "added_slots":added}
        for i,role in faces.items():
            mesh.polygons[i].material_index=mapping[role]
        mesh.update()
    group["original_finishes"]=json.dumps(originals,separators=(",",":"))


def group_for(scene):
    return next((c for c in scene.collection.children if c.get(PATCH)==CODE),None)


def group_make(scene):
    group=group_for(scene)
    if not group:
        group=bpy.data.collections.new(GROUP)
        group[PATCH]=CODE
        scene.collection.children.link(group)
    return group


def material_readback(scene,selection):
    counts={role:0 for role in PALETTE}
    errors=[]
    for name,faces in selection.items():
        obj=scene.objects[name]
        for index,role in faces.items():
            m=obj.material_slots[obj.data.polygons[index].material_index].material
            if not m or m.name!=PALETTE[role]:
                errors.append({"finish":role,"mesh":name,"face":index})
            counts[role]+=1
    return counts,errors


def linked_finishes(scene,selection):
    return any(scene.objects[name].library or scene.objects[name].data.library for name in selection)


def apply_finishes(scene,code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    survey=Saved(scene)
    if RIG not in survey.parts:
        return {"code":CODE,"passed":True,"applicable":False}
    selection=finish_plan(survey)
    if linked_finishes(scene,selection):
        return {"code":CODE,"passed":False,"applicable":True,"finish_input":"local_editable_required","material_faces":{}}
    group=group_make(scene)
    finish_apply(scene,group,selection)
    counts,errors=material_readback(scene,selection)
    return {"code":CODE,"passed":not errors,"applicable":True,"input":survey.mode,"material_faces":counts,
            "preserved_five_light_face_ordinals":list(survey.lamp_faces()),"errors":errors}


def apply(scene,code=CODE,*,finishes=False):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    survey=Saved(scene)
    strips,hangers=plan(survey)
    if not strips:
        return {"code":CODE,"passed":True,"applicable":False}
    selection=finish_plan(survey) if finishes else None
    if selection and linked_finishes(scene,selection):
        return {"code":CODE,"passed":False,"applicable":True,"finish_input":"local_editable_required","material_faces":{}}
    group=group_make(scene)
    if not group.get("geometry_installed"):
        create_geometry(group,strips,hangers)
        group["geometry_installed"]=True
    if finishes:
        finish_apply(scene,group,selection)
    bpy.context.view_layer.update()
    return review(scene,code)


def review(scene,code=CODE):
    group=group_for(scene) if str(code)==CODE else None
    if not group:
        return {"code":str(code),"passed":True,"applicable":False}
    survey=Saved(scene)
    if not group.get("geometry_installed") and "original_finishes" in group:
        counts,errors=material_readback(scene,finish_plan(survey))
        return {"code":CODE,"passed":not errors,"applicable":True,"input":survey.mode,"material_faces":counts,
                "preserved_five_light_face_ordinals":list(survey.lamp_faces()),"errors":errors}
    strips,hangers=plan(survey)
    actual={o.get("component_id"):o for o in group.objects if o.get(PATCH)}
    errors=[]
    closed=[]
    for strip in strips:
        name=f"408.L1.124.EAST-CEILING-RETURN.{strip['key']}"
        if name not in actual:
            errors.append(name)
            continue
        confirmations=[]
        for t in (.035,.25,.50,.75,.965):
            v=strip["local_y"][0]+t*(strip["local_y"][1]-strip["local_y"][0])
            for u in (strip["source_edge_x"]+.036,(strip["source_edge_x"]+44.755)/2.,44.717):
                ray=survey.ray(xyz(u,v,21.94),UP,.45,original=False)
                if not ray or ray["component"]!=name or abs(ray["point_m"][2]-22.157)>.002:
                    errors.append({"closure":name,"at":[u,v],"ray":ray})
                else:
                    confirmations.append(ray["point_m"])
        closed.append({**strip,"readback_mount_points":confirmations})
    attached=[]
    original_rig=survey.tree(RIG)
    original_deck=survey.tree(CAP)
    added_assemblies={obj.name:BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                       [tuple(p.vertices) for p in obj.data.polygons]) for obj in actual.values()
                      if obj.get("detail_type")=="suspension"}
    for h in hangers:
        name=f"408.L1.124.LIGHT-CHANNEL-HANGERS.{h.face:02d}"
        obj=actual.get(name)
        if not obj or obj.get("count")!=7:
            errors.append({"hanger_group_missing":name})
            continue
        old_channel=original_rig.ray_cast(xyz(h.x,h.y,22.035),-UP,.12)[0]
        cap=original_deck.ray_cast(xyz(h.x,h.y,22.065),UP,.17)[0]
        t=added_assemblies[obj.name]
        bottom=t.ray_cast(xyz(h.x,h.y,21.93),UP,.15)[0]
        top=t.ray_cast(xyz(h.x,h.y,22.205),-UP,.13)[0]
        if not all(p is not None for p in (old_channel,cap,bottom,top)) or not (.004<old_channel.z-bottom.z<.014 and .004<top.z-cap.z<.014):
            errors.append({"lamp_face":h.face,"support":h.at})
        else:
            attached.append({"original_light_face":h.face,"support_number":h.at,"world_m":traced(xyz(h.x,h.y,h.channel)),
                             "local_xy_m":[h.x,h.y],"channel_face":h.channel_face,"cap_face":h.deck_face,
                             "open_height_m":round(cap.z-old_channel.z,6),
                             "solid_insertions_m":[round(old_channel.z-bottom.z,6),round(top.z-cap.z,6)]})
    counts={}
    if "original_finishes" in group:
        counts,material_errors=material_readback(scene,finish_plan(survey))
        errors.extend(material_errors)
    return {"code":CODE,"passed":not errors and len(attached)==35,"applicable":True,"input":survey.mode,
            "geometry_mount_components":len(actual),"soffit_returns":closed,"hangers":attached,"material_faces":counts,
            "preserved_five_light_face_ordinals":list(survey.lamp_faces()),"errors":errors}


def restore(scene,code=CODE):
    group=group_for(scene) if str(code)==CODE else None
    if not group:
        return {"code":str(code),"passed":True}
    for name,props in json.loads(group.get("original_finishes","{}")).items():
        mesh=scene.objects[name].data
        for index,value in props["original_indices"].items():
            mesh.polygons[int(index)].material_index=value
        for i in reversed(props["added_slots"]):
            if i==len(mesh.materials)-1 and not any(p.material_index==i for p in mesh.polygons):
                mesh.materials.pop(index=i)
        mesh.update()
    for obj in list(group.objects):
        if obj.get(PATCH):
            bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(group)
    bpy.context.view_layer.update()
    return {"code":CODE,"passed":True}
