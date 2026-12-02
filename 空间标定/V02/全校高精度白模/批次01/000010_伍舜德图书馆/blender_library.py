"""Assemble and render the editable 576 white model with linked interior review scenes."""

import argparse
import gzip
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(V02/"格兰堂高精度白模"))
from grant_blender import autofocus_animation, illuminator, make_camera, scene_settings, select_camera, white_material


COLORS={"white":"paper","stucco":"wall","stone":"stone","trim":"trim","frame":"sash","glass":"glass","roof":"roof",
        "site":"site","paving":"paving","shadow":"case","light":"light"}
FLOOR_NAMES={"B1":"负一层", "L1":"一楼", "L2":"二楼", "L3":"三楼", "L4":"四楼", "L5":"五楼"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def unpack():
    with gzip.open(HERE/"geometry.json.gz","rt",encoding="utf-8") as stream:
        return json.load(stream)


def mesh_object(row, collection, part, materials):
    mesh=bpy.data.meshes.new(row["id"])
    mesh.from_pydata(row["vertices"],[],row["faces"])
    mesh.update()
    mesh.materials.append(materials[row["mat"]])
    if row["smooth"]:
        mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
    obj=bpy.data.objects.new(row["id"],mesh)
    collection.objects.link(obj)
    obj["part_id"]=part
    obj["component_id"]=row["id"]
    obj["role"]=row["role"]
    obj["source_ids_json"]=json.dumps(row["source_ids"],ensure_ascii=False)
    obj["evidence_state"]=row["state"]
    if row["walk"]:
        obj["walk_role"]=row["walk"]
    if row["room"]:
        obj["room_id"]=row["room"]
    return obj


def lettering(scene,collection,data,material):
    font_path=Path("C:/Windows/Fonts/msyh.ttc")
    font=None
    if font_path.is_file():
        font=bpy.data.fonts.load(str(font_path))
    position=Vector(data["sign"]["position"])
    east=Vector((*data["sign"]["east"],0))
    north=Vector((*data["sign"]["north"],0))
    up=Vector((0,0,1))
    axis=Matrix((north,up,east)).transposed().to_quaternion()
    captions=[("S.T. WU LIBRARY",.205,-.261)]
    if font:
        captions.insert(0,("館　書　圖　德　舜　伍",.486,.03))
    for i,(words,size,z) in enumerate(captions):
        curve=bpy.data.curves.new("lettering",type="FONT")
        curve.body=words
        curve.size=size
        curve.align_x="CENTER"
        curve.align_y="CENTER"
        curve.extrude=.010
        curve.bevel_depth=.0012
        if font and i==0 and len(captions)==2:
            curve.font=font
        ob=bpy.data.objects.new(f"east/name_frieze/{i}",curve)
        collection.objects.link(ob)
        ob.location=position+up*z
        ob.rotation_mode="QUATERNION"
        ob.rotation_quaternion=axis
        ob.data.materials.append(material)
        bpy.context.window.scene=scene
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active=ob
        ob.select_set(True)
        bpy.ops.object.convert(target="MESH")
        ob=bpy.context.view_layer.objects.active
        ob["part_id"]=data["model"]["part_id"]
        ob["component_id"]=f"east/name_frieze/{i}"
        ob["role"]="lettering"
        ob["source_ids_json"]='["WU-02"]'
        ob["evidence_state"]="photo_estimated"
    for curve in list(bpy.data.curves):
        if curve.users == 0:
            bpy.data.curves.remove(curve)
    if font:
        bpy.data.fonts.remove(font,do_unlink=True)


def set_technical(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    style=scene.display.shading
    style.light="STUDIO"
    style.studio_light="outdoor.sl"
    style.color_type="MATERIAL"
    style.show_specular_highlight=False
    style.show_shadows=True
    style.show_cavity=True
    style.cavity_type="BOTH"
    style.background_type="WORLD"
    scene.world.color=(.74,.75,.73)


def assemble(data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    campus=read(HERE/"campus_input.json")
    model=data["model"]
    root=bpy.context.scene
    root.name=model["scene"]
    setup={"references":{"part_id":model["part_id"],"geometry_revision":model["geometry_revision"],
                         "origin_v01":campus["coordinates"]["origin_v01"]}}
    scene_settings(root,setup)
    root["evidence_scope"]="实景比例与推定布局分开登记，V01 米制显示"
    model_coll=bpy.data.collections.new("Campus_Model")
    root.collection.children.link(model_coll)
    materials={key:white_material(value) for key,value in COLORS.items()}
    groups={}
    for row in data["meshes"]:
        group=row["group"]
        if group not in groups:
            groups[group]=bpy.data.collections.new(group)
            model_coll.children.link(groups[group])
        mesh_object(row,groups[group],model["part_id"],materials)
    lettering(root,groups["Facade"],data,materials["frame"])

    level_scenes={}
    for row in model["levels"]:
        key=row["id"]
        section=bpy.data.scenes.new("576逐层切开 · "+FLOOR_NAMES[key])
        level_scenes[key]=section
        scene_settings(section,setup)
        for name in ("Slabs/"+key,"Partitions/"+key,"Rooms/"+key):
            section.collection.children.link(groups[name])
    overall=bpy.data.scenes.new("576层位与中庭剖切")
    level_scenes["open_section"]=overall
    scene_settings(overall,setup)
    for name,c in groups.items():
        if name.startswith(("Slabs","Partitions","Rooms")):
            overall.collection.children.link(c)
    for row in model["levels"]:
        z=row["floor_z_m"]
        for x,y in ((53.6,365.8),(67.3,364.3),(66.9,380.5),(79.4,378.4),(59,388.2)):
            illuminator(root.collection,Matrix.Identity(4),"576楼层顶光","AREA",(x,y,z+2.67),(x,y,z+.8),560,4.2)
    for row in model["rooms"]:
        if row.get("center_xyz") and row["use"] not in {"stairwell","circulation"}:
            x,y,z=row["center_xyz"]
            illuminator(root.collection,Matrix.Identity(4),"576功能空间内光","AREA",(x,y,z+2.52),(x,y,z+.42),380,2.5)
            if row["id"] in {"L1-E01","L1-E02","B1-E05"}:
                illuminator(root.collection,Matrix.Identity(4),"576室内顶面补光","AREA",(x,y,z+1.07),(x,y,z+2.8),360,3.9)
    illuminator(root.collection,Matrix.Identity(4),"东面广阶天光","SUN",(108,351,47),(61,370,13),2.2,.29)
    illuminator(root.collection,Matrix.Identity(4),"屋顶周边反射","AREA",(37,386,43),(65,371,18),760,12.0)

    views={}
    for row in data["cameras"]:
        key=row["name"]
        scene=level_scenes[row["cut_level"]] if row["cut_level"] else root
        resolution=(1380,892) if row["scale"] else (1330,864)
        cam=make_camera(scene,Matrix.Identity(4),key,row["position"],row["target"],resolution,row["scale"],lens=19.7)
        views[key]={"scene":scene.name,"camera":cam.name}
        if scene!=root or key=="exterior":
            select_camera(scene,cam)
    tour=bpy.data.scenes.new("576 · 从广阶到五层的连续检查")
    scene_settings(tour,setup)
    tour.collection.children.link(model_coll)
    for obj in root.collection.objects:
        if obj.type=="LIGHT":
            tour.collection.objects.link(obj)
    records=model["paths"]
    continuous=[]
    for segment in (records[0]["points"],records[1]["points"],list(reversed(records[1]["points"])),
                    *(rec["points"] for rec in records[2:])):
        for point in segment:
            if not continuous or (Vector(continuous[-1])-Vector(point)).length>.01:
                continuous.append(point)
    cam=make_camera(tour,Matrix.Identity(4),"576_导览",continuous[0],continuous[1],(1380,892),lens=21)
    autofocus_animation(cam,Matrix.Identity(4),continuous,tour)
    select_camera(tour,cam)
    config={"setting":"library evidence and white display","views":views,
            "review_walk_scene":tour.name,"walk_frames":tour.frame_end}
    (HERE/"cameras.json").write_text(json.dumps(config,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    bpy.context.window.scene=root
    for screen in bpy.data.screens:
        for region in screen.areas:
            if region.type=="VIEW_3D":
                v=region.spaces.active
                v.clip_end=1400
                v.region_3d.view_perspective="CAMERA"
                v.shading.color_type="MATERIAL"
                v.overlay.show_overlays=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)


def render(keys):
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    views=read(HERE/"cameras.json")["views"]
    campus_scene=bpy.data.scenes[read(HERE/"model.json")["scene"]]
    output=HERE/"visual"
    output.mkdir(exist_ok=True)
    for key in keys or views:
        row=views[key]
        scene=bpy.data.scenes[row["scene"]]
        bpy.context.window.scene=scene
        select_camera(scene,bpy.data.objects[row["camera"]])
        if scene==campus_scene:
            elevation=key in {"south","north","east","west"}
            for name in ("site/world_display_surface/site","site/world_display_surface/paving"):
                if name in scene.objects:
                    scene.objects[name].hide_render=elevation
            if "ContextSkirt" in bpy.data.collections:
                bpy.data.collections["ContextSkirt"].hide_render=elevation
        if key in {"interior","conditioning","entry_inside"}:
            scene.render.engine="CYCLES"
            scene.cycles.samples=12
            scene.cycles.adaptive_threshold=.105
            scene.render.resolution_percentage=78
            scene.view_settings.look="AgX - Medium High Contrast"
            scene.view_settings.exposure=-.37
        else:
            set_technical(scene)
        scene.render.filepath=str(output/(key+".png"))
        bpy.ops.render.render(write_still=True,scene=scene.name)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","render"))
    parser.add_argument("--views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        assemble(unpack())
    else:
        render(args.views)
