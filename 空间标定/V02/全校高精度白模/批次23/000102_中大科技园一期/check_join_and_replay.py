"""Read the two frozen clips and saved A/B collections to check the common west gate.

Use --replay to compare two independently generated A meshes after opening each file.
"""
from argparse import ArgumentParser
from pathlib import Path
import gzip
import hashlib
import json
import struct
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(model):
    bpy.ops.wm.open_mainfile(filepath=str(model/"model.blend"),load_ui=False)
    objs=sorted((o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"),
                key=lambda o:o["component_id"])
    h=hashlib.sha256()
    for o in objs:
        h.update(o["component_id"].encode())
        for row in o.matrix_world:
            h.update(struct.pack("<4f",*row))
        for v in o.data.vertices:
            h.update(struct.pack("<3f",*v.co))
        for f in o.data.polygons:
            h.update(struct.pack("<II",f.material_index,len(f.vertices)))
            h.update(struct.pack("<"+"I"*len(f.vertices),*f.vertices))
    return {"geometry_sha256":h.hexdigest(),"components":len(objs),"blend_sha256":sha(model/"model.blend")}


def coll_append(folder,name):
    with bpy.data.libraries.load(str(folder/"model.blend"),link=False) as (src,dest):
        dest.collections=["Campus_Model"]
    coll=dest.collections[0]
    bpy.context.scene.collection.children.link(coll)
    coll.name=name
    return coll


def surface(collection,source,frozen_key):
    mesh=[o for o in collection.all_objects if o.type=="MESH" and
          o.get("walk_role") in ("both","support") and o.get("role")=="site"]
    vertices,faces,ids=[],[],[]
    for o in mesh:
        k=len(vertices)
        vertices.extend(o.matrix_world@p.co for p in o.data.vertices)
        faces.extend(tuple(k+i for i in f.vertices) for f in o.data.polygons)
        ids.extend([o["component_id"]]*len(o.data.polygons))
    if frozen_key:
        clip=json.loads(gzip.decompress((source/"terrain_input.json.gz").read_bytes()).decode("utf-8"))
        pos=len(vertices)
        vertices.extend(Vector(c) for c in clip["vertices"])
        faces.extend(tuple(pos+i for i in t) for t in clip["faces"])
        ids.extend([frozen_key]*len(clip["faces"]))
    return BVHTree.FromPolygons(vertices,faces),ids


def conext_tree(source):
    d=json.loads(gzip.decompress((source/"terrain_input.json.gz").read_bytes()).decode("utf-8"))
    return BVHTree.FromPolygons([Vector(p) for p in d["vertices"]],d["faces"],all_triangles=True)


def approach(root,other):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a=coll_append(root,"一期白模")
    b=coll_append(other,"二期白模")
    bpy.context.view_layer.update()
    a_site=surface(a,root,None)
    b_site=surface(b,other,None)
    a_base=conext_tree(root)
    b_base=conext_tree(other)

    design=read(root/"预审骨架.json")
    ox,oy=design["transform"]["v01_origin_of_local_grid"]
    ux,uy=design["transform"]["east_along_long_axis"]
    vx,vy=design["transform"]["north_inward_axis"]

    def read_surface(tree,face_map,p):
        hit,_,index,_=tree.ray_cast(p,Vector((0,0,-1)),5.)
        return ((hit.z,face_map[index] if face_map else None) if hit else (None,None))

    stats=[]
    pairs=[]
    transitions=[]
    for v in (2.75,9.95,13.06,17.35,20.90):
        samples=[]
        previous=None
        for step in range(81):
            u=-23.3+step*.205
            o=Vector((ox+u*ux+v*vx,oy+u*uy+v*vy,17.))
            aa,ac=read_surface(*a_site,o)
            bb,bc=read_surface(*b_site,o)
            za,_=read_surface(a_base,None,o)
            zb,_=read_surface(b_base,None,o)
            if aa is not None and bb is not None:
                pairs.append(abs(aa-bb))
            if za is not None and zb is not None:
                stats.append(abs(za-zb))
            responsible=("A" if aa is not None else "B" if bb is not None else "V01")
            used=aa if aa is not None else bb if bb is not None else za if za is not None else zb
            if previous and previous[0]!=responsible and previous[1] is not None and used is not None:
                transitions.append({"station":[round(u,3),v],"before":previous[0],"after":responsible,
                                    "step_height_m":round(abs(previous[1]-used),5)})
            previous=responsible,used
            samples.append({"u_m":round(u,3),"v_m":v,"world_xy_m":[round(o.x,5),round(o.y,5)],
                            "building_A_surface_m":round(aa,5) if aa is not None else None,
                            "building_B_surface_m":round(bb,5) if bb is not None else None,
                            "frozen_A_m":round(za,5) if za is not None else None,
                            "frozen_B_m":round(zb,5) if zb is not None else None,
                            "visible_support":responsible if used is not None else "outside_coverage",
                            "component":[ac,bc] if aa is not None or bb is not None else None})
        yield v,samples
    yield "summary",{"blends":{"A":sha(root/"model.blend"),"B":sha(other/"model.blend")},
                    "dual_clip_terrain_samples":len(stats),
                    "max_difference_m_frozen_overlap":round(max(stats),6) if stats else None,
                    "dual_model_patch_samples":len(pairs),
                    "maximum_difference_m_if_patches_overlap":round(max(pairs),6) if pairs else None,
                    "support_transitions":transitions}

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parent)
    args=p.add_mutually_exclusive_group(required=True)
    args.add_argument("--replay",type=Path)
    args.add_argument("--neighbor",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.replay:
        first=fingerprint(a.root)
        second=fingerprint(a.replay)
        result={"pass":first["geometry_sha256"]==second["geometry_sha256"],
                "original":first,"independent_rebuild":second,
                "matches_model_manifest":read(a.root/"model.json")==read(a.replay/"model.json")}
        dest=a.root/"独立复建回读.json"
        print(json.dumps(result,ensure_ascii=False))
    else:
        rows=dict(approach(a.root,a.neighbor))
        result={"scope":"A-B西门过道和显示地形；地面高程来自已重开的两个建筑网格及各自冻结裁切",
                "summary":rows.pop("summary"),"profiles":rows}
        dest=a.root/"西门两栋接边.json"
        print(json.dumps(result["summary"],ensure_ascii=False))
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

