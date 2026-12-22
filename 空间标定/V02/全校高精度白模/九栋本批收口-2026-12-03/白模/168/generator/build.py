"""Reconstruct the residential white model from frozen data and measured evidence tables."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from circulation import edge_rails,flights,floor_path,lifts,path,stair_stations
from envelope import envelope,porch,roof
from fitout import Household,public_lobby
from geom import Assembly,Project,contains,rectangle
from layout import Frame,PROFILES,lift_boxes,occupied_plates,suite_list
from grade import Site
from lift_fitout_168 import LCD_DIAGONAL_M, SOURCE, STONE_FINISH_M, STEEL_FACE_M, WORK_NOTICE


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def configure(P):
    scene=P.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.view_settings.view_transform="Standard"
    scene.render.image_settings.file_format="PNG"
    scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new("Overcast neutral context")
    scene.world.color=(.878,.888,.894)
    w=scene.display.shading
    w.light="STUDIO"
    w.studio_light="studio.sl"
    w.color_type="MATERIAL"
    w.background_type="WORLD"
    w.show_cavity=True
    w.cavity_type="BOTH"
    w.cavity_ridge_factor=.61
    w.cavity_valley_factor=1.14
    w.curvature_ridge_factor=.79
    w.curvature_valley_factor=.56
    w.show_shadows=False
    scene.display.render_aa="16"
    group=P.group("Documentation cameras and frozen ground context",scene.collection)
    data=bpy.data.cameras.new("Review camera optics")
    camera=bpy.data.objects.new("Review camera",data)
    group.objects.link(camera)
    camera.data.clip_start=.03
    camera.data.clip_end=640.
    camera.data.type="ORTHO"
    camera.data.ortho_scale=82.
    camera.location=P.frame.world(-72,-94,62)
    camera.rotation_euler=(Vector(P.frame.world(33,15,22))-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    return group


def circulation_paths(P,s,k,z,units):
    stem=f"L{k}_"
    paths=[]
    if s.number=="168":
        if k<=s.center_end:
            paths.append(floor_path(stem+"full_cross_gallery",k,z,((3.9,s.spine),(63.85,s.spine)),.32))
        else:
            for leg,(a,b) in enumerate(((12.1,25.9),(43.89,57.75)),1):
                paths.append(floor_path(stem+f"isolated_upper_wing{leg}_cross_gallery",k,z,((a,s.spine),(b,s.spine)),.29))
        reaches=((18.72,2.37,29.19),(51.17,2.40,29.05))
        for ix,(x,y0,y1) in enumerate(reaches):
            paths.append(floor_path(stem+f"wing_{ix+1}_north_south_passage",k,z,((x,y0),(x,s.spine),(x,y1)),.28))
            a,b,yy=stair_stations(s.cores[ix])
            paths.append(floor_path(stem+f"core_{ix+1}_stair_front_landing",k,z,((x,yy),(a,yy),(b,yy)),.26))
    else:
        paths.append(floor_path(stem+"cross_gallery",k,z,((4.4,s.spine),(46.,s.spine)),.28))
        for ix,x in enumerate(s.branches):
            paths.append(floor_path(stem+f"wing_{ix+1}_passage",k,z,((x,3.65),(x,15.97),(x,s.spine)),.27))
            a,b,yy=stair_stations(s.cores[ix])
            paths.append(floor_path(stem+f"core_{ix+1}_stair_front_landing",k,z,
                         ((x,s.spine),(x,yy),(a,yy),(b,yy)),.23))
    for unit in units:
        a,b,h=unit.entrance(z)
        if unit.side in ("east","west"):
            x=min(s.branches,key=lambda q:abs(q-a))
            head=(x,b)
        else:
            head=(a,s.spine)
        paths.append(floor_path(stem+unit.id+"_route_from_hall",k,z,(head,(a,b)),.205,"room_approach"))
    return paths


def edit_contact_report(P,s,foundation,entry):
    if s.number=="168":
        rows=(("west_outside_wall",-.53,14.37),("east_outside_wall",67.63,14.64),
              ("southwest_foot",12.15,-.44),("northeast_foot",44.16,32.45),
              ("center_north_foot",34.58,15.22))
    else:
        rows=(("west_outside_wall",-.52,12.2),("east_outside_wall",49.13,13.5),
              ("southwest_foot",3.21,-.50),("northeast_foot",43.62,26.45),
              ("court_return_foot",24.68,15.13))
    out=[]
    for key,x,y in rows:
        z=foundation.surface(x,y)
        if z is None:
            raise ValueError(f"Ground display out of support range: {key} {x} {y}")
        out.append({"id":key,"xyz":P.frame.world(x,y,z)})
    out.extend({"id":key,"xyz":P.frame.world(*row)} for key,row in
               (("street",entry[0]),("first_riser",entry[21]),("upper_landing",entry[-2])))
    return out


def build(root,n,envelope_only=False):
    s=PROFILES[n]
    source=read(root/"campus_input.json")
    frame=Frame(source["frozen_plan"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=f"SYSU South Campus Dormitory {n} Reconstructed"
    P=Project(frame,source,scene)
    diag=configure(P)
    site=P.group("Building-supported site and entry",P.root)
    roofs=P.group("Recessed and high roof assemblies",P.root)
    grade=Site(P,s,root/"terrain_input.json.gz")
    grade.terrain(site,diag)
    grade.footing(site)
    initial=grade.direct_entry(site)
    porch(P,site,s,s.floor)
    roof(P,roofs,s)
    routes=[]
    rooms=[]
    units_report=[]
    contact=edit_contact_report(P,s,grade,initial)
    rises=lift_boxes(s)
    for k in range(1,s.levels+1):
        z=s.z(k)
        top=(s.z(k+1) if k<s.levels else s.main_roof)-.227
        container=P.group(f"L{k}",P.root)
        ext=P.group(f"L{k} Loadbearing slabs and outer envelope",container)
        groups=occupied_plates(P,s,k)
        for ix,ring in enumerate(groups,1):
            slots=[rectangle(*q) for q in (*s.cores,*rises) if k>1 and
                   contains(ring,((q[0]+q[2])/2,(q[1]+q[3])/2))]
            slab=Assembly()
            slab.slab(ring,slots,z-.227,z,"floor")
            P.emit(f"L{k}_actual_plate_{ix}",ext,slab,"floor",walk="support",anchor=True,
                   source=s.source+"-DESIGN")
        unit_list=suite_list(s,k)
        homes,sockets=envelope(P,ext,s,k,groups,z,top,unit_list)
        if envelope_only:
            continue
        rooms.extend(homes)
        ins=P.group(f"L{k} Connected apartment rooms and circulation",container)
        routes.extend(circulation_paths(P,s,k,z,unit_list))
        edge_rails(P,ins,s,k,z)
        lifts(P,ins,s,k,z,top,rises)
        if k<s.levels:
            for idx in range(2):
                routes.append(flights(P,ins,s,k,idx,z,s.z(k+1)))
        rooms.extend(public_lobby(P,ins,s,k,z,top))
        for spec in unit_list:
            fit_group=P.group(f"L{k} {spec.id} {spec.beds} bed suite",ins)
            r,q=Household(P,fit_group,s,k,spec,z,top,sockets.get(spec.id)).interior()
            units_report.append({"id":f"L{k}_{spec.id}","level":f"L{k}","capacity":spec.beds,
                  "suite_envelope":spec.bounds,"occupied_plan_box_area_m2":spec.width*spec.depth,
                  "source_kind_for_people":"documented",
                  "plan_placement":"inferred","source_ids":[s.source+"-FIT",s.source+"-DESIGN"],
                  "children":[v["id"] for v in r]+[f"L{k}_{spec.id}_balcony"]})
            for v in homes:
                if v["id"]==f"L{k}_{spec.id}_balcony":
                    v["center_local"]=list(sockets[spec.id][3])
            rooms.extend(r)
            routes.extend(q)
    if not envelope_only:
        px,py=s.entry
        routes.append(path("continuous_campus_street_to_main_gallery",1,
                           [*initial,(px,s.spine,s.floor)],.235,"entry"))
    for p in routes:
        p["points"]=[frame.world(*q) for q in p["points"]]
    outline=source["frozen_plan"]
    model={
       **P.ids,"coordinates":source["coordinates"],"scene":scene.name,"collection":"Campus_Model",
       "building_number":s.number,"design_ground_outline":outline,
       "geometry_design_variant":{"source_plan":"frozen_r001_ground_plan",
               "id":f"{n}-dorms-northwest-visual-candidate","state":"inferred",
               "exterior_evidence":{"north_upper":s.source+"-QA-NW-2024",
                                    "west_upper":s.source+"-QA-NW-2024",
                                    "roof_partial":s.source+"-QA-NW-2024",
                                    "east":"inferred", "south":"inferred"},
               "entry_state":"inferred","interior_layout_state":"inferred",
               "height_selection":s.source+"-HEIGHT"},
       "reconstruction_frame":frame.manifest(),"envelope_only":envelope_only,
       "geometry_planes":{"main_roof_z_m":s.main_roof,
               "lower_bridge_roof_z_m":s.z(s.center_end+1) if n=="168" else None,
               "rim_top_z_m":s.main_roof+s.parapet,"floor_count_display":s.levels},
       "levels":[{"id":f"L{k}","floor_z_m":s.z(k),"state":"inferred","source_ids":[s.source+"-HEIGHT"]}
                 for k in range(1,s.levels+1)],
       "control_points":P.controls,"openings":P.openings,"rooms":rooms,"paths":routes,
       "suite_configuration":units_report,"site_contacts":contact,"site_display":grade.terrain_change,
       "site_surface_component_ids":["view_grade_local_closed_transition","entrance_stone_forecourt_plane"]
    }
    if n=="168":
        model["lift_reference"]={
            "source_id":"D168-LIFT-040","state":"documented_procurement_reference",
            "shaft_clear_xy_m":[2.20,2.20],"landing_clear_width_m":.90,
            "elevator_stops_each":9,"documented_travel_reference_m":24.,
            "display_travel_m":round(s.z(s.levels)-s.z(1),3),
            "plan_placement_and_building_absolute_elevation":"inferred",
           "cabin_fitout": {
                "requirement_source_id": SOURCE, "works_notice_source_id": WORK_NOTICE,
                "variant": "168-2026-cabin-finish-controls-candidate",
                "period": "replacement program announced 2026-07-14",
                "modeled_cars": ["L1_west_lift", "L1_east_lift"],
                "interior_lcd_active_minimum_diagonal_m": LCD_DIAGONAL_M,
                "artificial_marble_minimum_thickness_m": STONE_FINISH_M,
                "s304_control_panel_minimum_face_thickness_m": STEEL_FACE_M,
                "dimension_basis": "documented procurement minima",
                "exact_installed_product_layout_and_as_built_geometry": "inferred",
                "display_configuration": "static model with closed landing doors"
            }
        }
    (root/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                                   encoding="utf-8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--number",required=True,choices=tuple(PROFILES))
    cli.add_argument("--envelope-only",action="store_true")
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    build(opts.root.resolve(),opts.number,opts.envelope_only)

