"""Read back the standalone R10 blend, including actual linked instances and animated water."""
from collections import Counter
import hashlib
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(p) for p in (ROOT,ROOT/"园林/场地修正",ROOT/"园林/亭岸复核",ROOT/"建筑/深化",
                               ROOT/"园林/草被",ROOT/"道路",ROOT/"建筑/深化/廊脚")]
from scene_io import SCENE, DATA, CONFIG, read, write, digest
from site_refit import matrix_coords, triangles, ground_tree, altitude
from verify_refit import probe_sets
from review_terrace import probe_support
from terrace_refit import terrace_rings, tread_samples, probe_treads
from 复验深化 import wall_checks, guard_checks, _key
from road_refit import Surface, Line, CORRIDORS
from review_groundcover import read_points,closed_model
from 独立复核 import _room_entrances, _cameras, COMPONENT, _hit, LOCAL
import json
import bmesh


def require(condition, text):
    if not condition:
        raise ValueError(text)


def court_checks(scene,by_id,xyz):
    slab=by_id["slab.L1.main"]
    ground=by_id["R10/SITE/GROUND"]
    strip=by_id[COMPONENT]
    mesh=bmesh.new()
    mesh.from_mesh(strip.data)
    require(all(e.is_manifold for e in mesh.edges),"廊脚石体未闭合")
    mesh.free()
    with np.load(DATA/"善思堂首层投影源.npz") as src:
        require(np.max(abs(matrix_coords(slab)-src["xyz"]))<.00004 and
                np.array_equal(triangles(slab),src["faces"]),"底板坐标或拓扑与取样不符")
    with np.load(DATA/"廊前调坡.npz") as refit:
        clear=float(refit["z"])-np.sum(xyz[refit["faces"],2]*refit["weights"],axis=1)
        require(float(clear.min())>.044,"内院首层楼面被地表盖住")
        require(np.max(abs(xyz[refit["ids"],2]-refit["old"]-refit["dz"])) < .00004,"廊脚调坡偏离目标")
    legs=json.loads(strip["support_reference_json"])
    base=[]
    upper=[]
    for i in range(0,len(legs)-2,2):
        a=Vector(legs[i]["world_xy"]).lerp(Vector(legs[i+2]["world_xy"]),.47)
        b=Vector(legs[i+1]["world_xy"]).lerp(Vector(legs[i+3]["world_xy"]),.47)
        for p in (a.lerp(b,.12),a.lerp(b,.85)):
            uv=(LOCAL@Vector((*p,0))).xy
            toe=_hit(strip,strip.matrix_world.inverted(),uv,8.,1)
            head=_hit(strip,strip.matrix_world.inverted(),uv,10.5,-1)
            terrain=_hit(ground,ground.matrix_world.inverted(),uv,10.95,-1)
            ceiling=_hit(slab,slab.matrix_world.inverted(),uv,8.,1)
            require(None not in [toe,head,terrain,ceiling],"廊脚射线漏检")
            base.append(toe-terrain)
            upper.append(head-ceiling)
    require(max(base)<.001 and min(upper)>-.001 and max(map(abs,base+upper))<.03,"石材落位有缝隙或过深")
    doors=_room_entrances(scene)
    for name,result in doors.items():
        require(not any(result["obstacles_at_heights"]),"教室通行受阻 "+name)
        require(all(abs(z-10.30)<.001 and identity=="slab.L1.main" for _,_,z,identity in result["floor"]),
                "门前地表高于地板 "+name+str(result["floor"]))
    seen={k:sum(p["component"]==COMPONENT for p in rows) for k,rows in _cameras(scene).items()}
    require(all(seen.values()),"原有暗缝位置未命中修订几何")
    return {"slab_overlap_tests":len(clear),"slab_min_clearance_m":float(clear.min()),"doors":doors,
            "plinth_ground_max_abs_m":max(map(abs,base)),"plinth_slab_max_abs_m":max(map(abs,upper)),
            "support_rays":len(base),"plinth_hits_by_view":seen,"closed":True}


