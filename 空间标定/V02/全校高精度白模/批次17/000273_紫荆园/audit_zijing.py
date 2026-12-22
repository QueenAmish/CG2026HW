"""Reopen 259 and independently report room access, constructed openings and contact."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from zijing_geometry import COS, SIN, local, world


def triangle_soup(objects, depsgraph):
    vertices=[]
    faces=[]
    for ob in objects:
        live=ob.evaluated_get(depsgraph)
        mesh=live.to_mesh()
        offset=len(vertices)
        vertices.extend(live.matrix_world@point.co for point in mesh.vertices)
        faces.extend(tuple(offset+i for i in poly.vertices) for poly in mesh.polygons)
        live.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces)


def hit_support(tree,pt):
    vec=Vector(pt)
    hit=tree.ray_cast(vec+Vector((0,0,.08)),Vector((0,0,-1)),.25)[0]
    return abs(vec.z-hit.z) if hit is not None else None


def check_paths(model,support,obstructions):
    problems=[]
    checked=[]
    maximum=0.0
    num_segments=0
    for course in model["paths"]:
        points=[Vector(p) for p in course["points"]]
        name=course["id"]
        for i,pt in enumerate(points):
            err=hit_support(support,pt)
            if err is not None:
                maximum=max(maximum,err)
            if err is None or err>.030:
                problems.append({"path":name,"station":i+1,"error":err,"uvz":list(local(pt))})
        for i,(a,b) in enumerate(zip(points,points[1:])):
            diff=b-a
            if diff.length<.000001:
                continue
            num_segments+=1
            sidestep=Vector((-diff.y,diff.x,0))
            if sidestep.length:
                sidestep.normalize()
            collisions=[]
            for offset in (0.0,course["clearance_m"],-course["clearance_m"]):
                for eye in (.64,1.48):
                    start=a+sidestep*offset+Vector((0,0,eye))
                    pos=obstructions.ray_cast(start,diff.normalized(),diff.length)[0]
                    if pos is not None:
                        collisions.append({"side":offset,"height":eye,"hit_uvz":list(local(pos))})
            if collisions:
                problems.append({"path":name,"segment":i+1,"rays":collisions})
        checked.append(name)
    return {"checked_paths":len(checked),"path_lower_max_m":maximum,"path_segments":num_segments,
            "clearance_rays":num_segments*6,"issues":problems}


def aperture_probes(tree):
    positions=[
        ("west-lodging-entry",(-.56,5.18,17.52),(1,0),1.62,True),
        ("west-restaurant-entry",(-.26,14.90,17.50),(1,0),1.62,True),
        ("level-three-south-guest-window",(16.6,-.56,24.33),(0,1),1.10,True),
        ("level-three-south-wall-pier",(14.60,-.56,24.33),(0,1),1.10,False),
        ("level-four-long-window",(20.92,-.56,27.53),(0,1),1.10,True),
        ("north-kitchen-window-pier",(10.18,45.01,17.66),(0,-1),1.30,False),
    ]
    tests=[]
    for id_,point,travel,depth,empty in positions:
        dx,dy=travel
        direction=Vector((COS*dx-SIN*dy,SIN*dx+COS*dy,0))
        hit=tree.ray_cast(Vector(world(point)),direction,depth)[0]
        tests.append({"id":id_,"open":hit is None,"expected_open":empty,"passed":(hit is None)==empty,
                      "origin_xyz_m":list(world(point))})
    return tests


def fixture_mount_probes(index,support,walls):
    checks=[]
    room="L3-S-GUEST-04"
    for suffix in ("WC-vanity-vanity-case","WC-toilet-base"):
        name=room+"-"+suffix
        ob=index[name]
        coords=[ob.matrix_world@v.co for v in ob.data.vertices]
        footprint=Vector((
            sum(v.x for v in coords)/len(coords),
            sum(v.y for v in coords)/len(coords),
            min(v.z for v in coords),
        ))
        err=hit_support(support,footprint)
        checks.append({"id":name,"mount":"saved slab","gap_m":err,"passed":err is not None and err<=.005})
    for suffix,point,direction in (
        ("WC-mirror",(18.17,5.156,24.79),(-SIN,COS,0)),
        ("screen-wall-bracket",(14.66,4.39,24.43),(-COS,-SIN,0)),
    ):
        item=index[room+"-"+suffix]
        body=triangle_soup([item],bpy.context.evaluated_depsgraph_get())
        ray=Vector(direction)
        station=Vector(world(point))
        mount=walls.ray_cast(station-ray*.04,ray,.12)[0]
        panel=body.ray_cast(station-ray*.04,ray,.12)[0]
        positions=[local(item.matrix_world@v.co) for v in item.data.vertices]
        mountuv=local(mount) if mount else None
        axis=1 if suffix=="WC-mirror" else 0
        extent=(min(v[axis] for v in positions),max(v[axis] for v in positions))
        distance=None if mountuv is None else max(0,extent[0]-mountuv[axis],mountuv[axis]-extent[1])
        checks.append({"id":item["component_id"],"mount":"saved wall","gap_m":distance,
                       "passed":distance is not None and distance<=.005 and panel is not None})
    return checks


def west_revision_probes(model,index,support,walls,deps):
    """Sample the projecting rooms, lower enclosure and wall founding in the saved scene."""
    local_east=Vector((COS,SIN,0))
    local_north=Vector((-SIN,COS,0))
    samples=[]

    def opening(name,point,direction,length,expected_open=True):
        hit=walls.ray_cast(Vector(world(point)),direction,length)[0]
        samples.append({"id":name,"wall_open":hit is None,"expected_open":expected_open,
                        "passed":(hit is None)==expected_open})

    def floor(name,point):
        err=hit_support(support,world(point))
        samples.append({"id":name,"floor_delta_m":err,"passed":err is not None and err<=.010})

    for row in model["levels"][1:]:
        level=row["id"]
        z=row["floor_z_m"]
        floor(level+"-bay-extended-interior-slab",(-.66,8.94,z))
        opening(level+"-bay-to-parent-room",(-.74,8.94,z+1.40),local_east,1.33)
        opening(level+"-bay-west-window-hole",(-2.0,9.91,z+1.34),local_east,.43)
        opening(level+"-bay-south-return-window",(-.91,7.84,z+1.34),local_north,.71)

    floor("L1-annex-interior-slab",(3.9,-5.6,16.26))
    opening("L1-annex-to-hotel", (5.644,.47,17.68),-local_north,.83)
    opening("L1-annex-window",(-.6,-7.27,17.47),local_east,.75)
    opening("L1-annex-divider",(-.67,-8.75,17.47),local_east,.81,False)
    opening("L1-annex-south-wall-return",(5.25,-18.44,17.52),local_north,.79,False)

    roof_objects=[o for o in index.values() if o.get("role")=="roof"]
    roof_tree=triangle_soup(roof_objects,deps)
    for name,(u,v),expected in [
        ("separate-projecting-room-roof",(-.97,10.15),32.32),
        ("single-storey-annex-roof",(4.04,-6.12),19.379),
    ]:
        hit=roof_tree.ray_cast(Vector(world((u,v,37))),Vector((0,0,-1)),25)[0]
        dz=None if hit is None else abs(hit.z-expected)
        samples.append({"id":name,"roof_z_m":None if hit is None else hit.z,"roof_delta_m":dz,
                        "passed":dz is not None and dz<=.025})

    floor_data=triangle_soup([index["site-v01-adjustment"]],deps)
    foot_data=triangle_soup([o for o in index.values() if o.get("role")=="foundation"],deps)
    for name,u,v in [
        ("annex-west-footing",-.22,-8.44),
        ("annex-south-footing",4.75,-18.15),
        ("annex-east-footing",6.45,-6.84),
    ]:
        lower=Vector(world((u,v,13.0)))
        above=Vector(world((u,v,17.0)))
        soil=floor_data.ray_cast(above,Vector((0,0,-1)),5)[0]
        bottom=foot_data.ray_cast(lower,Vector((0,0,1)),5)[0]
        top=foot_data.ray_cast(above,Vector((0,0,-1)),5)[0]
        ok=soil is not None and bottom is not None and top is not None and bottom.z-.01<=soil.z<=top.z+.02
        samples.append({"id":name,"ground_Z_m":None if soil is None else soil.z,
                        "footing_lower_Z_m":None if bottom is None else bottom.z,
                        "footing_upper_Z_m":None if top is None else top.z,"passed":ok})

    def west_edge(key):
        ob=index[key]
        return min(local(ob.matrix_world@v.co)[0] for v in ob.data.vertices)
    fascia=west_edge("roof-annex-west-fascia")-west_edge("hotel-canopy-fascia")
    samples.append({"id":"primary-porch-nose-offset","main_roof_further_west_m":fascia,
                    "passed":1.02<=fascia<=1.24})
    return samples


def run(folder,output):
    manifest=json.loads((folder/"model.json").read_text("utf-8"))
    file=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    scene=bpy.context.scene
    assert scene.unit_settings.system=="METRIC"
    assert scene.unit_settings.scale_length==1.0
    deps=bpy.context.evaluated_depsgraph_get()
    obs=[ob for ob in bpy.data.collections["Campus_Model"].all_objects if ob.type=="MESH"]
    index={ob.get("component_id"):ob for ob in obs}
    assert len(index)==len(obs) and None not in index
    support=triangle_soup([ob for ob in obs if ob.get("walk_role") in ("support","both")],deps)
    obstacles=triangle_soup([ob for ob in obs if ob.get("walk_role") in ("obstacle","both")],deps)
    walls=triangle_soup([ob for ob in obs if ob.get("role")=="wall"],deps)
    path_results=check_paths(manifest,support,obstacles)
    contacts=[]
    for row in manifest["site_contacts"]:
        error=hit_support(support,row["xyz"])
        contacts.append({"id":row["id"],"offset_m":error,"passed":error is not None and error<=.030})
    missing=[]
    counts=Counter()
    path_ids={p["id"] for p in manifest["paths"]}
    for room in manifest["rooms"]:
        counts[room["use"]]+=1
        for code in room["fixture_ids"]:
            ob=index.get(code)
            if ob is None or ob.get("room_id")!=room["id"]:
                missing.append((room["id"],code))
        if room["use"]=="lodging" and room["id"]+"-room-entry" not in path_ids:
            missing.append((room["id"],"room-entry"))
        if room["use"]=="bathroom" and room["id"].endswith("-WC") and room["id"]!="L1-PUBLIC-WC" and room["id"]+"-entry" not in path_ids:
            missing.append((room["id"],"bathroom-entry"))
    probes=aperture_probes(walls)
    report={
        "part_id":manifest["part_id"],"model_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
        "blender_version":bpy.app.version_string,"model_components":len(obs),
        "floor_and_stair_void_probes":probes,"room_types":dict(counts),"room_reference_errors":missing,
        "site_contacts":contacts,"paths":path_results,
        "fixture_mounts":fixture_mount_probes(index,support,walls),
        "west_entrance_R02_probes":west_revision_probes(manifest,index,support,walls,deps),
    }
    report["passed"]=not missing and not path_results["issues"] and all(x["passed"] for x in contacts+probes+report["fixture_mounts"]+report["west_entrance_R02_probes"])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(f"Mesh {len(obs)}; rooms {sum(counts.values())}; paths {path_results['checked_paths']}; "
          f"path issues {len(path_results['issues'])}; contacts {len(contacts)}; passed {report['passed']}")
    return report


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path,default=ROOT/"saved_mesh_audit.json")
    opt=parser.parse_args(args)
    run(opt.folder.resolve(),opt.output.resolve())
