"""Independently reopen the R15.1 blend and verify its saved landscape and roads."""
from collections import Counter
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r151 import ART, BASE, BASE_SHA, CHECK, EXTENT, OUT, R09, R15, WORK, digest, put_path, read, write
from extract_r151 import image_points
from vegetation_r151 import TREE, flat_rings, point_inside
from build_r151 import mesh_fingerprint, protected_geometry

put_path(R15)
import review_sample_r15 as routes


def root_bvh(scene):
    sources=read(WORK/"R15真实表面索引.json")["surfaces"]
    return routes.mesh_tree([scene.objects[s["name"]] for s in sources.values() if s["level"] in (None,0)])


def check_plants(scene, receipt):
    plan=read(ART/"树木显示位置与冠幅.json")
    tree=root_bvh(scene)
    worlds={o.get("component_id",""):o for o in scene.objects if o.get("component_id","").startswith(TREE)}
    regions=np.load(WORK/"显示地表索引.npz")
    eligible=regions["eligible"]
    roles=regions["role"]
    step=(EXTENT[2]-EXTENT[0])/eligible.shape[1]
    water=[rings for row in read(R09/"冻结空间索引.json")["water"]
           for rings in flat_rings(row["geometry_local"])]
    points=[]
    for row in receipt["landscape"]["trees"]:
        obj=worlds[row["id"]]
        assert not obj.hide_render and obj.get("evidence_state")=="inferred_display" and obj.type=="EMPTY"
        x,y,z=obj.matrix_world.translation
        a=int((EXTENT[3]-y)/step)
        b=int((x-EXTENT[0])/step)
        assert eligible[a,b] and roles[a,b] in (2,3,4,5),(row["id"],x,y)
        assert not any(point_inside(x,y,rings[0]) and not any(point_inside(x,y,g) for g in rings[1:]) for rings in water),row["id"]
        h=routes.shot(tree,x,y,z=47.,distance=58.)
        assert h is not None and abs(h-z)<.004, (row["id"],h,z)
        assert np.linalg.norm(np.asarray(row["xyz_m"])-np.array([x,y,z]))<.002
        stem=worlds[row["id"]+"/WOOD"]
        assert stem.parent==obj and stem.data.polygons
        actual_trunk_min_z=min(v.co.z for v in stem.data.vertices)+z
        assert actual_trunk_min_z<z+.002
        leaf=worlds[row["id"]+("/FRONDS" if row["habit"]=="palm" else "/LEAVES")]
        assert leaf.parent==obj and not leaf.hide_render
        if row["habit"]=="palm":
            assert len(leaf.data.polygons)>4400,(row["id"],len(leaf.data.polygons))
        else:
            assert len(leaf.data.vertices)==row["leaf_clusters_or_frond_count"] and len(leaf.modifiers)>0
            canopy=worlds[row["id"]+"/EVERGREEN-CROWN"]
            assert canopy.parent==obj and not canopy.hide_render
            assert len(canopy.data.vertices)==row["mature_lobe_count"] and len(canopy.modifiers)>0
        points.append({"id":row["id"],"z_error_m":abs(h-z),"wood_faces":len(stem.data.polygons),
                       "relative_bottom_m":round(actual_trunk_min_z-z,3),"crown_geometry_role":leaf.get("component_id")})
    states={o.get("component_id",""):bool(o.hide_render) for o in scene.objects
            if o.type=="EMPTY" and o.get("component_id","").startswith("R15/GREEN/CAMPUS/T")}
    assert set(plan["superseded_r15_tree_ids"])=={k for k,v in states.items() if v}
    floor_tests=[]
    for ob in scene.objects:
        cid=ob.get("component_id","")
        if "/UNDERSTORY/" not in cid and not cid.endswith("TURF/BEDS"):
            continue
        if not cid.startswith("R151/") or ob.hide_render:
            continue
        for index in range(0,len(ob.data.vertices),5):
            v=ob.data.vertices[index]
            x,y,z=ob.matrix_world@v.co
            a,b=int((EXTENT[3]-y)/step),int((x-EXTENT[0])/step)
            h=routes.shot(tree,x,y,z=47.,distance=58.)
            assert eligible[a,b] and h is not None and -.028<z-h<.004,(cid,v.index,h,z)
            floor_tests.append(abs(z-h))
    assert len(points)==receipt["added_tree_count"]
    low_palms=[]
    component={o.get("component_id",""):o for o in scene.objects
               if o.get("component_id","").startswith("R151/LANDSCAPE/SHORE")}
    for row in receipt["landscape"]["low_palm_rows"]:
        o=component[row["id"]]
        x,y,z=o.matrix_world.translation
        h=routes.shot(tree,x,y,z=47.,distance=58.)
        assert h is not None and abs(h-z)<.004
        assert len(component[row["id"]+"/FRONDS"].data.polygons)>1500
        low_palms.append(abs(h-z))
    curb=component[receipt["landscape"]["shore_display_edge"]["id"]]
    edges=Counter(tuple(sorted(e)) for p in curb.data.polygons for e in p.edge_keys)
    assert edges and all(n==2 for n in edges.values())
    return {"new_tree_root_ray_tests":len(points),
            "retained_original_trees":sum(not v for v in states.values()),
            "max_tree_ground_error_m":max(v["z_error_m"] for v in points),
            "tree_roles":dict(Counter(r["habit"] for r in receipt["landscape"]["trees"])),
            "tree_detail":points,"understory_and_grass_contacts":len(floor_tests),
            "lower_palm_contact_checks":len(low_palms),"shore_rim_closed_faces":len(curb.data.polygons),
            "understory_max_below_support_m":max(floor_tests),
            "water_road_and_opening_root_check":"passed"}


