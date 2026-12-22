"""Verify the archived Blender scene. No production modules are executed during readback."""
from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Euler
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r14 import BASE, FINAL, R09, R11, R12, R13, R13_HASH, REPORTS, ROOT, digest, read, write
sys.path[:0]=[str(R11/"湖岸"),str(R11/"灯光"),str(R11)]
from road_r14 import recipe
import verify_r14 as road
import verify_touchups as stairs
import review_vegetation as plants
import verify_lighting
from planting_clearance import Footprints, positions, prototype_data
from turf_detail_r14 import MODE, VIEW_RANGE, point_attribute
from shore_refine import water_state
from site_support import world_vertices


def check_routes(before,after):
    result=road.route_summary(recipe(),before,after)
    assert not any(row["reopen_gaps"] for row in result), [(x["name"],x["reopen_gaps"][:4]) for x in result]
    return [{k:v for k,v in row.items() if k!="samples"} for row in result]


def widths(after):
    """First-to-last contiguous asphalt ray hits. Parking and junctions vary in width."""
    controls={"west":[(369.53,406.),(370.,411.),(370.57,416.)],
              "east":[(480.17,440.5),(480.69,448.7),(481.75,463.6),(482.5,474.7)]}
    res={}
    for label,centres in controls.items():
        output=[]
        for centre in centres:
            x0,y0=centre
            t=np.array([1.,-.061])
            t=t/np.linalg.norm(t)
            offsets=np.arange(-7,7.001,.05)
            hits=[after.at(tuple(np.array(centre)+f*t)) for f in offsets]
            index=np.argmin(abs(offsets))
            if hits[index][2]!=road.ASPHALT:
                continue
            lo=hi=index
            while lo>0 and hits[lo-1][2]==road.ASPHALT:
                lo-=1
            while hi<len(hits)-1 and hits[hi+1][2]==road.ASPHALT:
                hi+=1
            p=(offsets[hi]-offsets[lo])
            if p<=0:
                continue
            output.append({"xy_m":[x0,y0],"centre_display_z_m":hits[index][0],
                           "visible_asphalt_width_m":round(float(p),3),
                           "edge_display_z_m":[hits[lo][0],hits[hi][0]],
                           "mean_cross_slope_pct":round(100*(hits[hi][0]-hits[lo][0])/p,2),
                           "outside_codes":[hits[max(0,lo-1)][1],hits[min(len(hits)-1,hi+1)][1]]})
        res[label]=output
    assert all(res.values())
    return {"stations":res,"sample_step_m":.05,"meaning":"保存件横剖首击的沥青连续宽度。坡率为模型断面两缘高差平均。"}


def geometry_stairs(scene,changes):
    by=stairs.indexed_meshes(scene)
    ground=stairs.Ground(scene,by)
    gym=stairs.gym_readback(by,ground,changes["gym"])
    song=stairs.songtao_readback(by,ground,changes["songtao"])
    feet=stairs.planter_readback(by,ground,changes["gym_planter_feet"])
    ids=[r["component_id"] for r in (*changes["gym"],*changes["songtao"],*changes["gym_planter_feet"])]
    info=stairs.geometry_counts(by,ids)
    assert len(info)==7 and all(s["nonmanifold_edges"]==0 for s in info.values())
    assert all(n["largest_visible_step_m"]<=.20 and n["violations"]==0 and n["worst_foundation_embed_m"]>=.02
               for n in (*gym.values(),*song.values()))
    assert all(n["least_upper_overlap_m"]>.019 and n["least_lower_embed_m"]>.025 for n in feet.values())
    return {"new_closed_components":info,"gym":stairs.output_head(gym),"songtao":stairs.output_head(song),
            "feet":{k:{j:v for j,v in n.items()if j!="controls"} for k,n in feet.items()}}


def palette(scene):
    title="R13 · 草叶与草底共用的色场"
    graph=bpy.data.node_groups[title]
    linked=[m for m in bpy.data.materials if m.get("r13_palette")==title]
    assert len(linked)==5 and all(m.node_tree.nodes["R13_SHARED_SWATCH"].node_tree==graph for m in linked)
    prop="草坪 · 02 枯黄比例"
    values=[]
    original=scene[prop]
    for target in (0.04,.72,original):
        scene[prop]=target
        scene.update_tag()
        scene.frame_set(1)
        bpy.context.view_layer.update()
        evaluation=graph.evaluated_get(bpy.context.evaluated_depsgraph_get())
        value=evaluation.nodes["枯黄比例"].outputs[0].default_value
        assert abs(value-target)<1.e-6
        values.append(float(value))
    assert scene[MODE]==0 and scene[VIEW_RANGE]>0
    return {"shared_tint_materials":[m.name for m in linked],"tint_driver_reads":values}


def inherited_lighting(scene):
    plan=read(R12/"复核/装配记录.json")["interior"]["illumination"]
    assert scene[plan["phase_property"]]==0
    exterior={"369-adjacent","wall","pole"}
    daylight={"daylight_sun","daylight_court"}
    result=[]
    for phase in range(3):
        row=verify_lighting.actual_snapshot(scene,plan,phase,1)
        groups=row["groups"]
        result.append({"phase":phase,
                       "exterior_on":sum(x["sources_on"] for k,x in groups.items() if k in exterior),
                       "interior_on":sum(x["sources_on"] for k,x in groups.items() if k not in exterior|daylight)})
    assert [r["exterior_on"] for r in result]==[0,7,7]
    assert [r["interior_on"] for r in result]==[46,105,24]
    drivers=verify_lighting.check_native(scene,plan)
    verify_lighting.actual_snapshot(scene,plan,0,1)
    return {"phase_counts":result,"native_drivers":sum(drivers.values()),"water_motion":verify_lighting.wave(scene)}


