"""North Gate R15 white-model layer in unchanged V01 coordinates."""

from collections import Counter
from itertools import pairwise
import json
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from north_arch import ENTITY,PART,append_arch,cfg


COLLECTION="R15 · 北门广场与牌坊白模"
ARCHIVE_PREFIX="CAMPUS/R07/NORTH/PAIFANG"
PREFIX="R15/NORTH/"
REVISION="SYSU-SC-R15-NORTH-PLAZA-D01"
DECK_THICKNESS=.35


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def labeled_mesh(group,label,vertices,faces,role,material,evidence):
    cid=PREFIX+label
    mesh=bpy.data.meshes.new(cid)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    mesh.materials.append(material)
    obj=bpy.data.objects.new(cid,mesh)
    group.objects.link(obj)
    obj["component_id"]=cid
    obj["geometry_revision"]=REVISION
    obj["part_id"]=PART
    obj["entity_id"]=ENTITY
    obj["role"]=role
    obj["evidence_state"]=evidence
    return obj


def neutral(name,value):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(value,value,value,1)
    mat.roughness=.76
    return mat


def closed_deck(vertices,faces):
    order=Counter()
    for a,b,c in faces:
        order.update(((a,b),(b,c),(c,a)))
    boundary=[(a,b) for a,b in order if (b,a) not in order]
    n=len(vertices)
    world=np.concatenate((vertices,vertices-np.array([0.,0.,DECK_THICKNESS])))
    shell=[*map(tuple,faces),*((c+n,b+n,a+n) for a,b,c in faces)]
    shell.extend((a,a+n,b+n,b) for a,b in boundary)
    return world,shell,len(boundary)


def apply(scene):
    """Add prepared surfaces and stonework only; keep campus and municipal routes intact."""
    existing=next((c for c in scene.collection.children if c.get("display_revision")==REVISION),None)
    if existing is not None:
        return json.loads(existing["receipt_json"])
    records=read(HERE/"广场四周接口.json")
    with np.load(HERE/"北门广场地表三角.npz") as spec:
        points,shell_faces,edge_count=closed_deck(spec["vertices"],spec["faces"])
    group=bpy.data.collections.new(COLLECTION)
    group["display_revision"]=REVISION
    scene.collection.children.link(group)
    body=labeled_mesh(group,"PLAZA-BEARING-DECK",points,shell_faces,"floor",
                      neutral("R15 白模 · 广场闭合承托",.63),"inferred")
    body["walking_deck_thickness_m"]=DECK_THICKNESS
    body["source_id"]="way/301035491"
    body["roof_vertices_first"]=len(points)//2
    body["roof_polygons_first"]=records["triangle_count"]
    body["walk_role"]="support"
    with np.load(HERE/"北门可复用石件.npz") as reused:
        paving=labeled_mesh(group,"R07-PAVING-UNITS",reused["paving"],reused["paving_faces"],"floor",
                            neutral("R15 白模 · 旧铺石几何",.73),"photo_estimated")
        edging=labeled_mesh(group,"SOUTH-R07-PLANTING-EDGES",reused["edge"],reused["edge_faces"],"curb",
                            neutral("R15 白模 · 南园角石挡边",.68),"inferred")
        paving["source_component"]="CAMPUS/R07/NORTH/PAVING"
        edging["source_component"]="CAMPUS/R07/NORTH/PLANTER-EDGE"
        count=list(map(int,reused["source_unit_counts"]))
    monument=bpy.data.collections.new("北门牌坊 · R07石构及R15题额")
    group.children.link(monument)
    archive=append_arch(scene,monument)
    bpy.context.view_layer.update()
    result={"revision":REVISION,"collection":group.name,"deck":body["component_id"],
            "face_count":len(shell_faces),"bridge_deck_outline_edges":edge_count,"arch":archive,
            "stone_and_curbs":{paving["component_id"]:count[0],edging["component_id"]:count[1]},
            "north_boundary_z_m":3.46,"south_interface_xyz_m":records["road_interface_xyz_m"],
            "public_forecourt_and_campus_control_distinct":True,"city_lanes_in_surface_geometry":0}
    group["receipt_json"]=json.dumps(result,ensure_ascii=False)
    return result


def mesh_tree(obj):
    obj.data.calc_loop_triangles()
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                               [tuple(p.vertices) for p in obj.data.loop_triangles],all_triangles=True)


def arch_tree(by):
    points,faces=[],[]
    for cid,obj in by.items():
        if not cid or not cid.startswith(ARCHIVE_PREFIX):
            continue
        first=len(points)
        mesh=obj.data
        mesh.calc_loop_triangles()
        points.extend(obj.matrix_world@v.co for v in mesh.vertices)
        faces.extend(tuple(first+i for i in f.vertices) for f in mesh.loop_triangles)
    return BVHTree.FromPolygons(points,faces,all_triangles=True)


def hit(tree,xy,z=18.,direction=-1):
    return tree.ray_cast((xy[0],xy[1],z),(0,0,direction),27.)[0]


