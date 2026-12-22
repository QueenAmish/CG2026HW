"""Independently inspect the saved lake, planted ground, routes, and packed assets."""
from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import BASE, BASE_SHA, CHECK, CTX, DATA, DISPLAY_Z, LAKE, OLD_GRASS, OUT, R15, ROAD, WORK, digest, put, read, write
from terrain152 import RIM_OLD, SiteSurface, face_array, point_array
from build152 import protected,signature
put(R15)
import review_sample_r15 as routes


def tree(o):
    xyz=point_array(o)
    f=face_array(o)
    return BVHTree.FromPolygons(xyz.tolist(),f.tolist(),all_triangles=True)


def height(bvh,x,y):
    p,_,i,_=bvh.ray_cast((float(x),float(y),35.),(0,0,-1),68.)
    return None if p is None else float(p.z)


def geometry_audit(scene,by,floor,source):
    obj=by[LAKE]
    water=tree(obj)
    edge_tree=tree(by["R152/SHORE/CAP"])
    ring=np.load(DATA/"湖岸显示装配.npz")
    center,normal=ring["rim_center"],ring["rim_normal"]
    seam=[]
    sections=[]
    for i in range(0,len(center),2):
        j=(i+1)%len(center)
        p=(center[i]+center[j])*.5
        n=(normal[i]+normal[j])*.5
        w=p-n*.31
        e=p+n*.12
        land=p+n*.35
        water_z=height(water,*w)
        stone=height(edge_tree,*e)
        ground=floor.sample(*land)
        assert water_z is not None and abs(water_z-DISPLAY_Z)<.001,(i,"water",water_z)
        assert stone is not None and abs(stone-DISPLAY_Z-.28)<.002,(i,"edge",stone)
        assert ground is not None,(i,"ground")
        seam.append(ground[0]-(DISPLAY_Z+.223))
        if i%32==0:
            sections.append({"station":i,"wet_xy":w.tolist(),"stone_z":stone,"land_z":ground[0]})
    # The entire interior should be free of the earlier grass-bearing terrain.
    overlaps=[]
    x0,y0=center.min(0);x1,y1=center.max(0)
    points=0
    for x in np.arange(x0,x1,1.19):
        for y in np.arange(y0,y1,1.17):
            z=height(water,x,y)
            if z is None: continue
            points+=1
            g=floor.sample(x,y)
            if g is not None and g[0]>DISPLAY_Z-.018:
                overlaps.append([x,y,g[0],g[2]])
    assert not overlaps,overlaps[:6]
    assert max(map(abs,seam))<.068,(min(seam),max(seam))
    wet_edges=Counter(tuple(sorted(e)) for p in obj.data.polygons for e in p.edge_keys)
    assert all(n==2 for n in wet_edges.values())
    wverts=point_array(obj)
    ring_xy=wverts[np.abs(wverts[:,2]-DISPLAY_Z)<.001,:2].astype(np.float64)
    ring_xy-=ring_xy.mean(axis=0)
    area=.5*abs(np.sum(ring_xy[:,0]*np.roll(ring_xy[:,1],-1)-ring_xy[:,1]*np.roll(ring_xy[:,0],-1)))
    return {"saved_water_area_m2":float(area),"dry_face_intrusions":len(overlaps),"water_column_samples":points,
            "water_body_closed":True,"seam_probe_count":len(seam),"max_outer_grade_seam_delta_m":float(max(map(abs,seam))),
            "stone_top_freeboard_m":.28,"optical_water_level_m":DISPLAY_Z,"cross_sections":sections}


