"""Build and render the approved georeferenced Guanghan Hall in Blender."""

import argparse
import gzip
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parents[1]
BLEND=HERE/"model.blend"
VISUAL=HERE/"visual"

tool_spec=importlib.util.spec_from_file_location("accepted_whitemodel_render_tools",
        PARENT/"批次03/000051_荣光堂/build_model.py")
tools=importlib.util.module_from_spec(tool_spec)
tool_spec.loader.exec_module(tools)

PRIMARY=("north","east","south","west","exterior","wall_site","section","interior",
         "floor_B1","floor_L1","floor_L2","floor_L3","floor_A1")
DETAIL=("roof","north_entry","north_ground_and_stair","entry_section","east_portico","west_portico","east_gallery",
        "eave_detail","roof_ornament","roof_ornament_old","gable_west","stair_core","dorm_3","dorm_4","dorm_5","west_showers","west_wc",
        "historic_kitchen","historic_dining","roof_maintenance","activity_room","study_room","reception")


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def camera_specs(data):
    out={
        "north":((0.,72.,25.65),(0.,0.,25.65),48.5,(1620,1100),None),
        "south":((0.,-71.,25.65),(0.,0.,25.65),48.5,(1620,1100),None),
        "east":((80.,-.21,25.63),(0.,-.21,25.63),30.5,(1450,1230),None),
        "west":((-79.,-.21,25.63),(0.,-.21,25.63),30.5,(1450,1230),None),
        "exterior":((-41.3,50.85,44.5),(0.,2.15,25.10),52.2,(1620,1120),None),
        "wall_site":((-42.,19.85,24.31),(-15.26,6.72,18.93),24.85,(1480,945),None),
        "section":((-30.,-69.,41.),(-.08,1.08,25.01),49.55,(1610,1100),None),
        "roof":((37.77,37.,58.6),(0.,.4,29.04),46.4,(1520,1005),None),
        "north_entry":((1.81,30.4,22.33),(0.,8.84,20.82),24.85,(1520,1040),None),
        "north_ground_and_stair":((10.32,20.76,21.72),(0.,9.77,18.28),None,(1470,1085),27.6),
        "entry_section":((26.81,27.37,27.74),(.03,9.15,19.76),17.6,(1490,1110),None),
        "east_portico":((38.7,9.32,26.37),(20.93,.57,20.37),18.26,(1480,990),None),
        "west_portico":((-39.51,-11.45,24.9),(-20.98,-.35,19.93),17.18,(1480,990),None),
        "east_gallery":((31.78,13.33,29.03),(19.6,.13,23.31),15.4,(1480,1030),None),
        "eave_detail":((19.94,13.5,24.12),(19.44,7.20,26.11),5.70,(1380,1040),None),
        "gable_west":((-38.95,9.78,35.1),(-17.17,1.382,30.6),16.6,(1480,1080),None),
        "stair_core":((14.35,-13.51,32.65),(.16,-2.93,22.127),24.1,(1500,1190),None),
        "historic_kitchen":((-13.37,2.38,17.108),(-15.95,4.741,16.68),None,(1450,1000),18.2),
        "historic_dining":((11.54,2.142,17.067),(13.77,4.36,16.57),None,(1450,985),18.9),
        "roof_maintenance":((.48,.37,31.60),(10.9,.022,31.82),None,(1480,1000),18.8),
        "reception":((.1,4.92,20.35),(.49,1.59,19.97),None,(1450,990),18.5),
        "activity_room":((-1.63,1.911,24.53),(.394,4.13,23.79),None,(1450,984),19.86),
        "study_room":((-1.763,2.15,28.01),(.43,3.94,27.308),None,(1450,950),19.3),
        "west_showers":((-18.90,2.752,20.247),(-16.97,4.52,19.73),None,(1460,1010),18.0),
        "west_wc":((-18.93,-2.650,20.262),(-17.47,-4.55,19.52),None,(1460,1010),18.4),
    }
    slot=data["ornament_slots"][0]
    u,v,z=slot["coordinate_local_m"]
    out["roof_ornament"]=((u-2.78,v+3.621,z+.77),(u,v,z+.129),1.234,(1180,1000),None)
    for name,lv,width in (("B1",15.43,47.3),("L1",18.68,47.90),("L2",22.89,47.6),
                          ("L3",26.41,43.95),("A1",30.05,41.9)):
        target_y=2.16 if name=="L1" else .43
        out["floor_"+name]=((0.,target_y,lv+67),(0.,target_y,lv),width,(1610,900),None)
    z=18.68
    for n in (3,4,5):
        room=next(k for k in data["rooms"] if k.get("bed_count")==n and k["id"].startswith("L1-N"))
        a,b,c,d=room["bounds_local_m"]
        core=(a+c)*.50
        camera= ((core-.061,b+.803,z+(1.86 if n==5 else 1.642)),
                 (core+.138,b+(d-b)*.788,z+1.398),None,(1510,1050),16.2 if n==5 else 18.0)
        out[f"dorm_{n}"]=camera
        if n==4:
            out["interior"]=camera
    return out


