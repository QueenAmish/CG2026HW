"""Assemble the R04 revision and check the interventions on the saved Blender project."""

import argparse
from collections import defaultdict
from math import floor, pi
from pathlib import Path
import sys
from zlib import crc32

import bpy
import numpy as np
from mathutils import Vector


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/"M3-全校园环境集成"
sys.path[:0]=[str(ROOT),str(ROOT/"共用")]
from blender_campus_environment import (
    DOWN, EAST, EAST_TREES, PAVING, PILOT, SURFACE, TREES, TerrainSampler, attach,
    bounds_from_objects, compact, mesh, object_bvh, overlap, read, sha, terrain_classes,
    tile_key, write,
)
from canopy_forms import shared_meshes


BLEND="中山大学南校园_全校园环境R04.blend"
SOURCE=BASE/"中山大学南校园_全校园环境.blend"
R04_TREES="全校林荫 · 分枝树冠试配"
DETAILS="现有白模 · 高精度外观"
AUDIT="全校园R04保存版复核.json"
R04_POINTS="树冠试配点位与来源.json"


def named(root,name):
    return read(root/name)


def rebuild_tiles(stage,root,changes,cfg):
    with np.load(root/"精修后连续地表.npz") as source:
        p,f=source["vertices"],source["faces"]
    layer=bpy.data.collections[SURFACE]
    coords=p[f[:,:3],:2].mean(axis=1)
    ix=np.floor(coords/cfg["tile_size_m"]).astype(np.int32)
    keys=map(tuple,changes["affected_tiles"])
    classes=terrain_classes(changes["palette"])
    shapes=("接地与绿地","地面道路与广场","水面参考","运动场")
    for a,b in keys:
        key=tile_key(a,b)
        col=bpy.data.collections.get(key+" · 连续地表")
        if col is None:
            col=attach(layer,key+" · 连续地表")
        for obj in list(col.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        keep=(ix[:,0]==a)&(ix[:,1]==b)
        faces=f[keep]
        for j in np.unique(classes[faces[:,3]]):
            face=faces[classes[faces[:,3]]==j]
            points,face=compact(p,face)
            obj=mesh(col,f"{key} · {shapes[int(j)]}",points.tolist(),face,changes["palette"],j==0)
            obj["feature_id"]=f"CAMPUS/TERRAIN/{a}/{b}/{int(j)}"
            obj["environment_role"]="continuous_surface"
            obj["surface_kind"]=int(j)
            obj["source_ids_json"]='["V01-OSM","M3-FULL","R04-SCENE-FIT"]'
        col["bounds_xy"]=bounds_from_objects(col.objects)
    return TerrainSampler(p,f,cfg["tile_size_m"])


def building_display_copies(changes):
    root=bpy.data.collections[DETAILS]
    saved={}
    live={collection.get("part_id","")[-6:]:collection for collection in root.children_recursive
          if collection.get("integration_scope")=="exterior"}
    for part,revision in changes["building_site_changes"].items():
        parent=live[part]
        owners=[p for p in root.children_recursive if parent.name in p.children]
        if len(owners)!=1:
            raise ValueError(f"无法判定场地接点的建筑父集合 {part}")
        owner=owners[0]
        col=attach(owner,f"R04 {part} · 场地接点显示副本")
        for key in parent.keys():
            col[key]=parent[key]
        col["integration_scope"]="exterior"
        for old in parent.all_objects:
            code=old.get("component_id")
            if code not in revision:
                col.objects.link(old)
                continue
            drawn=revision[code]
            if drawn is not None and drawn["faces"]:
                body=mesh(col,old.name+" · R04",drawn["vertices"],drawn["faces"],drawn["materials"],True)
                for key in ("component_id","part_id","entity_id","geometry_revision","role","walk_role"):
                    if key in old:
                        body[key]=old[key]
                body["environment_role"]="localized_site_join"
                body["scene_display_revision"]="M3-R04"
                body["source_ids_json"]='["M3-FULL","R04-SCENE-FIT"]'
        owner.children.unlink(parent)
        box=bounds_from_objects(col.all_objects)
        saved[part]={"name":col.name,"bounds":box,"edited_components":sorted(revision)}
    return saved


def environment_objects(changes):
    slab=bpy.data.collections[PAVING]
    targets=set(changes["omit_environment_ids"])
    dropped=[obj for obj in slab.objects if obj.get("feature_id") in targets]
    if len(dropped)!=len(targets):
        raise ValueError("旧石板片段身份无法复核")
    for obj in dropped:
        bpy.data.objects.remove(obj,do_unlink=True)
    for row in changes["new_objects"]:
        obj=mesh(slab,row["name"],row["vertices"],row["faces"],row["materials"])
        obj["feature_id"]=row["id"]
        obj["environment_role"]=row["role"]
        obj["source_ids_json"]=str(row["source_ids"])
        obj["display_state"]="inferred_scene_detail"


def canopy(stage,root,changes,samples,cfg):
    old=bpy.data.collections[TREES]
    old.hide_viewport=old.hide_render=True
    active=attach(stage.collection,R04_TREES)
    forms=bpy.data.collections.new("R04 · 树冠形态共用网格")
    prototypes=shared_meshes(forms,False),shared_meshes(forms,True)
    prior=read(BASE/"林荫分布回读输入.json")["points"]
    source={o["id"]:o for o in read(ROOT.parent/"M2-全校园体量"/"植被分布与来源.json")["trees"]}
    active["survey_state"]="georef_canopy_relative_visual_density"
    areas=set(map(tuple,changes["affected_tiles"]))
    landscape_groups={}
    records=[]
    removed=[]
    radius_limit={0,6}
    for i,p in enumerate(changes["palette"]):
        if any(a in p["name"].lower() for a in ("lawn","grass","soil","ground","绿地","湖岸","透水","植被")):
            radius_limit.add(i)
    focus=[(-51.,-521.,72.),(-468.,-356.,67.),(275.,362.,72.),(95.,141.,50.),(12.,-140.,45.)]
    for i,item in enumerate(prior,1):
        key=item["id"]
        x,y,z=item["xyz"]
        tx,ty=floor(x/cfg["tile_size_m"]),floor(y/cfg["tile_size_m"])
        if (tx,ty) in areas:
            new_z,code=samples.sample((x,y))
            if new_z is None or code not in radius_limit:
                removed.append(key)
                continue
            z=new_z
        form=source[key]
        bucket=crc32(key.encode("utf-8"))
        h=float(form["proxy_height_m"])
        r=float(form["proxy_radius_m"])
        near=any((x-a)**2+(y-b)**2<width**2 for a,b,width in focus)
        if near and h>5.75:
            r=min(r*1.33,max(r,.285*h))
        wide=r/max(h,.1)>.22 or (near and h>5.75 and bucket%7<5)
        variant=bucket%8 if wide else 8+bucket%4
        node=landscape_groups.get((tx,ty))
        if node is None:
            node=attach(active,tile_key(tx,ty)+" · 分枝树冠")
            landscape_groups[(tx,ty)]=node
        obj=bpy.data.objects.new(f"全校林荫 {i:04d}",prototypes[int(near)][variant])
        node.objects.link(obj)
        obj.location=(x,y,z)
        yaw=((bucket>>4)%3600)*pi/1800
        obj.rotation_euler.z=yaw
        obj.scale=(r,r,h)
        obj["feature_id"]=key
        obj["display_state"]="inferred_tree_form_from_canopy_grid"
        obj["source_ids_json"]='["META-WRI","WORLDCOVER","V01-OSM"]'
        obj["template_id"]=variant+1
        obj["near_visual_detail"]=near
        records.append((tx,ty,{"id":key,"xy_z_m":[x,y,z],"height_m":h,"radius_m":r,
                              "rotation_z_rad":yaw,"geometry_variant":variant+1,"near_visual_detail":near}))
    canopy_map={}
    for key,col in landscape_groups.items():
        pts=[r for a,b,r in records if (a,b)==key]
        x0=min(x["xy_z_m"][0]-x["radius_m"] for x in pts)
        x1=max(x["xy_z_m"][0]+x["radius_m"] for x in pts)
        y0=min(x["xy_z_m"][1]-x["radius_m"] for x in pts)
        y1=max(x["xy_z_m"][1]+x["radius_m"] for x in pts)
        col["bounds_xy"]=[x0,y0,x1,y1]
        canopy_map[col.name]=[x0,y0,x1,y1]
    write(root/R04_POINTS,{"previous_reference_count":len(prior),"visible":len(records),"excluded_ids":removed,
                 "prototype_mesh_count":24,"provenance":"canopy_height_reference_not_trunk_registration",
                 "points":[r for _,_,r in records]})
    return canopy_map


def build(root):
    cfg=read(root/"精修参数.json")
    changes=read(root/"精修场地网格.json.gz")
    if sha(SOURCE)!=changes["source_sha256"]:
        raise ValueError("R04 的上轮输入源不符")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    stage=bpy.context.scene
    stage.name="中山大学广州校区南校园 · 全校园环境 R04"
    stage["stage"]="M3 R04 场地与林荫精修"
    stage["site_polish_source_scene_sha256"]=changes["source_sha256"]
    for lib in bpy.data.libraries:
        name=Path(bpy.path.abspath(lib.filepath)).name
        if not (root/"建筑库"/name).exists():
            raise FileNotFoundError(name)
        lib.filepath="//建筑库/"+name
    terrain=rebuild_tiles(stage,root,changes,cfg)
    environment_objects(changes)
    alternatives=building_display_copies(changes)
    forest=canopy(stage,root,changes,terrain,cfg)
    ext={
        name:bounds_from_objects([o])
        for collection in (PAVING,EAST,PILOT)
        for o in bpy.data.collections[collection].objects for name in [o.name]
    }
    hills={col.name:list(col["bounds_xy"]) for col in bpy.data.collections[SURFACE].children}
    write(root/"R04场景装配索引.json",{
        "render_spatial_index":{"terrain_tiles":hills,"canopy_tiles":forest,"environment_objects":ext},
        "local_exterior_overrides":alternatives,
    })
    # Standard saved modelling view remains free of high-contrast analysis shadows.
    stage.display.shading.show_shadows=False
    stage.render.filepath="//"
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True,relative_remap=False)
    print("SAVED_R04",len(hills),len(ext),len(forest),flush=True)


