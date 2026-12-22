"""Read 501 roof, opening and ground geometry from the finished Blender file."""

import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from geometry_501 import CENTRE, D, L, X0, X1, Y0, Y1, Z, Terrain, local, world
from dormers_196 import DORMER_X


def bvh(objects):
    vertices, faces = [], []
    for obj in objects:
        start=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(start+index for index in face.vertices) for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def topology(obj):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    counts={
        "vertices":len(bm.verts),"faces":len(bm.faces),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "bad_face_normals":sum(edge.is_manifold and not edge.is_contiguous for edge in bm.edges),
        "degenerate_faces":sum(face.calc_area()<1e-9 for face in bm.faces)
    }
    bm.free()
    return counts


def main():
    bundle=HERE/"model.blend"
    model=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(bundle),load_ui=False)
    bpy.context.view_layer.update()
    idx={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects
         if o.type=="MESH"}
    walls=bvh([o for o in idx.values() if o["role"]=="wall"])
    openings={}
    for row in model["openings_readback"]:
        a,b=Vector(row["outside"]),Vector(row["inside"])
        result=walls.ray_cast(a,(b-a).normalized(),(b-a).length)
        openings[row["id"]]=result[0] is None

    dormers=[o for name,o in idx.items() if name.startswith("north-dormer-") and name.endswith("-roof")]
    primary=bvh([idx["hip-roof-closed"]])
    roof=bvh([idx["hip-roof-closed"], *dormers])
    deck_cuts={}
    for label,center,_half,_state in DORMER_X:
        a=world((center,8.69,35))
        hit=primary.ray_cast(a,(0,0,-1),13)[0]
        cover=roof.ray_cast(a,(0,0,-1),13)[0]
        deck_cuts[label]={"primary_roof_is_open":hit is None,
                          "dormer_weather_cover_z":None if cover is None else cover.z}
    roof_samples=[]
    for fx in (.015,.14,.31,.5,.69,.86,.985):
        for fy in (.035,.24,.50,.76,.965):
            p=world((fx*L,fy*D,35))
            roof_top=roof.ray_cast(p,(0,0,-1),13)[0]
            roof_samples.append(None if roof_top is None else round(roof_top.z,5))

    terrain=Terrain()
    pipe=bvh([idx["north-light-downpipe"]])
    pipe_x=CENTRE+2.103
    anchor_x=pipe_x-.172
    pipe_base=terrain.z(pipe_x,Y1+.242)
    pipe_anchors=[]
    for z in (pipe_base+.77,17.94,19.07,20.55,22.65,24.28,25.51):
        at=world((anchor_x,Y1-.058,z))
        normal=Vector(world((anchor_x,Y1+.095,z)))-Vector(at)
        fastener=pipe.ray_cast(at,normal.normalized(),normal.length)[0]
        embed=None if fastener is None else round(Y1-local(fastener)[1],6)
        pipe_anchors.append({"local_z":z,"embed_depth_m":embed})
    pipe_anchors_ok=all(a["embed_depth_m"] is not None and a["embed_depth_m"]>.008 for a in pipe_anchors)
    footings=bvh([o for o in idx.values() if o["role"]=="foundation"])
    foundation_samples={}
    for key, check_set in {
        "N":[(x,Y1+.07) for x in range(1,39) if abs(x-CENTRE)>1.5],
        "S":[(x,Y0-.07) for x in range(1,39)],
        "E":[(X1+.07,y) for y in range(1,11)],
        "W":[(X0-.07,y) for y in range(1,11)]}.items():
        points=[]
        for x,y in check_set:
            reference=terrain.z(x,y)
            hit=footings.ray_cast(world((x,y,reference-.42)),(0,0,1),.45)[0]
            points.append({"xyz":world((x,y,reference)),
                           "embed_depth_m":None if hit is None else round(reference-hit.z,6)})
        foundation_samples[key]=points

    approach=bvh([idx["north-entry-monolith-steps"],idx["north-entry-landing"]])
    stair_bearing=[]
    for y in (11.35,11.66,11.99,12.33,12.61,12.92,13.23,13.56,13.85):
        for x in (CENTRE-1.12,CENTRE,CENTRE+1.12):
            reference=terrain.z(x,y)
            hit=approach.ray_cast(world((x,y,reference-.42)),(0,0,1),.45)[0]
            stair_bearing.append({"xyz":world((x,y,reference)),
                                  "embed_depth_m":None if hit is None else round(reference-hit.z,6)})

    watertight_keys=["hip-roof-closed","north-entry-monolith-steps","north-entry-landing",
                     "slab-L1","slab-L2","slab-L3"]
    watertight_keys.extend(key for key in idx if key.startswith(("stair-","landing-","rail-")))
    watertight_keys.extend(o["component_id"] for o in dormers)
    solid_topology={key:topology(idx[key]) for key in watertight_keys}
    joined_roof=all(row["primary_roof_is_open"] and row["dormer_weather_cover_z"] is not None
                    for row in deck_cuts.values())
    foundations_ok=all(r["embed_depth_m"] is not None and r["embed_depth_m"]>=0
                       for s in foundation_samples.values() for r in s)
    entry_ok=all(r["embed_depth_m"] is not None and r["embed_depth_m"]>=0 for r in stair_bearing)
    solid_ok=all(not any(v[name] for name in ("nonmanifold_edges","bad_face_normals","degenerate_faces"))
                 for v in solid_topology.values())
    result={
        "file":"model.blend",
        "sha256":hashlib.sha256(bundle.read_bytes()).hexdigest(),
        "passed":all(openings.values()) and all(v is not None for v in roof_samples)
                 and foundations_ok and entry_ok and solid_ok and joined_roof and pipe_anchors_ok,
        "building_part":model["part_id"],
        "opening_clear_wall_ray":openings,
        "openings_passed":sum(openings.values()),
        "roof_grid_z_m":roof_samples,
        "attic_dormer_openings":deck_cuts,
        "north_pipe_wall_anchor_depths":pipe_anchors,
        "foundation_samples":foundation_samples,
        "entry_bearing_samples":stair_bearing,
        "selected_closed_meshes":solid_topology,
        "foundation_point_count":sum(len(v) for v in foundation_samples.values()),
        "entry_bearing_point_count":len(stair_bearing),
    }
    (HERE/"构造与接地复验.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",
                                          encoding="utf-8")
    print("opening failures:",[key for key,passed in openings.items() if not passed])
    print("foundation all supported:",foundations_ok,"entry:",entry_ok)
    print("open or degenerate components:",
          {k:v for k,v in solid_topology.items() if v["nonmanifold_edges"] or
           v["bad_face_normals"] or v["degenerate_faces"]})
    print("total open wall rays",sum(openings.values()),"of",len(openings))
    print("dormer joint readback:",deck_cuts)
    print("pipe fastening readback:",pipe_anchors)
    print("result:",result["passed"])
    if not result["passed"]:
        raise RuntimeError("saved construction audit failed")


if __name__=="__main__":
    main()
