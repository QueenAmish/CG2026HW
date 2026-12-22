"""Reopen 336 and inspect the actual opening, stair, support and roof meshes."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def mesh_tree(objects):
    vertices, faces = [], []
    for obj in objects:
        start=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(start+i for i in f.vertices) for f in obj.data.polygons)
    if not faces:
        raise ValueError("Missing mesh faces")
    return BVHTree.FromPolygons(vertices,faces)


def cast(tree,xyz,direction,length):
    return tree.ray_cast(Vector(xyz),Vector(direction),length)[0]


def require(ok,message):
    if not ok:
        raise ValueError(message)


def verify(root):
    inventory=json.loads((root/"model.json").read_text(encoding="utf-8"))
    campus=json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
    target=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    bpy.context.view_layer.update()
    col=bpy.data.collections[inventory["collection"]]
    saved={o["component_id"]:o for o in col.all_objects if o.type=="MESH"}
    trees={}
    def tree(key):
        if key not in trees:
            trees[key]=mesh_tree([saved[key]])
        return trees[key]
    local_origin=Vector(inventory["local_origin_xy_m"])
    xd=Vector((*inventory["local_x_axis_world"],0))
    yd=Vector((*inventory["local_y_axis_world"],0))
    u,v=Vector(inventory["local_x_axis_world"]),Vector(inventory["local_y_axis_world"])
    width,depth=inventory["frozen_perimeter_local_m"][1],inventory["frozen_perimeter_local_m"][3]
    def world(x,y,z):
        q=local_origin+u*x+v*y
        return Vector((q.x,q.y,z))
    def flat(x,y):
        q=Vector((x,y))-local_origin
        return q.dot(u),q.dot(v)
    inwards={"south":yd,"north":-yd,"east":-xd,"west":xd}

    hole_counts={k:0 for k in inwards}
    for opening in inventory["opening_checks"]:
        side=opening["side"]
        key=opening["wall_component"]
        xy=Vector(opening["open_probe_xyz"])
        t=tree(key)
        require(cast(t,xy,inwards[side],.64) is None,f"Solid wall obstructs {opening['id']}")
        tangent=xd if side in {"south","north"} else yd
        reveal=xy+tangent*(opening["clear_width_m"]/2+.19)
        require(cast(t,reveal,inwards[side],.64) is not None,f"Masonry pier missing next to {opening['id']}")
        hole_counts[side]+=1

    x0,x1,y0,y1=inventory["wall_footprint_local_m"]
    z0=inventory["levels"][0]["floor_z_m"]
    door_begin=world(width/2,y0-.09,z0+1.55)
    portal=mesh_tree([saved[c] for c in ("336-south-L1-wall","336-south-entry-frame",
                                        "336-south-portico-and-canopy")])
    for shift in (0,-.69,.69):
        require(cast(portal,door_begin+shift*xd,yd,1.10) is None,"South door is blocked")

    door_count=0
    roomgroups=0
    room_group_outliers=[]
    for r in inventory["rooms"]:
        if "door_local_interval_m" not in r:
            continue
        side=r["side"]
        k=int(r["level"][1:])-1
        z=inventory["levels"][k]["floor_z_m"]
        a,b,x,y=r["bounds_local_m"]
        left,right=r["door_local_interval_m"]
        cy=y if side=="south" else x
        sgn=-1 if side=="south" else 1
        component=f"336-L{k+1}-{side}-corridor-wall"
        door=f"336-{r['id']}-door"
        both=mesh_tree([saved[component],saved[door]])
        for dx in (0,-.30,.30):
            p=world((left+right)/2+dx,cy-sgn*.33,z+1.52)
            require(cast(both,p,sgn*yd,.54) is None,f"Blocked interior door {r['id']}")
        door_count+=1
        for ref in r["fixture_ids"]:
            obj=saved[ref]
            local_x,local_y,local_z=[],[],[]
            for vrt in obj.data.vertices:
                p=obj.matrix_world@vrt.co
                xx,yy=flat(p.x,p.y)
                local_x.append(xx)
                local_y.append(yy)
                local_z.append(p.z)
            wall_points=max(a-min(local_x),max(local_x)-b,x-min(local_y),max(local_y)-y,0)
            if wall_points>.042 or min(local_z)<z-.015:
                room_group_outliers.append((ref,wall_points,min(local_z)-z))
            roomgroups+=1
    require(not room_group_outliers,f"Fixtures leave their own room bounds: {room_group_outliers[:8]}")

    tread_errors=[]
    stair_voids=0
    for check in inventory["stairs_checks"]:
        p=Vector(check["xyz"])
        if check["kind"]=="tread":
            actual=cast(tree(check["component"]),p+Vector((0,0,.07)),(0,0,-1),.14)
            require(actual is not None,f"Missing tread {check['id']}")
            tread_errors.append(abs(actual.z-p.z))
        else:
            miss=cast(tree(check["slab_id"]),p,(0,0,-1),check["cast_length_m"])
            require(miss is None,f"Uncut stair well {check['id']}")
            stair_voids+=1
    require(max(tread_errors)<.008,"Saved stairs differ from designed tread heights")

    headroom_objects=[o for o in saved.values()
                      if o.get("walk_role") in {"both","obstacle"} or o.get("role") in {"floor","ceiling"}]
    solids=mesh_tree(headroom_objects)
    measured_clearance=[]
    low_hits=[]
    for path in inventory["paths"]:
        for station,xyz in enumerate(path["points"]):
            p=Vector(xyz)+Vector((0,0,.091))
            hit=cast(solids,p,(0,0,1),2.68)
            h=2.77 if hit is None else hit.z-xyz[2]
            measured_clearance.append(h)
            if h<2.02:
                near=[o["component_id"] for o in headroom_objects
                      if cast(tree(o["component_id"]),p,(0,0,1),h-.09+.003) is not None]
                low_hits.append((path["id"],station,h,near))
    require(not low_hits,f"Circulation points below 2.02 m headroom {low_hits[:18]}")

    frozen_data=json.loads(gzip.decompress((root/campus["context_terrain"]).read_bytes()))
    frozen=BVHTree.FromPolygons([Vector(p) for p in frozen_data["vertices"]],frozen_data["faces"])
    site=tree("336-site-display")
    xmin,xmax,ymin,ymax=inventory["site_display"]["patch_bounds_local_m"]
    perimeter=[]
    for s in range(1,16):
        r=s/16
        perimeter.extend([(xmin+.012,ymin+(ymax-ymin)*r),(xmax-.012,ymin+(ymax-ymin)*r),
                          (xmin+(xmax-xmin)*r,ymin+.012),(xmin+(xmax-xmin)*r,ymax-.012)])
    edge_errors=[]
    for x,y in perimeter:
        xyz=world(x,y,65)
        a=cast(site,xyz,(0,0,-1),60)
        b=cast(frozen,xyz,(0,0,-1),60)
        require(a is not None and b is not None,"Missing display grade or frozen edge")
        edge_errors.append(abs(a.z-b.z))
    require(max(edge_errors)<.03,"Display terrain does not meet the frozen edge")

    support_errors=[]
    foundation_embed=[]
    for datum in inventory["physical_support_checks"]:
        expected=Vector(datum["xyz"])
        support=tree(datum["support"])
        actual=cast(support,expected+Vector((0,0,.075)),(0,0,-1),.19)
        require(actual is not None,f"Missing support beneath {datum['id']}")
        support_errors.append(abs(actual.z-expected.z))
        borne=tree(datum["borne"])
        ground_level=expected.z-datum["base_embed_m"]
        test=Vector(expected)
        test.z=ground_level-.16
        if datum["base_embed_m"]:
            toward=world(width/2,depth/2,expected.z)-expected
            test+=toward.normalized()*.027
        bottom=cast(borne,test,(0,0,1),.25)
        require(bottom is not None,f"Material is suspended above {datum['id']}")
        foundation_embed.append(abs(bottom.z-ground_level))
    require(max(support_errors)<.03 and max(foundation_embed)<.03,"Foundation contact mismatch")

    roof_results={}
    for face,points in {
        "south":((width*.5,.9),(width*.5,7.9)),
        "north":((width*.5,depth-.9),(width*.5,depth-7.9)),
        "west":((.72,depth*.5),(5.8,depth*.5)),
        "east":((width-.72,depth*.5),(width-5.1,depth*.5)),
    }.items():
        deck=tree(f"336-roof-{face}-deck")
        hit=[cast(deck,world(*p,80),(0,0,-1),60) for p in points]
        require(all(q is not None for q in hit) and hit[1].z-hit[0].z>1.8,f"Roof pitch not present on {face}")
        roof_results[face]=[q.z for q in hit]

    supported_lights = 0
    ceiling_ids = [f"336-L{k+2:02}-slab" for k in range(3)]+["336-L4-ceiling"]
    for key,obj in saved.items():
        if key.endswith("ceiling-strip-lights") or key.endswith("corridor-light-strips"):
            top=max((obj.matrix_world@v.co).z for v in obj.data.vertices)
            candidate=[obj.matrix_world@v.co for v in obj.data.vertices
                       if abs((obj.matrix_world@v.co).z-top)<.002]
            for p in candidate:
                hit=cast(tree(ceiling_ids[obj["level_index"]]),p+Vector((0,0,-.06)),(0,0,1),.10)
                require(hit is not None and abs(top-hit.z)<.009,f"Light canopy is detached: {key}")
            supported_lights+=1
    require(supported_lights >= 15,"Room and corridor light groups are missing")

    return {
        "passed":True,"blender_version":bpy.app.version_string,
        "part_id":inventory["part_id"],"display_revision":inventory["display_revision"],
        "model_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
        "record_scope":"Archived teaching-period design only. Values describe the saved mesh.",
        "masonry_opening_rays":2*sum(hole_counts.values()),"opening_count_by_side":hole_counts,
        "door_opening_count":door_count+1,"door_opening_probe_rays":3*(door_count+1),
        "fixture_bounds_checked":roomgroups,"ceiling_fixture_groups_with_real_support":supported_lights,
        "treads_checked":len(tread_errors),"max_tread_height_error_m":max(tread_errors),
        "stair_open_voids_checked":stair_voids,"minimum_station_headroom_m":min(measured_clearance),
        "terrain_perimeter_samples":len(edge_errors),"max_frozen_to_display_edge_error_m":max(edge_errors),
        "structural_contact_samples":len(support_errors),"max_terrain_or_landing_contact_error_m":max(support_errors),
        "max_foundation_or_post_base_difference_m":max(foundation_embed),"roof_face_samples_z_m":roof_results,
    }


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parent)
    p.add_argument("--output",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    result=verify(args.root)
    if args.output:
        args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))

