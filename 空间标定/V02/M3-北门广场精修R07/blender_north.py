"""Assemble the North Gate context and reopen the saved R07 scene for clearance checks."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


ROOT=Path(__file__).resolve().parent
BLEND="中山大学南校园_全校园环境R07.blend"
AUDIT="全校园R07保存版复核.json"
PRIOR_AUDIT="R07承接R06回读.json"
ARCH_COLLECTION="R07 · 北门牌坊石构"
sys.path[:0]=[str(ROOT),str(ROOT/"共用")]
import blender_entry as r06
from blender_campus_environment import (DOWN,EAST,PAVING,PILOT,SURFACE,attach,bounds_from_objects,mesh,object_bvh,
                                        overlap,read,sha,write)
from stone_arch import Arch,KEY


def cameras(scene,root):
    slots=attach(scene.collection,"R07 · 北门验收机位")
    for item in read(root/"北门机位.json"):
        label,loc,aim,ortho,lens=item["camera"]
        name="R07 · "+label
        cam=bpy.data.cameras.new(name)
        cam.clip_start,cam.clip_end,cam.lens=.05,4500.,lens
        if ortho:
            cam.type="ORTHO"
            cam.ortho_scale=ortho
        slot=bpy.data.objects.new(name,cam)
        slots.objects.link(slot)
        slot.location=loc
        slot.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat("-Z","Y").to_euler()


def build(root,source):
    change=read(root/"北门场地装配.json.gz")
    if sha(source)!=change["source_sha256"]:
        raise ValueError("北门场地方案偏离 R06 冻结场景")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.name="中山大学广州校区南校园 · 全校园环境 R07"
    scene["stage"]="M3 R07 北门广场、石牌坊与北湖步行接点"
    scene["north_gate_source_scene_sha256"]=change["source_sha256"]
    for lib in bpy.data.libraries:
        path=Path(bpy.path.abspath(lib.filepath)).name
        if not (root/"建筑库"/path).is_file():
            raise FileNotFoundError(path)
        lib.filepath="//建筑库/"+path
    r06.r05.prior.rebuild_tiles(scene,root,change,read(root/"精修参数.json"))
    layer=bpy.data.collections[PAVING]
    for item in change["objects"]:
        obj=mesh(layer,item["name"],item["vertices"],item["faces"],item["materials"])
        obj["feature_id"]=item["id"]
        obj["environment_role"]=item["role"]
        obj["display_state"]="OSM_outline_with_inferred_site_details"
        obj["source_ids_json"]=json.dumps(item["source_ids"],ensure_ascii=False)
        obj["geometry_revision"]="M3-R07"
    details=attach(scene.collection,ARCH_COLLECTION)
    details["feature_id"]=KEY
    details["survey_state"]="photo_constrained_display_geometry"
    keys=Arch(details,read(root/"北门参数.json")).build()
    cameras(scene,root)
    bpy.context.view_layer.update()
    index=read(root/"R06场景装配索引.json")
    model=index["render_spatial_index"]
    model["terrain_tiles"]={c.name:list(c["bounds_xy"]) for c in bpy.data.collections[SURFACE].children}
    model["environment_objects"]={o.name:bounds_from_objects([o])
                                for name in (PAVING,EAST,PILOT,ARCH_COLLECTION) for o in bpy.data.collections[name].objects}
    index["north_gate_components"]=keys
    write(root/"R07场景装配索引.json",index)
    scene.render.filepath="//"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True,relative_remap=False)
    print("R07 SAVED",sha(root/BLEND),"arch components",len(keys),flush=True)


def cast_height(tree,xyz):
    x,y,z=xyz
    for dx,dy in ((0.,0.),(.00013,0.),(-.00013,0.),(0.,.00013),(0.,-.00013)):
        hit=tree.ray_cast(Vector((x+dx,y+dy,z+.28)),DOWN,.62)[0]
        if hit is not None:
            return float(hit.z)
    return None


def verify(root):
    r06.BLEND,r06.AUDIT=BLEND,PRIOR_AUDIT
    r06.verification(root)
    previous=read(root/PRIOR_AUDIT)
    scene=bpy.context.scene
    change=read(root/"北门场地装配.json.gz")
    if scene.get("north_gate_source_scene_sha256")!=change["source_sha256"]:
        raise ValueError("R07 来自不同的原场景")
    info=read(root/"北门广场地形与铺装.json")
    cfg=read(root/"北门参数.json")
    box_xy=(130.,626.,229.,736.)
    all_ground=bpy.data.collections[SURFACE]
    sites=[o for c in all_ground.children if overlap(c["bounds_xy"],box_xy) for o in c.objects]
    slabs=[o for o in bpy.data.collections[PAVING].objects if overlap(bounds_from_objects([o]),box_xy)]
    surface=object_bvh(sites+slabs,box_xy)
    terrain=object_bvh(sites,box_xy)
    geometry=bpy.data.collections[ARCH_COLLECTION]
    elements={o["component_id"]:o for o in geometry.objects}
    if len(elements)!=len(geometry.objects):
        raise ValueError("牌坊构件身份重复")
    tree=object_bvh(geometry.objects,box_xy)
    arch=Arch(geometry,cfg)
    across=Vector((*arch.basis[:,0],0.))
    north=Vector((*arch.basis[:,1],0.))
    verts=[o.matrix_world@v.co for o in geometry.objects for v in o.data.vertices]
    coordinates=np.asarray(verts)-np.asarray([*arch.origin,arch.base])
    width=float(np.ptp(coordinates @ np.asarray(across)))
    height=float(max(p.z for p in verts)-arch.base)
    if (abs(width-cfg["photo_envelope_m"][0])>.037
            or abs(height-cfg["photo_envelope_m"][1])>.005):
        raise ValueError(f"牌坊展示包络偏离照片约束宽高 {width:.4f} {height:.4f}")

    steps=[]
    for p in info["walk_checks"]:
        actual=cast_height(surface,p["xyz"])
        if actual is None or abs(actual-p["xyz"][2])>.032:
            raise ValueError(f"北湖与北门广场接点无连续铺装 {p} {actual}")
        steps.append({**p,"saved_z_m":actual})
    delta=np.diff([p["saved_z_m"] for p in steps])
    maximum=float(np.max(abs(delta)))
    if maximum>.045:
        raise ValueError(f"北门步行接道存在高差突变 {maximum:.5f} m")
    finishes=[]
    for record in change["paving_checks"]:
        xyz=record["xyz"]
        value=cast_height(surface,xyz)
        if value is None or abs(value-xyz[2])>.027:
            raise ValueError(f"广场面层失去支承 {xyz} {value}")
        finishes.append(abs(value-xyz[2]))
    footing=[]
    cols=cfg["column_axes_m"]
    for i,u in enumerate(cols):
        for v,side in zip(cfg["front_and_rear_column_centers_m"],("校内一面","珠江一面"),strict=True):
            o=elements[f"{KEY}/{side}/P{i+1:02}/shaft"]
            low=float(min((o.matrix_world @ p.co).z for p in o.data.vertices))
            center=arch.world((u,v,.0))
            grade=cast_height(terrain,center)
            if grade is None or not .02 < grade-low < .172:
                raise ValueError(f"柱础有离地或过度埋入 {side} {i+1} {grade} {low}")
            footing.append({"component_id":o["component_id"],"ground_display_z_m":grade,"socket_depth_m":grade-low})
    clear=[]
    for i,(a,b) in enumerate(zip(cols[:-1],cols[1:],strict=True)):
        u=(a+b)/2
        p=Vector(arch.world((u,-4.5,1.63)))
        if tree.ray_cast(p,north,9.0)[0] is not None:
            raise ValueError(f"牌坊通行实洞被封住 {i+1}")
        cross_width, heights=[],[]
        for v in cfg["front_and_rear_column_centers_m"]:
            p=Vector(arch.world((u,v,2.00)))
            reach=[tree.ray_cast(p,sgn*across,8.)[2] for sgn in (-1.,1.)]
            top=tree.ray_cast(p,Vector((0.,0.,1.)),9.)[0]
            if any(xx is None for xx in reach) or top is None:
                raise ValueError(f"无法定位石柱或横梁净空 {i+1}")
            cross_width.append(float(sum(reach)))
            heights.append(top.z-arch.base)
        if min(cross_width)<2.5 or min(heights)<4.91:
            raise ValueError(f"照片所见开间缺少实洞 {i+1}")
        clear.append({"bay":i+1,"min_clear_width_m":min(cross_width),"min_clear_height_m":min(heights)})
    plaques={}
    for label,sign in (("校内一面",-1.),("珠江一面",1.)):
        ob=elements[f"{KEY}/{label}/inscription"]
        if ob["reading_order"]!=cfg["front_inscription_reading_order" if sign>0 else "rear_inscription_reading_order"]:
            raise ValueError("牌坊两面题额口径不同")
        triangles=object_bvh([ob],box_xy)
        distances=[]
        for u in np.linspace(-2.18,2.18,114):
            for h in np.linspace(7.03,7.63,24):
                origin=Vector(arch.world((u,sign*2.27,h)))
                _,_,_,distance=triangles.ray_cast(origin,-sign*north,.32)
                if distance is not None:
                    distances.append(distance)
        if not distances or max(distances)-min(distances)<.012:
            raise ValueError(f"{label} 题额缺少实际凹刻")
        plaques[label]={"reading_order":ob["reading_order"],"mesh_faces":len(ob.data.polygons),
                        "saved_recess_depth_m":max(distances)-min(distances)}
    write(root/AUDIT,{
        "passed":True,"blend_sha256":sha(root/BLEND),"source_sha256":change["source_sha256"],
        "reopened_libraries":previous["reopened_libraries"],"retained_entry_checks":
            sum(len(r["toe_points"]) for r in previous["entrances"].values()),
        "retained_R05_checks":previous["retained_R05_route_probes"],"massing_parts":previous["massing_parts"],
        "arch_feature_id":KEY,"reopened_components":len(elements),"display_width_m":width,
        "display_height_m":height,"actual_footing_contacts":footing,"bay_clearance":clear,"plaques":plaques,
        "paving_probes":len(finishes),"max_paving_probe_error_m":max(finishes,default=0.),
        "walk_controls":steps,"max_adjacent_walk_sample_step_m":maximum,
    })
    print("R07 VERIFIED",len(clear),"bays",len(footing),"posts",len(steps),"walk controls",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify"))
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--source",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        if args.source is None:
            parser.error("build requires --source")
        build(args.root.resolve(),args.source.resolve())
    else:
        verify(args.root.resolve())
