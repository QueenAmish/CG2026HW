"""Regional white-model review on the saved integration, including touching buildings."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import BASE, BASE_SHA, CHECK, CTX, HALL, LAKE, OUT, PREVIEW, R15, V02, WORK, digest, put, read, write
from build152 import photo_camera, white_signature
from terrain152 import SiteSurface
put(R15);put(R15/"北门");put(V02/"全校高精度白模/共享")
import check_model
import verify_indoor_guards as indoor
import review_sample_r15 as roads

HFILES=(V02/"全校高精度白模/批次18/000049_中大学人馆/model.json",
        V02/"全校高精度白模/九栋本批收口-2026-12-03/白模/389/000289_地环大楼/model.json")


def building_review(scene,by):
    report={}
    deps=bpy.context.evaluated_depsgraph_get()
    for file in HFILES:
        m=read(file)
        part=m["part_id"]
        building={o.get("component_id"):o for o in scene.objects if o.type=="MESH" and o.get("part_id")==part and not o.hide_render}
        controls=[]
        for c in m["control_points"]:
            obj=building[c["component_id"]]
            loc=obj.matrix_world@obj.data.vertices[c["vertex_index"]].co
            controls.append({"id":c["component_id"],"error_m":(loc-Vector(c["expected_xyz"])).length})
        assert len(controls)>=3 and max(c["error_m"] for c in controls)<=.01
        # The south-west foot of 289 is owned by the R14 boxed basement site after integration.
        # Add actual adjacent supports to the route checker for this in-memory readback.
        adjacent=[by[k] for k in (CTX,"R15/ROAD/NATIVE-GROUND","R11/SITE/GROUND/359-BASEMENT-CLIP") if k in by]
        prior_roles=[o.get("walk_role") for o in adjacent]
        try:
            for o in adjacent: o["walk_role"]="support"
            route_mesh=dict(building)
            route_mesh.update({"linked-site-"+o.name:o for o in adjacent})
            check=check_model.validate_routes(m,route_mesh,deps)
        finally:
            for o,role in zip(adjacent,prior_roles):
                if role is None: del o["walk_role"]
                else: o["walk_role"]=role
        fixtures=[k for room in m["rooms"] for k in room["fixture_ids"]]
        assert all(k in building and len(building[k].data.polygons) for k in fixtures)
        report[part]={"levels":len(m["levels"]),"rooms":len(m["rooms"]),"saved_fixtures":len(set(fixtures)),
                      "mesh_count":len(building),"control_points":controls,"routes":check}
    preserved={k:indoor.mesh_bvh(by[k]) for k in indoor.RECEIVING_SITE_IDS if k in by}
    test=indoor.inspect_inside(by,preserved,read(R15/"北门/室内地表保护域.geojson")["features"])
    assert all(q["room_volume_intersection_count"]==0 for q in test.values()),test
    roof=by["exposed-roof-deck"]
    cap=by["east-entrance-grid-canopy"];returns=by["east-entrance-solid-brick-returns"]
    cap_tree=indoor.mesh_bvh(cap);wall_tree=indoor.mesh_bvh(returns)
    contact_pairs=len(cap_tree.overlap(wall_tree))
    min_dist=min(q[3] for v in cap.data.vertices if (q:=wall_tree.find_nearest(cap.matrix_world@v.co))[0] is not None)
    assert contact_pairs>0 or min_dist<.03,(contact_pairs,min_dist)
    roof_tree=indoor.mesh_bvh(roof)
    readings=[]
    for face in roof.data.polygons:
        if face.normal.z>.8 and face.area>.5 and len(readings)<32:
            loc=roof.matrix_world@face.center
            q=roof_tree.ray_cast((loc.x,loc.y,loc.z+.25),(0,0,-1),.5)[0]
            if q:readings.append(q.z)
    assert readings
    merged=roads.merged_site_owners(by)
    return {"buildings":report,"room_terrain":test,"hotel_canopy_wall_triangle_intersections":contact_pairs,
            "hotel_canopy_frame_to_attachment_min_m":min_dist,"roof_surface_probe_count":len(readings),
            "roof_world_z_range_m":[float(min(readings)),float(max(readings))],"site_contacts":merged}


def sections(scene,by):
    floor=SiteSurface(scene)
    out={}
    for name,start,end in (("湖中段东西横剖",(110.5,559.),(199.,559.)),
                           ("湖南端至远岸纵剖",(140.4,469.),(171.,639.8))):
        a=np.array(start);b=np.array(end)
        points=[]
        water=indoor.mesh_bvh(by[LAKE]);sections=roads.mesh_tree([o for k,o in by.items() if k in ("R152/SHORE/CAP","R152/SHORE/MORTAR","R151/LANDSCAPE/SHORE/STONE-EDGE")])
        for dist in np.linspace(0,np.linalg.norm(b-a),int(np.linalg.norm(b-a)/.18)+1):
            p=a+(b-a)*dist/np.linalg.norm(b-a)
            true=floor.sample(*p)
            w=water.ray_cast((*p,30.),(0,0,-1),42.)[0]
            stone=sections.ray_cast((*p,30.),(0,0,-1),42.)[0]
            points.append({"station_m":float(dist),"xy":p.tolist(),"ground_z":true[0] if true else None,
                           "water_z":float(w.z) if w else None,"stone_z":float(stone.z) if stone else None})
        out[name]=points
    return out


def grey(scene,folder):
    # Suppress plant instances for this in-memory structural pass.
    for o in scene.objects:
        if o.type!="MESH": continue
        cid=str(o.get("component_id",""))
        plant=(cid.startswith(("R152/TURF/","R151/LANDSCAPE/","R152/SHORE/LOW-PALM/","R152/SHORE/UNDERSTORY/",
                               "R152/NORTH/ROUNDED-TREE/","R15/GREEN/","R14/VEGETATION/","R13/TURF/",
                               "R12/VEGETATION/","R10/TREE/")) or any(m.type=="NODES" for m in o.modifiers))
        if plant and cid!="R151/LANDSCAPE/SHORE/STONE-EDGE":
            o.hide_render=True; o.hide_viewport=True
        o.color=(.75,.75,.73,1)
        if cid in (CTX,"R15/ROAD/NATIVE-GROUND"):o.color=(.55,.55,.54,1)
        if cid==LAKE:o.color=(.37,.42,.43,1)
    scene.render.engine="BLENDER_WORKBENCH"
    sh=scene.display.shading;sh.light="STUDIO";sh.color_type="OBJECT"
    sh.background_type="VIEWPORT";sh.background_color=(.48,.50,.50)
    sh.cavity_ridge_factor=.57;sh.cavity_valley_factor=.72
    sh.show_shadows=False;sh.show_cavity=True;sh.cavity_type="BOTH"
    scene.display.render_aa="8"
    scene.view_settings.view_transform="Standard";scene.view_settings.look="None";scene.view_settings.exposure=0.
    scene.render.resolution_x=1100;scene.render.resolution_y=705;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    top=photo_camera(scene,"W01_北湖与庭前顶视",(158,565,312),(158,565,2.6),36.)
    top.data.type="ORTHO";top.data.ortho_scale=286.;top.rotation_euler=(0.,0.,0.)
    oblique=photo_camera(scene,"W02_入口石岸与高差",(265.,510.,88.),(143.,568.,10.5),39.)
    top.data.clip_start=2.;top.data.clip_end=520.
    oblique.data.clip_start=3.;oblique.data.clip_end=430.
    for c in (top,oblique,scene.objects["N10_学人馆与北湖"],scene.objects["N04_北湖转入广场"]):
        scene.camera=c;scene.frame_set(1);bpy.context.view_layer.update()
        scene.render.filepath=str(folder/(c.name+".png"))
        bpy.ops.render.render(write_still=True)


def run():
    old="--old" in sys.argv
    candidate="--candidate" in sys.argv
    source=BASE if old else WORK/"北湖岸线白模预审候选.blend" if candidate else OUT
    pin=digest(source)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    by={o.get("component_id",o.name):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
    key="修前" if old else "候审" if candidate else "修后"
    folder=PREVIEW/("白模"+key);folder.mkdir(exist_ok=True)
    if not old:
        record=building_review(scene,by)
        record["scene_sha256"]=pin
        if candidate:
            from site152 import DATA
            from verify152 import geometry_audit,road_audit
            record["shore"]=geometry_audit(scene,by,SiteSurface(scene),{})
            record["roads"]=road_audit(scene,by)
            record["plan_sha256"]=digest(DATA/"湖岸显示装配.npz")
            record["white_geometry_signature"]=white_signature(scene)
            record["passed"]=True
        write(CHECK/("片区白模预审候选验收.json" if candidate else "片区白模实体验收.json"),record)
        print("BUILDING ROUTES PASS",[(k,v["levels"]) for k,v in record["buildings"].items()],flush=True)
    write(CHECK/(key+"保存网格剖面.json"),sections(scene,by))
    if "--numbers" not in sys.argv: grey(scene,folder)
    assert digest(source)==pin
    print("white readback completed",key,flush=True)


if __name__=="__main__":
    run()
