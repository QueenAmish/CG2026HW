"""Assemble the native R09 road strip and its preserved solid paving in R15."""

import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r15 import V02, R09, digest, key, take, triangles, visible, xyz

R11=V02/"M3-松园湖白模复核R11"
sys.path.insert(0,str(R11/"铺石"))
from paving_finish import Blocks, fit


REVISION="R15-CAMPUS-ROAD-WHITE-02"
GROUND="R15/ROAD/NATIVE-GROUND"
PLAN=HERE/"道路裁接与铺边.json.gz"
ALBEDO={
    "motor":("R15 白模 · 车行沥青",.36),
    "shared_stone":("R15 白模 · 花岗岩校道",.61),
    "pedestrian":("R15 白模 · 步行承托",.69),
    "soft":("R15 白模 · 原软地",.51),
    "adjacent":("R15 白模 · 既有场地",.57),
    "legacy":("R15 白模 · 原实体石板",.67),
    "edging":("R15 白模 · 齐平石缘",.61),
    "pedestal":("R15 白模 · 北门步行石板",.72),
}
ROLE={"soft":0,"motor":101,"shared_stone":102,"pedestrian":103,"adjacent":0}
CODE="source_surface_code"
HARD={1,2,7,8,9,14,15,47,72,100,119,123,201,202,203,204,211,212,213,214}


def recipe():
    with gzip.open(PLAN,"rt",encoding="utf-8") as f:
        result=json.load(f)
    if result["revision"]!=REVISION:
        raise ValueError("R15 道路白模数据和运行模块版本不符。")
    return result


def neutral(role):
    name,shade=ALBEDO[role]
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(shade,shade,shade,1.)
    m.roughness=.82
    return m


def surface(scene):
    return [o for o in scene.objects if visible(o) and CODE in o.data.attributes]


class Bed:
    def __init__(self,objects):
        p=[]
        faces=[]
        self.code=[]
        self.zone=[]
        self.owner=[]
        for o in objects:
            f,parents=triangles(o)
            w=xyz(o)
            attr=o.data.attributes[CODE]
            codes=take(attr.data,"value",len(o.data.polygons),np.int32)[parents]
            formal=o.data.attributes.get("r15_road_zone")
            labels=take(formal.data,"value",len(o.data.polygons),np.int32)[parents] if formal else np.zeros(len(f),np.int32)
            faces.extend((f+len(p)).tolist())
            p.extend(w.tolist())
            self.code.extend(codes.tolist())
            self.zone.extend(labels.tolist())
            self.owner.extend([key(o)]*len(f))
        self.tree=BVHTree.FromPolygons(p,faces,all_triangles=True)

    def at(self,xy):
        x,y=xy
        for dx,dy in ((0.,0.),(.00011,0.),(-.00011,0.),(0.,.00011),(0.,-.00011)):
            p,_,i,_=self.tree.ray_cast((float(x+dx),float(y+dy),45.),(0.,0.,-1.),72.)
            if p is not None:
                return float(p.z),self.code[i],self.zone[i],self.owner[i]
        return None,-1,0,""

    def tap(self,xy,center=None):
        q=self.at(xy)
        return q[0],q[1]


def create_mesh(name,vertices,faces_,materials,ids):
    m=bpy.data.meshes.new(name)
    m.from_pydata(vertices,[],faces_)
    m.update()
    if m.validate(verbose=False):
        raise ValueError(f"R15 白模保存拓扑校验失败 {name}")
    for role in materials:
        m.materials.append(neutral(role))
    m.polygons.foreach_set("material_index",np.asarray(ids,dtype=np.int32))
    return m


def int_face_attr(m,name,values):
    m.attributes.new(name,"INT","FACE").data.foreach_set("value",np.asarray(values,dtype=np.int32))


def base_mesh(plan):
    lookup={}
    points=[]
    faces_=[]
    codes=[]
    roles=[]
    sources=[]
    mats=[]
    tag={}
    unique=set()
    for parent,code,role,p in plan["terra_triangles"]:
        ids=[]
        for pos in np.asarray(p,dtype=np.float32):
            point=tuple(pos)
            if point not in lookup:
                lookup[point]=len(points)
                points.append(point)
            ids.append(lookup[point])
        uniq=tuple(sorted(ids))
        if len(set(ids))!=3 or uniq in unique:
            continue
        q=np.array([points[i] for i in ids],dtype=float)[:,:2]
        if abs(np.linalg.det(q[1:]-q[0]))<3.e-9:
            continue
        unique.add(uniq)
        faces_.append(ids)
        codes.append(code)
        roles.append(ROLE[role])
        sources.append(parent)
        mats.append(tag.setdefault(role,len(tag)))
    organic=create_mesh("R15 · 园北路至北门原承托",points,faces_,tag,mats)
    for name,vector in ((CODE,codes),("r15_road_zone",roles),("r15_r09_parent_face",sources)):
        int_face_attr(organic,name,vector)
    organic.update()
    return organic,len(faces_)


def partitions(mesh):
    n=len(mesh.vertices)
    join=np.arange(n,dtype=np.int32)

    def root(i):
        while i!=join[i]:
            join[i]=join[join[i]]
            i=int(join[i])
        return i

    edges=take(mesh.edges,"vertices",len(mesh.edges)*2,np.int32).reshape(-1,2)
    for a,b in edges:
        join[root(int(a))]=root(int(b))
    return np.asarray([root(i) for i in range(n)],dtype=np.int32)