def audit(path=OUT,package_smoke=False):
    receipt=read(CHECK/"R15.1装配记录.json")
    checksum=digest(path)
    assert checksum==receipt["scene_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene["edition"]=="R15.1" and scene.unit_settings.scale_length==1.
    assert scene["r151_r15_source_sha256"]==BASE_SHA
    external=[i.name for i in bpy.data.images if i.source=="FILE" and i.type=="IMAGE" and not i.packed_file]
    assert not bpy.data.libraries and not external,external
    own=[image for image in bpy.data.images if image.name.startswith("场地表面PBR分区")]
    assert len(own)==1 and own[0].packed_file
    if package_smoke:
        count=sum(o.type=="EMPTY" and o.get("component_id","").startswith(TREE) for o in scene.objects)
        assert count==receipt["added_tree_count"]
        print("R151 package reopen verified",checksum,count,flush=True)
        return
    frozen={name:value for name,value in protected_geometry(scene).items()
            if not str(scene.objects[name].get("component_id","")).startswith("R151/")}
    assert len(frozen)==receipt["protected_mesh_count"]
    assert mesh_fingerprint(frozen)==receipt["protected_world_geometry_sha256"]
    assert digest(BASE)==BASE_SHA
    report={"design_revision":"review-only R15.1","scene_sha256":checksum,"base_unchanged_sha256":BASE_SHA,
            "packed_file_images":sum(bool(i.packed_file) for i in bpy.data.images),
            "unchanged_non_landscape_meshes":len(frozen),"planting":check_plants(scene,receipt)}
    after=image_points(scene)
    owners=read(CHECK/"原图两处浅色区域保存件射线.json")["groups"]
    report["same_camera_pixel_surface_readback"]={}
    for key,old in owners.items():
        report["same_camera_pixel_surface_readback"][key]=[
            {"pixel":a["pixel"],"r15_surface":a.get("component"),"r15_material":(a.get("material") or {}).get("name"),
             "r151_surface":b.get("component"),"r151_material":(b.get("material") or {}).get("name")}
            for a,b in zip(old,after[key],strict=True)]
    material_slots=[]
    for update in receipt["ground_slot_overrides"]:
        o=scene.objects[update["name"]]
        mm=[o.material_slots[i].material for i in update["slots"]]
        assert all(m.name.startswith("R15.1") for m in mm)
        shader_nodes=[node for m in mm for node in m.node_tree.nodes if node.type=="BSDF_PRINCIPLED"]
        assert shader_nodes
        material_slots.append({"component":update["component_id"],"saved_materials":[m.name for m in mm]})
    report["saved_ground_pbr"]=material_slots
    by={o.get("component_id",""):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
    report["campus_routes"]=routes.road_r15.review_final(scene)
    report["separated_city_carriageway"]=routes.half_clearance(scene,by)
    grades=routes.upper_and_slow(by)
    assert all(q["gap_m"] is not None and q["gap_m"]<.055 for q in grades["plaza_to_waterfront"])
    assert all(q["has_ground"] for q in grades["waterfront_continuity"])
    report["promenade_and_slow_path"]=grades
    gate=routes.north_gate.verify(scene)
    assert gate["deck_watertight"] and all(not s["obstructions"] for s in gate["five_openings"])
    report["plaza_and_gate"]=gate
    report["passed"]=True
    write(CHECK/"R15.1保存场景复核.json",report)
    assert digest(path)==checksum
    print("R151 verify pass",len(frozen),report["planting"]["new_tree_root_ray_tests"],
          report["planting"]["understory_and_grass_contacts"],flush=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    audit(Path(args[1]),True) if args and args[0]=="--package-smoke" else audit()