def verify_water(scene,water):
    with np.load(DATA/"松园湖波场.npz") as source:
        count=len(source["xy"])
        edges=np.unique(source["boundary"])
        level=float(source["level"].item())
        modes=source["modes"].copy()
        frequencies=source["harmonics"].copy()
    mesh=water.data
    edge_ids=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get("edge_index",edge_ids)
    require(np.all(np.bincount(edge_ids,minlength=len(mesh.edges))==2),"水体存在开放边或重复边")
    require(len(mesh.vertices)-len(mesh.edges)+len(mesh.polygons)==2,"水体闭合拓扑异常")
    require(len(mesh.shape_keys.key_blocks)==1+len(modes),"水面行波形态键不全")
    material=mesh.materials[0]
    bsdf=material.node_tree.nodes.get("Principled BSDF")
    ior=float(bsdf.inputs["IOR"].default_value)
    require(abs(ior-1.333)<.0001 and material.node_tree.nodes.get("Material Output").inputs["Volume"].is_linked,
            "水体折射率或体积光照缺失")
    observed={}
    scene.frame_set(1)
    for frame in (1,17,37,65,97,141,193):
        scene.frame_set(frame)
        evaluated=water.evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        evaluated.data.vertices.foreach_get("co",coords)
        actual=coords.reshape(-1,3)[:count,2].astype(float)
        phase=frequencies*math.tau*(frame-1)/scene.frame_end
        weights=np.column_stack((np.cos(phase),np.sin(phase))).ravel()
        expected=level+weights@modes
        gap=float(np.max(abs(actual-expected)))
        edge_error=float(np.max(abs(actual[edges]-level)))
        require(gap<.00003 and edge_error<.00001,f"波场求值或固定岸边有误 {frame}: {gap} / {edge_error}")
        if frame==1:
            beginning=actual.copy()
        delta=actual-beginning
        observed[str(frame)]={"max_spectral_error_m":gap,"max_rim_delta_m":edge_error,
                              "rms_change_m":float(np.sqrt(np.mean(delta**2))),
                              "max_displacement_m":float(np.max(abs(actual-level)))}
    require(observed["193"]["rms_change_m"]<.00001 and observed["37"]["rms_change_m"]>.0002,"波场静止或首尾不连续")
    scene.frame_set(1)
    return {"ior":ior,"closed_volume":True,"level_display_m":level,"top_vertices":count,
            "boundary_vertices":len(edges),"cycle_seconds":scene.frame_end/scene.render.fps,"observations":observed}


