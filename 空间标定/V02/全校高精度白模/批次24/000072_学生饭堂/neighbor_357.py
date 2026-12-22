"""Read adjacent site triangles and 357 interface points from accepted Blender files."""
import argparse
import gzip
import hashlib
import json
import site
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.append(site.getusersitepackages())
from shapely import make_valid
from shapely.geometry import Polygon, box, mapping
from shapely.ops import unary_union


def surfaces(objects):
    vertices, faces = [], []
    for obj in objects:
        start=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([start+i for i in poly.vertices] for poly in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def ground_on(tree, xy):
    p=tree.ray_cast(Vector((*xy,45.0)),Vector((0,0,-1)),80.0)[0]
    return round(float(p.z),6) if p is not None else None


def project_ground(items, context):
    triangles=[]
    finite=[]
    for item in items:
        item.data.calc_loop_triangles()
        vertices=[tuple(item.matrix_world @ v.co) for v in item.data.vertices]
        for loop in item.data.loop_triangles:
            points=[vertices[j] for j in loop.vertices]
            polygon=Polygon([p[:2] for p in points])
            if polygon.area > 1.0e-7 and polygon.intersects(context):
                triangles.append(polygon)
                finite.append([[round(i,7) for i in point] for point in points])
    outline=make_valid(unary_union(triangles).intersection(context))
    return outline, finite


def read_neighbor(source, component_stems, xy_list):
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    bpy.context.view_layer.update()
    collection=bpy.data.collections.get("Campus_Model")
    if collection is None:
        raise RuntimeError(f"Campus_Model not found in {source}")
    terrain=[o for o in collection.all_objects if o.type=="MESH" and o.get("role")=="site"
             and any(word in o.get("component_id","") for word in component_stems)]
    if not terrain:
        raise RuntimeError(f"no adjacent grade objects in {source.name}")
    outline, triangles=project_ground(terrain,box(437.5,284,533,355))
    site_tree=surfaces(terrain)
    with source.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    return {"model_sha256":sha, "part_id":terrain[0]["part_id"], "world_site_components":[o["component_id"] for o in terrain],
            "site_outline_clipped_xy":mapping(outline),"saved_site_triangles_xyz":triangles,"samples":[{"xy":xy,"z":ground_on(site_tree,xy)} for xy in xy_list]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model353",type=Path)
    p.add_argument("model359",type=Path)
    p.add_argument("out",type=Path)
    opts=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    controls=[(498.4698,292.1389),(497.48,293.04),(498.0,293.83),(498.82,292.72),
              (499.58,293.33),(500.36,293.89),(478.8,303.45),(458.48,333.30),(457.1,337.8)]
    q353=read_neighbor(opts.model353,["local_terrain","footway_direction"],controls)
    q359=read_neighbor(opts.model359,["site-local-adjustment"],controls)
    result={"basis":"saved terrain triangle footprints and downward support rays","353":q353,"359":q359}
    payload=json.dumps(result,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    opts.out.write_bytes(gzip.compress(payload,mtime=0))
    print(json.dumps({k:d["samples"] for k,d in result.items() if isinstance(d,dict)},ensure_ascii=False))


if __name__=="__main__":
    main()


