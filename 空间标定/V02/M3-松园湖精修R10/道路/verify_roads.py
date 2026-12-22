"""Apply the road module to a duplicate, reopen the result, and check camera 17."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_roads import HERE, WORK, open_copy
from road_refit import DRAIN_CONTACTS, GROUND_ID, PROTECTED, STONE_IDS, Surface, in_bounds, refit
from road_refit import summarize_network, topography, world_coordinates


def sha(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def ground(scene):
    return next(o for o in scene.objects if o.get("component_id")==GROUND_ID)


def prepare_site(scene):
    sys.path.insert(0,str(HERE.parent/"园林/场地修正"))
    from site_refit import refit as protect_contacts

    return protect_contacts(ground(scene),scene)


def camera(scene, output, width, samples):
    scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith("17_"))
    scene.frame_set(1)
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*.625)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath=str(output)
    scene.cycles.samples=samples
    scene.cycles.adaptive_threshold=.055
    scene.cycles.adaptive_min_samples=min(6,samples)
    scene.render.use_persistent_data=True
    bpy.ops.render.render(write_still=True)
    return {"sha256":sha(output),"file":output.relative_to(HERE).as_posix(),"lens_mm":scene.camera.data.lens,
            "frame":scene.frame_current,"width":width,"height":scene.render.resolution_y,
            "samples":samples,"threads":scene.render.threads,
            "world_matrix":[list(row) for row in scene.camera.matrix_world]}


def asset_id(obj):
    return obj.get("feature_id",obj.get("component_id",""))


def asset_geometry(obj):
    xyz,_=world_coordinates(obj)
    obj.data.calc_loop_triangles()
    faces=np.empty(len(obj.data.loop_triangles)*3,dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices",faces)
    materials=np.empty(len(obj.data.polygons),dtype=np.int32)
    obj.data.polygons.foreach_get("material_index",materials)
    return xyz,faces.reshape(-1,3),materials


def baseline_assets(scene):
    protected={"R10/LAKE/VOLUME","R10/LAKE/BED","R10.GARDEN.pavilion.terrace.body",
               "R10.GARDEN.shore.north.foundation","R10.GARDEN.shore.south.foundation"}
    return {key:asset_geometry(obj) for obj in scene.objects if obj.type=="MESH"
            and ((key:=asset_id(obj)) in STONE_IDS or key in DRAIN_CONTACTS or key in protected
                 or key.startswith(("R10.GARDEN.road.","R10.GARDEN.plants.")))}


def check_assets(scene, source_assets, planned, old_terrain, new_terrain):
    stored={key:obj for obj in scene.objects if obj.type=="MESH" and (key:=asset_id(obj)) in source_assets}
    rows=[]
    changes={row["id"]:row for row in planned["paving_and_garden"]}
    for key,(previous,tri,material) in source_assets.items():
        xyz,faces,actual_material=asset_geometry(stored[key])
        if (not np.array_equal(previous[:,:2],xyz[:,:2]) or not np.array_equal(tri,faces) or
            not np.array_equal(material,actual_material)):
            raise ValueError(f"R10 道路关联构件保存版发生 XY、网格或面材索引变化 {key}")
        delta=xyz[:,2]-previous[:,2]
        info=changes.get(key)
        if not info or not info["movements"]:
            if np.any(delta):
                raise ValueError(f"预定保护的保存版构件移动 {key}")
            continue
        if info["kind"]=="individual_existing_blade_root":
            points=xyz.reshape(-1,20,3)[:,1,:2]
            actual=delta.reshape(-1,20)[:,1]
        elif key in DRAIN_CONTACTS:
            points=np.asarray([DRAIN_CONTACTS[key]])
            actual=delta[:1]
            if np.ptp(delta)>.00001:
                raise ValueError(f"刚性检修盖发生形变 {key}")
        else:
            points,actual=xyz[:,:2],delta
        moved=np.flatnonzero(abs(actual)>.00005)
        selected=moved[np.linspace(0,len(moved)-1,min(len(moved),233),dtype=int)]
        targets=new_terrain.heights(points[selected])-old_terrain.heights(points[selected])
        error=float(np.max(abs(actual[selected]-targets)))
        if error>.01:
            raise ValueError(f"关联面层或小件仍离开新承托面 {key}: {error:.5f} m")
        row={"id":key,"saved_support_probes":len(selected),"max_delta_error_m":error}
        if key in STONE_IDS:
            a,b=xyz[faces[:,1]]-xyz[faces[:,0]],xyz[faces[:,2]]-xyz[faces[:,0]]
            upper=(a[:,0]*b[:,1]-a[:,1]*b[:,0])>.0008
            top=xyz[faces[upper & np.any(abs(delta[faces])>.00005,axis=1)]].mean(axis=1)
            gap=top[:,2]-new_terrain.heights(top[:,:2])
            if max(abs(gap))>.035:
                raise ValueError(f"原铺石顶部脱离承托 {key}")
            row.update({"saved_top_face_probes":len(top),"max_support_reveal_m":float(max(abs(gap)))})
        rows.append(row)

    roots={obj.get("component_id",obj.name):obj for obj in scene.objects if obj.type=="EMPTY" and obj.parent is None}
    rooted=[]
    for item in planned["moved_tree_roots"]:
        pos=np.array(roots[item["id"]].matrix_world.translation)
        xy=np.array([item["xy_m"]])
        if not np.array_equal(pos[:2],xy[0]):
            raise ValueError(f"道路随地树锚点水平位移 {item['id']}")
        alt0=old_terrain.heights(xy)[0]
        alt1=new_terrain.heights(xy)[0]
        relative_difference=abs((pos[2]-alt1)-(item["before_z_m"]-alt0))
        if relative_difference>.01:
            raise ValueError(f"道路随地树锚点承托偏差 {item['id']}")
        rooted.append({"id":item["id"],"saved_root_z_m":float(pos[2]),"support_delta_error_m":float(relative_difference)})
    return {"saved_mesh_controls":rows,"tree_roots":rooted,"protected_components":sorted(set(stored)-set(changes))}


def saved_check(path, old, planned, assets):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    current=topography(ground(scene))
    if not np.array_equal(old[0][:,:2],current[0][:,:2]):
        raise ValueError("道路保存版 XY 与输入不同。")
    if not all(np.array_equal(a,b) for a,b in zip(old[1:],current[1:],strict=True)):
        raise ValueError("道路保存版面网格与来源材质索引不一致。")
    inside=in_bounds(old[0][:,:2],PROTECTED.values())
    if not np.array_equal(old[0][inside],current[0][inside]):
        raise ValueError("受保护地形保存版发生变化。")
    terrain=Surface(current[0],current[1])
    source_world=json.loads(scene["road_refit_summary"])
    if source_world["revision"]!=planned["revision"]:
        raise ValueError("道路保存版修订信息丢失。")
    maximum=0.
    probes=0
    from road_refit import CORRIDORS, Line

    for spec,record in zip(CORRIDORS,planned["estimated_outline_walks"],strict=True):
        profile=np.asarray(record["profiles_after"])
        stations=profile[:,0]
        center,normal=Line(spec.points).section(stations)
        offsets=spec.width*np.array([-.5,-.38,0.,.38,.5])
        xy=center[:,None]+normal[:,None]*offsets[None,:,None]
        observed=terrain.heights(xy.reshape(-1,2))
        expected=profile[:,3:].ravel()
        error=float(np.max(abs(observed-expected)))
        if error>.01:
            raise ValueError(f"道路保存版射线超差 {spec.id}: {error:.5f} m")
        maximum=max(maximum,error)
        probes+=len(observed)
    return {"scene_sha256":sha(path),"rays":probes,"max_z_error_m":maximum,
            "protected_vertices":int(inside.sum()),"protected_z_max_change_m":0.0,
            "asset_supports":check_assets(scene,assets,planned,Surface(old[0],old[1]),terrain)},scene


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-site-first",action="store_true")
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--verify-existing",action="store_true")
    parser.add_argument("--width",type=int,default=688)
    parser.add_argument("--samples",type=int,default=9)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    scene,base_sha=open_copy()
    protected=prepare_site(scene) if args.with_site_first else None
    old=topography(ground(scene))
    assets=baseline_assets(scene)
    temp=WORK/"道路独立重开.blend"
    output=HERE/"道路保存复核.json"
    if args.verify_existing:
        report=json.loads(output.read_text(encoding="utf-8"))
        if (report["source_scene_sha256"]!=base_sha or report["saved_readback"]["scene_sha256"]!=sha(temp) or
            report["site_refit_first"]!=(protected["revision"] if protected else None)):
            raise ValueError("道路保存版与原回执关联不一致。")
        report["saved_readback"],_=saved_check(temp,old,report["road_revision"],assets)
        output.write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        print("ROAD SAVED SUPPORTS",len(report["saved_readback"]["asset_supports"]["saved_mesh_controls"]),flush=True)
        return
    dst=HERE/"17号机位"
    shots=[]
    if args.render:
        dst.mkdir(exist_ok=True)
        shots.append(camera(scene,dst/"17_松园路_前.png",args.width,args.samples))
    summary=refit(scene)
    print("ROAD GRADE",summarize_network(summary["estimated_outline_walks"]),flush=True)
    print("ROAD SUPPORT",[(x["id"],x["movements"]) for x in summary["paving_and_garden"]],flush=True)
    stable=refit(scene)
    if stable!=json.loads(json.dumps(summary)):
        raise ValueError("道路二次接入改变了修订结果。")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(temp),compress=True,relative_remap=False)
    readback,scene=saved_check(temp,old,summary,assets)
    if args.render:
        shots.append(camera(scene,dst/"17_松园路_后.png",args.width,args.samples))
        if any(shots[0][k]!=shots[1][k] for k in ("world_matrix","width","height","samples","threads","frame")):
            raise ValueError("17 号前后机位、出图参数不一致。")
    master=HERE.parent/"取证暂存/复拟/复拟整合.blend"
    if sha(master)!=base_sha:
        raise ValueError("R10 复拟母件在复核期间发生变化。")
    report={"source_scene_sha256":base_sha,"site_refit_first":protected["revision"] if protected else None,
            "road_revision":summary,"saved_readback":readback,"same_camera_comparison":shots}
    output.write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("ROAD SAVED CHECK",readback["rays"],readback["max_z_error_m"],flush=True)


if __name__=="__main__":
    main()
