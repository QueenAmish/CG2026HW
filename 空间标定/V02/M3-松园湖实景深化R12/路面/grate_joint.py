"""Replace the two local triangular offcut pockets around the retained drain frames."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_detail import HERE, REVISION as ROAD_REVISION, SlabBatch, Support, TONE, fit
from survey_r12 import keys, native, visible, world
from paving_finish import area, halfspace


REVISION="R12-ROAD-GRATE-JOINT-02"
PATH=HERE/"格栅局部拼板.json"
CODES=(7,8,14,15,201,204)


def fit_surround(polygon,support):
    pieces,reason=fit(polygon,support,CODES,depth=4)
    if not reason:
        return pieces
    # When a saved grade break crosses a panel, first use a square joint
    # parallel to the original laying axes rather than a diagonal offcut.
    if reason=="rough_local_join":
        angle=np.radians(-4.3)
        axes=np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
        for axis in axes[np.argsort(-np.ptp(polygon@axes.T,axis=0))]:
            projection=polygon@axis
            mid=float(.5*(projection.min()+projection.max()))
            left=halfspace(polygon,axis,mid+.0024)
            right=halfspace(polygon,-axis,-mid+.0024)
            if min(area(left),area(right))<.0038:
                continue
            left_fit,lf=fit(left,support,CODES,depth=4)
            right_fit,rf=fit(right,support,CODES,depth=4)
            if lf is None and rf is None:
                return left_fit+right_fit
    raise ValueError(f"格栅周围配板缺合格的保存版承托 {reason} {polygon.mean(axis=0)}")


def attribute(mesh,key,dtype):
    return native(mesh.attributes[key].data,"value",len(mesh.polygons),dtype)


def loops(mesh,mask):
    vertex=native(mesh.loops,"vertex_index",len(mesh.loops),np.int32)
    starts=native(mesh.polygons,"loop_start",len(mesh.polygons),np.int32)
    counts=native(mesh.polygons,"loop_total",len(mesh.polygons),np.int32)
    selected=np.repeat(mask,counts)
    used=np.unique(vertex[selected])
    remap=np.full(len(mesh.vertices),-1,dtype=np.int32)
    remap[used]=np.arange(len(used),dtype=np.int32)
    faces=[remap[vertex[a:a+n]].tolist() for a,n in zip(starts[mask],counts[mask],strict=True)]
    return used,selected,faces


def contains_ring(xy,ring):
    result=np.zeros(len(xy),dtype=bool)
    east,north=xy.T
    for a,b in zip(ring,ring[1:],strict=False):
        if a[1]!=b[1]:
            across=(a[1]>north)!=(b[1]>north)
            hit=a[0]+(b[0]-a[0])*(north-a[1])/(b[1]-a[1])
            result^=across&(east<hit)
    return result


def contains_scope(xy,scope):
    coordinates=scope["coordinates"]
    domains=coordinates if scope["type"]=="MultiPolygon" else [coordinates]
    result=np.zeros(len(xy),dtype=bool)
    for outer,*holes in domains:
        inside=contains_ring(xy,outer)
        for ring in holes:
            inside&=~contains_ring(xy,ring)
        result|=inside
    return result


def slab_centroids(apron):
    mesh=apron.data
    ids=attribute(mesh,"r12_road_unit",np.int32)
    loops_vertex=native(mesh.loops,"vertex_index",len(mesh.loops),np.int32)
    counts=native(mesh.polygons,"loop_total",len(mesh.polygons),np.int32)
    vertex_ids=np.zeros(len(mesh.vertices),dtype=np.int32)
    vertex_ids[loops_vertex]=np.repeat(ids,counts)
    xy=world(apron)[:,:2]
    hits=np.bincount(vertex_ids)
    unit=np.flatnonzero(hits)
    centers=np.column_stack([np.bincount(vertex_ids,xy[:,i]) for i in (0,1)])[unit]/hits[unit,None]
    return vertex_ids,xy,unit,centers


def replace_data(apron,old_ids):
    old=apron.data
    ids=attribute(old,"r12_road_unit",np.int32)
    keep=~np.isin(ids,old_ids)
    used,kept_loops,faces=loops(old,keep)
    if len(np.unique(ids[~keep]))!=len(old_ids):
        raise ValueError("有该撤回的旧配板缺少对应保留场景 ID。")
    p=native(old.vertices,"co",len(old.vertices)*3,np.float32).reshape(-1,3)
    m=bpy.data.meshes.new(old.name+" · 直边接缝")
    m.from_pydata(p[used].tolist(),[],faces)
    m.update()
    if m.validate(verbose=False):
        raise ValueError("重新保存广场网格时发现关闭面不一致。")
    for s in old.materials:
        m.materials.append(s)
    for k,dtype in (("material_index",np.int32),("use_smooth",bool)):
        m.polygons.foreach_set(k,native(old.polygons,k,len(old.polygons),dtype)[keep])
    for name,dtype in (("r12_road_unit",np.int32),("r12_road_edging",np.int32),(TONE,np.float32)):
        source=old.attributes[name]
        target=m.attributes.new(name,source.data_type,source.domain)
        target.data.foreach_set("value",attribute(old,name,dtype)[keep])
    for layer in old.uv_layers:
        target=m.uv_layers.new(name=layer.name,do_init=False)
        uv=native(layer.uv,"vector",len(old.loops)*2,np.float32).reshape(-1,2)
        target.uv.foreach_set("vector",np.ascontiguousarray(uv[kept_loops].ravel()))
    m.update()
    apron.data=m
    apron["units"]=int(np.unique(ids[keep]).size)


def apply(scene):
    if scene.get("r12_road_grate_joint_revision") in {REVISION,"R12-ROAD-GRATE-JOINT-01"}:
        return json.loads(scene["r12_road_grate_joint_receipt"])
    if scene.get("r12_road_revision")!=ROAD_REVISION:
        raise ValueError("格栅围边局部修正要求先完成 R12 路面深化。")
    src=json.loads(PATH.read_text(encoding="utf-8"))
    table={keys(o)[0]:o for o in scene.objects if visible(o)}
    apron=table["R12/ROAD/N01"]
    before=int(apron["units"])
    collection=apron.users_collection[0]
    support=Support(scene)
    old_ids=[]
    batches=[]
    vertex_ids,xy,units,centers=slab_centroids(apron)
    for location in src["drains"]:
        place=location["id"]
        scope=location["scope"]
        old=units[contains_scope(centers,scope)].tolist()
        there=xy[np.isin(vertex_ids,old)]
        if len(old)<3 or not np.all(contains_scope(there,scope)) or np.linalg.norm(there-np.array(location["center_xy_m"]),axis=1).max()>1.67:
            raise ValueError(f"格栅旧板接管超出邻边 {place}")
        batch=SlabBatch()
        controls=[]
        for footprint in location["panels"]:
            for panel in fit_surround(np.array(footprint,dtype=float),support):
                controls.append(batch.add_unit(panel,"plaza",False))
        old_ids.extend(old)
        batches.append((batch,location,controls,old))
    if len(set(old_ids))!=len(old_ids):
        raise ValueError("两处格栅局部覆盖重叠。")
    replace_data(apron,old_ids)
    sites=[]
    for batch,row,control,removed in batches:
        group_id=row["id"]+"-JOINT"
        label=f"北广场格栅{row['id'][-1]}直边拼板"
        obj=batch.link(collection,{"id":group_id,"name":label})
        obj["geometry_revision"]=REVISION
        sites.append({"id":row["id"],"component_id":keys(obj)[0],"object":obj.name,"removed_triangle_offcut_units":removed,
                      "closed_replacement_units":batch.total,"scope_area_m2":row["scope_area_m2"],
                      "old_projected_gaps":row["old_projected_gaps"],"planned_projected_gaps":row["new_planned_projected_gaps"],
                      "control_points":control})
    old_road=json.loads(scene["r12_road_receipt"])
    row=next(r for r in old_road["sections"] if r["id"]=="N01")
    retired=set(old_ids)
    row["control_points"]=[p for p in row["control_points"] if p["unit"] not in retired]
    row["before_grate_joint_units"]=row["units"]
    row["units"]=int(apron["units"])
    old_road["grate_joints"]=sites
    scene["r12_road_receipt"]=json.dumps(old_road,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    result={"revision":REVISION,"old_plaza_units":before,"retained_plaza_units":int(apron["units"]),
            "areas":sites,"source_grade_profiles":src["source_grade_profiles"]}
    scene["r12_road_grate_joint_revision"]=REVISION
    scene["r12_road_grate_joint_receipt"]=json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    bpy.context.view_layer.update()
    return result
