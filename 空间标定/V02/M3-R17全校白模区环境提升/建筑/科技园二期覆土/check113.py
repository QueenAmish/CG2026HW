"""Exercise a single actual public carrier and check its resulting world-coordinate hits."""

from collections import Counter
import gzip
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import ground113 as ground

LAND=ROOT/"实景精修/装配/南校园地表与景观.blend"
LIB=ROOT/"实景精修/装配/实网格/000113.blend"
INDEX=ROOT/"实景精修/装配/构件定位/000113.json.gz"
SOURCE=ROOT.parent/"全校高精度白模/批次23/000113_中大科技园二期"
UP=Vector((0.,0.,1.))
cfg=json.loads((SOURCE/"骨架尺度与坐标.json").read_text(encoding="utf-8"))
origin=np.array(cfg["world_origin_sw"],dtype=float)
basis=np.array((cfg["east_u_dir"],cfg["north_v_dir"]),dtype=float)


def uv(x,y):
    return (np.array((x,y))-origin)@basis.T


def xy(u,v):
    return origin+np.array((u,v))@basis


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    original=ground.read()
    terrain_road="E-03 N-02 · 地面道路与广场"
    names=[original["mesh_name"],terrain_road]
    with bpy.data.libraries.load(str(LAND),link=False) as (available,selected):
        assert set(names)<=set(available.objects)
        selected.objects=list(names)
    objects=selected.objects
    for obj in objects:scene.collection.objects.link(obj)
    with bpy.data.libraries.load(str(LIB),link=False) as (available,used):
        names=["R17_Out_000113","R17_In_000113"]
        assert set(names)<=set(available.collections)
        used.collections=list(names)
    for c in used.collections:scene.collection.children.link(c)
    bpy.context.view_layer.update()
    return scene,objects


def ground_tree(obj):
    m=obj.matrix_world
    mesh=obj.data
    mesh.calc_loop_triangles()
    faces=[tuple(f.vertices) for f in mesh.loop_triangles if (m.to_3x3()@f.normal).z>.00001]
    return BVHTree.FromPolygons([m@v.co for v in mesh.vertices],faces,all_triangles=True)


def signed_supports(scene):
    with gzip.open(INDEX,"rt",encoding="utf-8") as f:
        idx=json.load(f)
    parts={}
    for sub in idx["parts"].values():
        for values in sub:
            r=dict(zip(idx["columns"],values,strict=True));k=r["component_id"]
            if k.startswith(("STAIR-E-B", "STAIR-W-B")) or k in {"SITE-INFERRED-GARAGE-RAMPS","SITE-ENTRANCES-RAMPS-AND-STAIRS",
                                                                  "L01-STRUCTURAL-SLAB","B1-STRUCTURAL-SLAB","B2-STRUCTURAL-SLAB"}:
                obj=scene.objects.get(r["mesh"])
                if not obj:
                    raise ValueError(f"Missing saved geometry for {k}")
                start=r["vertex_start"]; first=r["face_start"]
                faces=[tuple(j-start for j in p.vertices) for p in obj.data.polygons[first:first+r["face_count"]]
                       if (obj.matrix_world.to_3x3()@p.normal).z>.00001]
                verts=[obj.matrix_world@v.co for v in obj.data.vertices[start:start+r["vertex_count"]]]
                parts[k]=BVHTree.FromPolygons(verts,faces)
    return parts


def column(trees,from_z,to_z,world_xy):
    hits=[]
    for name,tree in trees.items():
        here=Vector((*world_xy,from_z))
        while here.z>to_z:
            hit,n,face,dist=tree.ray_cast(here,-UP,here.z-to_z)
            if hit is None:
                break
            hits.append((hit.z,name))
            here=hit-UP*.001
    return sorted(hits,reverse=True)