def vegetation(scene,ground,by_id):
    plants=read(ROOT/"乔木/placement.json")["plants"] + read(ROOT/"乔木/understory_placement.json")["plants"]
    tree_origins={p["id"] for p in plants}
    errors=[]
    for p in plants:
        anchor=scene.objects[p["id"]]
        xyz=anchor.matrix_world.translation
        box=p.get("support",{})
        if box.get("kind")=="R09_court_bed":
            obj=by_id[box["material_or_component"]]
        elif box.get("kind")=="R10_pavilion":
            obj=by_id["R10.GARDEN.pavilion.planter.soil"]
        else:
            obj=None
        if obj is None:
            z=altitude(ground,xyz.xy)
        else:
            start=obj.matrix_world.inverted()@Vector((xyz.x,xyz.y,40.))
            hit,local,_,_=obj.ray_cast(start,Vector((0.,0.,-1.)),distance=80.)
            z=(obj.matrix_world@local).z if hit else None
        require(z is not None and abs(z-xyz.z)<.030,f"树根支承 {p['id']} {z} {xyz.z}")
        errors.append(abs(z-xyz.z))
    grass_counts = Counter()
    leaf_count=Counter()
    rounded=0
    for entry in bpy.context.evaluated_depsgraph_get().object_instances:
        if not entry.is_instance or not entry.parent:
            continue
        parent=entry.parent.original
        cid=parent.get("component_id","")
        if cid.startswith("R10.COVER."):
            grass_counts[cid]+=1
        elif cid.startswith("R10/INNER386/修剪带-"):
            rounded+=1
        elif parent.parent and parent.parent.name in tree_origins:
            leaf_count[parent.parent.name]+=1
    gc_count=0
    residual=0.
    groups=bpy.data.collections["R10_Groundcover"]
    for obj in groups.all_objects:
        if not obj.get("component_id","").startswith("R10.COVER."):
            continue
        sets=read_points(obj)
        keep=sets["keep"]
        expected=int(keep.sum())
        require(grass_counts[obj["component_id"]]==expected, f"草被显示数与落点不符 {obj.name}")
        for (x,y,z),embed in zip(sets["xyz_m"][keep],sets["embed"][keep],strict=True):
            actual=altitude(ground,(float(x),float(y)))
            if actual is None:
                raise ValueError(f"草簇无承托 {obj.name} {x} {y}")
            residual=max(residual,abs(actual-float(z)-float(embed)))
        gc_count+=expected
    require(residual<.003,"调坡后草簇根脚偏移")
    leaf_prototypes=[o for o in bpy.data.objects if o.get("component_id","").startswith("R10.GC.")]
    require(leaf_prototypes and all(closed_model(p) for p in leaf_prototypes),"草叶原型有开边")
    require(sum(leaf_count.values())>=100000,"树木枝梢实例未完整加载")
    return {"core_woody_plants":len(errors),"max_foot_delta_m":max(errors),
            "core_shoot_instances":sum(leaf_count.values()),"grass_instances":gc_count,
            "court_topiary_shoots":rounded,
            "closed_grass_prototypes":len(leaf_prototypes),"max_embed_error_m":residual}


def inspect_garden(scene,by_id,ground,report,plants):
    topiary=report["clipped_shrubs"]
    require(plants["court_topiary_shoots"]==sum(v["shoots"] for v in topiary),"灌木叶梢实例数异常")
    height_error=[]
    for row in topiary:
        x,y,z=row["base"]
        target=by_id[row["support"]]
        start=target.matrix_world.inverted() @ Vector((x,y,12.2))
        ok,co,_,_=target.ray_cast(start,Vector((0,0,-1)),distance=5)
        require(ok and abs((target.matrix_world@co).z-z)<.001,"内院灌木的土床支承异常")
        height_error.append(abs((target.matrix_world@co).z-z))
    feet=[]
    for n,row in enumerate(report["seats"],1):
        seat=by_id[f"R10/INNER386/水洗石圆台-{n}"]
        for cid in row["feet"]:
            p=matrix_coords(by_id[cid])
            for vertex in p[p[:,2]<p[:,2].min()+.001]:
                point=Vector(vertex)
                point.z+=.06
                ok,co,_,_=seat.ray_cast(point,Vector((0,0,-1)),distance=.10)
                require(ok and abs(co.z-vertex[2])<.002,"内院桌椅接地异常 "+cid)
                feet.append(float(abs(co.z-vertex[2])))
    stones=[]
    for row in report["stones"]:
        slab=by_id[row["id"]]
        pts=matrix_coords(slab)
        require(np.max(abs(pts[4:]-np.array(row["corners"])))<.0001,"踏石未正确保存在原位")
        for a,b in zip(pts[:4],pts[4:],strict=True):
            h=altitude(ground,a[:2])
            require(a[2]<h<b[2],"踏石底面或顶面悬空 "+row["id"])
        stones.append(pts[4:,:2])
    # Project the convex stone footprints on their four edge normals; at least one must separate each pair.
    margin=1.e6
    for i,a in enumerate(stones):
        for b in stones[:i]:
            if np.linalg.norm(a.mean(axis=0)-b.mean(axis=0))>1.7:continue
            ab=np.vstack([np.roll(q,1,axis=0)-q for q in (a,b)])
            axes=ab[:,::-1]*np.array([1.,-1.])/np.linalg.norm(ab,axis=1)[:,None]
            u,v=a@axes.T,b@axes.T
            split=float(max((u.min(0)-v.max(0)).max(),(v.min(0)-u.max(0)).max()))
            require(split>.001,"踏石之间发生重叠")
            margin=min(margin,split)
    require(by_id["court.inner_paths"].hide_render,"原连续步带重复显示")
    return {"shrub_groups":len(topiary),"topiary_joined_to_original_stems":sum(bool(v["existing_stem"]) for v in topiary),
            "shrub_support_max_delta_m":max(height_error),"stones":len(stones),
            "min_axis_separation_m":margin,"furniture_feet_checks":len(feet),"furniture_max_gap_m":max(feet)}