def road_materials():
    names=("R12 · 沥青 · 细粒密配","R12 · 广场板面 · 浅灰细花岗岩","R12 · 路缘 · 浅灰凿面石")
    checks={}
    for name in names:
        material=bpy.data.materials.get(name)
        assert material is not None and material.node_tree is not None,name
        node=next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        checks[name]=[p for p in ("Base Color","Roughness","Normal") if node.inputs[p].is_linked]
        assert len(checks[name])==3,name
    return checks


def foliage(scene,changes):
    turf=Footprints(scene)
    checked=0
    for o in scene.objects:
        tag=str(o.get("component_id",""))
        if tag.startswith("R13/TURF/"):
            original=next(n for n in o.modifiers[0].node_group.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
            rules=sorted(original.objects,key=lambda p:p["variant_number"])
            data=o.data
            xyz=positions(data)
            rpy=point_attribute(data,"patch_rpy",np.float32,"vector",3)
            scale=point_attribute(data,"patch_scale",np.float32,"vector",3)
            index=point_attribute(data,"patch_index",np.int32,"value")
            radius=rules[0].data["support_m"]*.72+.027
            probes=np.flatnonzero(turf.near(xyz,radius))
            stem_shapes=[prototype_data(p)[0].mean(axis=2) for p in rules]
            rng=np.random.default_rng(1442)
            for ix in probes:
                prototype=stem_shapes[int(index[ix])]
                selected=rng.choice(len(prototype),min(len(prototype),29),replace=False)
                rot=np.asarray(Euler(rpy[ix].tolist()).to_matrix(),np.float32)
                world=(prototype[selected]*scale[ix])@rot.T+xyz[ix]
                contacts=world.reshape(-1,3)[:, :2]
                checked+=len(contacts)
                assert not any(turf.covered(x,y)for x,y in contacts),(tag,int(ix))
        elif o.type=="MESH" and not o.hide_render and "r12_instance_count" in o:
            points=world_vertices(o)
            for ix in np.flatnonzero(turf.near(points,.12)):
                x,y,_=points[ix]
                checked+=1
                assert not turf.covered(x,y),(tag,ix)
    hedges=plants.check_hedges(scene)
    roots=plants.check_old_wood(scene,changes["older_tree_adjustments"])
    return {"scope":"R14 收回的硬地、阶脚和移位树盘","tested_leaf_and_stem_samples":checked,
            "hardscape_hits":0,"hedges":hedges,"root_readbacks":roots}


def main():
    metadata=read(REPORTS/"装配记录.json")
    stamp=digest(FINAL)
    assert stamp==metadata["scene_hash"] and digest(BASE)==R13_HASH
    # Read the earlier real surface first so new grades can be compared directly.
    before=road.Roadbed(road.load(BASE))
    scene=road.load(FINAL)
    assert not bpy.data.libraries and scene.unit_settings.scale_length==1.
    assert not any(i.type=="IMAGE" and i.source=="FILE" and not i.packed_file for i in bpy.data.images)
    assert metadata["types"]==dict(Counter(obj.type for obj in scene.objects))
    out={"scene":stamp,"baseline":R13_HASH,"meshes":metadata["types"]["MESH"],
         "libraries":len(bpy.data.libraries),"packed_images":sum(bool(i.packed_file) for i in bpy.data.images)}
    after=road.Roadbed(scene)
    out["roads"]=check_routes(before,after)
    out["cross_sections"]=widths(after)
    old_hard=read(ROOT/"道路/保存道路连通复验.json")["protected_existing_fingerprints"]
    by=road.entities(scene)
    old_success=all(k in by and road.mesh_token(by[k])==v for k,v in old_hard.items())
    assert old_success
    out["protected_road_objects"]=len(old_hard)
    if "north_road_edges" in metadata["stages"]:
        from verify_road_edges import review_final,seam
        out["edge_links"]=review_final(scene)
        out["edge_links"]["saved_seam_samples"]=seam(before,after)
    if "north_corridor" in metadata["stages"]:
        from yuanbei_link_r14 import review_final as review_north
        out["north_corridor"]=review_north(scene)
    if "gym_north_apron" in metadata["stages"]:
        from north_apron_r14 import review_final as review_apron
        out["gym_north_apron"]=review_apron(scene)
    print("R14 road readback",len(out["roads"]),sum(r["points"]for r in out["roads"]),flush=True)
    out["stairs"]=geometry_stairs(scene,metadata["stages"]["building_touches"])
    print("R14 stairs readback",len(out["stairs"]["new_closed_components"]),flush=True)
    out["planting"]=foliage(scene,metadata["stages"]["planting"])
    out["palette"]=palette(scene)
    out["lighting"]=inherited_lighting(scene)
    out["road_pbr"]=road_materials()
    water=next(o for o in scene.objects if o.get("component_id")=="R10/LAKE/VOLUME")
    w=water_state(water)
    assert w==read(R12/"复核/保存母件验收.json")["water"]
    out["water"]=w
    assert digest(FINAL)==stamp and digest(BASE)==R13_HASH
    out["passed"]=True
    write(REPORTS/"样板保存件交叉验收.json",out)
    print("R14 SAMPLE PASS",stamp,out["planting"]["tested_leaf_and_stem_samples"],flush=True)

if __name__=="__main__":
    main()
