"""Assemble, save and reopen the R11 solid paving and render three low review views."""

import argparse
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_paving import DEFAULT, HERE, OLD, ROOT, WORK, digest, native, xyz, triangles, ground_parts
from paving_finish import Support, apply, find_covered_grass


SAVED=WORK/"铺石独立复件.blend"
RECEIPT=HERE/"铺石保存复验.json"
CAMERAS=[("43_松园路西续铺低视角",(196.4,320.50),(210.5,317.83),.89,.24,34.),
         ("44_松园路东接缝低视角",(325.14,299.0),(337.07,298.78),.89,.20,31.),
         ("45_湖东林径低视角",(315.56,352.38),(310.10,364.48),.87,.12,26.)]


def fingerprints(scene):
    rows={}
    geometry=[o for o in scene.objects if o.type=="MESH" and o.get("feature_id","") in OLD]
    geometry.extend(ground_parts(scene))
    for ob in geometry:
        f,_,material=triangles(ob)
        h=sha256(np.asarray(xyz(ob),dtype="<f4").tobytes())
        h.update(np.asarray(f,dtype="<i4").tobytes())
        h.update(np.asarray(material,dtype="<i4").tobytes())
        rows[ob.get("feature_id",ob.get("component_id",ob.name))]=h.hexdigest()
    return rows


def stage(scene,skip):
    steps=[]
    for directory,module in (("树草","planting"),("道路复核","street_detail")):
        path=ROOT/directory/(module+".py")
        if module in skip or not path.exists():
            continue
        sys.path.insert(0,str(path.parent))
        data=importlib.import_module(module).apply(scene)
        print("PAVING STAGE",module,flush=True)
        steps.append({"module":module,"receipt_keys":list(data)})
    return steps


def terrain_ray(tree,xy):
    for dx,dy in ((0.,0.),(.0001,0.),(-.0001,0.),(0.,.0001),(0.,-.0001)):
        hit,_,_,_=tree.ray_cast((float(xy[0]+dx),float(xy[1]+dy),66.),(0.,0.,-1.),80.)
        if hit is not None:
            return float(hit.z)
    return None


def mesh_edges(data):
    vertices=native(data.loops,"vertex_index",len(data.loops),np.int32)
    edges=native(data.loops,"edge_index",len(data.loops),np.int32)
    begins=native(data.polygons,"loop_start",len(data.polygons),np.int32)
    totals=native(data.polygons,"loop_total",len(data.polygons),np.int32)
    used=np.bincount(edges,minlength=len(data.edges))
    if np.any(used!=2):
        raise ValueError("铺石保存网格中有未封合的体块。")
    return vertices,begins,totals


def grass_readback(scene):
    objects=[o for o in scene.objects if o.get("component_id","").startswith("R11/PAVING/")]
    return [r[-1] for r in find_covered_grass(scene,objects)]


def verify(scene,blueprint,protected):
    if fingerprints(scene)!=protected:
        raise ValueError("R11 铺石改变了原路面 002–004 或承托地表。")
    support=Support(scene)
    rows=[]
    for row in blueprint["sections"]:
        obj=scene.objects[row["object"]]
        world=xyz(obj)
        f,p,_=triangles(obj)
        tree=BVHTree.FromPolygons(world.tolist(),f.tolist(),all_triangles=True)
        ids,starts,counts=mesh_edges(obj.data)
        group=native(obj.data.attributes["r11_stone_unit"].data,"value",len(obj.data.polygons),np.int32)
        stored=np.unique(group)
        if stored.size!=row["closed_units"] or not obj.data.uv_layers.get("R10 场地米制"):
            raise ValueError(f"实体铺装单位、米制 UV 不一致 {row['id']}")
        proven=set()
        sampling=[]
        largest_error=0.
        deepest=0.
        min_reveal=10.
        max_reveal=0.
        for ctrl in row["control_points"]:
            x,y,z=ctrl["xyz_surface_m"]
            z_top=terrain_ray(tree,(x,y))
            carrier=support.tap(np.array([x,y]))[0]
            if z_top is None or carrier is None or abs(z_top-z)>.005:
                raise ValueError(f"铺石实体位置保存回读不同 {row['id']} {x} {y}")
            largest_error=max(largest_error,abs(z_top-z))
            depth=z_top-carrier
            min_reveal=min(min_reveal,depth)
            max_reveal=max(max_reveal,depth)
            if not .0001<depth<.03:
                raise ValueError(f"铺石净露量异常 {row['id']} {depth:.6f}m")
            polygons=np.flatnonzero(group==ctrl["unit"])
            points=np.concatenate([ids[starts[p]:starts[p]+counts[p]] for p in polygons])
            bottom=float(world[points,2].min())
            if bottom>carrier-.024:
                raise ValueError(f"实体块底无连续承托 {row['id']} {ctrl['unit']}")
            deepest=max(deepest,carrier-bottom)
            proven.add(ctrl["unit"])
            sampling.append({"unit":ctrl["unit"],"center_x_y_m":[x,y],"saved_z_m":z_top,"carrier_z_m":carrier,
                             "bottom_lower_bound_m":bottom,"edge":ctrl["edge"]})

        # Verify actual top triangles of each individual block, with bevel slopes omitted.
        cells=world[f]
        direction=np.cross(cells[:,1]-cells[:,0],cells[:,2]-cells[:,0]); horizontal=np.linalg.norm(direction,axis=1)
        up=(direction[:,2]>0.)&(direction[:,2]>=horizontal*.91)&(horizontal>.0012)
        first=np.unique(group[p[up]],return_index=True)[1]
        probe=world[f[up][first]].mean(axis=1)
        exposed=[]
        for xy in probe:
            carrier=support.tap(xy[:2])[0]
            if carrier is not None:
                exposed.append(float(xy[2]-carrier))
        if not exposed or min(exposed)<-.006 or max(exposed)>.03:
            raise ValueError(f"实体铺石与路基大面积失配 {row['id']} {min(exposed,default=-1):.5f}/{max(exposed,default=-1):.5f}")
        rows.append({"id":row["id"],"closed_stone_units":len(stored),"verified_units":len(proven),
                     "additional_top_probes":len(exposed),"top_for_all_units_range_m":[min(exposed),max(exposed)],
                     "max_position_error_m":largest_error,"controlled_top_reveal_m":[min_reveal,max_reveal],
                     "max_bottom_embed_bound_m":deepest,"controls":sampling})
    return rows


