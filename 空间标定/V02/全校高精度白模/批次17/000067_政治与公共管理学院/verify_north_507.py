"""Reopen R02 and check the built north pier, window, and entrance relationships."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry import EAVE_Z, NORTH, V, VP, Z, lerp, local, world
from north_507 import DETAIL, STONE_TOP, WING
from verify_507 import bounds, index, require


def first_north_hit(tree, u, z, start, distance=2.0):
    q=tree.ray_cast(world(u,start,z),-V,distance)[0]
    if q is None:
        raise ValueError(f"No actual face at u={u:.4f} z={z:.4f}, starting v={start:.4f}")
    return local(*q)[1]


def check_piers(objects):
    foot_objects=[o for key,o in objects.items() if key.startswith("507-N-LOW-COURSE-")]
    foot,_=index(foot_objects)
    report=[]
    hit_count=0
    for i,item in enumerate(DETAIL["continuous_piers_u_m"],1):
        key=f"507-N-WING-{item['wing']}-CONTINUOUS-BRICK-PIER-{i:02}"
        obj=objects[key]
        geometry,_=index([obj])
        a,c=item["span_m"]
        u=(a+c)/2
        depth=item["depth_outside_bay_plane_m"]
        shape=bounds(obj)
        ranges=[STONE_TOP+.022,STONE_TOP+.242,Z[0]+.51,Z[0]+1.75,Z[0]+3.02,
                Z[1]-.088,Z[1]+.095,Z[1]+1.60,Z[2]-.087,Z[2]+.102,Z[2]+1.74,EAVE_Z-.337]
        sampled=[]
        for height in ranges:
            for fraction in (.12,.39,.62,.87):
                v=first_north_hit(geometry,lerp(a,c,fraction),height,WING.offset+.53)
                require(v-WING.offset>.068,f"Width of bonded masonry vanishes at {key} {height:.3f}")
                sampled.append(v-WING.offset)
                hit_count+=1
        foot_u=(a+c)/2
        start=world(foot_u,WING.offset+depth-.041,STONE_TOP+.065)
        bottom=foot.ray_cast(start,(0,0,-1),.195)[0]
        require(bottom is not None and abs(bottom.z-shape[2][0])<=.016,
                f"Pier does not connect to saved stone foot {key}")
        shaft=first_north_hit(geometry,u,EAVE_Z-.353,WING.offset+.55)
        cap=first_north_hit(geometry,u,EAVE_Z-.103,WING.offset+.55)
        require(cap-shaft>=.038 and cap-shaft<=.092,f"Eave brick corbelling lost at {key}")
        require(abs(shape[2][0]-STONE_TOP)<.007 and shape[2][1]>EAVE_Z-.077,
                f"Continuous top/end range not achieved for {key}")
        report.append({"component_id":key,"min_z_m":shape[2][0],"max_z_m":shape[2][1],
                       "shaft_width_m":c-a,"minimum_front_projection_m":min(sampled),
                       "maximum_front_projection_m":max(sampled),
                       "cap_outward_step_from_shaft_m":cap-shaft,
                       "foot_bearing_difference_m":abs(bottom.z-shape[2][0]),
                       "front_samples":len(sampled)})
    require(len(report)==10,"Ten full-height wing piers expected")
    return report,hit_count


def check_bays(model,objects):
    result=[]
    for open_ in model["openings"]:
        key=open_["id"]
        if not key.startswith("507-N-MAIN-WALL-") or "-CENTER_ABOVE-" in key:
            continue
        wall=open_["wall_id"]
        level=open_["level"]
        z=Z[int(level[-1])-1]
        u,v,_=local(*open_["section_xyz"])
        # Vary t slightly to hit the glazing rather than a central timber muntin.
        pane=index([objects[key+"-GLAZING"]])[0]
        opening=first_north_hit(pane,u+.128,z+1.424,WING.offset+.44)
        field=index([objects[wall],objects[wall+"-BAY-BRICKS"]])[0]
        face=first_north_hit(field,u,z+.308,WING.offset+.44)
        setback=face-opening
        require(.120<setback<.205,f"Insufficient saved window-well depth {key} ({setback})")
        interval=bounds(objects[key+"-SILL-AND-HEAD"])
        require(interval[0][1]-interval[0][0]<2.46,f"Sill extends beyond its locally shared bay {key}")
        require(interval[1][1]-WING.offset<.061, f"Sill projects in front of main pier row {key}")
        result.append({"opening_id":key,"glass_setback_behind_bay_m":setback,
                       "sill_and_head_width_m":interval[0][1]-interval[0][0],
                       "sill_front_from_bay_reference_m":interval[1][1]-WING.offset})
    require(len(result)==24,"Read eight wing windows per occupied level")
    frames=[]
    for k,o in objects.items():
        if k.endswith("-LOCAL-RECESSED-PANEL"):
            (low,hi),_,_=bounds(o)
            frames.append({"id":k,"width_m":hi-low})
            require(hi-low<2.33,"Shallow horizontal strip crosses a pier line")
    require(len(frames)==8,"Each upper spandrel is individually bounded")
    return result,frames


def check_door(model,objects):
    sample=next(row for row in model["openings"] if row["id"]=="507-N-STONE-ARCH")
    arch=index([objects["507-N-FLUSH-BRICK-ENTRY-ARCH"]])[0]
    plane_diffs=[]
    for p in (-.40,-.28,-.13,0.,.14,.31,.43):
        u=NORTH+sample["span_m"]*p
        inner=sample["top_z_m"]-sample["curve_rise_m"]*(2*p)**2
        vis=first_north_hit(arch,u,inner+.079,VP+.55)
        plane_diffs.append(vis-VP)
    require(max(plane_diffs)<.034 and min(plane_diffs)>-.017,"Entry arch must sit in facade plane")
    stone_key=objects["507-N-ENTRY-ARCH-EMBEDDED-KEY-AND-SPRING-STONES"]
    embedded=bounds(stone_key)[1]
    require(embedded[0]<VP-.107 and embedded[1]<VP+.042,"Spring ends or original keystone not embedded")
    glyphs=objects["507-N-ORIGINAL-NAME-KEYSTONE"]
    require(len(glyphs.data.vertices)>18,"Historic name needs retained editable lettering")
    timber=objects["507-N-DEEP-TIMBER-PORTAL-FIXED-SIDELIGHTS"]
    frame,_=index([timber])
    depths=[]
    for u in (NORTH-.81,NORTH+.81):
        v=first_north_hit(frame,u,Z[0]+1.276,VP+.540)
        setback=VP-v
        require(.48<setback<.59,f"Timber assembly no longer agrees with observed reveal {setback:.03f}")
        depths.append(setback)
    lamp=objects["507-N-SHORT-REVEAL-GLASS-GLOBE"]
    raise1,raise2=[bounds(objects[f"507-N-ENTRY-STEP-{k}"])[2][1] for k in (2,3)]
    toe=bounds(objects["507-N-ENTRY-STEP-3"])[1][1]
    require(abs(raise1-raise2-.149)<.004 and .77<toe-VP<.84,"Opposite steps not matching shorter north approach")
    # Demonstrate that the usable clear aperture runs under the flat soffit.
    all_shadows=index([objects[k] for k in (
        "507-N-PROJECTING-PORTAL-WALL-L1", "507-N-DEEP-DOOR-REVEAL",
        "507-N-DEEP-TIMBER-PORTAL-FIXED-SIDELIGHTS","507-N-DEEP-TIMBER-PORTAL-LEFT-OPEN",
        "507-N-DEEP-TIMBER-PORTAL-RIGHT-OPEN")])[0]
    clear_width_samples=[]
    for du in (-.34,-.17,0,.17,.34):
        for z_height in (.46,1.06,1.74):
            p=all_shadows.ray_cast(world(NORTH+du,VP+.45,Z[0]+z_height),-V,1.83)[0]
            require(p is None,"North threshold route blocked by a leaf or covering")
            clear_width_samples.append([du,z_height])
    roof_join=index([objects["507-N-ARCH-TO-FLAT-HOOD-CONTINUITY"]])[0]
    above_soffit_hits=[]
    for du in (-.78,-.42,0.,.41,.77):
        for h in (2.39,2.49,2.56):
            v=first_north_hit(roof_join,NORTH+du,Z[0]+h,VP+.35)
            require(VP-.28<v<VP-.18,"A bright pass-through remains above the flat entrance ceiling")
            above_soffit_hits.append(VP-v)
    stone_upper=bounds(objects["507-N-SECOND-LEVEL-ARCH-WINDOW-EMBEDDED-KEYSTONE"])[1]
    require(stone_upper[0]<VP-.117 and stone_upper[1]<VP+.038,"Second-floor keystone not embedded")
    upper=index([objects["507-N-REVISED-PORCH-L2-WINDOW-3-GLAZING"]])[0]
    upper_setback=VP-first_north_hit(upper,NORTH+.28,Z[1]+2.599,VP+.44)
    require(.235<upper_setback<.287,"Upper segmental transom lacks the saved reveal depth")
    return {"name":"507 north historic entrance","arched_masonry_front_relief_m":plane_diffs,
            "closed_wall_above_flat_hood_samples":above_soffit_hits,
            "upper_center_transom_glass_setback_m":upper_setback,
            "upper_center_window_keystone_v_bounds_m":stone_upper,
            "key_and_spring_stones_v_bounds_m":embedded,"keystone_has_editable_glyphs":True,
            "timber_sidelight_setback_m":depths,"door_clearance_samples":len(clear_width_samples),
            "outer_stone_step_top_z_m":[raise1,raise2],"outer_step_total_reach_m":toe-VP,
            "circular_shade":lamp.name,"north_entry_route_in_manifest":
                any(row["id"]=="SOUTH-HALL-THROUGH-NORTH-ENTRY" for row in model["paths"])}


def main():
    file=ROOT/"model.blend"
    model=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    bpy.context.view_layer.update()
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects}
    piers,tests=check_piers(objects)
    windows,panels=check_bays(model,objects)
    door=check_door(model,objects)
    result={"passed":True,"model_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
            "north_wing_continuous_piers":piers,"north_pier_face_sightline_count":tests,
            "north_wing_recessed_windows":windows,"short_window_spandrel_panels":panels,
            "north_entrance_from_saved_mesh":door}
    (ROOT/"north_facade_check.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"passed":True,"north_piers":len(piers),"sightlines":tests,"windows":len(windows),
                      "bounded_lintels":len(panels),"portal_sidelight_setback_m":door["timber_sidelight_setback_m"]}))


if __name__=="__main__":
    main()