def check_roads(scene,xyz,indices):
    surface=Surface(xyz,indices)
    report=read(DATA/"集成记录.json")["revisions"]["road_profiles"]
    checks=[]
    for spec,result in zip(CORRIDORS,report["estimated_outline_walks"],strict=True):
        rows=np.asarray(result["profiles_after"])
        centers,normals=Line(spec.points).section(rows[:,0])
        xy=centers[:,None]+normals[:,None]*spec.width*np.array([-.5,-.38,0.,.38,.5])[None,:,None]
        z=surface.heights(xy.reshape(-1,2))
        err=float(np.max(abs(rows[:,3:].ravel()-z)))
        require(err<.01,f"道路断面高度异常 {spec.id} {err}")
        checks.append({"name":spec.id,"rays":len(z),"max_delta_m":err,
                       "cross_before":result["before"]["cross_max_fraction"],"cross_after":result["after"]["cross_max_fraction"]})
    return checks


def check_buildings(scene,profile):
    report={}
    for part,expected in profile["geometry"].items():
        wrapper=bpy.data.collections[expected["wrapper"]]
        require(wrapper.get("part_id")==expected["part_id"],f"丢失登记身份 {part}")
        original={o.get("component_id",o.name):o for o in wrapper.all_objects if o.type=="MESH"}
        deviations=[]
        for reference in expected["controls"]:
            obj=original[reference["component"]]
            current=obj.matrix_world@obj.data.vertices[0].co
            deviations.append((current-Vector(reference["world_xyz"])).length)
        require(max(deviations)<.01,f"原有建筑发生坐标偏移 {part}")
        visible=[o for o in original.values() if not o.hide_render]
        unassigned=[]
        empty_unused=0
        for obj in visible:
            slots=obj.material_slots
            invalid={i for i,s in enumerate(slots) if not s.material or not s.material.node_tree}
            indices=np.empty(len(obj.data.polygons),dtype=np.int32)
            obj.data.polygons.foreach_get("material_index",indices)
            # Boolean wall cut-outs can retain a spare cutter slot. Check the material of every visible face.
            used=set(np.unique(indices).tolist())
            if used & invalid or any(index>=len(slots) for index in used):
                unassigned.append(obj.name)
            empty_unused+=len(invalid-used)
        require(not unassigned,f"未赋 PBR 的可见网格 {part}: {unassigned[:8]}")
        report[part]={"part_id":wrapper["part_id"],"visible_meshes":len(visible),"controls":len(deviations),
                      "max_error_m":max(deviations),"rooms":expected["rooms"],"unused_cutter_slots":empty_unused,
                      "interior_objects":len(bpy.data.collections[expected["interior_name"]].all_objects)}
    original={_key(o):o for o in scene.objects if o.type=="MESH" and o.get("part_id","").endswith("000287")}
    walls=wall_checks(original)
    guard=guard_checks(original)
    report["apertures"]={"walls":len(walls),"aperture_rays":sum(v["added_aperture_rays"] for v in walls.values()),
                         "retained_door_samples":sum(v["door_clearance_samples"] for v in walls.values()),
                         "contact_points":sum(v["contacts"] for v in guard.values())}
    return report