def properties(obj,row,data):
    for key in ("part_id","entity_id","geometry_revision"):
        obj[key]=data[key]
    obj["component_id"]=row["id"]
    obj["role"]=row["role"]
    obj["evidence_state"]=row["state"]
    obj["level_id"]=row["level"]
    obj["source_ids_json"]=json.dumps(row["sources"],ensure_ascii=False)
    obj["display_layer"]="independent_Guanghan_Hall_white_model"
    if row.get("room"):
        obj["room_id"]=row["room"]
    if row.get("walk"):
        obj["walk_role"]=row["walk"]
    for key,value in row.get("extra",{}).items():
        obj[key]=value


def mesh_item(row,collection,basis,palette,data):
    mesh=bpy.data.meshes.new(row["id"])
    mesh.from_pydata(row["vertices"],[],row["faces"])
    for m in row.get("materials",[row["material"]]):
        mesh.materials.append(palette[m])
    mesh.update()
    if row.get("face_materials"):
        mesh.polygons.foreach_set("material_index",row["face_materials"])
    if row.get("smooth"):
        mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
    obj=bpy.data.objects.new(row["id"],mesh)
    collection.objects.link(obj)
    obj.matrix_world=basis
    properties(obj,row,data)


def text_meshes(data,collections,basis,palette):
    if not data["signs"]:
        return
    font_file=Path("C:/Windows/Fonts/simkai.ttf")
    font=bpy.data.fonts.load(str(font_file),check_existing=True)
    for spec in data["signs"]:
        geo=bpy.data.curves.new(spec["id"],"FONT")
        geo.font=font
        geo.body=spec["text"]
        geo.align_x="CENTER"
        geo.align_y="CENTER"
        geo.size=spec["height_m"]
        geo.extrude=.0021
        geo.bevel_depth=.00032
        obj=bpy.data.objects.new(spec["id"],geo)
        collections[spec["level"]].objects.link(obj)
        transform=Matrix.Translation(spec["local_xyz"])@Matrix.Rotation(spec["angle_rad"],4,"Z")@Matrix.Rotation(math.pi*.5,4,"X")
        obj.matrix_world=basis@transform
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        obj.data.materials.append(palette["dark"])
        properties(obj,{"id":spec["id"],"sources":spec["sources"],"role":"sign","state":"photo_estimated",
                        "level":spec["level"],"room":spec.get("room")},data)
        obj.select_set(False)
    for orphan in list(bpy.data.curves):
        if isinstance(orphan,bpy.types.TextCurve) and not orphan.users:
            bpy.data.curves.remove(orphan)
    if not font.users:
        bpy.data.fonts.remove(font)