def render_local(scene):
    support=Support(scene)
    collection=bpy.data.collections.new("R11 · 实体铺石验收机位")
    scene.collection.children.link(collection)
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="8"
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.color_type="MATERIAL"
    shade.show_shadows=False
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.curvature_valley_factor=1.15
    shade.curvature_ridge_factor=1.0
    shade.cavity_ridge_factor=.95
    shade.cavity_valley_factor=.92
    shade.show_object_outline=False
    shade.background_type="WORLD"
    scene.world.color=(.63,.68,.71)
    diffuse={"松园 · 松园路花岗岩":(.70,.68,.65),"松园 · 浅色花岗岩":(.76,.74,.70),
             "松园 · 深色石缝":(.53,.53,.51),"松园 · 岸边水洗石":(.66,.64,.60),
             "松园 · 回转道灰石":(.63,.64,.63),"松园 · 园路小料石":(.68,.66,.62)}
    for material in bpy.data.materials:
        key=material.name.lower()
        if material.name in diffuse:
            rgb=diffuse[material.name]
        elif any(word in key for word in ("leaf","leaves","草","冠","foliage","earth")):
            rgb=(.48,.54,.43)
        elif any(word in key for word in ("glass","玻璃","skylight")):
            rgb=(.57,.65,.66)
        else:
            rgb=(.72,.72,.69)
        material.diffuse_color=(*rgb,1.)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=0.
    scene.render.resolution_x=896
    scene.render.resolution_y=560
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.image_settings.file_format="PNG"
    folder=HERE/"近景"
    folder.mkdir(exist_ok=True)
    output=[]
    for key,eye,target,raise_eye,raise_target,lens in CAMERAS:
        eye_z, target_z=(support.tap(np.array(pair,dtype=float))[0] for pair in (eye,target))
        if eye_z is None or target_z is None:
            raise ValueError(f"铺石复验机位脱离地表 {key}")
        p=(*eye,eye_z+raise_eye)
        aim=(*target,target_z+raise_target)
        cam=bpy.data.cameras.new(key)
        cam.lens=lens
        cam.sensor_width=36.
        cam.clip_start=.024
        ob=bpy.data.objects.new(key,cam)
        collection.objects.link(ob)
        ob.location=p
        ob.rotation_euler=(Vector(aim)-Vector(p)).to_track_quat("-Z","Y").to_euler()
        scene.camera=ob
        target=folder/(key+".png")
        scene.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        output.append({"key":key,"eye":list(p),"aim":list(aim),"lens":lens,
                       "image":target.relative_to(HERE).as_posix(),"sha256":digest(target)})
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=DEFAULT)
    parser.add_argument("--skip",nargs="*",default=[])
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--render-existing",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.render_existing:
        record=json.loads(RECEIPT.read_text(encoding="utf-8"))
        if digest(SAVED)!=record["saved_sha256"]:
            raise ValueError("铺石出图文件的指纹和复验不一致。")
        bpy.ops.wm.open_mainfile(filepath=str(SAVED),load_ui=False,use_scripts=False)
        record["views"]=render_local(bpy.context.scene)
        RECEIPT.write_text(json.dumps(record,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
        return
    source=args.input.resolve()
    baseline=digest(source)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    staged=stage(scene,args.skip)
    protected=fingerprints(scene)
    packed=apply(scene)
    print("PAVING TEST",[(r["id"],r["closed_units"],r["skipped"],r["max_top_reveal_m"]) for r in packed["sections"]],flush=True)
    if json.loads(json.dumps(packed))!=apply(scene):
        raise ValueError("重入对象被重复建立。")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(SAVED),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    checked=verify(scene,packed,protected)
    grass=grass_readback(scene)
    if grass:
        raise ValueError(f"保存路面仍有原草叶穿入 {[(r['id'],r['removed_count']) for r in grass]}")
    shots=render_local(scene) if args.render else []
    if digest(source)!=baseline:
        raise ValueError("铺石复验期间原始保存件发生变化。")
    record={"source_path":source.name,"source_sha256":baseline,"stack_after_stored_road_plaza_basement":staged,
            "saved_sha256":digest(SAVED),"preserved_fingerprints":protected,"paving_receipt":packed,
            "reopened":checked,"grass_on_paving":grass,"views":shots}
    RECEIPT.write_text(json.dumps(record,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("PAVING SAVED",sum(r["closed_stone_units"] for r in checked),len(shots),flush=True)


if __name__=="__main__":
    main()
