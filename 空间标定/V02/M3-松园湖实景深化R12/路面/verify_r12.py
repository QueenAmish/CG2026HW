"""Independently reopen and measure the R12 closed paving and protected R11 fabric."""

from hashlib import sha256
import json
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey_r12 import COPY, LOCK, MASTER, HERE, WORK, digest, keys, native, open_copy, triangles, visible, world
from road_detail import Support, TONE, find_covered_grass
from paving_finish import OLD
from verify_finish import fingerprints as original_fingerprints, mesh_edges, verify as verify_r11


SAVED=WORK/"R12路面独立复件.blend"
RESULT=HERE/"独立回读.json"


def tree(obj,materials=None):
    f,_,m=triangles(obj)
    if materials is not None:
        f=f[np.isin(m,materials)]
    return BVHTree.FromPolygons(world(obj).tolist(),f.tolist(),all_triangles=True)


def ray(bvh,xy,z=66.,direction=-1.):
    hit,_,_,_=bvh.ray_cast((float(xy[0]),float(xy[1]),z),(0.,0.,direction),90.)
    return float(hit.z) if hit is not None else None


def mesh_fingerprint(obj):
    f,_,m=triangles(obj)
    h=sha256(world(obj).astype("<f4").tobytes())
    h.update(f.astype("<i4").tobytes())
    h.update(m.astype("<i4").tobytes())
    h.update(json.dumps([s.material.name if s.material else "" for s in obj.material_slots]).encode())
    return h.hexdigest()


def protected(scene):
    out={}
    for obj in scene.objects:
        if not visible(obj):
            continue
        key,id_,_=keys(obj)
        if key.startswith(("R11/PAVING/","R11.STREET.MARKS.","R11.STREET.CURB.")) or id_ in OLD or key in {"north-fan-steps","south-entrance-platform","south-steps"}:
            out[key]=mesh_fingerprint(obj)
    return out


def check_units(obj,report,support):
    group=native(obj.data.attributes["r12_road_unit"].data,"value",len(obj.data.polygons),np.int32)
    edging=native(obj.data.attributes["r12_road_edging"].data,"value",len(obj.data.polygons),np.int32)
    tone=native(obj.data.attributes[TONE].data,"value",len(obj.data.polygons),np.float32)
    units=np.unique(group)
    if len(units)!=int(obj["units"]) or not obj.data.uv_layers.get("R10 场地米制"):
        raise ValueError(f"实体分块或米制 UV 未从保存网格回读 {obj.name}")
    vertex,begin,count=mesh_edges(obj.data)
    xyz=world(obj)
    f,parent,_=triangles(obj)
    d=xyz[f]
    normal=np.cross(d[:,1]-d[:,0],d[:,2]-d[:,0])
    # The highest projected upward triangle is the top, even where the old route is steep.
    projected=normal[:,2]
    candidates=np.flatnonzero(projected>1.e-7)
    largest=candidates[np.argsort(-projected[candidates])]
    top_units,first=np.unique(group[parent[largest]],return_index=True)
    if not np.array_equal(units,top_units):
        raise ValueError(f"实体保存网格缺少实际向上板面 {obj.name}")
    centers=d[largest[first]].mean(axis=1)
    bvh=BVHTree.FromPolygons(xyz.tolist(),f.tolist(),all_triangles=True)
    all_reveals=[]
    all_bottoms=[]
    for x,y,z in centers:
        xy=np.array([x,y])
        grade,_=support.tap(xy)
        crown=ray(bvh,xy)
        if grade is None or crown is None or abs(crown-z)>.001:
            raise ValueError(f"实体中心无承托 {obj.name} {xy.tolist()}")
        base=ray(bvh,xy,grade-.30,1.)
        if base is None:
            raise ValueError(f"实体中心下方不可回射实体底板 {obj.name} {xy.tolist()}")
        all_reveals.append(float(z-grade))
        all_bottoms.append(float(grade-base))
    if min(all_reveals)<-.004 or max(all_reveals)>.030 or min(all_bottoms)<.024:
        raise ValueError(f"铺装保存网格露量/埋深超限 {obj.name} {min(all_reveals):.5f} {max(all_reveals):.5f} {min(all_bottoms):.5f}")

    checks=[]
    for control in report["control_points"]:
        x,y,z=control["xyz_surface_m"]
        xy=np.array([x,y])
        raised=ray(bvh,xy)
        carrier=support.tap(xy)[0]
        if raised is None or carrier is None or abs(raised-z)>.010 or not 0.<raised-carrier<.03:
            raise ValueError(f"几何控制点无法独立复射 {obj.name} {xy.tolist()}")
        part=np.flatnonzero(group==control["unit"])
        vertices=np.concatenate([vertex[begin[i]:begin[i]+count[i]] for i in part])
        bottom=float(xyz[vertices,2].min())
        checks.append({"unit":control["unit"],"x_y_m":[x,y],"top_z_m":raised,"support_z_m":carrier,
                       "solid_bottom_lower_z_m":bottom,"position_error_m":abs(raised-z)})
    return {"id":keys(obj)[0],"closed_units":len(units),"curb_or_collar_units":len(np.unique(group[edging>0])),
            "top_probe_for_each_unit_m":[min(all_reveals),max(all_reveals)],"bottom_anchor_for_each_unit_m":[min(all_bottoms),max(all_bottoms)],
            "max_xyz_reopen_error_m":max(c["position_error_m"] for c in checks),"tested_spot_positions":len(checks),
            "tone_range":[float(tone.min()),float(tone.max())],"controls":checks}


