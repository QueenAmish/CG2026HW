"""Compare the 425/427 courtyard seam using saved geometries and the frozen triangle grid."""
from pathlib import Path
import gzip
import hashlib
import json
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from plan_173 import boundary_y,world


def read_ground(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    objects=bpy.data.collections["Campus_Model"].all_objects
    positions=[]
    facets=[]
    for obj in objects:
        if obj.type!="MESH" or obj.get("role")!="site":
            continue
        mesh=obj.data
        count=len(positions)
        positions.extend(obj.matrix_world@v.co for v in mesh.vertices)
        mesh.calc_loop_triangles()
        facets.extend(tuple(i+count for i in face.vertices) for face in mesh.loop_triangles)
    assert facets,path
    return BVHTree.FromPolygons(positions,facets,all_triangles=True)


def find_z(tree,xyz):
    p=tree.ray_cast(Vector(xyz),Vector((0,0,-1)),88)[0]
    return None if p is None else p.z


def main(a,b,result):
    south,north=read_ground(a),read_ground(b)
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as src:
        ground=json.load(src)
    reference=BVHTree.FromPolygons([Vector(v) for v in ground["vertices"]],ground["faces"],all_triangles=True)
    valid=[]
    missing=[]
    for i in range(47):
        x=3.+i*.94
        line=boundary_y(x)
        north_xy=world(x,line+.020,75)
        south_xy=world(x,line-.020,75)
        hs,hn=find_z(south,south_xy),find_z(north,north_xy)
        if hs is None or hn is None: missing.append(x); continue
        sn,nn=find_z(north,south_xy),find_z(south,north_xy)
        pitch=abs(find_z(reference,south_xy)-find_z(reference,north_xy))
        valid.append({"x_local":x,"south":hs,"north":hn,"line_gap_m":abs(hs-hn),
                      "reference_difference_m":pitch,"two_surfaces_on_either_side":sn is not None or nn is not None})
    stats={"south_sha256":hashlib.sha256(a.read_bytes()).hexdigest(),"north_sha256":hashlib.sha256(b.read_bytes()).hexdigest(),
           "sample_count":len(valid),"maximum_grade_step_m":max(v["line_gap_m"] for v in valid),
           "number_with_other_side_patch":sum(row["two_surfaces_on_either_side"] for row in valid),
           "missing_positions_x_m":missing,"contacts":valid}
    result.write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print({k:v for k,v in stats.items() if k!="contacts"})


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[sys.argv.index("--")+1:]))
