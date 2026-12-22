"""Independently check saved masonry apertures, suite fixtures and terrain transitions."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def must(ok,message):
    if not ok:
        raise ValueError(message)


def tree(obj):
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                                [tuple(f.vertices) for f in obj.data.polygons])


def intersect(bvh,a,b):
    delta=b-a
    return bvh.ray_cast(a,delta.normalized(),delta.length)[0]


def height(bvh,p,up=False,limit=20.0):
    dx,dy,z=p
    direction=Vector((0,0,1 if up else -1))
    val=bvh.ray_cast(Vector((dx,dy,z)),direction,limit)[0]
    return None if val is None else val.z


def validate(root):
    manifest=read(root/"model.json")
    design=read(root/"骨架参数.json")
    profile=read(root/"site_readback_profiles.json")
    blend=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    bpy.context.view_layer.update()
    collection=bpy.data.collections[manifest["collection"]]
    meshes={o["component_id"]:o for o in collection.all_objects if o.type=="MESH"}
    missing_roles=[]
    for obj in meshes.values():
        expected=manifest["entity_id"],manifest["geometry_revision"],design["display_revision"]
        seen=obj.get("entity_id"),obj.get("geometry_revision"),obj.get("display_geometry_revision")
        must(seen==expected,f"Inconsistent source identity on {obj.name}: {seen}")

    count=Counter()
    verts={}
    for row in manifest["apertures"]:
        wall=meshes[row["component_id"]]
        entry=tree(wall)
        for z in row["verification_z_m"]:
            a,b=(Vector((p[0],p[1],z)) for p in row["points"])
            must(intersect(entry,a,b) is None,f"Blocked modeled aperture {row['id']} at {z:.4f}")
            count[wall["feature"] if "feature" in wall else "partition"]+=1

    # Read actual fabricated props for every space, not only the example suite.
    room_by_id={r["id"]:r for r in manifest["rooms"]}
    z_by_level={x["id"]:x["floor_z_m"] for x in manifest["levels"]}
    paths_by_id={p["id"]:p for p in manifest["paths"]}
    room_check={}
    for rid,record in room_by_id.items():
        use=record["use"]
        fixtures={meshes[cid]["feature"]:meshes[cid] for cid in record["fixture_ids"]}
        if use=="dormitory":
            expect=("low_bed","room_air_conditioning","wardrobe")
            route=rid+"-ENTRY"
        elif use=="bathroom":
            expect=("private_toilet","private_vanity","private_shower")
            route=rid[:-5]+"-BATH-ACCESS"
        elif use=="balcony":
            expect=("balcony_vertical_rails","balcony_washstand","bracket_air_conditioning")
            route=rid[:-8]+"-BALCONY-ACCESS"
        else:
            continue
        must(route in paths_by_id,f"No route through doorway into {rid}")
        must(set(expect).issubset(fixtures),f"Missing physical fixture in {rid}")
        z=z_by_level[record["level"]]
        supported_feature=expect[0]
        fixture=fixtures[supported_feature]
        floor=min(v.co.z for v in fixture.data.vertices)
        must(abs(floor-z)<=.015,f"Suspected suspended {supported_feature} in {rid}")
        room_check[use]=room_check.get(use,0)+1

    u0,v0=design["origin_xy_m"]
    theta=math.radians(design["axis_deg_east_to_north"])
    c,s=math.cos(theta),math.sin(theta)
    def xyz(u,v,z):
        return Vector((u0+c*u-s*v,v0+s*u+c*v,z))

    # Re-sample the central portion of each representative physical intrados.
    arches=tree(meshes["L1-N-ARCADE-ARCHES"])
    arch_report=[]
    for row in manifest["arcade_cross_section_m"]:
        u=sum(row["span_x"])/2
        actual=height(arches,xyz(u,18.83,z_by_level["L1"]+1.37),up=True,limit=5.)
        must(actual is not None and abs(actual-row["crown_z_m"])<=.01,f"Missing arch intrados at {u}")
        z=row["crown_z_m"]+.184
        near=intersect(arches,xyz(u,19.45,z),xyz(u,18.25,z))
        far=intersect(arches,xyz(u,18.25,z),xyz(u,19.45,z))
        must(near and far,f"No two-face wall arch at {u}")
        depth=(near-far).length
        must(abs(depth-row["intrados_depth_m"])<=.02,f"Arch depth mismatch at {u}")
        arch_report.append({"axis_x_m":u,"readback_crown_z_m":actual,"readback_depth_m":depth})

    terrain=tree(meshes["161-SITE-TRANSITION"])
    with gzip.open(root/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        raw=json.load(stream)
    original=BVHTree.FromPolygons([Vector(v) for v in raw["vertices"]],raw["faces"])
    contacts=[]
    for row in manifest["site_contacts"]:
        support=tree(meshes[row["support_component_id"]])
        p=Vector(row["xyz"])
        hit=height(support,p+Vector((0,0,.065)),limit=.13)
        must(hit is not None and abs(hit-p.z)<=.03,f"No intended support at {row['id']}")
        contacts.append({"id":row["id"],"height_error_m":abs(hit-p.z)})
    deltas=[]
    for row in profile["rim_samples"]:
        u,v=row["u"],row["v"]
        # Rays .005 m inside the shared edge avoid triangles' coordinate tolerance.
        sample_v=v-.005 if v>0 else v+.005
        p=xyz(u,sample_v,35.)
        before,after=height(original,p,limit=40),height(terrain,p,limit=40)
        if before is not None and after is not None:
            deltas.append(abs(before-after))
    must(len(deltas)>=20,"Insufficient independent saved-mesh rim samples")
    must(max(deltas)<=.03,f"Frozen transition did not meet at the rim: {max(deltas):.4f}")
    thin_levels=[
        {"level":level["id"],
         "suite_count":sum(r["use"]=="dormitory" for r in room_by_id.values() if r["level"]==level["id"]),
         "arrival_routes":sum(p["level"]==level["id"] and "-STAIR-to-" in p["id"] for p in manifest["paths"])}
        for level in manifest["levels"]
    ]
    for r in thin_levels[1:]:
        must(r["arrival_routes"]==3,f"Expected three physical stairs arriving at {r['level']}")
    stair_components=[o for o in meshes.values() if o.get("feature")=="full_depth_treads"]
    must(len(stair_components)==78,"Expected 78 connected stair flights for the three cores")
    sealed={"model_sha256":digest(blend),"passed":True,"rooms":room_check,"levels":thin_levels,
            "path_count":len(manifest["paths"]),"wall_aperture_rays":sum(count.values()),
            "aperture_ray_categories":dict(count),"arcade_mesh_sections":arch_report,
            "intended_supports":contacts,"transition_rim_samples":len(deltas),
            "max_transition_rim_error_m":max(deltas),"mesh_components":len(meshes),
            "stair_flight_meshes":len(stair_components),"value_interpretation":"Candidate engineering values"}
    return sealed


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",nargs="?",type=Path,default=ROOT)
    p.add_argument("--output",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    path=args.output or args.root/"161专项网格回读.json"
    record=validate(args.root.resolve())
    save(path,record)
    print(json.dumps({key:record[key] for key in ("passed","rooms","path_count","wall_aperture_rays",
                                                "max_transition_rim_error_m","mesh_components")}))

