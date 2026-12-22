"""Read the actual site surfaces where 572 approaches neighboring saved models."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent


def load_ground(path,component):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    collection=bpy.data.collections["Campus_Model"]
    matches=[o for o in collection.all_objects if o.get("role")=="site"
             and (o.get("component_id")==component or o.get("component_id","").startswith(component+"/"))]
    if not matches:
        raise LookupError(f"{path.name}: missing terrain group {component}")
    vertices,faces=[],[]
    for obj in matches:
        n=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(n+i for i in face.vertices) for face in obj.data.polygons)
    tree=BVHTree.FromPolygons(vertices,faces)
    bounds=[[min(v[i] for v in vertices),max(v[i] for v in vertices)] for i in (0,1)]
    return tree,bounds


def sample(tree,x,y):
    hit=tree.ray_cast(Vector((x,y,42)),Vector((0,0,-1)),45)[0]
    return None if hit is None else hit.z


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("philosophy",type=Path)
    p.add_argument("library",type=Path)
    p.add_argument("--output",type=Path,default=ROOT/"邻栋场地保存网格回读.json")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    own,own_bounds=load_ground(ROOT/"model.blend","site-local-south-courtyard-and-road-shoulders")
    model=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
    scenario=[
        ("571",args.philosophy,"site-ground"),
        ("576",args.library,"site/world_display_surface"),
    ]
    frame=model["transform"]
    results=[]
    for number,path,ground in scenario:
        neighbor,bounds=load_ground(path.resolve(),ground)
        rows=[]
        for i in range(61):
            y=-8.80+.533*i
            for x in (43.80,44.45,45.05,45.62,46.18,46.73,47.19,47.411):
                e,n=[frame["translation"][k]+x*frame["u"][k]+y*frame["v"][k] for k in (0,1)]
                a,b=sample(own,e,n),sample(neighbor,e,n)
                if a is not None and b is not None:
                    rows.append({"xy_m":[e,n],"572_z_m":a,"neighbor_z_m":b,"difference_m":a-b})
        results.append({"building":number,"neighbor_component":ground,"neighbor_world_xy_bounds_m":bounds,
                        "common_probes":len(rows),
                        "max_abs_overlap_difference_m":max((abs(r["difference_m"]) for r in rows),default=None),
                        "common_boundary_probes":rows})
    result={"measurement":"Saved project display terrain, EPSG:32649 local","572_world_xy_bounds_m":own_bounds,
            "probes_per_pair":61*8,"pairs":results,
            "integration":"Overlapping display triangles can be trimmed to a common edge. Use the 572 south courtyard patch for the entry."}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    for row in results:
        print(row["building"],row["common_probes"],row["max_abs_overlap_difference_m"])


if __name__=="__main__":
    main()
