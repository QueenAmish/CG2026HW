"""Compare the saved 425 and 427 ground meshes along their V01 courtyard boundary."""
from __future__ import annotations

import argparse
from bisect import bisect_left
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
SEAM_V=-17.7
XY_TOLERANCE=.003
Z_TOLERANCE=.03
EDGE_SEARCH=.00045


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def append_library(folder):
    manifest=json.loads((folder/"model.json").read_text(encoding="utf8"))
    with bpy.data.libraries.load(str(folder/"model.blend"),link=False) as (library,copy):
        if manifest["collection"] not in library.collections:
            raise ValueError(f"Missing saved building collection in {folder}")
        copy.collections=[manifest["collection"]]
    building=copy.collections[0]
    bpy.context.scene.collection.children.link(building)
    building.name=manifest["part_id"]
    bpy.context.view_layer.update()
    control_errors=[]
    objects={o["component_id"]:o for o in building.all_objects if o.type=="MESH"}
    for row in manifest["control_points"]:
        obj=objects[row["component_id"]]
        coord=obj.matrix_world@obj.data.vertices[row["vertex_index"]].co
        control_errors.append((coord-Vector(row["expected_xyz"])).length)
    matches=[o for o in objects.values() if o.get("role")=="site" and
             "V01/校园显示地形" in json.loads(o.get("source_ids_json","[]"))]
    if len(matches)!=1:
        raise ValueError(f"Expected one frozen-derived display terrain for {building.name}, got {[x.name for x in matches]}")
    return matches[0],max(control_errors),manifest["part_id"]


def surface(obj):
    world=[obj.matrix_world@vertex.co for vertex in obj.data.vertices]
    faces=[]
    for face in obj.data.polygons:
        poly=tuple(face.vertices)
        a,b,c=(world[i] for i in poly[:3])
        normal=(b-a).cross(c-a)
        if normal.length>.0000001 and abs(normal.z)/normal.length>.55 and max(world[i].z for i in poly)>11.85:
            faces.append(poly)
    return world,faces,BVHTree.FromPolygons(world,faces)