def drains(scene,added=()):
    support=Support(scene)
    out={}
    around=[tree(o) for o in added]
    for obj in scene.objects:
        key,_,_=keys(obj)
        if not visible(obj) or not key.startswith("R10.GARDEN.songtao.north.drain."):
            continue
        names=[s.material.name for s in obj.material_slots]
        metal=[i for i,s in enumerate(names) if "铸铁" in s]
        dark=[i for i,s in enumerate(names) if "围框" in s or "下槽" in s]
        if len(metal)!=1 or len(dark)!=1:
            raise ValueError(f"排水实体格栅和低槽的材质对应异常 {key}")
        f,_,m=triangles(obj)
        vertices=np.unique(f[np.isin(m,metal)])
        xyz=world(obj)[vertices]
        iron=tree(obj,metal)
        base=tree(obj,dark)
        center=xyz[:,:2].mean(axis=0)
        duv=xyz[:,:2]-center
        _,basis=np.linalg.eigh(duv.T@duv)
        anchors=duv@basis
        a,b=anchors.min(axis=0)*.69
        c,d=anchors.max(axis=0)*.69
        deep=[]
        masked=0
        matrix=np.column_stack([duv,np.ones(len(duv))])
        plane=np.linalg.lstsq(matrix,xyz[:,2],rcond=None)[0]
        normalized=xyz[:,2]-matrix@plane
        plane[2]+=float(normalized.max())
        for x in np.linspace(a,c,35):
            for y in np.linspace(b,d,31):
                xy=np.array([x,y])@basis.T+center
                if ray(iron,xy) is not None:
                    continue
                here=ray(base,xy)
                carrier=support.tap(xy)[0]
                if here is None or carrier is None:
                    continue
                if any(value is not None and value>max(here,carrier)+.0002 for value in (ray(t,xy) for t in around)):
                    masked+=1
                deep.append(float((xy-center)@plane[:2]+plane[2]-max(here,carrier)))
        if not deep or masked:
            raise ValueError(f"格栅原通缝丢失或被新增铺面遮盖 {key}")
        out[key]={"iron_plan_and_topology_sha256":sha256(xyz[:,:2].astype("<f4").tobytes()+f[np.isin(m,metal)].astype("<i4").tobytes()).hexdigest(),
                  "iron_relative_z_structure_mm":[round(float(x*1000.),3) for x in normalized],
                  "iron_plane_at_center_z_m":float(plane[2]),"iron_plane_slope_xy":plane[:2].tolist(),
                  "unobstructed_aperture_rays":len(deep),"paving_obstructions":masked,
                  "recess_depth_from_local_iron_plane_m":[float(min(deep)),float(max(deep))]}
    if len(out)!=2:
        raise ValueError("缺失两处应可检查的有证据格栅。")
    return out