def platform_walk(surface,stone,edging):
    # The southern stations are OSM walkway nodes. North of the last node they
    # are display-model reachability checks rather than a current visitor route.
    points=np.array([[181.45,644.79],[181.839,646.483],[184.461,657.636],
                     [189.244,678.075],[190.425,683.123],[188.8,691.8],
                     [187.9,714.65],[190.1,723.47]])
    values=[]
    probes=0
    obstacles=[]
    for start,end in pairwise(points):
        heading=end-start
        n=ceil(np.linalg.norm(heading)/.22)
        d=heading/np.linalg.norm(heading)
        for a,b in pairwise(np.linspace(start,end,n+1)):
            targets=[hit(tree,a) for tree in (surface,stone)]
            z=max((p.z for p in targets if p is not None),default=None)
            if z is None:
                raise RuntimeError(f"Open point along the north walking model {a}")
            values.append(z)
            for y in (.3,1.06,1.86):
                for span in (-.21,0.,.21):
                    xy=a+span*np.array([-d[1],d[0]])
                    p=edging.ray_cast((*xy,z+y),(*d,0.),float(np.linalg.norm(b-a)))[0]
                    if p is not None:
                        obstacles.append(list(p))
                    probes+=1
    return {"centerline_support_points":len(values),"side_probe_count":probes,
            "body_height_hits_on_stone_edges":obstacles,"maximum_adjacent_rise_m":max(map(abs,np.diff(values))),
            "control_polyline_xy_m":points.tolist()}


def verify(scene):
    """Measure the actual deck, two post rows, and archive-to-road datum seams."""
    by={o.get("component_id"):o for o in scene.objects if o.type=="MESH"}
    slab=by[PREFIX+"PLAZA-BEARING-DECK"]
    surface=mesh_tree(slab)
    tile=mesh_tree(by[PREFIX+"R07-PAVING-UNITS"])
    curbs=mesh_tree(by[PREFIX+"SOUTH-R07-PLANTING-EDGES"])
    data=read(HERE/"广场四周接口.json")
    post_rows=[]
    settings=cfg()
    origin=np.asarray(settings["photo_constrained_gate_center_xy_m"])
    east=np.asarray(settings["across_east"])
    east=east/np.linalg.norm(east)
    north=np.array([-east[1],east[0]])
    stone=arch_tree(by)
    openings=[]
    for j,(a,b) in enumerate(zip(settings["column_axes_m"],settings["column_axes_m"][1:]),1):
        probes=0
        hits=0
        for u in np.linspace((a+b)/2-.6,(a+b)/2+.6,7):
            for z in (3.76,4.36,5.04,5.52):
                xy=origin+east*u-north*5.3
                point=stone.ray_cast((*xy,z),(*north,0.),10.6)[0]
                hits+=point is not None
                probes+=1
        openings.append({"span":j,"body_rays":probes,"obstructions":hits})
    for v,side in zip(settings["front_and_rear_column_centers_m"],("校内一面","珠江一面"),strict=True):
        for j,u in enumerate(settings["column_axes_m"],1):
            cid=f"{ARCHIVE_PREFIX}/{side}/P{j:02d}/shaft"
            pillar=mesh_tree(by[cid])
            for dx,dy in ((0.,0.),(-.32,0.),(.32,0.),(0.,-.32),(0.,.32)):
                xy=origin+east*(u+dx)+north*(v+dy)
                lower=hit(pillar,xy,2.,1)
                top=hit(surface,xy)
                paver=hit(tile,xy)
                if lower is None or top is None:
                    raise RuntimeError(f"No closure beneath an archived post {cid}")
                post_rows.append({"component_id":cid,"xy":xy.tolist(),"deck_z":top.z,
                                  "stone_z":paver.z if paver is not None else None,"post_bottom_z":lower.z,
                                  "signed_post_embed_m":top.z-lower.z})
    edges={}
    center=np.array([181.,686.])
    for label,xyz in data["edge_points_xyz_m"].items():
        residual=[]
        for x,y,z in xyz:
            xy=np.array([x,y])
            reading=hit(surface,xy)
            if reading is None:
                reading=hit(surface,xy+(center-xy)*.00003)
            if reading is None:
                raise RuntimeError(f"No physical plaza closure on {label} rim: {xy}")
            residual.append(abs(reading.z-z))
        edges[label]={"samples":len(residual),"max_z_error_m":max(residual)}
    seam=[]
    for x,y,z in data["road_interface_xyz_m"]:
        reading=hit(surface,(x+.00007,y+.001))
        if reading is None:
            raise RuntimeError("The closed plaza has no south walkway seam")
        seam.append(abs(reading.z-z))
    manifold=Counter(tuple(sorted(e)) for p in slab.data.polygons for e in p.edge_keys)
    report={"post_seats":post_rows,"five_openings":openings,"deck_watertight":all(n==2 for n in manifold.values()),
            "deck_seam_readings":edges,"road_interface_max_z_error_m":max(seam),
            "minimum_post_embed_m":min(r["signed_post_embed_m"] for r in post_rows),
            "model_walk_to_north_facade":platform_walk(surface,tile,curbs),
            "inscriptions":[{"key":o["component_id"],"triangulated_faces":len(o.data.polygons),
                             "text":o["reading_order"]} for o in by.values() if o.get("role")=="inscription"
                            and o.get("part_id")==PART]}
    return report


review_final=verify
