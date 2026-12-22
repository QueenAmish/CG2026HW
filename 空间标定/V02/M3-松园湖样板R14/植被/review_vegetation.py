"""Save, reopen and photograph the vegetation detail with a shared camera setup."""

from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
BASE=V02/"M3-松园湖短草R13"/"松园湖_短草与林下R13.blend"
LOCAL=HERE/"取证暂存"/"R14植被保存件复验.blend"
sys.path.insert(0,str(HERE))
import vegetation_r14 as planting
import hedge_369 as hedges
from site_support import component, world_vertices, triangles, is_hard

CAMERAS=(
 ("01_体育馆南阶低篱",(418.37,377.3,12.55),(418.2,398.7,13.55),22.0),
 ("02_南阶种植槽近看",(434.1,391.13,11.79),(431.63,395.64,11.59),31.0),
 ("03_善思堂阶前树脚",(224.32,338.08,11.61),(230.30,343.11,10.62),27.0),
)


def hash_file(path):
    with path.open("rb") as raw:
        return file_digest(raw,"sha256").hexdigest()


def protected(scene):
    result={}
    for obj in scene.objects:
        key=component(obj)
        if obj.type!="MESH" or not key:
            continue
        if is_hard(obj) or key.startswith(("R13/TURF/","R11/SITE/GROUND/","R10/LAKE/")) or key=="369-S-planting-beds":
            h=sha256(world_vertices(obj).tobytes())
            h.update(triangles(obj).tobytes())
            result[key]=h.hexdigest()
    return result


def node_fingerprint():
    state={}
    for group in bpy.data.node_groups:
        if not group.name.startswith("R13"):
            continue
        nodes=[(node.name,node.bl_idname,[(s.name,repr(s.default_value)) for s in node.inputs
               if hasattr(s,"default_value") and s.type not in {"COLLECTION","OBJECT","IMAGE","MATERIAL"}])
               for node in group.nodes]
        links=sorted((link.from_node.name,link.from_socket.identifier,link.to_node.name,link.to_socket.identifier)
                     for link in group.links)
        state[group.name]=[nodes,links]
    return sha256(repr(state).encode("utf8")).hexdigest()


def check_hedges(scene):
    by={component(o):o for o in scene.objects}
    soil=hedges.accepted_soil(by["369-S-planting-beds"])
    loaded=[]
    unique_mesh=set()
    for identity,obj in by.items():
        if not identity.startswith(hedges.PREFIX):
            continue
        values=obj.data.attributes["r14_contact_radius"].data
        positions=world_vertices(obj)
        heights=[]
        for (x,y,z),size in zip(positions,values,strict=True):
            floor=hedges.depth(soil,x,y)
            assert floor is not None and abs(z-floor)<.004, (identity,z,floor)
            assert hedges.check_radius(soil,x,y,size.value), (identity,x,y,size.value)
            heights.append(abs(z-floor))
        modifier=obj.modifiers[0].node_group
        source=next(n.inputs["Collection"].default_value for n in modifier.nodes if n.type=="COLLECTION_INFO")
        for item in source.objects:
            if item.data.name in unique_mesh:
                continue
            unique_mesh.add(item.data.name)
            uses=Counter(tuple(sorted(k)) for face in item.data.polygons for k in face.edge_keys)
            assert set(uses.values())=={2}, item.name
        loaded.append({"component_id":identity,"count":len(positions),"radial_tests":12*len(positions),
                       "max_burial_m":max(heights)})
    assert loaded
    return {"segments":loaded,"all_closed_varieties":len(unique_mesh),
            "tested_root_total":sum(p["count"] for p in loaded),
            "tested_leaf_envelopes":sum(p["radial_tests"] for p in loaded)}


def check_old_wood(scene,rows):
    site=planting.Site(scene)
    roads=planting.revised_road_exclusions(scene)
    roots={planting.name_id(o):o for o in scene.objects if o.type=="EMPTY" and o.parent is None}
    proof=[]
    for prior in rows:
        obj=roots[prior["id"]]
        invisible=prior["status"]=="inferred_undergrowth_hidden"
        if invisible:
            assert all(x.hide_render and x.hide_viewport for x in [obj,*obj.children_recursive])
            proof.append({"id":prior["id"],"hidden_group":True})
            continue
        assert not obj.hide_render and prior["status"]!="retained_for_field_clearance"
        shape=planting.wood_footprint(obj)
        co=np.asarray(obj.location)
        surface=site.ground_at(*co[:2])
        touched=planting.footprint_overlap(site,roads,shape,co)
        assert not touched, (obj.name,len(touched))
        embed=abs(float(co[2])-surface[0])
        assert embed<.03, (obj.name,embed)
        proof.append({"id":prior["id"],"tested_wood_vertices":len(shape),
                      "ground_z_error_m":embed,"original_contact_count":prior["prior_intersection_count"],
                      "clearance_hits":len(touched),"saved_location":co.tolist()})
    return proof


def render(scene,suffix):
    folder=HERE/"预览"
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=736
    scene.render.resolution_y=460
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    # Frame branches, stones and flower beds at the same cost in each proof.
    for o in scene.objects:
        if component(o).startswith("R13/TURF/"):
            o.hide_render=True
    for key,eye,aim,lens in CAMERAS:
        camera=bpy.data.cameras.new(key)
        camera.lens=lens
        obj=bpy.data.objects.new(key,camera)
        scene.collection.objects.link(obj)
        obj.location=eye
        obj.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
        scene.camera=obj
        scene.render.filepath=str(folder/(key+"_"+suffix+".png"))
        bpy.ops.render.render(write_still=True)


def main():
    if Path(bpy.data.filepath).resolve()!=BASE.resolve():
        bpy.ops.wm.open_mainfile(filepath=str(BASE))
    assert hash_file(BASE)==planting.R13_SHA
    scene=bpy.context.scene
    sys.path.insert(0,str(HERE.parent/"道路"))
    from road_r14 import apply as road
    stages=road(scene)
    initial=protected(scene)
    nodes=node_fingerprint()
    record=planting.apply(scene)
    assert planting.apply(scene)==record
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(LOCAL))
    scene=bpy.context.scene
    assert initial==protected(scene)
    assert node_fingerprint()==nodes
    report={"status":"passed","source_R13_sha256":planting.R13_SHA,"road_revision":stages["revision"],
            "module_hashes":{name:hash_file(HERE/name) for name in ("vegetation_r14.py","hedge_369.py")},
            "saved_asset_sha256":hash_file(LOCAL),"protected_mesh_count":len(initial),
            "preserved_R13_node_fingerprint":nodes,"vegetation_receipt":record,
            "hedge_readback":check_hedges(scene),
            "older_wood_readback":check_old_wood(scene,record["older_tree_adjustments"]),
            "review_cameras":[{"id":key,"eye":eye,"target":aim,"lens_mm":lens} for key,eye,aim,lens in CAMERAS],
            "comparison_visibility":"R13 short turf object display disabled in both render-only copies"}
    (HERE/"植被保存版复验.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:report[k] for k in ("status","protected_mesh_count","hedge_readback","older_wood_readback")},
                     ensure_ascii=False),flush=True)
    if "--render" in sys.argv:
        render(scene,"R14")
        bpy.ops.wm.open_mainfile(filepath=str(BASE))
        scene=bpy.context.scene
        road(scene)
        render(scene,"R13")


if __name__=="__main__":
    main()