def build():
    data=read("model.json")
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as stream:
        raw=json.load(stream)
    if raw["part_id"]!=data["part_id"]:
        raise ValueError("Mismatched building mesh manifest")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=data["scene"]
    scene["part_id"]=data["part_id"]
    scene["source_geometry_revision"]=data["geometry_revision"]
    scene["spatial_status"]="EPSG:32649 V01 local / EGM2008 display; per-level heights inferred"
    scene["scope"]="B1 historic program + three dwelling floors + A1 roof maintenance. Distinct display reconstruction."
    scene.world=bpy.data.worlds.new("Guanghan Hall neutral daylight")
    tools.style(scene)
    basis=tools.basis_of(data)
    palette=tools.colors(raw["palette"])
    root=bpy.data.collections.new("Campus_Model")
    scene.collection.children.link(root)
    aliases={"site":"Local_Site_Display","shell":"Exterior_and_Heritage_Roof","B1":"Historic_Basement_Candidate","A1":"Roof_Maintenance"}
    collections={}
    for row in raw["rows"]:
        level=row["level"]
        if level not in collections:
            sub=bpy.data.collections.new(aliases.get(level,level))
            root.children.link(sub)
            collections[level]=sub
        mesh_item(row,collections[level],basis,palette,data)
    text_meshes(data,collections,basis,palette)
    cams=bpy.data.collections.new("Review_Cameras")
    scene.collection.children.link(cams)
    for name,setup in camera_specs(data).items():
        tools.add_camera(cams,basis,name,setup)
    scene.camera=bpy.data.objects["exterior"]
    for scr in bpy.data.screens:
        for sa in scr.areas:
            if sa.type=="VIEW_3D":
                current=sa.spaces.active
                current.clip_end=6000.
                current.overlay.show_floor=False
                current.shading.color_type="MATERIAL"
                current.region_3d.view_distance=48.1
                current.region_3d.view_location=basis@Vector((0.,1.75,25.))
                current.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND),compress=True)
    print("Saved",BLEND,len(raw["rows"]),"registered mesh assemblies",flush=True)


def elevation_mask(scene,basis,side):
    ground=bpy.data.objects["site.context"].data
    tree=BVHTree.FromPolygons([v.co.copy() for v in ground.vertices],[tuple(p.vertices) for p in ground.polygons])
    is_long=side in {"north","south"}
    sign=1. if side in {"north","east"} else -1.
    points=[]
    for s in (i*.287 for i in range(-161,162)):
        x,y=(s,14.47 if side=="north" else -7.53) if is_long else (sign*26.51,s)
        p=tree.ray_cast(Vector((x,y,31.)),Vector((0,0,-1)),22.)[0]
        points.append((s,float(p.z) if p is not None else None))
    available=[q for q in points if q[1] is not None]
    verts=[]
    for s,z in points:
        if z is None:
            z=min(available,key=lambda p:abs(p[0]-s))[1]
        x,y=(s,sign*53.5) if is_long else (sign*59.6,s)
        verts.extend(((x,y,11.),(x,y,z),(x,y,z+.013)))
    faces=[]
    for i in range(0,len(verts)-3,3):
        faces.extend(((i,i+3,i+4,i+1),(i+1,i+4,i+5,i+2)))
    mesh=bpy.data.meshes.new("Diagnostic elevation ground-cut profile")
    mesh.from_pydata(verts,[],faces)
    obj=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world=basis
    palette=[]
    for label,t in (("profile ground",.693),("profile ground line",.494)):
        m=bpy.data.materials.new(label)
        m.diffuse_color=(t,t,t-.011,1.)
        mesh.materials.append(m)
        palette.append(m)
    for i,s in enumerate(mesh.polygons):
        s.material_index=i%2
    return obj,mesh,palette


def visual_layers(name,objects,data):
    previous={obj:obj.hide_render for obj in objects}
    edits=[]
    def cut(obj,axis,level,keep_up):
        result=tools.cut_object(obj,axis,level,keep_up)
        if result:
            edits.append(result)
    if name in {"north","south","east","west"}:
        for obj in objects:
            if obj.get("component_id")=="site.context" or obj.get("role")=="foundation":
                obj.hide_render=True
    if name.startswith("floor_"):
        lv=name[6:]
        z=next(row["floor_z_m"] for row in data["levels"] if row["id"]==lv)
        for obj in objects:
            if obj.get("level_id") in {lv,"shell"}:
                cut(obj,2,z+1.465,False)
                if not obj.hide_render:
                    cut(obj,2,z-.211,True)
            else:
                obj.hide_render=True
    if name in {"entry_section","section","stair_core"}:
        for obj in objects:
            if name=="entry_section":
                cut(obj,0,.68,False)
            elif name=="stair_core":
                if obj.get("level_id") in {"site","shell"}:
                    obj.hide_render=True
                else:
                    cut(obj,0,1.66,False)
            else:
                cut(obj,1,-4.294,True)
    return previous,edits


