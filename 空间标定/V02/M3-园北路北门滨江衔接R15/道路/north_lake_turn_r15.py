"""Clip the grass tip sharing the exact frozen Yixian North Lake turn."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r15 import V02, WORK, digest, key, load, take, triangles, write, xyz
from road_r15 import Bed, CODE, GROUND, HARD, int_face_attr, surface


REVISION="R15-NORTH-LAKE-TURN-01"
COMPONENT="R15/ROAD/NORTH-LAKE-TURN-JOIN"
STATION=np.array([188.11474007286597,628.6445082304999])
PARENT=1414171
# Less than half a regular R09 stone. The two cuts are placed on the
# existing hard/grass edges and leave the neighboring lake-side lawn intact.
SETBACK=.28
BEFORE=WORK/"R15北湖联验输入副本.blend"
AFTER=WORK/"R15北湖转接独立复件.blend"
REPORT=HERE/"北湖转接保存复验.json"
PIN="3fc0d3639a90889e4f7e09b42f1b2bbd140b235869c7a7091113f20e0941c512"
R09=V02/"M3-核心区步行接合R09/接地网格/精修后连续地表.npz"


def find_native_tip(original,points,f):
    n=len(f)
    c=take(original.attributes[CODE].data,"value",n,np.int32)
    p=take(original.attributes["r15_r09_parent_face"].data,"value",n,np.int32)
    near=(np.linalg.norm(points[f][:,:,:2]-STATION,axis=2)<.00008).any(axis=1)
    candidates=np.flatnonzero((c==0)&(p==PARENT)&near)
    if len(candidates)!=1:
        raise ValueError("未找到已核实的原草面母三角。")
    index=int(candidates[0])
    order=f[index]
    at=int(np.argmin(np.linalg.norm(points[order,:2]-STATION,axis=1)))
    apex,left,right=np.roll(order,-at).tolist()
    hard=near&np.isin(c,list(HARD))
    if not {2,123}.issubset(c[hard]):
        raise ValueError("原草尖四周找不到已保存的车行与石铺边。")
    slots=take(original.polygons,"material_index",n,np.int32)
    selected=int(slots[np.flatnonzero(hard&(c==123))[0]])
    return index,(apex,left,right),selected


def cut_ground(obj):
    original=obj.data
    f,parent=triangles(obj)
    if len(f)!=len(original.polygons) or not np.array_equal(np.asarray(obj.matrix_world),np.eye(4)):
        raise ValueError("北湖转接要求原道路的世界三角网格。")
    position=xyz(obj)
    # Read the R09 provenance and exact saved use code before editing.
    i,(a,b,c),slot=find_native_tip(original,position,f)
    p,ql,qr=position[[a,b,c]]
    side=np.array([ql-p,qr-p])
    lengths=np.linalg.norm(side[:,:2],axis=1)
    if min(lengths)<=SETBACK+.25:
        raise ValueError("北湖局部草尖的硬边尺幅和锁定几何不一致。")
    edges=(p+side*(SETBACK/lengths)[:,None]).astype(np.float32)
    # Replace just the old tip. The original grass sides continue along the
    # same two edges beyond the setback. All other polygons and codes stay.
    verts=position.tolist()+edges.tolist()
    u,v=len(verts)-2,len(verts)-1
    rows=f.tolist()
    rows[i]=(u,b,c)
    rows.append((u,c,v))
    use=np.r_[parent,parent[i]].astype(np.int32)
    road=bpy.data.meshes.new(original.name+" · 北湖石铺接边")
    road.from_pydata(verts,[],rows)
    road.update()
    if road.validate(verbose=False):
        raise ValueError("草尖裁面保存拓扑异常。")
    for m in original.materials:
        road.materials.append(m)
    for channel in original.attributes:
        if channel.domain!="FACE" or channel.data_type!="INT" or channel.name in {"material_index","sharp_face"}:
            continue
        original_values=take(channel.data,"value",len(f),np.int32)
        int_face_attr(road,channel.name,original_values[use])
    old=take(original.polygons,"material_index",len(f),np.int32)
    smooth=take(original.polygons,"use_smooth",len(f),bool)
    road.polygons.foreach_set("material_index",np.ascontiguousarray(old[use]))
    road.polygons.foreach_set("use_smooth",np.ascontiguousarray(smooth[use]))
    # Existing UV coordinates are inherited for each old corner. The new
    # endpoints are interpolated on the actual source triangle's UV plane.
    for old_uv in original.uv_layers:
        uv=take(old_uv.uv,"vector",2*len(original.loops),np.float32).reshape(-1,3,2)
        old_loop=original.polygons[i].vertices
        intended={int(node):uv[i,j] for j,node in enumerate(old_loop)}
        for v_id,new,far in zip((u,v),edges,(b,c),strict=True):
            weight=np.linalg.norm(new[:2]-p[:2])/np.linalg.norm(position[far,:2]-p[:2])
            intended[v_id]=intended[a]+(intended[far]-intended[a])*weight
        coords=uv[use]
        coords[i]=np.array([intended[n] for n in rows[i]])
        coords[-1]=np.array([intended[n] for n in rows[-1]])
        active=road.uv_layers.new(name=old_uv.name,do_init=False)
        active.uv.foreach_set("vector",np.ascontiguousarray(coords,dtype=np.float32).ravel())
    road.update()
    cap=np.vstack([p,edges]).astype(np.float32)
    group=bpy.data.meshes.new("R15 · 北湖转向的原承托石铺接边")
    group.from_pydata(cap.tolist(),[],[(0,1,2)])
    group.update()
    group.materials.append(original.materials[slot])
    for name,values in ((CODE,[123]),("r15_road_zone",[103]),("r15_r09_parent_face",[PARENT])):
        int_face_attr(group,name,values)
    return road,group,cap,int(i),selected_soft(raw=position[[a,b,c]],tip=cap)


def selected_soft(raw,tip):
    before=float(abs(np.linalg.det((raw[1:,:2]-raw[:1,:2]).astype(float)))*.5)
    take_out=float(abs(np.linalg.det((tip[1:,:2]-tip[:1,:2]).astype(float)))*.5)
    return {"original_grass_triangle_m2":before,"hard_join_m2":take_out,"remaining_grass_m2":before-take_out}


def apply(scene):
    if scene.get("r15_north_lake_turn_revision")==REVISION:
        return json.loads(scene["r15_north_lake_turn_receipt"])
    found={key(o):o for o in surface(scene)}
    native=found[GROUND]
    road,mesh,xyz_patch,face,areas=cut_ground(native)
    polygon=xyz_patch[:,:2].tolist()
    one={"type":"Feature","properties":{"id":"R15_NORTH_LAKE_TURN_JOIN","r15_road_zone":103},
         "geometry":{"type":"Polygon","coordinates":[[*polygon,polygon[0]]]}}
    receipt={"revision":REVISION,"component_id":COMPONENT,"unchanged_frozen_station_xy_m":STATION.tolist(),
             "old_native_face_index":face,"source_parent_face":PARENT,"new_patch_xyz_m":xyz_patch.tolist(),
             "cut_back_along_existing_edges_m":SETBACK,"existing_grass_reclassified_m2":areas,
             "planting_exclusion":{"type":"FeatureCollection","features":[one]}}
    raw=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    native.data=road
    o=bpy.data.objects.new(mesh.name,mesh)
    native.users_collection[0].objects.link(o)
    o["component_id"]=COMPONENT
    o["part_id"]="SYSU-SC-R15-CAMPUS-ROAD"
    o["geometry_revision"]=REVISION
    o["source_status"]="native R09 plane with paved junction edge closure"
    scene["r15_north_lake_turn_revision"]=REVISION
    scene["r15_north_lake_turn_receipt"]=raw
    bpy.context.view_layer.update()
    return receipt


def review_final(scene):
    info=json.loads(scene["r15_north_lake_turn_receipt"])
    grade=Bed(surface(scene))
    z,code,zone,owner=grade.at(STATION)
    if z is None or code not in HARD:
        raise ValueError(f"北湖转接原冻结点硬地首击复验失败 {[z,code,zone,owner]}")
    a=[]
    for distance in (.006,.018,.055,.11,.20):
        for t in np.linspace(0.,2*np.pi,32,endpoint=False):
            p=STATION+distance*np.array([np.cos(t),np.sin(t)])
            q=grade.at(p)
            if q[0] is None or q[1] not in HARD:
                raise ValueError(f"北湖原转接的硬铺收口仍有断点 {p.tolist()} {q}")
            a.append({"xy":p.tolist(),"top_z_m":q[0],"code":q[1],"surface":q[3]})
    v=xyz(next(o for o in scene.objects if key(o)==COMPONENT))
    with np.load(R09) as data:
        f=data["faces"][PARENT,:3]
        p=data["vertices"][f]
    normal=np.cross(p[1]-p[0],p[2]-p[0])
    t=p[0,2]-((v[:,:2]-p[0,:2])@normal[:2])/normal[2]
    residual=float(np.max(abs(v[:,2]-t)))
    outer=(v[0,:2]+.52*((v[1,:2]+v[2,:2])*.5-v[0,:2])+0.35*(v[1,:2]+v[2,:2]-2*v[0,:2]))
    land=grade.at(outer)
    if residual>.001 or land[1]!=0:
        raise ValueError(f"北湖实地表保持条件未通过 {residual:.8f} m / {land}")
    return {"exact_unmoved_frozen_control":[*STATION.tolist(),z],"first_hard_surface_class":code,
            "first_surface_identifier":owner,"radius_checks_are_hard":len(a),
            "max_R09_original_plane_error_m":residual,"remaining_grass_validated":True,
            "radius_checks":a,"actual_fill":info["existing_grass_reclassified_m2"]}


def standalone():
    from road_r15 import review_final as review_road
    if digest(BEFORE)!=PIN:
        raise ValueError("独立复件来源不是已核对的总装。")
    scene=load(BEFORE)
    actual=apply(scene)
    if actual!=apply(scene):
        raise ValueError("北湖石铺接边重复调用回执不符。")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(AFTER),relative_remap=False,compress=True)
    scene=load(AFTER)
    patch=review_final(scene)
    route=review_road(scene)
    data={"before_sha256":PIN,"reopened_sha256":digest(AFTER),"application":actual,
          "reopened_turn":patch,"global_road_controls":sum(x["support_foot_probes"] for x in route["walk_and_motor_route_profiles"]),
          "turn_controls_count":sum(x["connected_turn_samples"] for x in route["connected_junctions"])}
    write(REPORT,data)
    print("NORTH LAKE TURN SAVED",patch["exact_unmoved_frozen_control"],patch["first_hard_surface_class"],
          patch["radius_checks_are_hard"],data["global_road_controls"],flush=True)


if __name__=="__main__":
    standalone()