def material_and_markings(scene,paved):
    nodes={}
    for ob in paved:
        for slot in ob.material_slots:
            item=slot.material
            principle=next(n for n in item.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            channels=[socket for socket in ("Base Color","Roughness","Normal") if principle.inputs[socket].is_linked]
            if len(channels)!=3 or not any(n.type=="ATTRIBUTE" and n.attribute_name==TONE for n in item.node_tree.nodes):
                raise ValueError(f"分块石材 PBR 通道保存不全 {item.name}")
            nodes[item.name]=channels
    mark_probes=0
    asphalt_probes=0
    tests=[tree(o) for o in paved]
    for o in scene.objects:
        if not visible(o):
            continue
        is_mark=keys(o)[0].startswith("R11.STREET.MARKS.")
        asphalt_slots=[i for i,s in enumerate(o.material_slots) if s.material and s.material.get("surface_kind")=="asphalt"]
        if not is_mark and not asphalt_slots:
            continue
        f,_,m=triangles(o)
        if not is_mark:
            f=f[np.isin(m,asphalt_slots)]
        for xyz in world(o)[f].mean(axis=1):
            values=[ray(t,xyz[:2]) for t in tests]
            if any(z is not None and z>=xyz[2]-.001 for z in values):
                raise ValueError(f"新增铺面遮挡原斑马线、停车线或真实沥青面 {o.name} {xyz.tolist()}")
            mark_probes+=int(is_mark)
            asphalt_probes+=int(not is_mark)
    return {"stone_pbr_channels":nodes,"unobstructed_marking_triangles":mark_probes,"unobstructed_asphalt_triangles":asphalt_probes}


def main():
    scene=open_copy()
    initial=protected(scene)
    prior=original_fingerprints(scene)
    drain_before=drains(scene)
    old_receipt=json.loads(scene["r11_paving_receipt"])
    bpy.ops.wm.open_mainfile(filepath=str(SAVED),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    if initial!=protected(scene):
        raise ValueError("R11 实体铺石、原标线、部分已验台阶及石缘必须原封保持。")
    receipt=json.loads(scene["r12_road_receipt"])
    support=Support(scene)
    indexed={keys(o)[0]:o for o in scene.objects if visible(o)}
    reports={r["component_id"]:r for r in receipt["sections"]}
    reports.update({r["collar_component_id"]:r for r in receipt["existing_recessed_drainage"]})
    added=[indexed[k] for k in reports]
    check=[check_units(o,reports[keys(o)[0]],support) for o in added]
    notes=material_and_markings(scene,added)
    drain_after=drains(scene,added)
    for key,r in drain_after.items():
        old=drain_before[key]
        if r["iron_plan_and_topology_sha256"]!=old["iron_plan_and_topology_sha256"] or r["unobstructed_aperture_rays"]!=old["unobstructed_aperture_rays"]:
            raise ValueError(f"原铸铁格栅或通缝开口布局改变 {key}")
        depth=r["recess_depth_from_local_iron_plane_m"]
        if not .0003<depth[0]<depth[1]<.03 or max(np.abs(np.subtract(r["iron_relative_z_structure_mm"],old["iron_relative_z_structure_mm"])))>.02:
            raise ValueError(f"格栅实体或跟坡通口回读超限 {key} {depth}")
    original=verify_r11(scene,old_receipt,prior)
    grass=find_covered_grass(scene,added+[indexed[k] for k in indexed if k.startswith("R11/PAVING/")])
    if grass:
        raise ValueError(f"保存路面仍露出遗留草根：{[g[-1] for g in grass]}")
    if digest(MASTER)!=LOCK or digest(COPY)!=LOCK:
        raise ValueError("输入或 R11 母件变动。")
    result={"source_scene_sha256":LOCK,"reopened_scene_sha256":digest(SAVED),"untouched_old_mesh_fingerprints":initial,
            "untouched_source_grades_material_index_and_original_002_004":prior,"existing_r11_rechecked":original,
            "drains_before":drain_before,"drains_after":drain_after,"r12_stones_reopened":check,"grass_reopen":[],
            "markings_asphalt_and_pbr":notes,"apply_receipt":receipt}
    RESULT.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("R12 READBACK",[(r["id"],r["closed_units"],r["top_probe_for_each_unit_m"],r["bottom_anchor_for_each_unit_m"]) for r in check],notes,flush=True)


if __name__=="__main__":
    main()
