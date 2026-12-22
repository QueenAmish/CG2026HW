"""Assemble R16 campus paths from locked native bedding and editable saved stone units."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture_r16 import CODE, HOTEL_SITE, active, digest, key, object_xyz, overlap, take, triangle_indices, world

REVISION="R16-CAMPUS-ROAD-WHITE-01"
SITE="R16/SITE/NATIVE"
PAVE="R16/ROAD/PAVING/"
BED="R16/ROAD/BED/"
RECEIPT="r16_campus_road_white_receipt"
PLAN=HERE/"道路实体装配与控制.json"
DATA=HERE/"道路首轮实体R16.npz"
INVENTORY=HERE/"道路原地表与冻结路网断面.json"
COLLECTION="R16 · 岭南学院校园道路"
BUILDING_SUPPORT={"site/world_display_surface/site","site-ground","site-locally-graded","site.blended_approaches/terrain",HOTEL_SITE}
HOTEL_SUPPORT=-15049
WUZHANDE_EAST="R16/BUILDING/000011/ENTRY/SUPPORT-EAST"
WUZHANDE_EAST_STONE=1602
WHITE_MATERIAL={
    "walk":("R16 白模 · 坡面石铺",.63),
    "stone":("R16 白模 · 中轴实体花岗岩",.68),
    "edge":("R16 白模 · 原齐平石缘",.61),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def palette(role):
    name,shade=WHITE_MATERIAL[role]
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color=(shade,shade,shade,1.)
    mat.roughness=.82
    mat.use_nodes=True
    sh=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    sh.inputs["Base Color"].default_value=(shade,shade,shade,1.)
    sh.inputs["Roughness"].default_value=.82
    return mat


def int_attr(mesh,name,values):
    a=mesh.attributes.new(name,"INT","FACE")
    a.data.foreach_set("value",np.asarray(values,dtype=np.int32))


def attr_array(mesh,name):
    a=mesh.attributes.get(name)
    return take(a.data,"value",len(mesh.polygons),np.int32) if a else np.zeros(len(mesh.polygons),np.int32)


def face_mesh(name,p,f,material_names,idx):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(p.tolist(),[],f.tolist())
    mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"R16 保存网格的拓扑不符 {name}")
    for role in material_names:
        mesh.materials.append(palette(role))
    mesh.polygons.foreach_set("material_index",np.asarray(idx,dtype=np.int32))
    return mesh


def mesh_digest(o):
    faces,_=triangle_indices(o)
    h=sha256(object_xyz(o).astype("<f4").tobytes()+faces.astype("<i4").tobytes())
    for a in (CODE,"r16_r09_parent_face","r16_paving_unit","r16_paving_role"):
        if a in o.data.attributes:
            h.update(attr_array(o.data,a).astype("<i4").tobytes())
    return h.hexdigest()


def site_support(o):
    original=str(o.get("r16_source_component") or o.get("source_component") or key(o))
    if not active(o) or not overlap(world(o,o.bound_box)):
        return False
    if CODE in o.data.attributes:
        return True
    if east_wuzhande_support(o):
        return True
    return original in BUILDING_SUPPORT or any(original.endswith("/"+x) for x in BUILDING_SUPPORT)


def east_wuzhande_support(o):
    return key(o)==WUZHANDE_EAST


class Surface:
    def __init__(self,objects):
        p=[];f=[];codes=[];owners=[]
        for o in objects:
            v=object_xyz(o)
            face,parents=triangle_indices(o)
            sel=overlap(v[face])
            if not sel.any():
                continue
            t=face[sel]
            used, renumber=np.unique(t.ravel(),return_inverse=True)
            f.extend((renumber.reshape(-1,3)+len(p)).tolist())
            p.extend(v[used].tolist())
            if key(o).endswith(HOTEL_SITE):
                codes.extend([HOTEL_SUPPORT]*len(t))
            elif east_wuzhande_support(o):
                walk=attr_array(o.data,"r16_entry_walk_surface")[parents[sel]]
                codes.extend(np.where(walk>0,WUZHANDE_EAST_STONE,0).tolist())
            else:
                codes.extend(attr_array(o.data,CODE)[parents[sel]].tolist())
            owners.extend([key(o)]*len(t))
        if not f:
            raise ValueError("R16 新旧实际地表射线没有可用三角网")
        self.tree=BVHTree.FromPolygons(p,f,all_triangles=True)
        self.codes,self.owners=codes,owners

    def down(self,xy):
        x,y=map(float,xy)
        hit,_,index,_=self.tree.ray_cast((x,y,39.),(0.,0.,-1.),75.)
        if hit is None:
            return None,-1,""
        return float(hit.z),int(self.codes[index]),self.owners[index]


def parameters():
    plan=read(PLAN)
    if plan["revision"]!=REVISION or digest(DATA)!=plan["mesh_archive_sha256"]:
        raise ValueError("R16 道路输入的版本或实体数据指纹不同。")
    return plan


def objects_with_key(scene,name):
    return [o for o in scene.objects if active(o) and key(o)==name]


def patch_opening(surface,xyz,faces,object_id):
    mid=xyz[faces].mean(axis=1)
    # Very small clipped triangles carry a common edge less than float32
    # precision from the neighbour. Use interior faces for the installation gate.
    edges=xyz[faces[:,1:],:2]-xyz[faces[:,:1],:2]
    area=np.abs(edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0])*.5
    for v in mid[area>.002]:
        z,_,source=surface.down(v[:2])
        if z is not None and abs(z-v[2])<.03:
            raise ValueError(f"道路补片的实投影未从母场地让出 {object_id}，{v[:2].tolist()} 位于 {source}")


def add(scene,collection,info,mesh):
    id_=info["key"]
    obj=bpy.data.objects.new(id_,mesh)
    collection.objects.link(obj)
    obj["component_id"]=id_
    obj["geometry_revision"]=REVISION
    obj["part_id"]="R16-CAMPUS-ROADS"
    obj["entity_id"]=id_
    if info.get("source_feature_id"):
        obj["feature_id"]=info["source_feature_id"]
    return obj


def apply(scene):
    if scene.get(RECEIPT):
        return json.loads(scene[RECEIPT])
    if len(objects_with_key(scene,SITE))!=1:
        raise ValueError("装配 R16 道路需首先接入唯一活动 R16/SITE/NATIVE。")
    plan=parameters()
    initial=Surface(o for o in scene.objects if site_support(o))
    inputs=plan["objects"]
    installed=[]
    with np.load(DATA) as data:
        for s in inputs["bed_patches"]:
            prefix=s["prefix"]
            patch_opening(initial,data[prefix+"_v"],data[prefix+"_f"],s["key"])
        dst=bpy.data.collections.get(COLLECTION)
        if dst is not None and dst.objects:
            raise ValueError("已有同名 R16 道路集合但缺保存回执。")
        if not dst:
            dst=bpy.data.collections.new(COLLECTION)
            scene.collection.children.link(dst)
        for s in inputs["bed_patches"]+inputs["original_closed_paving"]:
            p=s["prefix"]
            v,f=data[p+"_v"],data[p+"_f"]
            if s["key"].startswith(BED):
                m=face_mesh(s["key"],v,f,("walk",),np.zeros(len(f),np.int32))
                int_attr(m,CODE,np.full(len(f),s["source_surface_code"],np.int32))
                int_attr(m,"r16_road_zone",np.full(len(f),103,np.int32))
                int_attr(m,"r16_r09_parent_face",data[p+"_parent"])
            else:
                m=face_mesh(s["key"],v,f,("stone","edge"),data[p+"_role"])
                int_attr(m,"r16_paving_unit",data[p+"_unit"])
                int_attr(m,"r16_paving_role",data[p+"_role"])
            obj=add(scene,dst,s,m)
            installed.append({"key":s["key"],"vertices":len(v),"triangles":len(f),"world_sha256":mesh_digest(obj)})
    result={"revision":REVISION,"R09_native_mesh_sha256":plan["R09_TIN_sha256"],
            "display_cut_fill_m3":0.,"objects":installed,
            "closed_units":sum(s["closed_units"] for s in inputs["original_closed_paving"])}
    scene[RECEIPT]=json.dumps(result,ensure_ascii=False,allow_nan=False)
    bpy.context.view_layer.update()
    return result


def closed_units(obj):
    f,src=triangle_indices(obj)
    units=attr_array(obj.data,"r16_paving_unit")[src]
    order=np.argsort(units,kind="stable")
    tr=units[order]
    chunks=np.split(order,np.flatnonzero(np.diff(tr)!=0)+1)
    for subset in chunks:
        a=f[subset]
        edge=np.sort(np.concatenate((a[:,[0,1]],a[:,[1,2]],a[:,[2,0]])),axis=1)
        if not np.all(np.unique(edge,axis=0,return_counts=True)[1]==2):
            raise ValueError(f"实际保存石板没有闭合 {key(obj)} / {units[subset[0]]}")
    return len(chunks)


def check_paving(ground,obj,s,points):
    actual=Surface([obj])
    clearance=[]
    floor_gap=[]
    for unit,x,y,z,support,prior in points:
        seen,_,owner=actual.down((x,y))
        actual_soil,_,car=ground.down((x,y))
        underside,_,_,_=actual.tree.ray_cast((float(x),float(y),float(z-.30)),(0.,0.,1.),.30)
        if seen is None or actual_soil is None or underside is None:
            raise ValueError(f"保存石板缺承托或封底 {s['key']}/{int(unit)} ({x:.3f},{y:.3f}) {car}")
        gap=z-actual_soil
        if abs(seen-z)>.001 or gap<.0010 or gap>.06:
            raise ValueError(f"保存石板高程、贴合或遮埋失效 {s['key']}/{int(unit)} ({x:.3f},{y:.3f}) {car} ΔZ={gap:.5f}")
        lift=float(underside.z)-actual_soil
        if lift>.010:
            raise ValueError(f"保存石板底与承托间出现空腔 {s['key']}/{int(unit)} ({x:.3f},{y:.3f}) {lift:.5f} m")
        clearance.append(float(gap))
        floor_gap.append(lift)
    units=closed_units(obj)
    if units!=s["closed_units"]:
        raise ValueError(f"保存闭合石的原件数不同 {s['key']}")
    return {"key":s["key"],"units":units,"ground_and_top_samples":len(points),
            "top_minus_ground_min_max_m":[min(clearance),max(clearance)],
            "bottom_minus_ground_max_m":max(floor_gap)}


def check_patch(ground,s,data):
    p=s["prefix"]
    tri=data[p+"_v"][data[p+"_f"]]
    xy=tri[:,:,:2].mean(axis=1)
    z=tri[:,:,2].mean(axis=1)
    e0=tri[:,1,:2]-tri[:,0,:2]
    e1=tri[:,2,:2]-tri[:,0,:2]
    use=np.abs(e0[:,0]*e1[:,1]-e0[:,1]*e1[:,0])*.5>.001
    n=0
    for point,h in zip(xy[use],z[use],strict=True):
        v,code,owner=ground.down(point)
        if owner!=s["key"] or code!=s["source_surface_code"] or v is None or abs(v-h)>.001:
            raise ValueError(f"道路补片保存回读失败 {s['key']} {point.tolist()} {owner}/{code}/{v}")
        n+=1
    return {"key":s["key"],"area_m2":s["area_m2"],"same_source_grade_checks":n}


def check_route(ground,top,row):
    ids=[];seen=[];old=[];recent=[];expected=[];stations=[];cross=[];feet=[]
    r15_run=row["osm_id"]=="way/1554389150"
    for k,s in enumerate(row["stations"]):
        if k in (0,len(row["stations"])-1):
            # The audit part continues beyond the sample line at the exact rim.
            continue
        dist,x,y,z,code,_,r15_z,r15_code=s
        xy=(x,y)
        h,co,root=ground.down(xy); g,c,front=top.down(xy)
        if h is None or g is None or co not in {123,144,1601,HOTEL_SUPPORT}:
            raise ValueError(f"中轴保存步线缺硬地 {row['id']} {xy} {h}/{co}/{root}")
        from_r152=root.startswith(("R15/","R11/","R14/")) or co==HOTEL_SUPPORT
        expected_z=r15_z if from_r152 and r15_z is not None and r15_code!=-1 else z
        if abs(h-expected_z)>.018 or g-h<-.002 or g-h>.06:
            raise ValueError(f"中轴保存步线高度不同 {row['id']} {xy} {expected_z:.5f}→{h:.5f}→{g:.5f}")
        if root.startswith(("R15/","R11/","R14/")) or co==HOTEL_SUPPORT:
            recent.append(k)
        if front.startswith(PAVE):
            old.append(k)
        ids.append(root);seen.append(g);expected.append(expected_z);stations.append(dist)
        d=np.array(row["stations"][k+1][1:3])-np.array(row["stations"][k-1][1:3])
        normal=d[::-1]*[-1.,1.] / np.linalg.norm(d)
        a=ground.down(np.asarray(xy)-normal)[0]
        b=ground.down(np.asarray(xy)+normal)[0]
        if a is not None and b is not None:
            cross.append(abs(a-b)/2.)
        for off in (-.63,.63):
            xyf=np.asarray(xy)+normal*off
            foothold,fcode,foot_carrier=top.down(xyf)
            if foothold is None or (not foot_carrier.startswith(PAVE) and fcode not in {123,144,1601,HOTEL_SUPPORT}):
                raise ValueError(f"中轴保存步线侧足缺硬地 {row['id']} {xyf.tolist()}")
            feet.append(foot_carrier.startswith(PAVE))
    prev=np.asarray(expected)
    vl=np.asarray(seen)
    seam_pairs=[i for i in range(1,len(ids)) if ids[i]!=ids[i-1]]
    shift=max((abs((vl[i]-vl[i-1])-(prev[i]-prev[i-1])) for i in seam_pairs),default=0.)
    if r15_run and (not recent or len(set(ids))<2 or shift>.034):
        raise ValueError("北湖西支接口无法实际跨过两个保存承托，或出现新增台坎")
    return {"id":row["id"],"hard_stations":len(ids),"original_stone_stations":len(old),
            "hard_side_foot_probes":len(feet),"side_foot_probes_on_original_stone":sum(feet),
            "prior_active_ground_stations":len(recent),"carrier_counts":dict(Counter(ids)),
            "cross_grade_fraction_min_med_max":np.percentile(cross,[0,50,100]).tolist() if cross else None,
            "maximum_visible_adjacent_grade_fraction":float(np.max(np.abs(np.diff(vl)/np.diff(stations)))),
            "cross_carrier_seam_steps":len(seam_pairs),"max_excess_height_change_at_carrier_seam_m":float(shift)}


def control_report(ray,plan):
    output={}
    for kind in ("north_nodes","south_exit"):
        output[kind]=[[*xy,*ray.down(xy)] for xy in plan["review_controls"][kind]]
        if any(sample[2] is None for sample in output[kind]):
            raise ValueError(f"R16 接口控制点缺实际踏面 {kind}")
    output["south_sample_boundary"]=plan["review_controls"]["south_boundary"]
    info=[]
    for r in plan["review_controls"]["building_connection"]:
        points=[[*xy,*ray.down(xy)] for xy in r["xy"]]
        if any(p[2] is None for p in points):
            raise ValueError(f"场地接口缺实际脚下支承 {r['part']}")
        info.append({"part":r["part"],"path":r["path"],"samples":points})
    output["building_connection"]=info
    return output


def check_wuzhande_join(scene,ray,plan):
    cfg=plan["review_controls"]["wuzhande_east"]
    if not any(active(o) and east_wuzhande_support(o) for o in scene.objects):
        return {"status":"awaiting_approved_011_architectural_support"}
    a=np.asarray(cfg["axis_start_xyz_m"],dtype=float)
    b=np.asarray(cfg["stair_toe_xyz_m"],dtype=float)
    length=float(np.linalg.norm(b[:2]-a[:2]))
    step=np.linspace(0,length,1+int(np.ceil(length/cfg["spacing_m"])))
    u=(b[:2]-a[:2])/length
    n=u[::-1]*[-1.,1.]
    center=a[:2]+step[:,None]*u
    offsets=np.asarray([0.,-cfg["side_offset_m"],cfg["side_offset_m"]])
    stations=[]
    for k,mid in enumerate(center):
        pts=[ray.down(mid+n*w) for w in offsets]
        if any(h is None or (c not in {144,152,153,1601,WUZHANDE_EAST_STONE} and not o.startswith(PAVE))
               for h,c,o in pts):
            raise ValueError(f"伍沾德堂东口道路与阶脚之间存在无硬面支承点 {mid.tolist()} {pts}")
        stations.append([float(step[k]),*mid.tolist(),[[h,c,o] for h,c,o in pts]])
    z=np.asarray([[h for h,c,o in row[3]] for row in stations])
    jump=np.max(abs(np.diff(z,axis=0)),axis=0)
    final_delta=float(z[-1,0]-b[2])
    if abs(final_delta)>.03 or jump.max()>.12:
        raise ValueError(f"伍沾德堂东面连续步行实射失败。阶脚差 {final_delta:.5f} m，最大相邻差 {jump.max():.5f} m。")
    return {"status":"passed","path_length_m":length,"center_and_side_hard_hits":len(stations)*3,
            "stair_foot_display_z_error_m":final_delta,"side_offsets_m":offsets.tolist(),
            "surface_counts":dict(Counter(o for s in stations for h,c,o in s[3])),
            "maximum_adjacent_delta_center_right_left_m":jump.tolist(),"stations":stations}


def review_final(scene):
    prior=scene.get(RECEIPT)
    if not prior:
        raise ValueError("保存件未装配 R16 道路白模")
    plan=parameters()
    installed={}
    for r in json.loads(prior)["objects"]:
        b=objects_with_key(scene,r["key"])
        if len(b)!=1 or mesh_digest(b[0])!=r["world_sha256"]:
            raise ValueError(f"保存重开后道路构件几何或身份不同 {r['key']}")
        installed[r["key"]]=b[0]
    ground_objs=[o for o in scene.objects if site_support(o)]
    bed=Surface(ground_objs)
    full=Surface([*ground_objs,*[o for k,o in installed.items() if k.startswith(PAVE)]])
    with np.load(DATA) as archive:
        paving=[check_paving(bed,installed[s["key"]],s,archive[s["prefix"]+"_check"])
                for s in plan["objects"]["original_closed_paving"]]
        patches=[check_patch(bed,s,archive) for s in plan["objects"]["bed_patches"]]
    routes=read(INVENTORY)["inventory"]
    must={"way/300949482/1","way/1554389150/1"}
    route=[check_route(bed,full,r) for r in routes if r["id"] in must]
    return {"revision":REVISION,"restored_paving":paving,"cut_and_fill_m3":0.,
            "support_patches":patches,"primary_routes":route,"entrances":control_report(full,plan),
            "wuzhande_east_full_approach":check_wuzhande_join(scene,full,plan)}