def verify(root):
    path=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    changes=read(root/"精修场地网格.json.gz")
    cfg=read(root/"精修参数.json")
    check=read(root/"建筑装配清单.json")
    if scene.get("site_polish_source_scene_sha256")!=changes["source_sha256"] or scene.unit_settings.scale_length!=1.:
        raise ValueError("场景测量坐标不同")
    actual={o.get("part_id"):o for o in bpy.data.collections[DETAILS].children_recursive
            if o.get("integration_scope")=="exterior"}
    detailed={r["part_id"] for r in check["detailed"]}
    volume={o.get("part_id") for o in bpy.data.collections["Building_Massing"].objects}
    if set(actual)!=detailed or set(check["massing_only_ids"])!=volume or detailed.intersection(volume):
        raise ValueError("建筑身份重复或缺失")
    libraries=set()
    for lib in bpy.data.libraries:
        p=Path(bpy.path.abspath(lib.filepath)).resolve()
        if not p.is_relative_to(root.resolve()) or not p.is_file():
            raise ValueError(f"建筑库链接跳出当前包 {lib.filepath}")
        libraries.add(p.name)
    if len(libraries)!=len(detailed):
        raise ValueError("缺相对链接建筑库")
    old_delta=[]
    edited=changes["building_site_changes"]
    visible={}
    override_meshes=[]
    for part,col in actual.items():
        suffix=part[-6:]
        case=edited.get(suffix,{})
        rec=read(root/"装配记录"/f"{suffix}.json")
        objs={o.get("component_id"):o for o in col.all_objects if o.type=="MESH"}
        if len(objs)!=rec["exterior_mesh_objects"]-sum(v is None for v in case.values()):
            raise ValueError(f"楼栋外观构件发生意外变化 {part}")
        if case:
            visible[suffix]=sorted(k for k in case if k in objs)
            for key,record in case.items():
                if (key in objs)!=(record is not None):
                    raise ValueError(f"已处理场地对象的显隐错误 {suffix} {key}")
                if record is not None:
                    override_meshes.append(objs[key])
        else:
            bounds=[o.matrix_world @ Vector(c) for o in objs.values() if not o.get("room_id")
                    for c in o.bound_box]
            for j in range(3):
                old_delta.extend([abs(min(p[j] for p in bounds)-rec["bounds_xyz"][0][j]),
                                  abs(max(p[j] for p in bounds)-rec["bounds_xyz"][1][j])])
        for anchor in rec["anchors"]:
            name=anchor["component_id"]
            if name in objs and name not in case:
                obj=objs[name]
                pos=obj.matrix_world @ obj.data.vertices[anchor["vertex_index"]].co
                old_delta.append((pos-Vector(anchor["world_xyz"])).length)
    if not old_delta or max(old_delta)>.01:
        raise ValueError("未修订建筑网格的世界坐标发生变化")

    controls=[*changes["retained_controls"],*changes["road_checks"],*changes["water_checks"]]
    surface=list(bpy.data.collections[SURFACE].children)
    components=[o for k in (PAVING,EAST,PILOT) for o in bpy.data.collections[k].objects]+override_meshes
    outlines={o.name:bounds_from_objects((o,)) for o in components}
    sample_count=defaultdict(list)
    step=cfg["tile_size_m"]
    key=lambda p:(floor(p["xyz"][0]/step),floor(p["xyz"][1]/step))
    last=None
    slots={}
    for check_pt in sorted(controls,key=key):
        cell=key(check_pt)
        if cell!=last:
            x0,y0=cell[0]*step,cell[1]*step
            bx=(x0-4.,y0-4.,x0+step+4.,y0+step+4.)
            possible=[o for group in surface if overlap(group.get("bounds_xy"),bx) for o in group.objects]
            possible.extend(o for o in components if overlap(outlines[o.name],bx))
            ray_tree=object_bvh(possible,bx)
            last=cell
        x,y,z=check_pt["xyz"]
        name=check_pt["kind"]
        if name=="drain_slot":
            top=np.array((x,y,z+.18))
            hit=ray_tree.ray_cast(Vector(top),DOWN,.32)[0]
        elif name in {"way/300917761","way/300957326","lake_pier_water"}:
            hit=ray_tree.ray_cast(Vector((x,y,z+.22)),DOWN,.50)[0]
        else:
            hit=ray_tree.ray_cast(Vector((x,y,z+.28)),DOWN,.63)[0]
        if hit is None:
            for dx,dy in ((.00018,0.),(-.00018,0.),(0.,.00018),(0.,-.00018)):
                hit=ray_tree.ray_cast(Vector((x+dx,y+dy,z+.24)),DOWN,.62)[0]
                if hit is not None:
                    break
        if hit is None:
            raise ValueError(f"{name} 无有效实际接点 {x:.4f} {y:.4f}")
        err=abs(hit.z-z)
        max_err=.038 if name=="south_road_profile" else .022 if name in {"road_support","stone_surface"} else .013
        if err>max_err:
            raise ValueError(f"{name} 网格高差 {err:.5f} m （{x:.4f},{y:.4f}）")
        sample_count[name].append(err)
        if name in {"drain_slot","drain_bar"}:
            slots.setdefault(check_pt["drain_id"],{})[name]=hit.z
    slot_depth=[pair["drain_bar"]-pair["drain_slot"] for pair in slots.values()]
    drain_case=read(root/"精修几何指标.json")["road"]["drains"]
    drainage=object_bvh([o for o in components if o.get("environment_role")=="polished_drain"],(-78,-582,-27,-461))
    chambers=[]
    for item in drain_case:
        direction=Vector(item["chamber_probe_ray"])
        p=Vector(item["chamber_probe_xyz"])
        hits=[drainage.ray_cast(p,direction*s,.185)[0] for s in (-1.,1.)]
        if any(face is None or abs((face-p).length-.124)>.018 for face in hits):
            raise ValueError(f"排水井侧壁未闭合 {item['drain_id']}")
        chambers.append(item["drain_id"])
    if len(chambers)!=len(slot_depth) or min(slot_depth)<.102:
        raise ValueError("排水槽孔净深不足")
    settings=read(root/R04_POINTS)
    plants=list(bpy.data.collections[R04_TREES].all_objects)
    by_id={p.get("feature_id"):p for p in plants}
    expected_variants=len({(p["near_visual_detail"],p["geometry_variant"]) for p in settings["points"]})
    if len(plants)!=settings["visible"] or len(by_id)!=len(plants) or len({p.data for p in plants})!=expected_variants:
        raise ValueError("树冠试配实例与共用网格数量不同")
    individual=[]
    for r in settings["points"]:
        obj=by_id[r["id"]]
        xyz=Vector(r["xy_z_m"])
        bounding=[obj.matrix_world @ Vector(p) for p in obj.bound_box]
        individual.append((obj.location-xyz).length)
        if not .005 <= xyz.z-min(q.z for q in bounding)<=.52:
            raise ValueError(f"树脚未合理贴地 {r['id']}")
    r03=bpy.data.collections[EAST]
    if len(r03.objects)!=398:
        raise ValueError("园东湖接入范围的 R03 网格身份不同")
    final={
        "passed":True,"blend_sha256":sha(path),"source_sha256":changes["source_sha256"],
        "reopened_relative_libraries":len(libraries),"detailed_building_parts":len(actual),
        "existing_massing_parts":len(volume),"unchanged_world_point_checks":len(old_delta),
        "max_unchanged_world_delta_m":max(old_delta),"audited_building_site_copies":visible,
        "r03_environment_objects":len(r03.objects),"tree_instances":len(plants),
        "tree_mesh_variants":expected_variants,"max_tree_root_record_difference_m":max(individual),
        "reopened_drain_mouths":len(slot_depth),"closed_drain_chambers":len(chambers),
        "minimum_clear_slot_depth_m":min(slot_depth),
        "checks":{k:{"count":len(rows),"max_abs_delta_m":max(rows)} for k,rows in sorted(sample_count.items())},
    }
    write(root/AUDIT,final)
    print(final,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify"))
    parser.add_argument("--root",type=Path,default=ROOT)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    (build if args.action=="build" else verify)(args.root.resolve())