def boundary_edges(world,faces,to_uv):
    counts={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            edge=tuple(sorted((a,b)))
            counts[edge]=counts.get(edge,0)+1
    edges=[]
    for (a,b),count in counts.items():
        if count!=1:
            continue
        row_a,row_b=(to_uv(world[index]) for index in (a,b))
        if max(abs(row_a[1]-SEAM_V),abs(row_b[1]-SEAM_V))>EDGE_SEARCH:
            continue
        p,q=sorted((row_a,row_b))
        if q[0]-p[0]>.000001:
            edges.append((p,q))
    return sorted(edges)


def sample_edge(edges,positions,u):
    pivot=bisect_left(positions,u)
    for i in range(max(0,pivot-4),min(pivot+3,len(edges))):
        a,b=edges[i]
        if a[0]-.00002<=u<=b[0]+.00002:
            t=(u-a[0])/(b[0]-a[0])
            return a[1]+t*(b[1]-a[1]),a[2]+t*(b[2]-a[2])
    raise ValueError(f"Exposed seam edge missing at u427={u:.5f}")


def surface_hash(world,faces):
    corners={i for face in faces for i in face}
    rows = [tuple(tuple(round(float(coord),6) for coord in world[i]) for i in face) for face in faces]
    data=json.dumps(sorted(rows),separators=(",",":"),allow_nan=False)
    return {"visible_face_count":len(faces),"vertices_on_visible_faces":len(corners),
            "world_surface_sha256":sha256(data.encode("utf8")).hexdigest()}


def verify(south_folder,north_folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    south,err_s,part_s=append_library(south_folder)
    north,err_n,part_n=append_library(north_folder)
    assert part_s.endswith("000173") and part_n.endswith("000141")
    design=json.loads((north_folder/"开工图坐标.json").read_text(encoding="utf8"))
    axes=design["axes"]
    ox,oy=axes["anchor_xy_m"]
    ux,uy=axes["u_unit"]
    vx,vy=axes["v_unit"]
    def to_uv(co):
        dx,dy=co[0]-ox,co[1]-oy
        return dx*ux+dy*uy,dx*vx+dy*vy,float(co[2])
    def to_xy(u,v):
        return ox+ux*u+vx*v,oy+uy*u+vy*v
    def ray(tree,u,v):
        x,y=to_xy(u,v)
        hit=tree.ray_cast(Vector((x,y,20.)),Vector((0.,0.,-1.)),9.0)[0]
        return None if hit is None else float(hit.z)

    sw,sf,st=surface(south)
    nw,nf,nt=surface(north)
    sedges,nedges=boundary_edges(sw,sf,to_uv),boundary_edges(nw,nf,to_uv)
    if not sedges or not nedges:
        raise ValueError("No saved terrain edges along the agreed courtyard line")
    sedge_u=[p[0] for p,_ in sedges]
    nedge_u=[p[0] for p,_ in nedges]
    u0=max(sedges[0][0][0],nedges[0][0][0])
    u1=min(max(q[0] for p,q in sedges),max(q[0] for p,q in nedges))
    source=json.loads(gzip.decompress((north_folder/"terrain_input.json.gz").read_bytes()))
    frozen=BVHTree.FromPolygons([Vector(p) for p in source["vertices"]],source["faces"])
    anchors=[-15.,-7.,0.,5.8,10.8,15.5,18.5,22.9,25.5,30.,36.,42.,47.,52.,58.]
    anchors=[u for u in anchors if u0+.03<u<u1-.03]
    samples={round(u,4) for u in anchors}
    samples.update(round(u0+(u1-u0)*i/120,4) for i in range(1,120))
    # The linear height difference can reach an extremum at a vertex of either clipped edge.
    samples.update(round(p[0],5) for edge in [*sedges,*nedges] for p in edge if u0+.001<p[0]<u1-.001)
    tests=[]
    for u in sorted(samples):
        sn,sz=sample_edge(sedges,sedge_u,u)
        nn,nz=sample_edge(nedges,nedge_u,u)
        nominal=ray(frozen,u,SEAM_V)
        a=ray(st,u,SEAM_V-.025)
        b=ray(nt,u,SEAM_V+.025)
        if nominal is None or a is None or b is None:
            raise ValueError(f"Missing saved surface/ray immediately adjacent to shared line at {u:.5f}")
        tests.append({"u_427_m":u,"v_427_m":SEAM_V,"xy_m":[round(t,6) for t in to_xy(u,SEAM_V)],
                      "south_edge_z_m":round(sz,7),"north_edge_z_m":round(nz,7),"frozen_z_m":round(nominal,7),
                      "edge_vertical_difference_m":round(abs(sz-nz),8),
                      "edge_plan_offset_signed_m":round(nn-sn,8),
                      "south_0.025m_inside_z_m":round(a,7),"north_0.025m_inside_z_m":round(b,7)})
    max_plan=max(abs(x["edge_plan_offset_signed_m"]) for x in tests)
    max_gap=max(x["edge_vertical_difference_m"] for x in tests)
    max_s=max(abs(x["south_edge_z_m"]-x["frozen_z_m"]) for x in tests)
    max_n=max(abs(x["north_edge_z_m"]-x["frozen_z_m"]) for x in tests)
    passed=max_plan<=XY_TOLERANCE and max(max_gap,max_s,max_n)<=Z_TOLERANCE and max(err_s,err_n)<=.01
    return {"passed":passed,
            "reading":"Reopened saved meshes. Boundary vertices and support rays use V01 world coordinates.",
            "seam":{"v_427_m":SEAM_V,"shared_u_range_m":[round(u0,5),round(u1,5)],
                    "seam_world_endpoints_m":[[round(c,5) for c in to_xy(u,SEAM_V)] for u in (u0,u1)],
                    "sample_count":len(tests),"south_boundary_edge_count":len(sedges),"north_boundary_edge_count":len(nedges),
                    "max_plan_offset_m":max_plan,"max_vertical_difference_m":max_gap,
                    "max_south_frozen_difference_m":round(max_s,8),"max_north_frozen_difference_m":round(max_n,8),
                    "control_error_m_425":err_s,"control_error_m_427":err_n,
                    "plan_tolerance_m":XY_TOLERANCE,"vertical_tolerance_m":Z_TOLERANCE},
            "425_saved_model_sha256":digest(south_folder/"model.blend"),
            "427_saved_model_sha256":digest(north_folder/"model.blend"),
            "425_display_site":surface_hash(sw,sf),"427_display_site":surface_hash(nw,nf),
            "comparison_uses_saved_425_source":"425 model.blend as identified by SHA-256",
            "representative_samples":[x for x in tests if x["u_427_m"] in anchors],"all_samples":tests}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("south",type=Path)
    parser.add_argument("--north",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path,default=ROOT/"425与427庭院接边回读.json")
    cfg=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    result=verify(cfg.south.resolve(),cfg.north.resolve())
    write_json(cfg.output,result)
    print(json.dumps({key:result[key] for key in ("passed","seam","425_saved_model_sha256","427_saved_model_sha256")},ensure_ascii=False))
    if not result["passed"]:
        raise RuntimeError("Joint terrain failed the alignment check")


if __name__=="__main__":
    main()
