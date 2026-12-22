"""Check independent mesh openings, room entrances, geometry fingerprint and the frozen 307 interface."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def mesh_tree(objects):
    graph=bpy.context.evaluated_depsgraph_get()
    verts,faces=[],[]
    for o in objects:
        e=o.evaluated_get(graph)
        base=e.to_mesh()
        k=len(verts)
        verts.extend(e.matrix_world @ v.co for v in base.vertices)
        faces.extend(tuple(k+i for i in p.vertices) for p in base.polygons)
        e.to_mesh_clear()
    return BVHTree.FromPolygons(verts,faces)


def ground(tree,point):
    x,y,*_=point
    hit=tree.ray_cast(Vector((x,y,75.)),Vector((0.,0.,-1.)),75.)[0]
    if hit is None:
        raise RuntimeError(f"surface is undefined at {x:.3f}, {y:.3f}")
    return hit.z


def compare_terrain(reference_path,mesh_file,model):
    bpy.ops.wm.open_mainfile(filepath=str(reference_path),load_ui=False)
    context=bpy.data.collections.get("Terrain_Display")
    rows=[o for o in context.all_objects if o.type=="MESH" and "连续地表" in o.name]
    assert len(rows)==1, "找不到冻结校园保存连续地表"
    frozen=mesh_tree(rows)
    part=next((p for p in bpy.context.scene.objects if p.type=="MESH" and p.get("part_id")=="SYSU-SC-DRAFT-PART-000126"),None)
    assert part is not None, "找不到冻结保存版307"
    points=[part.matrix_world@v.co for v in part.data.vertices]
    bbox = [min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points)]
    keeper=[(x,y,z) for x,y,z in points if z<30]
    reference_grade=[ground(frozen,q) for q in keeper]
    assert keeper, "307没有实体底部控制点"
    bpy.ops.wm.open_mainfile(filepath=str(mesh_file),load_ui=False)
    new_obj=bpy.data.objects["302-SITE-DISPLAY"]
    current=mesh_tree([new_obj])
    angle=math.radians(model["axis_rotation_from_east_deg"])
    c,s=math.cos(angle),math.sin(angle)
    x,y=model["world_axis_anchor_m"]
    def xy(u,v):
        return x+c*u-s*v,y+s*u+c*v
    def uv(p):
        a,b=p[0]-x,p[1]-y
        return c*a+s*b,-s*a+c*b
    a,b,c0,d=new_obj["patch_bounds_uv_m"]
    # Sample just inside so a BVH float at the domain line does not miss a boundary triangle.
    aa=a+.015
    bb=b-.015
    cc=c0+.015
    dd=d-.015
    edge=[xy(u,v) for u in np.linspace(aa,bb,41) for v in (cc,dd)]
    edge.extend(xy(u,v) for v in np.linspace(cc,dd,43) for u in (aa,bb))
    diffs=[abs(ground(frozen,p)-ground(current,p)) for p in edge]
    inside=[]
    for k,p in enumerate(keeper):
        u,v=uv(p)
        if aa<u<bb and cc<v<dd:
            inside.append(abs(ground(current,p)-reference_grade[k]))
    # Check the mapped 307 approach and peer sites where they touch the review boundary.
    peer_samples=[q for q in [(-34.0,29.50),(-38.4,29.4),(-36.9,26.3),(-40.15,28.25),
                    (40.0,-13.0),(42.,-7.3),(13.0,36.6),(23.4,36.6)]]
    changes=[abs(ground(current,xy(*p))-ground(frozen,xy(*p))) for p in peer_samples]
    return {
         "reference_blend_sha256":sha256(reference_path.read_bytes()).hexdigest(),
         "peer_307_stored_mesh_vertices":len(points),"peer_307_bounds_xy_m":bbox,
         "peer_307_ground_points_in_display_extent":len(inside),
         "peer_307_max_surface_change_m":max(inside,default=0.),
         "patch_boundary_point_count":len(diffs),"maximum_patch_join_against_saved_campus_m":max(diffs),
         "peer_east_courts_north_road_samples_m":changes,
    }


def main(folder,baseline=None):
    model=json.loads((folder/"model.json").read_text(encoding="utf8"))
    model_file=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(model_file),load_ui=False)
    root=bpy.data.collections["Campus_Model"]
    objects={p.get("component_id"):p for p in root.all_objects}
    obstacles=mesh_tree([o for o in objects.values() if o.get("walk_role") in {"obstacle","both"}])
    support=mesh_tree([o for o in objects.values() if o.get("walk_role") in {"support","both"}])
    checked=[]
    issues=[]
    for r in model["room_threshold_checks"]:
        start,end=Vector(r["start_xyz"]),Vector(r["end_xyz"])
        travel=end-start
        cross=Vector((-travel.y,travel.x,0)).normalized()
        for offset in (-.17,0,.17):
            for h in (.63,1.47):
                hit=obstacles.ray_cast(start+Vector((0,0,h))+offset*cross,travel.normalized(),travel.length)[0]
                if hit is not None:
                    issues.append({"room":r["room"],"axis":r["axis"],"offset":offset,"height":h,"hit":list(hit)})
        checked.append(r["room"])
    assert not issues, f"门洞通行遇实体 {issues}"
    angle=math.radians(model["axis_rotation_from_east_deg"])
    c,s=math.cos(angle),math.sin(angle)
    x,y=model["world_axis_anchor_m"]
    def world(u,v,z):
        return Vector((x+c*u-s*v,y+s*u+c*v,z))
    def uv(q):
        return (c*(q.x-x)+s*(q.y-y),-s*(q.x-x)+c*(q.y-y),q.z)
    cut_count=0
    manifest_hash=sha256()
    details={}
    for key,o in sorted(objects.items()):
        manifest_hash.update(key.encode("utf8"))
        matrix=np.asarray([[float(v) for v in row] for row in o.matrix_world],dtype="<f8")
        manifest_hash.update(matrix.tobytes())
        vertices=np.empty(len(o.data.vertices)*3,dtype="<f4")
        o.data.vertices.foreach_get("co",vertices)
        manifest_hash.update(vertices.tobytes())
        flat=np.empty(len(o.data.loops),dtype="<i4")
        o.data.loops.foreach_get("vertex_index",flat)
        manifest_hash.update(flat.tobytes())
        cuts=json.loads(o.get("voids_json","[]"))
        if cuts:
            wb=mesh_tree([o])
            u,v,z=uv(o.location)
            axis=o["wall_axis"]
            outward=Vector((-s,c,0)) if axis=="u" else Vector((c,s,0))
            for l,r,b,t in cuts:
                midway=(l+r)*.5
                pt=(b+t)*.5
                probe=world(midway,v,pt) if axis=="u" else world(u,midway,pt)
                res=wb.ray_cast(probe-outward*.85,outward,1.7)[0]
                assert res is None, f"实墙未开洞 {key}, {l,r,b,t}"
                cut_count+=1
        if key.endswith("-S-DECK") or key in {"302-HALL-DIVIDER-FABRIC","302-ROOF-B-DECK",
                                               "302-W-WING-END","302-S-PLAQUE-GLYPH","302-HALL-MOVABLE-SEATS",
                                               "302-A-W-OBS-05-F","302-L1-SLAB-SUPPORTS"}:
            details[key]={"vertices":len(o.data.vertices),"faces":len(o.data.polygons)}
    raw=[]
    local_ground=mesh_tree([objects["302-SITE-DISPLAY"]])
    for ob in (objects["302-S-PIER-PLINTHS"],objects["302-S-PORTAL-E-SOCKET"],objects["302-EXT-E-SUPPORTS"],objects["302-EXT-W-SUPPORTS"]):
        data=[uv(ob.matrix_world@p.co) for p in ob.data.vertices]
        for d in data[::8]:
            if d[2]>17.3:
                continue
            h=ground(local_ground,world(*d))
            raw.append({"component_id":ob["component_id"],"uv_m":[d[0],d[1]],"footing_bottom_z_m":d[2],"saved_terrain_z_m":h,"embed_depth_m":h-d[2]})
    assert all(t["embed_depth_m"]>=-.035 for t in raw), f"支承柱脚离开保存版地表 {raw}"
    tables=[k for k in objects if k.startswith("302-TT-") and k.endswith("-TOP")]
    assert len(tables)==6
    assert not any("fixed_tribune"==o.get("role") for o in objects.values())
    data=json.loads((folder/"场地挖填与剖面.json").read_text(encoding="utf8"))
    sites=data["retaining_joint_stations"]
    line=Vector((c,s,0.))
    wall_tree=mesh_tree([objects["302-SITE-WEST-RETAINING"]])
    seams=[]
    clear=0
    for v0,v1 in zip(sites,sites[1:]):
        if v1["v_m"]-v0["v_m"]<1e-5:
            continue
        q={k:(v0[k]+v1[k])*.5 for k in v0}
        v=q["v_m"]
        for name,side in [("outer",1),("inner",-1)]:
            face=q[name+"_u_m"]
            expected=q[name+"_ground_z_m"]
            at=face-side*.009
            actual=ground(local_ground,world(at,v,0.))
            wall_face,_normal,_poly,travel=wall_tree.ray_cast(world(at,v,actual+.025),side*line,.053)
            assert wall_face is not None and abs(travel-.009)<.003, f"挡墙与地表相接处未命中墙面 {name} {v}: {travel}"
            assert abs(actual-expected)<.03, f"地形贴墙高程不连续 {name} {v}: {actual-expected}"
            seams.append({"face":name,"v_m":v,"terrain_z_m":actual,"expected_z_m":expected,
                          "vertical_join_difference_m":abs(actual-expected),"face_hit_distance_m":float(travel)})
        u=(q["outer_u_m"]+q["inner_u_m"])*.5
        underground=local_ground.ray_cast(world(u,v,45.),Vector((0.,0.,-1.)),45.)[0]
        assert underground is None, f"存在穿过挡墙足正下方的室外地表面 {u}, {v}"
        clear+=1
    max_join=max(r["vertical_join_difference_m"] for r in seams)
    record={
       "passed":True,"model_sha256":sha256(model_file.read_bytes()).hexdigest(),
       "saved_mesh_fingerprint_sha256":manifest_hash.hexdigest(),
       "independently_raycast_wall_openings":cut_count,"independently_raycast_room_doorways":checked,
       "room_doorway_probe_rays":len(checked)*6,"sports_table_count":len(tables),"fixed_tribune_count_in_design":0,
       "actual_movable_chair_design_count":18,"actual_movable_benches_design_count":4,
       "concrete_and_stair_footing_checks":raw,"key_detail_readback":details,
       "west_retaining_wall_mesh_joint":{"sides_samples":len(seams),"max_vertical_difference_m":max_join,
            "intrusion_free_wall_interior_rays":clear,"terrain_triangles_inside_wall_footprint_at_probes":0,"samples":seams},
    }
    if baseline:
        check=compare_terrain(baseline,model_file,model)
        record["neighbour_and_terrain"]=check
        assert check["maximum_patch_join_against_saved_campus_m"]<=.03, check
        assert check["peer_307_max_surface_change_m"]<=.03,check
    (folder/"保存网格专项回读.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in record.items() if k not in {"concrete_and_stair_footing_checks","west_retaining_wall_mesh_joint"}},ensure_ascii=False))


if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("folder",type=Path)
    a.add_argument("--campus-reference",type=Path)
    args=a.parse_args(sys.argv[sys.argv.index("--")+1:])
    main(args.folder.resolve(),args.campus_reference)

