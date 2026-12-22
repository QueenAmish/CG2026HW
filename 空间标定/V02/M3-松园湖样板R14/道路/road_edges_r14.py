"""Connect the two R09 road stubs and repair the small R14 pavement edge."""

import gzip
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r13 import get, log_key, visible
from road_r14 import CODE, ZONE, REVISION as R14_ROAD, form


PLAN=HERE/"道路收边与接头.json.gz"
REVISION="R14-ROAD-EDGES-02"
FIRST="R14-ROAD-EDGES-01"
ASPHALT="R12 · 沥青 · 细粒密配"
PALE="松园 · 松涛园广场大板"
SOFT="松园 · 湖畔草坡"


def recipe():
    with gzip.open(PLAN,"rt",encoding="utf-8") as f:
        plan=json.load(f)
    if plan["revision"]!=REVISION:
        raise ValueError("R14 道路收边与接头数据版本不符。")
    return plan


def keep_zone(mesh,areas):
    own=mesh.attributes[ZONE]
    parent=mesh.attributes.get(ZONE+".001")
    count=len(mesh.polygons)
    slots=get(own.data,"value",count,np.int32)
    archived=get(parent.data,"value",count,np.int32) if parent else np.zeros(count,dtype=np.int32)
    index=np.asarray([0]+[a["zone"] for a in areas.values()],dtype=np.int32)
    own.data.foreach_set("value",np.asarray(np.where(slots>0,index[slots],archived),dtype=np.int32))
    if parent:
        mesh.attributes.remove(parent)


def native_stitch(row):
    points=[]
    faces=[]
    parent=[]
    codes=[]
    slots=[]
    area_labels=[]
    vertices={}
    used=set()
    for provenance,code,xyz in row["faces"]:
        shape=[]
        for v in np.asarray(xyz,dtype=np.float32):
            q=tuple(v)
            i=vertices.get(q)
            if i is None:
                i=len(points)
                vertices[q]=i
                points.append(q)
            shape.append(i)
        identity=tuple(sorted(shape))
        if len(set(shape))!=3 or identity in used:
            continue
        used.add(identity)
        p=np.array([points[i] for i in shape],dtype=float)
        x,y=p[1,:2]-p[0,:2]
        a,b=p[2,:2]-p[0,:2]
        if abs(x*b-y*a)<3.e-9:
            continue
        faces.append(tuple(shape))
        parent.append(provenance)
        codes.append(code)
        slots.append(0 if code==2 else 1 if code==14 else 2)
        area_labels.append(row["zone"] if code in {2,14} else 0)
    name="R14 · 园北路有限接头 · "+row["id"]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"园北路原 TIN 接头保存拓扑异常 {row['id']}")
    for n in (ASPHALT,PALE,SOFT):
        material=bpy.data.materials.get(n)
        if material is None:
            raise ValueError(f"缺少 R14 既有路面材质 {n}")
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index",np.asarray(slots,dtype=np.int32))
    for key,vector in ((CODE,codes),(ZONE,area_labels),("r14_r09_parent_face",parent)):
        attr=mesh.attributes.new(key,"INT","FACE")
        attr.data.foreach_set("value",np.array(vector,dtype=np.int32))
    phi=np.radians(-9.82671)
    basis=np.array([[np.cos(phi),-np.sin(phi)],[np.sin(phi),np.cos(phi)]])
    uv=(np.array(points)[:,:2]-[258.,347.])@basis
    ids=get(mesh.loops,"vertex_index",len(mesh.loops),np.int32)
    layer=mesh.uv_layers.new(name="R10 场地米制",do_init=False)
    layer.uv.foreach_set("vector",np.ascontiguousarray(uv[ids],dtype=np.float32).ravel())
    mesh.update()
    return mesh,len(faces)


def exclusions(local,extensions):
    return {"type":"FeatureCollection","features":[
        {"type":"Feature","properties":{"id":r["id"],"r14_road_zone":r["zone"]},"geometry":r["geometry"]}
        for r in [*local,*extensions]
    ]}


def apply(scene):
    old_revision=scene.get("r14_road_edges_revision")
    if old_revision==REVISION:
        return json.loads(scene["r14_road_edges_receipt"])
    if scene.get("r14_road_revision")!=R14_ROAD:
        raise ValueError("收边模块接在 R14 道路之后。")
    plan=recipe()
    areas={r["index"]:r for r in plan["local_areas"]}
    existing={log_key(o):o for o in scene.objects if visible(o)}
    preparation=[]
    if old_revision==FIRST:
        previous=json.loads(scene["r14_road_edges_receipt"])["current_carrier_readout"]
    else:
        for old in plan["existing_carriers"]:
            obj=existing[old["id"]]
            candidate,receipt=form(obj,old,areas)
            keep_zone(candidate,areas)
            preparation.append((obj,candidate,receipt))
        previous=[r[2] for r in preparation]
    stubs=[]
    for row in plan["native_r09_extensions"]:
        data,num=native_stitch(row)
        token="R14/ROAD/YUANBEI/"+("W" if row["zone"]==104 else "E")
        out={k:row[k] for k in ("id","zone","total_asphalt_projected_m2","original_soft_margin_m2")}
        out["new_native_triangles"]=num
        out["component_id"]=token
        stubs.append((row,data,out))
    result={"revision":REVISION,"r09_source_sha256":plan["r09_source_sha256"],
            "edge_rows":plan["local_areas"],"current_carrier_readout":previous,
            "new_r09_stubs":[r[2] for r in stubs],"network_interfaces":plan["network_interfaces"],
            "planting_exclusion":exclusions(plan["local_areas"],plan["native_r09_extensions"])}
    packed=json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    for obj,mesh,_ in preparation:
        obj.data=mesh
        obj["r14_road_edges_revision"]=REVISION
    if old_revision!=FIRST:
        c=bpy.data.collections.new("R14 · 园北路两个原地形接头")
        scene.collection.children.link(c)
    for row,mesh,report in stubs:
        if old_revision==FIRST:
            obj=existing[report["component_id"]]
            obj.data=mesh
        else:
            obj=bpy.data.objects.new(mesh.name,mesh)
            c.objects.link(obj)
        obj["component_id"]=report["component_id"]
        obj["part_id"]="SYSU-SC-R14-ROAD-CONNECTION"
        obj["geometry_revision"]=REVISION
        obj["source_status"]="R09 model grade and photo-estimated connection"
    scene["r14_road_edges_revision"]=REVISION
    scene["r14_road_edges_receipt"]=packed
    bpy.context.view_layer.update()
    return result
