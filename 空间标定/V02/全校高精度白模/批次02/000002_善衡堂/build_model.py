"""Save Blender geometry and render consistent exterior, room and section views."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def basis_of(data):
    x,y=data["basis"]["origin_xy"]
    u=data["basis"]["local_east"]
    v=data["basis"]["local_north"]
    return Matrix(((u[0],v[0],0.,x),(u[1],v[1],0.,y),(0.,0.,1.,0.),(0.,0.,0.,1.)))


def cameras(levels):
    out={
        "exterior":((-77,-43,52),(-20.85,16.76,20.95),86.0,(1500,945),None),
        "west":((-103,17.33,22.64),(-25.0,17.33,22.64),56.3,(1500,770),None),
        "east":((77,17.32,22.61),(-22.0,17.32,22.61),56.3,(1500,770),None),
        "south":((-22,-95,22.72),(-22,22.0,22.72),50.5,(1450,870),None),
        "north":((-22,99,22.83),(-22,17.0,22.83),50.5,(1450,870),None),
        "wall_site":((-59.1,10.68,23.42),(-34.18,18.6,14.37),27.6,(1440,900),None),
        "front_entrance":((-54.20,18.54,24.87),(-35.68,18.54,15.53),22.40,(1440,920),None),
        "entrance_threshold":((-31.69,18.48,13.95),(-36.64,18.55,12.58),None,(1400,875),21.),
        "east_courtyard":((17.21,18.73,24.60),(-21.46,18.43,14.51),35.38,(1450,940),None),
        "east_aerial":((59.8,22.0,51.2),(-20.72,17.58,20.62),70.30,(1500,980),None),
        "roof":((-56,38.5,78),(-18.9,18.9,22.0),62.0,(1450,1030),None),
        "guardian_south":((-42.93,11.65,13.07),(-40.03,12.69,12.43),None,(1110,950),34.5),
        "guardian_north":((-42.87,24.51,13.03),(-40.02,23.69,12.45),None,(1110,950),34.5),
        "section":((-85.0,13.1,49.2),(-23.0,17.49,21.2),59.8,(1500,1100),None),
        "section_south":((-77.7,17.52,42.4),(-14.35,17.56,21.1),58.9,(1500,1100),None),
        "stairs_section":((-50.1,10.71,31.3),(-33.12,31.9,22.8),28.4,(1350,1090),None),
        "interior":((-27.08,2.66,14.10),(-10.59,-1.95,13.95),None,(1440,920),20.5),
        "S201":((-26.94,2.78,18.04),(-11.09,-2.12,17.77),None,(1400,870),21.3),
        "S109":((-42.54,2.79,14.08),(-36.40,-.36,13.37),None,(1400,870),20.9),
        "S412":((-27.08,3.13,24.88),(-22.65,-1.72,24.54),None,(1250,850),20.3),
        "S502":((-26.97,3.14,28.22),(-22.75,-1.68,27.94),None,(1250,850),20.2),
        "foyer_stair":((-33.61,15.46,14.52),(-29.75,23.17,15.33),None,(1400,930),18.6),
        "office_N218":((-17.98,36.89,17.78),(-18.79,40.99,17.29),None,(1250,850),18.9),
    }
    for i,rec in enumerate(levels):
        name=rec["id"]
        z=rec["floor_z_m"]
        x,y=(-22.0,17.59) if i<5 else (-22.77,35.54)
        out["floor_"+name]=((x,y,z+64),(x,y,z),62.2 if i<5 else 40.,(1500,1390) if i<5 else (1350,930),None)
    return out


def create_camera(scene,group,basis,name,params):
    location,target,scale,res,lens=params
    camera=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,camera)
    group.objects.link(obj)
    obj.location=basis@Vector(location)
    if location[:2]==target[:2]:
        obj.rotation_euler=basis.to_quaternion().to_euler()
    else:
        obj.rotation_euler=((basis@Vector(target))-obj.location).to_track_quat("-Z","Y").to_euler()
    camera.clip_start=.042
    camera.clip_end=1300
    if scale:
        camera.type="ORTHO"
        camera.ortho_scale=scale
    else:
        camera.lens=lens
    obj["dimensions_px"]=list(res)


def materials(palette):
    mat={}
    for name,color in palette.items():
        x=bpy.data.materials.new(name)
        x.diffuse_color=(*color,1.)
        x.use_nodes=True
        shader=x.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value=(*color,1.)
        shader.inputs["Roughness"].default_value=.62
        if name=="glass":
            shader.inputs["Base Color"].default_value=(.84,.902,.875,1.)
            shader.inputs["Transmission Weight"].default_value=.965
            shader.inputs["Roughness"].default_value=.073
            shader.inputs["IOR"].default_value=1.47
            x.diffuse_color=(.69,.74,.71,.42)
        mat[name]=x
    return mat


def attributes(obj,row,data):
    obj["part_id"]=data["part_id"]
    obj["entity_id"]=data["entity_id"]
    obj["geometry_revision"]=data["geometry_revision"]
    obj["component_id"]=row["id"]
    obj["role"]=row["role"]
    obj["evidence_state"]=row["state"]
    obj["source_ids_json"]=json.dumps(row["sources"],ensure_ascii=False)
    obj["level_id"]=row.get("level","shell")
    obj["display_layer"]="independent_white_model"
    if row.get("room"):
        obj["room_id"]=row["room"]
    if row.get("walk"):
        obj["walk_role"]=row["walk"]
    for key,value in row.get("extras",{}).items():
        obj[key]=value


def surface_mesh(row,collection,basis,palette,data):
    base=bpy.data.meshes.new(row["id"])
    base.from_pydata(row["vertices"],[],row["faces"])
    base.update()
    for m in row.get("surface_materials",[row["material"]]):
        base.materials.append(palette[m])
    if row.get("face_materials"):
        base.polygons.foreach_set("material_index",row["face_materials"])
    if row["smooth"]:
        base.polygons.foreach_set("use_smooth",[True]*len(base.polygons))
    obj=bpy.data.objects.new(row["id"],base)
    collection.objects.link(obj)
    obj.matrix_world=basis
    attributes(obj,row,data)
    if row.get("extras",{}).get("weld_voxels"):
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        base.remesh_voxel_size=float(row["extras"]["weld_voxels"])
        bpy.ops.object.voxel_remesh()
        smoothed=obj.modifiers.new("Stone surface tooling","SMOOTH")
        smoothed.factor=.57
        smoothed.iterations=4
        bpy.ops.object.modifier_apply(modifier=smoothed.name)
        obj.data.polygons.foreach_set("use_smooth",[True]*len(obj.data.polygons))
        if not obj.data.materials:
            obj.data.materials.append(palette[row["material"]])
        obj.select_set(False)


def writing(collection,basis,palette,data):
    fontfile=Path("C:/Windows/Fonts/simkai.ttf")
    font=bpy.data.fonts.load(str(fontfile),check_existing=True) if fontfile.is_file() else None
    if not font:
        raise FileNotFoundError("KaiTi font is needed to create the Chinese architectural plaque meshes")
    signs=[(f"foyer.name_text_{i+1}",character,(-37.991,17.51+1.082*i,19.583),.300)
           for i,character in enumerate("善衡堂")]
    signs.extend((f"foyer.west_identity_{i+1}",character,(-37.155,29.08,30.63-.58*i),.415)
                 for i,character in enumerate("管理学院"))
    for name,message,center,size in signs:
        curve=bpy.data.curves.new(name,"FONT")
        curve.body=message
        curve.font=font
        curve.size=size
        curve.extrude=.009
        curve.bevel_depth=.0011
        curve.align_x="CENTER"
        curve.align_y="CENTER"
        spr=bpy.data.objects.new(name,curve)
        collection.objects.link(spr)
        local=Matrix.Translation(center)@Matrix.Rotation(-math.pi/2,4,"Z")@Matrix.Rotation(math.pi/2,4,"X")
        spr.matrix_world=basis@local
        bpy.context.view_layer.objects.active=spr
        spr.select_set(True)
        bpy.ops.object.convert(target="MESH")
        spr.data.materials.append(palette["sign"])
        attributes(spr,{"id":name,"role":"sign","state":"photo_estimated","sources":["SH-WEST","SH-WCLOSE"]},data)
        spr.select_set(False)
    if font.users==0:
        bpy.data.fonts.remove(font)


def configure(scene):
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene.unit_settings.length_unit="METERS"
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.display.render_aa="32"
    scene.view_settings.exposure=0.
    scene.world.color=(.257,.274,.259)
    style=scene.display.shading
    style.light="STUDIO"
    style.studio_light="outdoor.sl"
    style.color_type="MATERIAL"
    style.show_shadows=True
    style.show_cavity=True
    style.cavity_type="BOTH"
    style.curvature_ridge_factor=1.26
    style.curvature_valley_factor=.91
    style.cavity_ridge_factor=1.27
    style.cavity_valley_factor=1.20
    style.show_specular_highlight=True
    style.background_type="WORLD"
    scene.display.light_direction=(-.412,-.491,.768)
    scene.display.shadow_shift=.067
    scene.display.shadow_focus=.40


def build():
    data=read("model.json")
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as f:
        raw=json.load(f)
    if raw["part_id"]!=data["part_id"]:
        raise ValueError("Model and mesh payload have distinct identity")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=data["scene"]
    scene["part_id"]=data["part_id"]
    scene["geometry_revision"]=data["geometry_revision"]
    scene["world_crs"]="EPSG:32649 local V01 scene"
    scene["vertical_datum"]="EGM2008 display only"
    if not scene.world:
        scene.world=bpy.data.worlds.new("Neutral studio surroundings")
    configure(scene)
    bpy.context.preferences.filepaths.save_version=0
    basis=basis_of(data)
    palette=materials(raw["palette"])
    campus=bpy.data.collections.new("Campus_Model")
    scene.collection.children.link(campus)
    collections={}
    for row in raw["rows"]:
        level=row["level"]
        if level not in collections:
            sub=bpy.data.collections.new({"shell":"Exterior and roofs","site":"Local display landscape"}.get(level,level))
            campus.children.link(sub)
            collections[level]=sub
        surface_mesh(row,collections[level],basis,palette,data)
    writing(collections["shell"],basis,palette,data)
    studies=bpy.data.collections.new("Proof Cameras")
    scene.collection.children.link(studies)
    configured=cameras(data["levels"])
    for name,param in configured.items():
        create_camera(scene,studies,basis,name,param)
    scene.camera=bpy.data.objects["exterior"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                area.spaces.active.region_3d.view_location=basis@Vector((-20.85,16.76,19.1))
                area.spaces.active.region_3d.view_distance=84
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"))


def clip(objects,basis,axis,split,keep_positive):
    """Clip render-only copies. All native scene objects remain editable after render."""
    altered=[]
    vector=basis.to_3x3().col[axis]
    pin=[0,0,0]
    pin[axis]=split
    point=basis@Vector(pin)
    for ob in objects:
        if ob.hide_render:
            continue
        coords=[(ob.matrix_world@Vector(p)-point).dot(vector) for p in ob.bound_box]
        if (min(coords)>=-1e-6 if keep_positive else max(coords)<=1e-6):
            continue
        if (max(coords)<0. if keep_positive else min(coords)>0.):
            ob.hide_render=True
            continue
        raw=ob.data
        cut=raw.copy()
        frame=ob.matrix_world.inverted()
        work=bmesh.new()
        work.from_mesh(cut)
        elems=list(work.verts)+list(work.edges)+list(work.faces)
        cut_geometry=bmesh.ops.bisect_plane(work,geom=elems,dist=.0001,plane_co=frame@point,
                              plane_no=frame.to_3x3()@vector,
                              clear_inner=keep_positive,clear_outer=not keep_positive)
        cut_edges=[edge for edge in cut_geometry["geom_cut"]
                   if isinstance(edge,bmesh.types.BMEdge) and edge.is_valid and edge.is_boundary]
        if cut_edges:
            bmesh.ops.holes_fill(work,edges=cut_edges,sides=0)
        work.to_mesh(cut)
        work.free()
        ob.data=cut
        altered.append((ob,raw,cut))
    return altered


def lit_study(scene,basis,name):
    rigs={
        "interior":[((-15,-4,15.05),(-9,-1,13.9),305,6.),((-19,1.2,13.17),(-16,-3,15.6),165,3.4),
                    ((-11,1.34,15.17),(-15,-4,13.2),223,3.1),((-25,-1.23,15.22),(-24,-.27,12.80),165,5.1)],
        "S201":[((-19.1,-1.47,18.95),(-12,-2,16.3),330,6.),((-21,1.75,17.0),(-15,-2,19.43),171,3.8),
                ((-10.76,-2.41,19.08),(-14,1.2,17.5),156,4.1)],
        "S109":[((-40,-.5,15.6),(-37.5,-1.5,12.6),218,3.4),((-35.6,1.3,13.7),(-37,0,15.8),132,3.2)],
        "entrance_threshold":[((-35.88,17.87,17.47),(-35.22,18.4,12.07),398,4.3),
                              ((-30.55,15.86,14.0),(-35.2,18.6,12.7),209,4.),((-39.45,19.4,17.38),(-34,18,14),215,3.6)],
        "foyer_stair":[((-32.8,22.8,18.14),(-29.2,22.1,14),385,4.5),((-31.25,17.66,14.5),(-29.4,21.2,18.4),150,3.5)],
        "guardian_south":[((-42.74,10.89,15.44),(-40.02,12.72,12.19),395,3.02),
                           ((-41.03,15.71,13.59),(-40.02,12.72,12.21),130,3.35)],
        "guardian_north":[((-42.52,21.49,15.38),(-39.95,23.46,12.21),372,2.92),
                           ((-41.08,26.94,13.68),(-40.1,23.71,12.35),159,3.22)],
    }[name]
    group=bpy.data.collections.new("Temporary inspection lighting")
    scene.collection.children.link(group)
    for i,(xyz,look,power,size) in enumerate(rigs,1):
        light=bpy.data.lights.new(f"Proof area {i}","AREA")
        light.energy=power
        light.size=size
        obj=bpy.data.objects.new(light.name,light)
        group.objects.link(obj)
        obj.location=basis@Vector(xyz)
        obj.rotation_euler=((basis@Vector(look))-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.samples=15
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.render.threads_mode="FIXED"
    scene.render.threads=6
    scene.view_settings.exposure=-.15
    scene.world.use_nodes=True
    background=scene.world.node_tree.nodes.get("Background")
    background.inputs[0].default_value=(.686,.702,.691,1.)
    background.inputs[1].default_value=.35
    return group


def crop_ray_context(objects,basis,name):
    boundaries={
        "interior":(-28.93,-5.2,-8.81,5.25,11.72,16.26),
        "S201":(-29.0,-5.2,-8.87,5.20,15.72,19.83),
        "S109":(-45.0,-28.9,-6.20,5.18,11.70,16.31),
        "entrance_threshold":(-46.12,-26.0,9.13,28.04,11.40,20.02),
        "foyer_stair":(-42.44,-23.5,9.13,28.81,11.70,20.38),
        "guardian_south":(-43.8,-33.1,9.58,16.0,11.48,18.9),
        "guardian_north":(-43.8,-33.1,20.24,27.26,11.48,18.9),
    }[name]
    inverse=basis.inverted()
    for o in objects:
        if "brick_bond" in o.name:
            o.hide_render=True
            continue
        t=inverse@o.matrix_world
        pts=[t@Vector(p) for p in o.bound_box]
        if any(max(p[k] for p in pts)<boundaries[k*2] or min(p[k] for p in pts)>boundaries[k*2+1] for k in range(3)):
            o.hide_render=True


def render(targets):
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    data=read("model.json")
    basis=basis_of(data)
    configure(scene)
    levels={row["id"]:row["floor_z_m"] for row in data["levels"]}
    visuals=HERE/"visual"
    visuals.mkdir(exist_ok=True)
    objects=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    available=cameras(data["levels"])
    for name in targets or available:
        if name not in bpy.data.objects:
            create_camera(scene,bpy.data.collections["Proof Cameras"],basis,name,available[name])
        cam=bpy.data.objects[name]
        scene.camera=cam
        scene.render.resolution_x,scene.render.resolution_y=cam["dimensions_px"]
        scene.render.filepath=str(visuals/(name+".png"))
        scene.render.engine="BLENDER_WORKBENCH"
        scene.view_settings.exposure=0.
        neutral_rooms={"S412","S502","office_N218"}
        scene.display.shading.light="FLAT" if name in neutral_rooms else "STUDIO"
        scene.display.shading.studio_light="outdoor.sl"
        scene.display.shading.show_shadows=name not in {"south","north","east","west",*neutral_rooms}
        for obj in objects:
            obj.hide_render=False
        sectional=[]
        rig=None
        if name in {"south","north","east","west"}:
            for o in objects:
                if o["component_id"] in {"site.campus_ground","site.integrated_plinth","site.west.apron_grid",
                                         "site.west.top_stone_base","site.east.top_stone_base"}:
                    o.hide_render = True
            for opening,toe in (("west",11.677),("east",11.12)):
                exposed=[o for o in objects if o["component_id"]==f"site.{opening}.stairs"]
                sectional.extend(clip(exposed,basis,2,toe,True))
        if name.startswith("floor_"):
            level=name.split("_")[1]
            for o in objects:
                active=o["level_id"]
                above_foyer=levels[level]>=19.61 and o.name.startswith(("foyer.","ext.SW."))
                o.hide_render=(active not in {level,"shell"} or o["role"] in {"ceiling","roof","sign","site"}
                               or "brick_bond" in o.name or o.name.startswith("roof.") or above_foyer)
            sectional=clip(objects,basis,2,levels[level]+1.54,False)
        if name in {"section","section_south","stairs_section"}:
            for o in objects:
                if "brick_bond" in o.name or o["role"]=="sign":
                    o.hide_render=True
            axis,at={"section":(0,-34.0),"section_south":(0,-25.8),"stairs_section":(1,30.10)}[name]
            sectional=clip(objects,basis,axis,at,True)
            for o in objects:
                if o.data.materials and o.data.materials[0].name=="glass":
                    o.hide_render=True
        if name in {"front_entrance","wall_site","east_courtyard"}:
            for o in objects:
                if o.data.materials and o.data.materials[0].name=="glass" and o.name.startswith("foyer."):
                    o.hide_render=True
        if name in {"interior","S201","S109","entrance_threshold","foyer_stair","guardian_south","guardian_north"}:
            crop_ray_context(objects,basis,name)
            rig=lit_study(scene,basis,name)
        bpy.ops.render.render(write_still=True)
        if rig:
            for o in tuple(rig.objects):
                src=o.data
                bpy.data.objects.remove(o,do_unlink=True)
                bpy.data.lights.remove(src)
            bpy.data.collections.remove(rig)
        for obj,old,new in sectional:
            obj.data=old
            bpy.data.meshes.remove(new)
        print("rendered",name,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","render"))
    p.add_argument("--views",nargs="+")
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["build"]
    args=p.parse_args(argv)
    build() if args.action=="build" else render(args.views)
