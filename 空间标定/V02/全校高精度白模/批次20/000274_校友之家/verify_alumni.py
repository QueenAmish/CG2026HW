"""Inspect masonry voids, supported furniture, and the 371 / Songtao terrain relationship."""
from pathlib import Path
from math import hypot
import argparse
import gzip
import hashlib
import json
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
HERE_ID="SYSU-SC-DRAFT-PART-000274"
SONG_ID="SYSU-SC-DRAFT-PART-000278"
DOWN=Vector((0,0,-1))

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha256(path):
    with open(path,"rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()

def component_index(collection):
    return {obj["component_id"]:obj for obj in collection.all_objects if obj.type=="MESH"}

def mesh_tree(objects):
    depsgraph=bpy.context.evaluated_depsgraph_get()
    points=[];faces=[]
    for obj in objects:
        evaluated=obj.evaluated_get(depsgraph)
        mesh=evaluated.to_mesh()
        offset=len(points)
        points.extend(evaluated.matrix_world@row.co for row in mesh.vertices)
        faces.extend(tuple(offset+k for k in face.vertices) for face in mesh.polygons)
        evaluated.to_mesh_clear()
    if not faces:
        raise ValueError("No mesh faces in requested source components")
    return BVHTree.FromPolygons(points,faces)

def sample(tree,x,y,top=35):
    loc=tree.ray_cast(Vector((x,y,top)),DOWN,45)[0]
    return None if loc is None else loc.z

def gate_assert(condition,label):
    if not condition:
        raise ValueError(label)

def wall_rays(spec,parts,transform):
    result=[]
    height=spec["elevations_z_m"]["floor"]
    for wall in spec["walls"]:
        a,b=map(Vector,wall["line_uv"])
        axis=(b-a).normalized()
        side=Vector((-axis.y,axis.x))
        direction=(transform.to_3x3()@Vector((side.x,side.y,0))).normalized()
        tree=mesh_tree([parts["wall-"+wall["id"].lower()]])
        for opening in wall["openings"]:
            for shoulder in (-.28,0,.28):
                u=opening["at"]+opening["width"]*shoulder
                point=a+axis*u-side*.56
                z=height+(opening["bottom"]+opening["top"])*.5
                o=transform@Vector((*point,z))
                hit=tree.ray_cast(o,direction,1.12)[0]
                gate_assert(hit is None,"Solid material in opening "+opening["id"])
            outside=a+axis*(opening["at"]+opening["width"]*.50+.020)-side*.56
            lower_brick=height+.43 if opening["kind"]=="window" else height+1.08
            material=tree.ray_cast(transform@Vector((*outside,lower_brick)),direction,1.12)[0]
            gate_assert(material is not None,"Missing masonry next to opening "+opening["id"])
            result.append(dict(id=opening["id"],wall=wall["id"],opening_type=opening["kind"],
                               void_rays=3,wall_solid_probe=1,nominal_width_m=opening["width"]))
    east=mesh_tree([parts["foundation-east"]])
    w=spec["wall_length_east_m"]
    west=(transform.to_3x3()@Vector((-1,0,0))).normalized()
    for v in (4.54,8.73,11.26):
        origin=transform@Vector((w+.180,v,9.426))
        gate_assert(east.ray_cast(origin,west,.36)[0] is None,"East foundation vent cavity blocked "+str(v))
        outside=transform@Vector((w+.180,v+.19,9.426))
        gate_assert(east.ray_cast(outside,west,.36)[0] is not None,"East foundation lower web missing")
    return result

def support_nodes(spec,parts,transform,current):
    supports=[]
    for i,x in enumerate(spec["support_parts"]["porch_posts_x"],1):
        cid=f"south-pier-{i}"
        pillar=parts[cid]
        vertices=[pillar.matrix_world@row.co for row in pillar.data.vertices]
        bottom=min(row.z for row in vertices);top=max(row.z for row in vertices)
        xy=transform@Vector((x,.223,0))
        grade=sample(current,xy.x,xy.y)
        beam_tree=mesh_tree([parts["roof-porch-ring-beams"]])
        probe=beam_tree.ray_cast(Vector((xy.x,xy.y,top-.20)),Vector((0,0,1)),.45)[0]
        gate_assert(grade is not None and abs(grade-bottom)<.03,"Porch pier foot misplaced "+cid)
        gate_assert(probe is not None and probe.z-top<.018,"Missing bearing beam "+cid)
        supports.append(dict(pier=cid,grade_m=grade,foot_z_m=bottom,embedment_m=grade-bottom,
                             pier_top_m=top,actual_beam_soffit_m=probe.z,beam_bearing_clearance_m=probe.z-top))
    names=[("gal","gallery-display-1-support"),("foyer","reception-main-desk"),
           ("hall","salon-chair-01-01-frame"),("lounge","lounge-sofa-west-frame"),
           ("pantry","pantry-cabinet"),("wc","wc-pedestal-and-cistern"),("porch","porch-bench")]
    floor_mesh=mesh_tree([parts["l1-slab"],parts["south-porch-slab"]])
    floor_points=[]
    for zone,name in names:
        fixture=parts[name]
        vertices=[fixture.matrix_world@row.co for row in fixture.data.vertices]
        first=min(vertices,key=lambda v:v.z)
        surface=sample(floor_mesh,first.x,first.y,first.z+.15)
        clearance=None if surface is None else first.z-surface
        gate_assert(clearance is not None and abs(clearance)<=.068,"Furniture foot/base bearing "+name)
        floor_points.append(dict(room=zone,id=name,room_floor_z_m=surface,fixture_mesh_lowest_z_m=first.z,
                                 vertical_clearance_m=clearance))
    return supports,floor_points

def get_neighbor(filepath):
    with bpy.data.libraries.load(str(filepath),link=False) as (source,target):
        gate_assert("Campus_Model" in source.collections,"Songtao missing published Campus_Model")
        target.collections=["Campus_Model"]
    collection=target.collections[0]
    bpy.context.scene.collection.children.link(collection)
    collection.name=SONG_ID
    bpy.context.view_layer.update()
    return collection

def extent(objects):
    pts=[obj.matrix_world@Vector(xyz) for obj in objects for xyz in obj.bound_box]
    return [tuple(min(point[i] for point in pts) for i in range(3)),
            tuple(max(point[i] for point in pts) for i in range(3))]

def neighbor_gate(spec,parts,own_base,neighbor,filename,reference,transform):
    neighbor_site=[obj for obj in neighbor.all_objects if obj.type=="MESH" and obj.get("role")=="site"]
    gate_assert(bool(neighbor_site),"Songtao has no saved display terrain mesh")
    sample_neighbor=mesh_tree(neighbor_site)
    patch=parts["site-grade"]
    coords=[patch.matrix_world@v.co for v in patch.data.vertices]
    mins,maxs=extent(neighbor_site)
    probes=[]
    for idx,coord in enumerate(coords):
        x,y,z=coord
        baseline=sample(reference,x,y)
        n_z=None
        if mins[0]<=x<=maxs[0] and mins[1]<=y<=maxs[1]:
            n_z=sample(sample_neighbor,x,y)
        if n_z is not None:
            probes.append(dict(index=idx,x=x,y=y,calibrated_z=z,frozen_z=baseline,songtao_z=n_z,
                               current_vs_songtao_m=z-n_z))
    south_rays=[]
    for x in (-10,-5,0,5,10,15,20,24):
        for y in (-9.3,-13.,-17.,-21.):
            point=transform@Vector((x,y,0))
            xt,yt=point.x,point.y
            r=sample(reference,xt,yt)
            a=sample(own_base,xt,yt)
            b=sample(sample_neighbor,xt,yt)
            south_rays.append(dict(local_u=x,local_v=y,world_x=xt,world_y=yt,frozen_z=r,
                                   alumni_site_z=a,songtao_site_z=b,
                                   delta_m=None if a is None or b is None else a-b))
    edge_probes=[row for row in probes if row["index"]<121 or row["index"]>=121*88 or row["index"]%121 in (0,120)]
    sorted_probes=sorted(probes,key=lambda row:-abs(row["current_vs_songtao_m"]))
    pair_z=None if not probes else max(abs(row["current_vs_songtao_m"]) for row in probes)
    edge_z=None if not edge_probes else max(abs(row["current_vs_songtao_m"]) for row in edge_probes)
    # Frozen-to-display continuity is meaningful even if the two display patches do not touch.
    coords_nearest=None
    if not probes:
        closest=2e10
        nys=[obj.matrix_world @ row.co for obj in neighbor_site for row in obj.data.vertices]
        points=[coord for i,coord in enumerate(coords) if i<121 or i>=121*88 or i%121 in (0,120)]
        for q in points:
            for n in nys:
                dist=(q.x-n.x)**2+(q.y-n.y)**2
                if dist<closest:
                    closest=dist
                    coords_nearest=dict(alumni=list(q),songtao=list(n),xy_distance_m=hypot(q.x-n.x,q.y-n.y))
    return dict(songtao_saved_sha256=sha256(filename),site_meshes=[obj.get("component_id") for obj in neighbor_site],
                songtao_site_xyz_extent=[mins,maxs],alumni_site_xyz_extent=extent([patch]),
                overlaps=bool(probes),overlap_saved_vertex_probes=len(probes),edge_overlap_saved_vertex_probes=len(edge_probes),
                max_overlap_difference_m=pair_z,max_edge_overlap_difference_m=edge_z,
                highest_differences=sorted_probes[:12],nearest_disjoint_vertices=coords_nearest,
                south_facing_cross_profiles=south_rays)

def audit(args):
    inputs=ROOT/"campus_input.json"
    spec=read(ROOT/"腔体与通行草图.json")
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as file:
        frozen=json.load(file)
    reference=BVHTree.FromPolygons(frozen["vertices"],frozen["faces"],all_triangles=True)
    file=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    model=bpy.data.collections["Campus_Model"]
    parts=component_index(model)
    transform=parts["site-grade"].matrix_world.copy()
    current=mesh_tree([parts["site-grade"]])
    windows=wall_rays(spec,parts,transform)
    pier_support,furniture=support_nodes(spec,parts,transform,current)
    saved_heights={key:max((parts[key].matrix_world@vertex.co).z for vertex in parts[key].data.vertices)
                   for key in ("roof-south-deck","roof-main-ridge-cap","roof-stack-1-cap","roof-stack-2-cap")}
    cap_assortment={"tall":saved_heights["roof-stack-1-cap"],"short":saved_heights["roof-stack-2-cap"]}
    gate_assert(cap_assortment["tall"]-cap_assortment["short"]>.30,"The two saved stacks do not have the documented height contrast")
    edge_sample=[]
    mesh=parts["site-grade"]
    for i,mesh_v in enumerate(mesh.data.vertices):
        if i<121 or i>=121*88 or i%121 in (0,120):
            x,y,z=mesh.matrix_world@mesh_v.co
            orig=sample(reference,x,y)
            edge_sample.append(abs(z-orig))
    max_edge=max(edge_sample)
    gate_assert(max_edge<.03,"The final display-grade edge differs from the frozen mesh")
    if args.neighbor:
        neighbor=get_neighbor(args.neighbor)
        join_report=neighbor_gate(spec,parts,current,neighbor,args.neighbor,reference,transform)
        edge_match=join_report["max_edge_overlap_difference_m"]
        gate_assert(edge_match is None or edge_match<=.03,
                    "The neighboring saved terrain has an actual edge seam: "+str(edge_match))
    else:
        join_report=None
    result=dict(passed=True,part_id=HERE_ID,display_revision=spec["display_revision"],
                building_sha256=sha256(file),frozen_input_sha256=sha256(inputs),
                open_wall_apertures=windows,west_main_entry_void_probes=3,
                east_footing_vents={"gaps":3,"open_and_masonry_probes":6},
                porch_pier_actual_bearings=pier_support,fixture_seating=furniture,
                saved_roof_height_m=saved_heights,frozen_site_edge_count=len(edge_sample),
                frozen_to_display_edge_max_difference_m=max_edge,songtao_saved_terrain=join_report)
    (ROOT/"保存网格节点与松涛园接边回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(passed=True,wall_apertures=len(windows),east_foundation_vents=3,pier_count=len(pier_support),
                          fixture_contacts=len(furniture),frozen_edge_samples=len(edge_sample),
                          max_frozen_to_display_m=max_edge,
                          songtao_overlap_samples=None if join_report is None else join_report["overlap_saved_vertex_probes"],
                          songtao_boundary_max_difference_m=None if join_report is None else join_report["max_edge_overlap_difference_m"])),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--neighbor",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    audit(args)