def plant_audit(scene,by,floor,record):
    palm_xyz=[]
    grass_xyz=[]
    tips_xy=[]
    rng=np.random.default_rng(152365)
    errors=[];root_deltas=[];overshoot=[];forests={}
    placement_arrays={}
    ground=lambda px,py:floor.sample(float(px),float(py))
    for item in record["palms"]:
        o=by[item["id"]]
        x,y,z=o.matrix_world.translation
        q=ground(x,y)
        assert q and abs(z-q[0])<.004 and not o.hide_render
        fronds=by[item["id"]+"/FRONDS"]
        assert fronds.parent==o and fronds.data["leaflets"]==item["leaflets"] and fronds.data.polygons
        palm_xyz.append([x,y,z])
    for o in scene.objects:
        cid=o.get("component_id","")
        if not cid.startswith("R152/TURF/") or o.hide_render: continue
        mesh=o.data
        n=len(mesh.vertices)
        xyz=point_array(o)
        rpy=np.empty(n*3,np.float32);mesh.attributes["patch_rpy"].data.foreach_get("vector",rpy)
        scale=np.empty(n*3,np.float32);mesh.attributes["patch_scale"].data.foreach_get("vector",scale)
        ix=np.empty(n,np.int32);mesh.attributes["patch_index"].data.foreach_get("value",ix)
        rpy=rpy.reshape(-1,3);scale=scale.reshape(-1,3)
        prefix=cid.rsplit("/",1)[-1]
        native_radius={"平地":.465,"近边":.122,"细边":.069}[prefix]
        placement_arrays[prefix]=np.column_stack((xyz,scale[:,0]*native_radius)).astype(np.float32)
        group=o.modifiers[0].node_group
        assert any(node.type=="INPUT_ACTIVE_CAMERA" for node in group.nodes) or any(node.bl_idname=="GeometryNodeInputActiveCamera" for node in group.nodes)
        libraries=[node.inputs["Collection"].default_value for node in group.nodes if node.type=="COLLECTION_INFO"]
        high=max(libraries,key=lambda c0:sum(obj.data["blades"] for obj in c0.objects))
        photos=sorted(high.objects,key=lambda ob:ob.name)
        leaf=[point_array(t) for t in photos]
        assert len(photos)==12 and all(t.data.attributes.get("blade_colour") for t in photos)
        root_errors=[]
        for x,y,z in xyz:
            g=ground(x,y)
            assert g is not None,(cid,x,y,z)
            root_errors.append(abs(z+.0035-g[0]))
        assert max(root_errors)<.004,(cid,max(root_errors))
        step=max(1,n//3100)
        for k in range(0,n,step):
            ob=photos[ix[k]]
            arr=leaf[ix[k]]
            b=int(rng.integers(0,ob.data["blades"]))*12
            rot=np.asarray(Euler(rpy[k]).to_matrix()).T
            root=np.mean(arr[b:b+3],axis=0)*scale[k]@rot+xyz[k]
            tip=np.mean(arr[b+9:b+12],axis=0)*scale[k]@rot+xyz[k]
            g=ground(root[0],root[1])
            if g is None:
                errors.append([cid,k,"no support",root.tolist()]);continue
            signed=root[2]-g[0]
            root_deltas.append(signed)
            grass_xyz.append(root)
            tips_xy.append(tip)
            if abs(signed)>.028:
                errors.append([cid,k,float(signed),root.tolist()])
            gtop=ground(tip[0],tip[1])
            if gtop: overshoot.append(float(tip[2]-gtop[0]))
        forests[cid]={"centres":n,"max_centre_error_m":max(root_errors),
                      "high_prototype_count":len(high.objects),"representative_blades":n//step}
    assert not errors,errors[:5]
    low=[]
    for k,o in by.items():
        if k.startswith("R152/SHORE/UNDERSTORY/"):
            for x,y,z in point_array(o):
                g=ground(x,y)
                assert g and abs(z+.009-g[0])<.003,(k,x,y,z)
                low.append([float(x),float(y),float(z)])
    np.savez_compressed(WORK/"保存实物叶根抽样.npz",root=np.asarray(grass_xyz),tip=np.asarray(tips_xy),low=np.asarray(low),palm=np.asarray(palm_xyz))
    np.savez_compressed(WORK/"保存草芯布置.npz",**placement_arrays)
    return {"high_and_low_palms":len(palm_xyz),"palm_direct_leaflet_meshes":len(palm_xyz),
            "bank_groundcover_supports":len(low),"turf_emitters":forests,"sampled_blades":len(grass_xyz),
            "actual_root_gap_range_m":[float(min(root_deltas)),float(max(root_deltas))],
            "actual_grass_tips_mm_p05_p50_p95":np.percentile(overshoot,[5,50,95]).tolist()}


def graded_road_readback(scene,original,ob):
    """Apply the frozen road tests and verify the declared R15.2 soft-grade exception independently."""
    import json
    import verify_r15 as legacy
    plan=legacy.recipe()
    inherited=json.loads(scene["r15_road_receipt"])
    support=legacy.Bed(legacy.surface(scene))
    paving,piece_tree=legacy.solid_controls(scene,support,inherited)
    new=point_array(ob)[face_array(ob)]
    old_indices=np.asarray([q.value for q in ob.data.attributes["r152_source_triangle"].data])
    flag=np.asarray([q.value for q in ob.data.attributes["r152_shore_grade_adjusted"].data]).astype(bool)
    ref=original[old_indices]
    normal=np.cross(ref[:,1]-ref[:,0],ref[:,2]-ref[:,0])
    valid=np.abs(normal[:,2])>1.e-8
    z=ref[:,:1,2]-np.sum((new[:,:,:2]-ref[:,:1,:2])*normal[:,None,:2],axis=2)/np.where(valid,normal[:,2],1.)[:,None]
    d=np.max(np.abs(new[:,:,2]-z),axis=1)
    assert np.max(d[valid&~flag])<.00040
    archived=np.load(WORK/"基线湖区三角及源属性.npz")
    codes=np.array([q.value for q in ob.data.attributes["source_surface_code"].data])
    assert np.array_equal(codes,archived["road_source_surface_code"][old_indices])
    assert np.all(codes[flag]==0) and flag.any()
    prescribed=np.load(DATA/"湖岸显示装配.npz")
    exact=prescribed["road_v"][prescribed["road_f"]]
    assert abs(new[flag]-exact[flag]).max()<.00015
    return {"retained_paving":paving,"R151_source_plane":{"unchanged_faces":int((valid&~flag).sum()),
                 "grade_revision_soft_faces":int(flag.sum()),"unadjusted_max_error_m":float(d[valid&~flag].max()),
                 "grade_revision_design_max_error_m":float(abs(new[flag]-exact[flag]).max())},
            "same_xy_east_R14_seam":legacy.seam(support,plan),"walk_and_motor_route_profiles":legacy.route_probes(plan,support,piece_tree),
            "crossfall_both_sides":legacy.cross_profiles(plan,support),"connected_junctions":legacy.intersections(plan,support),
            "gate_pedestrian_join":legacy.gate(support,plan)}


def road_audit(scene,by):
    prior=np.load(WORK/"基线湖区三角及源属性.npz")
    footprint=np.load(DATA/"湖岸显示装配.npz")
    # Preserve the exact non-soft triangle vertices of the R15 named roads independent of old index order.
    original=prior["road_v"][prior["road_f"]]
    select=prior["road_mat"]!=7
    new=by[ROAD]
    v=point_array(new);faces=face_array(new)
    p=footprint["road_source"]
    on_road=select[p]
    assert int(on_road.sum())==int(select.sum())
    delta=float(np.max(np.abs(v[faces[on_road]]-original[p[on_road]])))
    assert delta<.00015,delta
    checks=graded_road_readback(scene,original,new)
    upper=routes.upper_and_slow(by)
    motor=routes.half_clearance(scene,by)
    gate=routes.north_gate.verify(scene)
    assert gate["deck_watertight"] and all(q["obstructions"]==0 for q in gate["five_openings"])
    assert all(q["gap_m"] is not None and q["gap_m"]<.055 for q in upper["plaza_to_waterfront"])
    # Verify the additional foreground gate against a pedestrian body at its mapped crossing.
    pier_mesh=routes.mesh_tree([o for k,o in by.items() if k.startswith(("R152/NORTH/FOREGROUND-PIER","R152/NORTH/OUTER-SCREEN"))])
    w=np.array([181.4456679,644.7704487])
    ax=np.array([.1952,.9808]);across=np.array([.9808,-.1952])
    beams=0
    for x in np.linspace(-1.48,1.48,11):
        for h in (.28,1.15,1.78,2.15):
            a=w+across*x-ax*3.3
            hit=pier_mesh.ray_cast((a[0],a[1],2.63+h),(*ax,0),6.6)[0]
            assert hit is None,(x,h)
            beams+=1
    return {"native_hard_triangles":int(select.sum()),"unchanged_hard_vertex_max_error_m":delta,
            "forecourt_free_body_rays":beams,"upper":upper,"motor":motor,"archive_gate":gate,"campus_route":checks}


def run():
    options=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    model=Path(options[1]) if options and options[0]=="--zip" else OUT
    attest=read(CHECK/"最终装配记录.json")
    checksum=digest(model)
    assert checksum==attest["scene_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene["edition"]=="R15.2" and scene.unit_settings.scale_length==1.
    externals=[i.name for i in bpy.data.images if i.type=="IMAGE" and i.source=="FILE" and not i.packed_file]
    assert not externals and not bpy.data.libraries,(externals,len(bpy.data.libraries))
    by={o.get("component_id",o.name):o for o in scene.objects if not o.hide_render and o.type in ("MESH","EMPTY")}
    if options and options[0]=="--zip":
        assert by[LAKE].data.polygons and all(len(by[d["component"]].data.vertices)==d["placed"] for d in attest["turf"])
        print("R152 ARCHIVE REOPEN PASS",checksum,len(scene.objects),flush=True)
        return
    keep=protected(scene)
    assert len(keep)==attest["protected_mesh_count"] and signature(keep)==attest["protected_geometry_sha256"]
    assert digest(BASE)==BASE_SHA
    floor=SiteSurface(scene)
    data={"source_sha256":BASE_SHA,"scene_sha256":checksum,"protected_mesh_count":len(keep),
          "water":geometry_audit(scene,by,floor,attest),"plants":plant_audit(scene,by,floor,attest),
          "road":road_audit(scene,{k:o for k,o in by.items() if o.type=="MESH"})}
    for name in (RIM_OLD,*OLD_GRASS):
        obj=next(o for o in scene.objects if o.get("component_id")==name)
        assert obj.hide_viewport and obj.hide_render
    camera=scene.objects["F01_北湖校方实景方向"]
    eye=camera.matrix_world.translation;g=floor.sample(eye.x,eye.y)
    assert g and 1.12<eye.z-g[0]<2.0
    data["photo_camera_height_above_saved_ground_m"]=float(eye.z-g[0])
    data["packed_images"]=sum(bool(i.packed_file) for i in bpy.data.images)
    data["passed"]=True
    write(CHECK/"保存场景几何复验.json",data)
    print("R152 SAVED GEOMETRY PASS",data["water"]["saved_water_area_m2"],data["plants"]["sampled_blades"],flush=True)


if __name__=="__main__":
    run()