def old_ornament_view(data,basis,scene):
    position=data["ornament_slots"][0]
    prefix=position["fallback_component_prefix"]
    active=bpy.data.objects[position["active_component_id"]]
    active.hide_render=True
    view=bpy.data.collections.new("Temporary original ornament comparison")
    scene.collection.children.link(view)
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as stream:
        raw=json.load(stream)
    rows=[row for row in raw["rows"] if row["id"].startswith(prefix)]
    palette={m:bpy.data.materials[m] for m in {row["material"] for row in rows}}
    for row in rows:
        mesh_item(row,view,basis,palette,data)
    return view


def render(names,draft):
    data=read("model.json")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False)
    scene=bpy.data.scenes[data["scene"]]
    basis=tools.basis_of(data)
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    cameras=camera_specs(data)
    destination=HERE/"取证暂存"/"预览" if draft else VISUAL
    destination.mkdir(parents=True,exist_ok=True)
    for name in names:
        viewpoint="roof_ornament" if name=="roof_ornament_old" else name
        obj=bpy.data.objects[viewpoint]
        tools.pose_camera(obj,basis,viewpoint,cameras[viewpoint])
        scene.camera=obj
        tools.style(scene)
        if name in {"interior","reception","historic_kitchen","historic_dining","roof_maintenance","activity_room","study_room",
                    "dorm_3","dorm_4","dorm_5","west_showers","west_wc"}:
            shade=scene.display.shading
            shade.show_shadows=False
            shade.cavity_valley_factor=1.17
            shade.studio_light="studio.sl"
        if name in {"north_ground_and_stair","east_portico","west_portico","wall_site"}:
            scene.display.shading.show_shadows=False
            scene.display.shading.studio_light="paint.sl"
        if viewpoint=="roof_ornament":
            scene.display.shading.show_shadows=False
        scene.render.resolution_x,scene.render.resolution_y=obj["size_px"]
        if draft:
            scene.render.resolution_percentage=56
            scene.display.render_aa="8"
        states,edits=visual_layers(name,objects,data)
        mask=None
        prior=None
        try:
            if name in {"north","east","south","west"}:
                mask=elevation_mask(scene,basis,name)
                scene.display.shading.show_shadows=False
            if name=="roof_ornament_old":
                prior=old_ornament_view(data,basis,scene)
            scene.render.filepath=str(destination/(name+".png"))
            bpy.ops.render.render(write_still=True)
        finally:
            for obj,base,shaped in reversed(edits):
                obj.data=base
                bpy.data.meshes.remove(shaped)
            for obj,value in states.items():
                obj.hide_render=value
            if prior:
                for fixture in list(prior.objects):
                    mesh=fixture.data
                    bpy.data.objects.remove(fixture,do_unlink=True)
                    bpy.data.meshes.remove(mesh)
                bpy.data.collections.remove(prior)
            if mask:
                obj,mesh,materials=mask
                bpy.data.objects.remove(obj,do_unlink=True)
                bpy.data.meshes.remove(mesh)
                for m in materials:
                    bpy.data.materials.remove(m)
        print("Rendered",name,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("build","render"))
    p.add_argument("views",nargs="*")
    p.add_argument("--draft",action="store_true")
    options=p.parse_intermixed_args(sys.argv[sys.argv.index("--")+1:])
    if options.action=="build":
        build()
    else:
        render(options.views or [*PRIMARY,*DETAIL],options.draft)


if __name__=="__main__":
    main()
