"""Build the geo-referenced, editable white model of SYSU South Campus 371."""
import gzip
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from alumni_geometry import Grade, Project
from alumni_shell import floor_and_porches, full_exterior
from alumni_roof import roof
from alumni_fitout import fit_out

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write(name,data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def route_information(model,grade):
    elevations=model.z
    floor=model.f
    paths=model.spec["planned_paths_uv"]
    edited={
        "west_to_hall":[(-11.4,8.19,grade.approach_top(-11.4)),(-8.2,8.19,grade.approach_top(-8.2)),
                       (-5.3,8.19,grade.approach_top(-5.3)),(-3.61,8.19,elevations["west_walk_end"]),
                       (-3.31,8.19,elevations["west_step_1"]),(-2.98,8.19,elevations["west_deck"]),
                       (-.46,8.19,elevations["west_deck"]),(-.075,8.19,floor),
                       (.48,8.19,floor),(3.50,8.19,floor),(6.26,8.21,floor),(7.10,8.21,floor)],
        "hall_to_north":[(12.1,10.45,floor),(14.87,10.45,floor),(14.87,12.16,floor),
                         (14.87,12.54,9.456),(14.87,13.11,grade.height(14.87,13.11))],
        "hall_to_porch":[(7.10,8.21,floor),(7.10,4.2,floor),(9.50,4.2,floor),
                         (9.50,2.72,floor),(9.50,2.40,elevations["porch"]),
                         (9.50,1.28,elevations["porch"]),(9.50,.19,elevations["porch"]),
                         (9.50,-.22,9.428),(9.50,-.85,grade.height(9.50,-.85))],
    }
    for key in ("foyer_to_gallery","foyer_to_lounge","foyer_to_pantry","hall_to_wc"):
        edited[key]=[(x,y,floor) for x,y in paths[key]]
    labels={"west_to_hall":"West campus walk, steps and porch deck to indoor salon",
            "hall_to_north":"Side door and north step","hall_to_porch":"Inside to south porch and lawn"}
    return [
        dict(id=name,level="L1",points=[model.world(point) for point in points],
             clearance_m=.22 if name=="west_to_hall" else .178,label=labels.get(name,name))
        for name,points in edited.items()]

def site_contacts(p,g):
    exterior=[
        ("west-wall-foot",-.13,3.50),("north-wall-foot",7.89,p.d+.17),
        ("east-wall-foot",p.w+.15,7.89),("south-wall-foot",3.2,-.16),
        ("northeast-wall-return",p.w+.11,p.d+.15),("southeast-pier-ground",p.w+.10,.31)]
    values=[dict(id=key,xyz=p.world((x,y,g.height(x,y)))) for key,x,y in exterior]
    for key,position in [
        ("west-approach",(-5.30,8.19,g.approach_top(-5.30))),("west-lower-step",(-3.62,8.19,9.24)),
        ("west-upper-step",(-3.31,8.19,9.37)),("west-deck",(-2.00,8.19,9.50)),
        ("west-door-threshold",(-.074,8.19,p.f)),("south-porch-step",(9.50,-.23,9.428)),
        ("north-secondary-step",(14.87,p.d+.20,9.456)),
        ("south-colonnade-platform-support",(11.70,.40,9.51)),
    ]:
        values.append(dict(id=key,xyz=p.world(position)))
    return values

def reference_views(p):
    contacts = {
        "south":((p.w*.5,-31,13.55),(p.w*.5,p.d/2,12.12),23.2),
        "east":((p.w+31,p.d*.5,13.55),(p.w*.5,p.d/2,12.12),20.0),
        "north":((p.w*.5,p.d+31,13.5),(p.w*.5,p.d/2,12.12),23.2),
        "west":((-31,p.d*.5,13.55),(p.w*.5,p.d/2,12.12),20.0),
        "exterior":((-26,-24,23.8),(p.w*.45,p.d*.40,11.99),26.5),
    }
    from mathutils import Vector
    for name,(position,target,scale) in contacts.items():
        data=bpy.data.cameras.new("371 "+name.title()+" camera")
        data.type="ORTHO";data.ortho_scale=scale
        obj=bpy.data.objects.new("371 Camera "+name,data)
        p.diagnostics.objects.link(obj)
        obj.location=p.world(position)
        obj.rotation_euler=(Vector(p.world(target))-obj.location).to_track_quat("-Z","Y").to_euler()
        if name=="exterior":
            p.scene.camera=obj
    p.scene.world=bpy.data.worlds.new("White model neutral world")
    p.scene.world.use_nodes=True
    p.scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.63,.66,.685,1)
    p.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.55
    for name,position,target,power,size in (
        ("Key",(-10,-8,26),(p.w*.45,p.d*.4,10),2600,11),
        ("Fill",(16,22,24),(p.w*.55,p.d*.55,10),1750,15),
    ):
        data=bpy.data.lights.new("371 "+name,"AREA")
        data.energy=power;data.shape="DISK";data.size=size
        obj=bpy.data.objects.new("371 "+name,data)
        p.diagnostics.objects.link(obj)
        obj.location=p.world(position)
        obj.rotation_euler=(Vector(p.world(target))-obj.location).to_track_quat("-Z","Y").to_euler()

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec=read(ROOT/"腔体与通行草图.json")
    campus=read(ROOT/"campus_input.json")
    with gzip.open(ROOT/campus["context_terrain"],"rt",encoding="utf-8") as handle:
        terrain=json.load(handle)
    model=Project(campus,spec)
    grade=Grade(model,terrain)
    print("GRADE",flush=True)
    terrain_checks=grade.make()
    print("SHELL",flush=True)
    floor_and_porches(model,grade)
    full_exterior(model)
    print("ROOF",flush=True)
    roof(model)
    print("INTERIOR",flush=True)
    fit_out(model)
    reference_views(model)
    bpy.context.view_layer.update()
    anchors=[
        ("l1-slab",6),
        ("south-pier-3",4),
        ("wall-north",0),
        ("roof-west-deck",2),
        ("west-step-upper",5),
    ]
    control=[
        dict(component_id=key,vertex_index=i,expected_xyz=model.world(tuple(model.components[key].data.vertices[i].co)))
        for key,i in anchors]
    rooms=[dict(id=row["id"],level="L1",name=row["name"],use=row["use"],state="inferred",
                basis=row["basis"],polygon_uv=row["polygon_uv"],fixture_ids=model.rooms[row["id"]])
           for row in spec["rooms"]]
    manifest={k:campus[k] for k in ("part_id","entity_id","geometry_revision","osm_id")}
    manifest.update(display_revision=spec["display_revision"],campus_building_number=371,
                    scene=model.scene.name,collection="Campus_Model",coordinates=campus["coordinates"],
                    levels=[dict(id="L1",floor_z_m=model.f,state="inferred",floor_count_state="documented",
                                 source_ids=["HERITAGE-P74-MAP"])],rooms=rooms,control_points=control,
                    paths=route_information(model,grade),site_contacts=site_contacts(model,grade),
                    display_dimensions_and_plan=json.loads((ROOT/"同坐标轮廓量读.json").read_text(encoding="utf-8-sig")),
                    roof_heights={"eave":model.z["eave_cover"],"ridge":model.z["ridge"],
                                  "highest":model.z["tall_vent"],"physical_measurement":None},
                    open_door_leaf_state="Both west entry leaves open, inner and side doors open at the saved file state.",
                    exclusions="The west terrace canopy pictured in the fund-881 proposal remains an unverified alternate.")
    surface=model.components["site-grade"]
    u0,v0,_=surface.data.vertices[0].co
    u1,v1,_=surface.data.vertices[-1].co
    manifest["terrain_display"]={
        "component_id":"site-grade",
        "replacement_boundary_v01_xy":[list(model.world((u,v,0)))[:2] for u,v in
                                        [(u0,v0),(u1,v0),(u1,v1),(u0,v1),(u0,v0)]],
        "neighbor_id":"SYSU-SC-DRAFT-PART-000278",
        "neighbor_site_component_id":"site-local-adjustment",
        "composition_entry":"assemble_grade.py",
    }
    for key,cid in (
        ("roof_ridge_tile_saved_m","roof-main-ridge-cap"),
        ("tall_stack_saved_m","roof-stack-1-cap"),
        ("short_stack_saved_m","roof-stack-2-cap"),
    ):
        obj=model.components[cid]
        manifest["roof_heights"][key]=max((obj.matrix_world@vertex.co).z for vertex in obj.data.vertices)
    bpy.context.preferences.filepaths.save_version=0
    model.scene.render.engine="BLENDER_WORKBENCH"
    model.scene.render.resolution_x=1500;model.scene.render.resolution_y=1080
    model.scene.render.resolution_percentage=100
    model.scene.display.shading.light="STUDIO"
    model.scene.display.shading.color_type="MATERIAL"
    model.scene.display.shading.show_cavity=True
    model.scene.display.shading.cavity_type="BOTH"
    model.scene.display.shading.show_shadows=True
    model.scene.display.shading.show_specular_highlight=False
    model.scene.display.shading.background_type="WORLD"
    model.scene.world.color=(.68,.70,.72)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_location=model.world((model.w*.5,model.d*.5,12.3))
                area.spaces.active.region_3d.view_distance=32
                area.spaces.active.shading.color_type="MATERIAL"
    write("model.json",manifest)
    write("场地接合设计量.json",terrain_checks)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print(f"Saved {len(model.components)} stable mesh components",flush=True)

if __name__=="__main__":
    main()

