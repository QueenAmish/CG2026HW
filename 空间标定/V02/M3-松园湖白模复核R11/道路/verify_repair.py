"""Apply the R11 road repairs on a copy and independently reopen the repaired meshes."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_repair import apply, _coords, _faces, _get
from scene_readback import HERE, MASTER, SHA, WORK, digest, open_copy, vertices


def ground(scene):
    return next(obj for obj in scene.objects if obj.get("component_id")=="R10/SITE/GROUND")


def terrain(obj):
    mesh=obj.data
    xyz=_coords(mesh)
    triangles=_faces(mesh)
    source=_get(mesh.attributes["source_surface_code"].data,"value",len(triangles),np.int32)
    materials=_get(mesh.polygons,"material_index",len(triangles),np.int32)
    return xyz,triangles,source,materials


def raw_parts(scene):
    ids={"south-steps","south-entrance-platform","R10.GARDEN.shore.north.west_access_treads",
         "R10.GARDEN.shore.north.foundation","R10.GARDEN.shore.north.retaining_tread",
         "R10.GARDEN.pavilion.terrace.body","R10/LAKE/VOLUME","R10/LAKE/BED"}
    protected={}
    for obj in scene.objects:
        cid=obj.get("component_id","")
        feature=obj.get("feature_id","")
        if cid not in ids and not feature.startswith("CAMPUS/PAVE/way/301016548/"):
            continue
        if cid in {"south-steps","south-entrance-platform"} and not obj.get("part_id","").endswith("000278"):
            continue
        result=sha256(np.asarray(vertices(obj),dtype="<f4").tobytes()); obj.data.calc_loop_triangles()
        result.update(_get(obj.data.loop_triangles,"vertices",3*len(obj.data.loop_triangles),np.int32).tobytes())
        protected[feature or cid]=result.hexdigest()
    return protected


def ray(obj, xy):
    for dx,dy in ((0.,0.),(.00018,0.),(-.00018,0.),(0.,.00018),(0.,-.00018)):
        x,y=map(float,xy)
        h,_,f,_=obj.ray_cast((x+dx,y+dy,66.),(0.,0.,-1.),85.)
        if h is not None:
            return float(h.z),int(f)
    return None,-1


def triangles_tree(data):
    return BVHTree.FromPolygons(data[0].tolist(),data[1].tolist(),all_triangles=True)


def check_existing_blades(scene,tree,mark):
    checked=0
    clash=[]
    for obj in scene.objects:
        cid=obj.get("component_id","")
        if not cid.startswith("R10.COVER."):
            continue
        data=obj.data
        points=_coords(data)
        keep=_get(data.attributes["gc_keep"].data,"value",len(points),bool)
        for position in points[keep]:
            _,index=ray(tree,position[:2])
            if index>=0 and mark[index]:
                clash.append((cid,position.tolist()))
            checked+=1
    if clash:
        raise ValueError(f"R11 新铺面仍被草簇盖住 {clash[:3]}")
    return checked


def saved_checks(source, protected):
    scene=bpy.context.scene
    obj=ground(scene)
    current=terrain(obj)
    xyz,faces,codes,mats=current
    if not np.array_equal(source[0],xyz[:len(source[0])]):
        raise ValueError("R11 保存版原地面顶点改变。")
    receipt=json.loads(scene["r11_road_receipt"])
    if protected!=raw_parts(scene):
        raise ValueError("入口、原铺石、亭岸或水体的保存网格发生变化。")
    labels=_get(obj.data.attributes["r11_road_patch_index"].data,"value",len(faces),np.int32)
    report=[]
    t0,t1=map(triangles_tree,(source,current))
    for i,patch in enumerate(receipt["patches"],1):
        selected=np.flatnonzero(labels==i)
        if len(selected)<3:
            raise ValueError(f"R11 路面区域缺少三个保存三角面 {patch['id']}")
        valid=faces[selected]
        triangles=xyz[valid]
        a,b=triangles[:,1,:2]-triangles[:,0,:2],triangles[:,2,:2]-triangles[:,0,:2]
        area=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
        usable=triangles[area>.0006]
        errors=[]
        probes=[]
        for p in usable.mean(axis=1):
            z0,_=ray(t0,p[:2]); z1,idx=ray(t1,p[:2])
            if z0 is None or z1 is None or (codes[idx]!=patch["code"] and abs(p[2]-z1)>.004):
                raise ValueError(f"R11 路面嵌合支承或面层误差 {patch['id']} {p}")
            errors.append(max(abs(z0-z1),abs(p[2]-z1)))
            if len(probes)<7:
                probes.append([*map(float,p[:2]),z1])
        maximum=float(max(errors))
        if maximum>.01:
            raise ValueError(f"R11 路面保存高程回读超差 {patch['id']} {maximum:.5f}m")
        report.append({"id":patch["id"],"triangles":len(selected),"rays":len(usable),"max_z_error_m":maximum,
                       "area_m2":float(area.sum()),"representative_xyz_m":probes})

    # Check whether the saved 359 lower step is still encountered at the same above-ground reveal.
    steps=next(o for o in scene.objects if o.get("component_id")=="south-steps" and o.get("part_id","").endswith("000278"))
    steps.data.calc_loop_triangles()
    step_tri=_get(steps.data.loop_triangles,"vertices",3*len(steps.data.loop_triangles),np.int32).reshape(-1,3)
    step_xyz=vertices(steps)[step_tri]
    a,b=step_xyz[:,1]-step_xyz[:,0],step_xyz[:,2]-step_xyz[:,0]
    upper=step_xyz[np.cross(a,b)[:,2]>.00012]
    tested=0
    altitude_delta=0.
    for p in upper.mean(axis=1):
        old_z,_=ray(t0,p[:2]); new_z,_=ray(t1,p[:2])
        if old_z is not None and new_z is not None:
            altitude_delta=max(altitude_delta,abs(old_z-new_z))
            tested+=1
    if altitude_delta>.001:
        raise ValueError("松涛园南弧踏面下方地表高程改变。")
    clear=check_existing_blades(scene,t1,labels)
    np.savez_compressed(WORK/"R11保存地表.npz",vertices=xyz,faces=faces,codes=codes,materials=mats)
    return {"patch_readbacks":report,"existing_protected_features":sorted(protected),
            "south_arc_treads":tested,"south_arc_max_ground_z_fluctuation_m":altitude_delta,
            "remaining_visible_grass_roots_readback":clear}


def main():
    scene=open_copy()
    previous=terrain(ground(scene))
    keep=raw_parts(scene)
    receipt=apply(scene)
    if json.loads(json.dumps(receipt))!=apply(scene):
        raise ValueError("道路重复加载未返回原回执。")
    print("R11 ROADS",receipt["mesh"],receipt["covered_grass_roots"],flush=True)
    target=WORK/"R11道路独立复件.blend"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    reopened=saved_checks(previous,keep)
    if digest(MASTER)!=SHA:
        raise ValueError("R11 道路复核期间 R10 母件指纹改变。")
    output={"source_scene_sha256":SHA,"tested_variant_sha256":digest(target),"receipt":receipt,"saved":reopened}
    (HERE/"道路保存网格复验.json").write_text(json.dumps(output,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("R11 ROADS SAVED",reopened["south_arc_treads"],[(r["id"],r["rays"],r["max_z_error_m"]) for r in reopened["patch_readbacks"]],flush=True)


if __name__=="__main__":
    main()