def previous_paving(collection,plan,bed):
    record=plan["previous_hard_piece_inventory"]
    if digest(R09)!=plan["R09_building_scene_sha256"]:
        raise ValueError("R15 复用的 R09 原板面源归档指纹不同。")
    reports=[]
    for index,row in enumerate(record,1):
        role="pedestrian" if "1554389150" in row["feature_id"] else "shared_stone"
        material="pedestal" if role=="pedestrian" else "legacy"
        store=Blocks()
        controls=[]
        lost=[]
        for outline in row["recovered_closed_outline_candidates"]:
            use,reason=fit(np.array(outline),bed,HARD,depth=3)
            if reason:
                lost.append(reason)
            for element in use:
                controls.append(store.add(element,material,False,"stone"))
        if not controls or len(lost)>len(row["recovered_closed_outline_candidates"])*.10:
            raise ValueError(f"原投影内无法建实地板 {row['feature_id']} {lost[:16]}")
        name="R15 · R09 原铺排重建闭合体 · "+row["mesh_name"]
        mesh=create_mesh(name,store.points,store.faces,store.palette,store.face_mat)
        int_face_attr(mesh,"r15_paver_unit",store.ids)
        o=bpy.data.objects.new(name,mesh)
        collection.objects.link(o)
        o["component_id"]=f"R15/ROAD/R09-PAVING/{index:02d}"
        o["geometry_revision"]=REVISION
        o["feature_id"]=row["feature_id"]
        o["r15_use"]=role
        o["source_status"]="Measured R09 paver plan; reconstructed closed depth on native support"
        tests=np.linspace(0,len(controls)-1,min(32,len(controls)),dtype=int)
        reports.append({"component_id":key(o),"feature_id":row["feature_id"],"closed_units":store.total,
                        "source_projected_area_in_owned_ground_m2":row["source_projected_area_in_owned_ground_m2"],
                        "recovered_plan_units":len(row["recovered_closed_outline_candidates"]),"unsupported_outline_count":len(lost),
                        "reference_controls":[controls[j] for j in tests]})
    return reports


def tongue_mesh(collection,bed,plan):
    out=Blocks()
    native=[]
    lost=[]
    for original in plan["tongue_closed_units"]:
        p=np.asarray(original["xy"],dtype=float)
        closed,problem=fit(p,bed,(1,14),depth=3)
        if problem:
            lost.append((original["xy"],problem))
        for piece in closed:
            native.append(out.add(piece,"edging" if original["edge"] else "pedestal",original["edge"],"stone"))
    if not native or len(lost)>len(plan["tongue_closed_units"])*.08:
        raise ValueError(f"北门步行舌铺面失去承托 {lost[:8]}")
    data=create_mesh("R15 · 北门步行舌齐平石板和边石",out.points,out.faces,out.palette,out.face_mat)
    int_face_attr(data,"r15_paver_unit",out.ids)
    int_face_attr(data,"r15_flush_edge",out.roles)
    obj=bpy.data.objects.new(data.name,data)
    collection.objects.link(obj)
    obj["component_id"]="R15/ROAD/GATE-TONGUE-STONES"
    obj["geometry_revision"]=REVISION
    obj["paving_width_evidence"]="R07 archived plan and corresponding north gate floor evidence"
    return {"component_id":key(obj),"closed_units":len(native),"flush_edge_units":sum(x["edge"] for x in native),
            "rejected":lost,"spot_controls":native}


def apply(scene):
    running=scene.get("r15_road_revision")
    if running==REVISION:
        return json.loads(scene["r15_road_receipt"])
    if running:
        raise ValueError("载入已锁 R14 后执行当前道路白模，现景已有其他 R15 道路试装。")
    current={key(o) for o in scene.objects}
    if "R14/ROAD/YUANBEI/W" not in current:
        raise ValueError("R15 道路需要已锁 R14 西向接头。")
    plan=recipe()
    mesh,total=base_mesh(plan)
    collection=bpy.data.collections.new("R15 · 园北路至北门交通白模")
    scene.collection.children.link(collection)
    obj=bpy.data.objects.new(mesh.name,mesh)
    collection.objects.link(obj)
    obj["component_id"]=GROUND
    obj["part_id"]="SYSU-SC-R15-CAMPUS-ROAD"
    obj["geometry_revision"]=REVISION
    obj["white_model_semantics"]=json.dumps(ROLE)
    bpy.context.view_layer.update()
    support=Bed([obj])
    old=previous_paving(collection,plan,support)
    gate=tongue_mesh(collection,support,plan)
    res={"revision":REVISION,"frozen_R14_sha256":plan["R14_sha256"],"source_R09_TIN_sha256":plan["R09_TIN_sha256"],
         "ground_component":GROUND,"native_triangles_and_gate_base":total,"retained_R09_real_solids":old,
         "gate_closed_units":gate,"northgate_grade_controls":plan["northgate_grade_controls"],
         "east_handoff_xy_m":plan["east_handoff_xy_m"],"yixian_transition_xy_m":plan["yixian_transition_xy_m"],
         "possession":plan["possession"],"planting_exclusion":plan["planting_exclusion"]}
    scene["r15_road_receipt"]=json.dumps(res,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    scene["r15_road_revision"]=REVISION
    bpy.context.view_layer.update()
    return res


def review_final(scene):
    from verify_r15 import read_saved
    return read_saved(scene)
