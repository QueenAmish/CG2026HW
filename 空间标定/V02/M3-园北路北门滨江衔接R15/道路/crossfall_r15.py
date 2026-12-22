"""Refine the local east Yixian Road crossfall on the existing R15 road copy."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r15 import V02, WORK, digest, key, load, take, triangles, visible, write, xyz
from road_r15 import Bed, CODE, GROUND, HARD, fit, int_face_attr, surface


PLAN=HERE/"逸仙路东线局部横坡.json.gz"
REVISION="R15-YIXIAN-LOCAL-CROSSFALL-01"
GROUND_ATTR="r15_crossfall_adjusted"
STONES="R15/ROAD/R09-PAVING/04"
NAIL="r15_crossfall_receipt"
R09=V02/"M3-核心区步行接合R09/接地网格/精修后连续地表.npz"
AFTER=WORK/"R15道路白模横坡对照复件.blend"
REPORT=HERE/"逸仙路东线横坡保存复验.json"


def recipe():
    with gzip.open(PLAN,"rt",encoding="utf-8") as r:
        info=json.load(r)
    if info["revision"]!=REVISION:
        raise ValueError("逸仙路东线显示横坡补丁的几何版本不符。")
    return info


def objects(scene):
    return {key(o):o for o in scene.objects if visible(o)}


def revised_ground(field,plan):
    old=field.data
    f,parent=triangles(field)
    position=xyz(field)
    tri=position[f]
    fingerprint=sha256(tri.astype("<f4").tobytes()).hexdigest()
    if fingerprint!=plan["before_terrain_triangles_sha256"] or len(f)!=len(old.polygons):
        raise ValueError("逸仙路横坡补丁要求先按已验 R15 道路几何装配。")
    if not np.array_equal(np.asarray(field.matrix_world),np.eye(4)):
        raise ValueError("局部调坡网格世界坐标已经改变。")
    points=position.tolist()
    lookup={tuple(p):i for i,p in enumerate(position.astype(np.float32))}
    forms=[]
    seen=set()
    for i,indices in enumerate(f):
        record=plan["prepared_old_face_replacement"].get(str(i))
        if record is None:
            forms.append((indices.tolist(),int(parent[i]),0))
            continue
        before=((tri[i,1,:2]-tri[i,0,:2]),(tri[i,2,:2]-tri[i,0,:2]))
        orientation=np.linalg.det(np.asarray(before))
        first=len(forms)
        for altered,polygon in record:
            piece=np.asarray(polygon,dtype=np.float32)
            test=float(np.linalg.det((piece[1:,:2]-piece[:1,:2]).astype(float)))
            if abs(test)<3.e-9:
                continue
            if orientation*test<0.:
                piece=piece[[0,2,1]]
            selected=[]
            for p in piece:
                at=tuple(p)
                if at not in lookup:
                    lookup[at]=len(points)
                    points.append(p.tolist())
                selected.append(lookup[at])
            identity=tuple(sorted(selected))
            if len(set(selected))<3 or identity in seen:
                continue
            seen.add(identity)
            forms.append((selected,int(parent[i]),altered))
        if len(forms)==first:
            raise ValueError("局部改坡丢失原三角承托，停止应用。")
    mapping=np.array([x[1] for x in forms],dtype=np.int32)
    outcome=bpy.data.meshes.new("R15 · 逸仙路东线局部横坡")
    outcome.from_pydata(points,[],[x[0] for x in forms])
    outcome.update()
    if outcome.validate(verbose=False):
        raise ValueError("横坡补片独立保存拓扑检查失败。")
    for m in old.materials:
        outcome.materials.append(m)
    for name in ("material_index",):
        original=take(old.polygons,name,len(f),np.int32)
        outcome.polygons.foreach_set(name,np.ascontiguousarray(original[mapping]))
    for name in (CODE,"r15_road_zone","r15_r09_parent_face"):
        original=take(old.attributes[name].data,"value",len(f),np.int32)
        int_face_attr(outcome,name,original[mapping])
    int_face_attr(outcome,GROUND_ATTR,[x[2] for x in forms])
    outcome.update()
    return outcome,{"old_faces":len(f),"new_faces":len(forms),"cut_original_faces":len(plan["prepared_old_face_replacement"]),
                    "adjusted_triangles":sum(x[2] for x in forms)}


def place_stones(obj,bed,plan):
    if not np.array_equal(np.asarray(obj.matrix_world),np.eye(4)):
        raise ValueError("保存原铺石世界矩阵发生变化。")
    old=obj.data
    points=xyz(obj)
    let=take(old.attributes["r15_paver_unit"].data,"value",len(old.polygons),np.int32)
    loop=take(old.loops,"vertex_index",len(old.loops),np.int32)
    count=take(old.polygons,"loop_total",len(old.polygons),np.int32)
    unit=np.zeros(len(points),dtype=np.int32)
    unit[loop]=np.repeat(let,count)
    if not np.all(unit>0):
        raise ValueError("原铺石有缺少闭合单元标记的顶点。")
    steer=np.asarray(plan["tangent_xy"],dtype=float)
    origin=np.asarray(plan["origin_xy_m"],dtype=float)
    axis=(points[:,:2]-origin)@steer
    s=plan["station_limits"]
    ids=np.unique(unit)
    proposed=points.copy()
    applied={}
    for k in ids:
        span=np.flatnonzero(unit==k)
        ends=axis[span]
        if ends.min()>=s[-1] or ends.max()<=s[0]:
            continue
        if len(span)%4:
            raise ValueError("不规则 R15 石件没有可用的四层闭合结构。")
        ring=len(span)//4
        geometry=points[span]
        corners=geometry[2*ring:3*ring,:2]
        notes,why=fit(corners,bed,HARD,depth=4)
        if why or len(notes)!=1:
            raise ValueError(f"局部横坡改后，板件 {int(k)} 无法单块落座 {why}")
        _,mid,expected,_,_=notes[0]
        prior=geometry[:ring]
        lens=np.column_stack([prior[:,:2]-mid,np.ones(len(prior))])
        old_fit=np.linalg.lstsq(lens,prior[:,2],rcond=None)[0]
        delta=expected-old_fit
        z=(geometry[:,:2]-mid)@delta[:2]+delta[-1]
        if float(np.max(abs(z)))<.00006:
            continue
        proposed[span,2]+=z
        applied[int(k)]=(mid,delta)
    if not applied:
        raise ValueError("局部调坡段所示真实铺石未找到相应的闭合组件。")
    mesh=old.copy()
    mesh.vertices.foreach_set("co",np.ascontiguousarray(proposed,dtype=np.float32).ravel())
    mesh.update()
    return mesh,applied


def apply(scene):
    if scene.get("r15_crossfall_revision")==REVISION:
        return json.loads(scene[NAIL])
    plan=recipe()
    directory=objects(scene)
    carrier=directory[GROUND]
    stone=directory[STONES]
    surface0,details=revised_ground(carrier,plan)
    temporary=bpy.data.objects.new("R15 · 临时承托射线",surface0)
    try:
        bed=Bed([temporary])
        slab,displacement=place_stones(stone,bed,plan)
    finally:
        bpy.data.objects.remove(temporary)
    old_view=json.loads(scene["r15_road_receipt"])
    old=next(x for x in old_view["retained_R09_real_solids"] if x["component_id"]==STONES)
    for pt in old["reference_controls"]:
        motion=displacement.get(pt["unit"])
        if motion:
            mid,delta=motion
            pt["xyz_surface_m"][2]+=float((np.array(pt["xy_m"])-mid)@delta[:2]+delta[-1])
            pt["original_ground_z_m"]=bed.at(pt["xy_m"])[0]
    old_view["local_yixian_regraded_units"]=len(displacement)
    receipt={"revision":REVISION,"affected_stones":len(displacement),"affected_stone_ids":sorted(displacement),
             "display_grade_strategy":plan["target_display_crossfall_pct"],"pavement_core_half_width_m":plan["street_core_half_width_m"],
             "regrade_polygon":plan["adjusted_domain"],"feather_w_e_m":plan["side_feathers_m"],
             "calculated_cut_fill":plan["volumes"],"actual_ground":details}
    r=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    carrier.data=surface0
    stone.data=slab
    scene["r15_road_receipt"]=json.dumps(old_view,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    scene["r15_crossfall_revision"]=REVISION
    scene[NAIL]=r
    bpy.context.view_layer.update()
    return receipt


def amount(tri,sign):
    polygon=[]
    for i,p in enumerate(tri):
        q=tri[(i+1)%len(tri)]
        a,b=sign*p[2],sign*q[2]
        if a>=0.:
            polygon.append(p)
        if (a<0.<b) or (b<0.<a):
            polygon.append(p+(q-p)*(a/(a-b)))
    if len(polygon)<3:
        return 0.
    p=polygon[0]
    result=0.
    for a,b in zip(polygon[1:-1],polygon[2:],strict=True):
        d=np.linalg.det(np.array([a[:2]-p[:2],b[:2]-p[:2]]))
        result+=.5*abs(d)*(p[2]+a[2]+b[2])*sign/3.
    return result


def measure_saved_volume(scene):
    ground=objects(scene)[GROUND]
    t,p=triangles(ground)
    n=len(ground.data.polygons)
    keep=take(ground.data.attributes[GROUND_ATTR].data,"value",n,np.int32)[p]>0
    r09=take(ground.data.attributes["r15_r09_parent_face"].data,"value",n,np.int32)[p][keep]
    p=xyz(ground)[t[keep]]
    with np.load(R09) as s:
        native=s["vertices"][s["faces"][r09,:3]]
    norm=np.cross(native[:,1]-native[:,0],native[:,2]-native[:,0])
    d=p[:,:,:2]-native[:,:1,:2]
    update=p[:,:,2]-native[:,:1,2]+np.einsum("fij,fj->fi",d,norm[:,:2])/norm[:,2,None]
    q=np.concatenate([p[:,:,:2],update[:,:,None]],axis=-1)
    cut=float(sum(amount(t,-1.) for t in q))
    fill=float(sum(amount(t,1.) for t in q))
    return {"original_R09_parent_faces":int(len(r09)),"cut_m3":cut,"fill_m3":fill,"net_fill_m3":fill-cut,
            "max_fill_m":float(update.max()),"max_cut_m":float(-update.min())}


def refine_review(scene):
    plan=recipe()
    road=Bed(surface(scene))
    center=[]
    for x,y,z in plan["locked_longitudinal_center_xyz_m"]:
        after=road.tap((x,y))[0]
        if after is None or abs(after-z)>.001:
            raise ValueError(f"冻结纵向中心基线移动 {x:.4f} {y:.4f} {z} {after}")
        center.append(abs(after-z))
    sections=[]
    for section in plan["before_after_sections"]:
        reference=section["baseline_xyz_m"]
        p=[]
        for x,y,_ in reference:
            z,code,*_=road.at((x,y))
            if z is None or code not in HARD:
                raise ValueError("局部横坡有效通行石铺带出现无承托断点。")
            p.append([x,y,z])
        old=np.array(reference)
        new=np.array(p)
        c=len(p)//2
        indices=(2,len(p)-3)
        before=[(old[i,2]-old[c,2])/1.4*100. for i in indices]
        slopes=[(new[i,2]-new[c,2])/1.4*100. for i in indices]
        extent=section["station_y_on_center_m"]
        if 554.6<extent<565.3 and max(abs(s) for s in slopes)>3.25:
            raise ValueError(f"调整后横坡仍在核心显著过大 {extent} {slopes}")
        sections.append({"y_m":extent,"before_side_slope_pct":before,"saved_side_slope_pct":slopes,"after_xyz_m":p})

    old=np.array(plan["origin_xy_m"])
    tangent=np.array(plan["tangent_xy"])
    side=np.array(plan["east_normal_xy"])
    stations=plan["station_limits"]
    west,east=plan["lateral_limits_m"]
    boundaries=[]
    for end in (stations[0],stations[-1]):
        boundaries.extend((old+end*tangent+s*side,tangent) for s in (-4.8,-3.3,-1.6,0.,1.6,3.3,5.7))
    for edge in (west,east):
        boundaries.extend((old+s*tangent+edge*side,side) for s in np.linspace(stations[0]+.4,stations[-1]-.4,10))
    closure=[]
    for point,d in boundaries:
        z=[road.tap(point+d*k*.015)[0] for k in (-2,-1,1,2)]
        if any(x is None for x in z):
            raise ValueError(f"横坡补丁外接中缺承托 {point.tolist()}")
        error=abs((2*z[1]-z[0])-(2*z[2]-z[3]))
        if error>.004:
            raise ValueError(f"横坡补丁与原外地面产生跳级 {point.tolist()} {error}")
        closure.append({"xy_m":point.tolist(),"same_grade_extrapolated_jump_m":error})
    volumes=measure_saved_volume(scene)
    if abs(volumes["net_fill_m3"])>.45:
        raise ValueError("保存白模内的局部调坡与预算土方出入过大。")
    return {"before_after_sections":sections,"actual_volume":volumes,"protected_center_probes":len(center),"max_center_delta_m":max(center),
            "reopened_border_seams":closure}


def test():
    from verify_r15 import SAVED, original_geometry, read_saved
    before_scene=load(SAVED)
    expected=recipe()
    if digest(SAVED)!=expected["baker_scene_sha256"]:
        raise ValueError("对照所用 R15 已验道路白模输入发生变化。")
    old=original_geometry(before_scene)
    out=apply(before_scene)
    if out!=apply(before_scene):
        raise ValueError("局部坡面重复调用回执不同。")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(AFTER),compress=True,relative_remap=False)
    after_scene=load(AFTER)
    if old!=original_geometry(after_scene):
        raise ValueError("局部调坡改变已封 R14 原地表。")
    report=refine_review(after_scene)
    saved_road=read_saved(after_scene)
    result={"before_sha256":expected["baker_scene_sha256"],"after_sha256":digest(AFTER),"application":out,"review":report,
            "continuity_probes":sum(a["support_foot_probes"] for a in saved_road["walk_and_motor_route_profiles"]),
            "stone_sets_after":saved_road["retained_R09_and_gate_physical_paving"]}
    write(REPORT,result)
    print("R15 LOCAL CROSS-FALL SAVED",report["actual_volume"],report["max_center_delta_m"],len(report["reopened_border_seams"]),
          [(r["y_m"],r["before_side_slope_pct"],r["saved_side_slope_pct"]) for r in report["before_after_sections"]],
          out["affected_stones"],flush=True)


if __name__=="__main__":
    test()