def main():
    manifest=read(DATA/"集成记录.json")
    hashed=digest(SCENE)
    require(hashed==manifest["sha256"],"场景和交付目录指纹不同")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    require(scene.unit_settings.scale_length==1. and scene.render.engine=="CYCLES","光照引擎或米制单位错误")
    require(not bpy.data.libraries,"交付件带外链库")
    images={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
    require(not any(i.source=="FILE" and i.type=="IMAGE" and not i.packed_file for i in bpy.data.images),"缺少已打包贴图")
    require(len(images)>=21,"法线、粗糙度或展陈材料出现遗漏")
    by_id={obj.get("component_id"):obj for obj in scene.objects if obj.type=="MESH"}
    require("site.lake_surface_near_386" not in by_id,"善思堂旧水面重复")
    profile=read(DATA/"建筑与场地输入.json")
    architecture=check_buildings(scene,profile)
    waves=verify_water(scene,by_id["R10/LAKE/VOLUME"])
    surface=by_id["R10/SITE/GROUND"]
    xyz,faces=matrix_coords(surface),triangles(surface)
    courtyard=court_checks(scene,by_id,xyz)
    with np.load(DATA/"园路与场地.npz") as original:
        initial=original["vertices"]
        require(np.max(abs(initial[:,:2]-xyz[:,:2]))<.00004 and np.array_equal(original["faces"][:,:3],faces),
                "地表的水平位置或三角拓扑发生变化")
    old_tree=ground_tree(initial,faces)
    new_tree=ground_tree(xyz,faces)
    contacts=probe_sets(scene,old_tree,new_tree)
    require(all(s["samples"] and not s["after_failed_samples"] for s in contacts),"建筑与庭前地面接合复验失败")
    roads=check_roads(scene,xyz,faces)
    _,rings=terrace_rings(scene)
    apron=probe_treads(new_tree,tread_samples(rings))
    stone=probe_support(scene,manifest["revisions"]["terrace"])
    require(all(q["stone_clearance_m"]>=-.002 for rows in apron.values() for q in rows),"亭岸踏面有穿插")
    require(stone["actual_support_failures"]==0 and stone["actual_waterline_misses"]==0,"亭台与水面接合失败")
    print("WATER / TERRAIN / BUILDINGS",len(images),sum(r["samples"] for r in contacts),flush=True)
    plant_report=vegetation(scene,new_tree,by_id)
    courtyard["garden"]=inspect_garden(scene,by_id,new_tree,manifest["revisions"]["court_details"],plant_report)
    keys={o.name for o in scene.objects if o.type=="CAMERA"}
    require(all(c["key"] in keys for c in manifest["cameras"]),"交付机位缺失")
    report={"passed":True,"scene_sha256":hashed,"coordinates":scene["coordinate_reference"],
            "external_libraries":len(bpy.data.libraries),"packed_images":images,"camera_count":len(keys),
            "objects":len(scene.objects),"lights":sum(o.type=="LIGHT" for o in scene.objects),
            "architectural_controls":architecture,"water":waves,"roads":roads,
            "building_terrain":[{k:v for k,v in row.items() if k!="probes"} for row in contacts],
            "terrace":{"steps":sum(len(v) for k,v in apron.items() if k.startswith("tread")),
                       "toe_support":len(stone["toe_support"]),"rim":len(stone["fixed_waterline_contacts"]),
                       "maximum_positive_gap_m":stone["largest_bedding_gap_m"]},
            "vegetation":plant_report,"courtyard":courtyard}
    write(DATA/"交付场景重开验收.json",report)
    print("R10 VERIFIED",report["scene_sha256"],plant_report,flush=True)


if __name__=="__main__":
    main()