def terrain_probes(public,signed):
    subjects={}
    z_expected={}
    for u,v0,v1,name in ((6.53,-16.23,.12,"B1 public vehicle ramp"),):
        subjects[name]=[xy(a,v) for v in np.linspace(v0,v1,85) for a in (u-1.57,u,u+1.57)]
    subjects["B2 internal ramp"]=[xy(u,v) for u in np.linspace(18.54,39.06,86) for v in (17.50,19.25,20.98)]
    model=json.loads((SOURCE/"model.json").read_text(encoding="utf-8"))
    for r in model["paths"]:
        key=r["id"]
        if key.startswith(("STAIR-E-B","STAIR-W-B","L01-CAMPUS-","L01-SOUTH-","L01-SIDE-","L01-NORTH-")):
            subjects[key]=[p[:2] for p in r["points"]]
            z_expected[key]=[p[2] for p in r["points"]]
    result={}
    for name,points in subjects.items():
        samples=[]
        vehicle="ramp" in name
        for j,p in enumerate(points):
            if vehicle:
                foot=column({"saved ramp surface":signed["SITE-INFERRED-GARAGE-RAMPS"]},15.45,7.12,p)
                assert foot,(name,p)
                h=foot[0][0]
            else:
                expected=z_expected[name][j]
                parts={k:v for k,v in signed.items() if k==name or k=="SITE-ENTRANCES-RAMPS-AND-STAIRS" or "STRUCTURAL-SLAB" in k}
                foot=column(parts,expected+.21,expected-.21,p)
                h=min((q[0] for q in foot),key=lambda z:abs(z-expected)) if foot else expected
            above=column(public,16.,h+.033,p)
            in_walk=[(z,key) for z,key in above if vehicle and name.startswith("B1 public") or z<h+(2.44 if vehicle else 2.06)]
            samples.append({"world_xy":np.round(p,6).tolist(),"uv":np.round(uv(*p),6).tolist(),"foot_z":round(h,6),
                            "actual_signed_support":bool(foot),"public_mesh_over_walk":in_walk[:2]})
        errors=[q for q in samples if q["public_mesh_over_walk"]]
        result[name]={"samples":len(samples),"actual_support_sample_count":sum(s["actual_signed_support"] for s in samples),
                      "retained_public_intersections":len(errors),"examples":errors[:5]}
    return result


def main():
    scene,items=load()
    tile,road=items
    source_signature=ground.digest(tile.data)
    road_signature=ground.digest(road.data)
    descriptor=ground.read()
    plan_path=ground.PLAN
    assert ground.sha(plan_path)==descriptor["patch_sha256"]
    supported=signed_supports(scene)
    untouched={"active public soil carrier":ground_tree(tile),"independent hard surface":ground_tree(road)}
    before=terrain_probes(untouched,supported)
    audited=ground.apply(scene,tile=tile)
    if not audited["passed"]:
        raise ValueError(audited)
    assert ground.apply(scene,tile=tile)==audited
    after=terrain_probes({"active public soil carrier":ground_tree(tile),"independent hard surface":ground_tree(road)},supported)
    restore=ground.undo(scene,tile=tile)
    assert restore["passed"] and ground.digest(tile.data)==source_signature
    assert ground.digest(road.data)==road_signature
    result={"passed":not any(row["retained_public_intersections"] for row in after.values()),
            "original_public_source_sha256":ground.sha(LAND),"original_building_source_sha256":ground.sha(LIB),
            "entry_sha256":ground.sha(HERE/"ground113.py"),"mesh_readback":audited,"world_probes_before":before,
            "world_probes_after":after,"undo_restored":restore,
            "source_regions":list(descriptor["scopes"][i]["scope"] for i in range(len(descriptor["scopes"]))) }
    (HERE/"同瓦片实体回读及撤销.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("705 local tile",audited,flush=True)
    for k,after_state in after.items(): print(k,before[k]["retained_public_intersections"],after_state["retained_public_intersections"],after_state["actual_support_sample_count"],after_state["samples"],flush=True)


if __name__=="__main__":
    main()
