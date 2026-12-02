"""Save the current white model and render reproducible inspection cameras."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
COLOR = {
    "mortar": (.57,.55,.515,1), "brick": (.69,.666,.625,1), "arch": (.74,.718,.673,1),
    "limestone": (.816,.805,.77,1), "granite": (.47,.464,.442,1),
    "site": (.62,.626,.585,1), "window_reveal": (.65,.653,.633,1),
    "tiles": (.48,.516,.507,1), "tiles_dark": (.439,.466,.456,1), "tiles_edge": (.574,.59,.572,1),
    "wall_white": (.84,.839,.802,1), "concrete": (.6,.604,.58,1),
    "glass": (.775,.808,.802,1), "frame": (.603,.625,.62,1), "metal": (.48,.493,.492,1),
    "wood": (.651,.637,.597,1), "skirting": (.637,.628,.598,1),
    "tile": (.795,.789,.759,1), "floor": (.661,.663,.623,1), "letter": (.855,.845,.787,1),
    "light": (.873,.864,.83,1), "electronics": (.46,.479,.476,1), "screen": (.73,.734,.718,1),
    "fixture_white": (.839,.831,.803,1), "upholster": (.746,.737,.70,1), "seat": (.76,.74,.694,1),
    "paper": (.878,.852,.806,1), "book": (.688,.689,.662,1), "ink": (.469,.463,.447,1),
    "artefact": (.613,.60,.568,1), "plinth_dark": (.41,.422,.407,1), "stone_relief": (.782,.775,.737,1),
    "portrait": (.694,.683,.65,1), "portrait_detail": (.648,.639,.61,1), "portrait_shadow": (.518,.526,.507,1),
}


def input_model():
    with (HERE/"model.json").open(encoding="utf-8") as f:
        data=json.load(f)
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as f:
        return data,json.load(f)


def material(name):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = COLOR[name]
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = COLOR[name]
    shader.inputs["Roughness"].default_value = .27 if name == "glass" else .76
    if name == "glass":
        shader.inputs["Transmission Weight"].default_value = .78
        shader.inputs["IOR"].default_value = 1.42
    elif name == "light":
        shader.inputs["Emission Strength"].default_value = .5
        shader.inputs["Emission Color"].default_value = COLOR[name]
    return mat


def collection(parent, name):
    existing = parent.children.get(name)
    if existing:
        return existing
    child = bpy.data.collections.new(name)
    parent.children.link(child)
    return child


def text_mesh(row, dest, font):
    curve=bpy.data.curves.new(row["component_id"],"FONT")
    curve.body=row["text"]
    if font:
        curve.font=font
    curve.align_x="CENTER";curve.align_y="CENTER"
    curve.size=row["size"];curve.extrude=.027;curve.bevel_depth=.006
    ob=bpy.data.objects.new(row["component_id"],curve)
    dest.objects.link(ob)
    right=Vector((*row["right"],0)); up=Vector((0,0,1)); n=right.cross(up)
    basis=Matrix((right,up,n)).transposed().to_4x4()
    basis.translation=Vector(row["xyz"])
    ob.matrix_world=basis
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.convert(target="MESH")
    return bpy.context.view_layer.objects.active


def part(row, root, data, palette, font):
    level=row["level"]
    section = ("本栋审查用地形" if row["role"]=="reference" else "09 · 规划地下候选" if level=="B1"
               else "楼层 · "+level if level else "01 · 建筑外壳与场地")
    dest=collection(root, section)
    if "text" in row:
        item=text_mesh(row,dest,font)
    else:
        mesh=bpy.data.meshes.new(row["component_id"])
        mesh.from_pydata(row["vertices"],[],row["faces"])
        mesh.update()
        item=bpy.data.objects.new(row["component_id"],mesh)
        dest.objects.link(item)
        if row["smooth"]:
            mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
    for key in ("part_id","entity_id","geometry_revision"):
        item[key]=data[key]
    for key in ("component_id","role","evidence_state"):
        item[key]=row[key]
    item["source_ids_json"]=json.dumps(row["source_ids"],ensure_ascii=False)
    for key,label in (("level","level"),("walk","walk_role"),("room","room_id")):
        if row.get(key):
            item[label]=row[key]
    if level=="B1":
        item["display_fact_status"]="planned_location_preview_only"
    item.data.materials.append(palette[row["material"]])


def add_light(root,name,location,energy,size,target):
    data = bpy.data.lights.new(name,"AREA")
    ob = bpy.data.objects.new(name,data)
    ob.location=location
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    data.energy=energy
    data.shape="DISK"
    data.size=size
    root.objects.link(ob)
    return ob


def camera_object(root,key,record):
    camera=bpy.data.cameras.new(key)
    obj=bpy.data.objects.new(key,camera)
    root.objects.link(obj)
    obj.location=record["location"]
    direction=Vector(record["target"])-obj.location
    if abs(direction.z) < direction.length*.999:
        obj.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    else:
        obj.rotation_euler=(0.,0.,0.)
    camera.clip_start=.025;camera.clip_end=400
    if record["scale"] is not None:
        camera.type="ORTHO"; camera.ortho_scale=record["scale"]
    else:
        camera.type="PERSP";camera.lens=record["lens"]
    return obj


def set_workbench(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    bench=scene.display.shading
    bench.type="SOLID";bench.color_type="MATERIAL"
    bench.light="STUDIO"
    bench.studiolight_rotate_z=.48
    bench.background_type="WORLD"
    bench.show_cavity=True
    bench.cavity_type="BOTH"
    bench.curvature_ridge_factor=.75
    bench.curvature_valley_factor=.8
    bench.show_shadows=True
    bench.show_specular_highlight=True
    bench.show_object_outline=False
    scene.display.render_aa="32"


def white_review_lighting(scene):
    set_workbench(scene)
    bench=scene.display.shading
    bench.studio_light="paint.sl"
    bench.show_shadows=False
    bench.curvature_ridge_factor=.55
    bench.curvature_valley_factor=.66
    scene.view_settings.view_transform="Standard"


def build():
    model,raw=input_model()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=model["scene"]
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.world=bpy.data.worlds.new("白模灰亮环境")
    scene.world.color=(.71,.73,.73)
    scene.world.use_nodes=True
    back=scene.world.node_tree.nodes.get("Background")
    back.inputs["Color"].default_value=(.78,.82,.84,1)
    back.inputs["Strength"].default_value=.42
    scene.view_settings.view_transform="AgX"
    models=collection(scene.collection,"Campus_Model")
    reference=collection(scene.collection,"Review_Reference")
    cameras=collection(scene.collection,"Review_Cameras")
    lights=collection(scene.collection,"Review_Lighting")
    fontpath=Path("C:/Windows/Fonts/msyh.ttc")
    font=bpy.data.fonts.load(str(fontpath)) if fontpath.exists() else None
    palette={k:material(k) for k in COLOR}
    for row in raw["parts"]:
        part(row,reference if row["role"]=="reference" else models,model,palette,font)
    for key,row in raw["cameras"].items():
        obj=camera_object(cameras,key,row)
        obj["review_spec"]=json.dumps(row)
    scene.camera=cameras.objects["exterior"]
    exterior=raw["cameras"]["exterior"]["target"]
    add_light(lights,"Exterior roof ambient",(exterior[0]+9,exterior[1]-20,58),1600,25,exterior)
    sun=bpy.data.lights.new("Clay studio sun","SUN")
    ob=bpy.data.objects.new("Clay studio sun",sun)
    lights.objects.link(ob)
    ob.rotation_euler=(.45,-.56,-.9)
    sun.energy=1.9
    sun.angle=math.radians(12)
    scene["horizontal_crs"]="EPSG:32649"
    scene["coordinates_scope"]="V01 campus world, EGM2008 display vertical reference"
    scene["model_status"]="current exterior with documented and inferred display geometry"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_x=1360;scene.render.resolution_y=1040
    scene.render.resolution_percentage=100
    set_workbench(scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                r=area.spaces.active.region_3d
                r.view_rotation=scene.camera.rotation_euler.to_quaternion()
                r.view_location=Vector(exterior)
                r.view_distance=98
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)


def section_for_render(root,z):
    """Clip the review copy to a horizontal section and keep the mesh below it."""
    import bmesh

    for ob in list(root.all_objects):
        rid=ob["component_id"]
        if ob.get("role") in ("roof","site","site_edge","foundation","ceiling") or rid.startswith("lecture.233.ceiling"):
            ob.hide_render=True
            continue
        world=[ob.matrix_world@Vector(v) for v in ob.bound_box]
        if min(v.z for v in world)>=z:
            ob.hide_render=True
            continue
        ob.hide_render=False
        if max(v.z for v in world)<=z:
            continue
        dup=ob.data.copy()
        bm=bmesh.new()
        bm.from_mesh(dup)
        inv=ob.matrix_world.inverted()
        co=inv@Vector((0,0,z))
        n=ob.matrix_world.to_3x3().transposed()@Vector((0,0,1))
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.0001,
                               plane_co=co,plane_no=n.normalized(),clear_outer=True)
        bm.to_mesh(dup)
        bm.free()
        ob.data=dup


def show_for_view(root,spec):
    level=spec["level"]
    max_z=spec["max_z"]
    for ob in list(root.all_objects):
        visible=True
        if level:
            visible=ob.get("level")==level
            if visible:
                rid=ob["component_id"]
                above=rid.startswith(("gallery.slats.", "lecture.")) and ob.get("role") in ("ceiling","equipment")
                if above:
                    center_z=(ob.matrix_world@((Vector(ob.bound_box[0])+Vector(ob.bound_box[6]))*.5)).z
                    visible=max_z is not None and center_z<max_z
                if rid.startswith("ceiling."):
                    visible=False
        elif max_z is not None:
            center=sum((Vector(p) for p in ob.bound_box),Vector())*.125
            mid=(ob.matrix_world@center).z
            visible=mid<=max_z and ob.get("role")!="roof" and ob.get("role")!="site"
        elif spec.get("elevation"):
            rid=ob["component_id"]
            no_inside=ob.get("level") is None and not rid.startswith("lobby.")
            visible=no_inside and ob.get("role") not in ("site","site_edge","foundation")
        ob.hide_render=not visible


def render(selected, quick, studio, path_galleries):
    model,raw=input_model()
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    models=bpy.data.collections["Campus_Model"]
    reference=bpy.data.collections["Review_Reference"]
    lights=bpy.data.collections["Review_Lighting"]
    dest=HERE/"visual"
    dest.mkdir(exist_ok=True)
    keys=list(selected or raw["cameras"])
    if "section" in keys:
        keys.remove("section")
        keys.append("section")
    for key in keys:
        spec=raw["cameras"][key]
        spec["elevation"]=key in {"east","south","north","west"}
        if key=="section":
            section_for_render(models,model["levels"][2]["floor_z_m"]+2.2)
        else:
            show_for_view(models,spec)
        reference.hide_render=bool(spec["elevation"] or spec["level"] or spec["max_z"] is not None)
        scene.camera=bpy.data.objects[key]
        if key=="wall_site":
            # Frame the actual wall/step joint above the illustrative context edge.
            scene.camera.data.ortho_scale=15.95
            scene.camera.data.shift_y=.057
        elif key=="south_entry":
            scene.camera.data.shift_y=.051
        elif key=="exterior":
            scene.camera.data.ortho_scale=82.5
            scene.camera.data.shift_y=.031
        elif key=="interior":
            scene.camera.data.lens=22
            scene.camera.data.shift_y=.065
        elif key in {"gallery_1","gallery_2"}:
            # Look along the documented case wall from inside a continuous gallery bay.
            rotation = Matrix.Rotation(math.radians(-11.263), 3, "Z")
            local_eye,local_aim = ((22.88,2.95,17.43),(23.28,6.69,17.26)) if key=="gallery_1" else (
                                    (19.36,-6.96,21.47),(17.23,-10.31,21.34))
            origin=Vector((-131.62464563,-54.93274111,0))
            eye=origin+rotation@Vector(local_eye)
            aim=origin+rotation@Vector(local_aim)
            scene.camera.location=eye
            scene.camera.rotation_euler=(aim-eye).to_track_quat("-Z","Y").to_euler()
            scene.camera.data.lens=32 if key=="gallery_1" else 23
            spec["location"],spec["target"]=list(eye),list(aim)
        lamps=[]
        if spec["ray"] and not quick and (not studio or path_galleries and key in {"gallery_1","gallery_2"}):
            scene.render.engine="CYCLES"
            scene.view_settings.view_transform="AgX"
            scene.cycles.samples=16 if key not in {"interior","statue_front","statue_head","statue_threequarter"} else 22
            scene.cycles.use_denoising=True
            if key not in {"exterior","wall_site","south_entry"}:
                eye=Vector(spec["location"]); center=Vector(spec["target"])
                lamps.append(add_light(lights,"Inspection bounce",eye+Vector((-.6,.12,1.1)),650,3.5,center))
                lamps.append(add_light(lights,"Inspection bounce 2",eye.lerp(center,.61)+Vector((.9,1.0,1.01)),510,2.3,center))
                if key=="interior":
                    lamps[0].data.energy=260
                    lamps[1].data.energy=140
                elif key.startswith("gallery"):
                    lamps[0].data.energy=220
                    lamps[1].data.energy=150
                if key.startswith("statue"):
                    lamps[0].data.energy=82
                    lamps[1].data.energy=45
                if key.startswith("hall"):
                    lamps[0].data.energy=860;lamps[1].data.energy=1150
        else:
            if key in {"interior","gallery_1","gallery_2","hall233","hall433","statue_head","statue_front","statue_threequarter"}:
                white_review_lighting(scene)
            else:
                set_workbench(scene)
                scene.view_settings.view_transform="AgX"
        scene.render.resolution_x=1330;scene.render.resolution_y=940
        if key in ("north","south"):
            scene.render.resolution_y=660
        if key.startswith("floor_"):
            scene.render.resolution_y=770
        scene.render.resolution_percentage=65 if quick else 100
        scene.render.filepath=str(dest/(key+("_快速" if quick else "")+".png"))
        bpy.ops.render.render(write_still=True)
        for item in lamps:
            bpy.data.objects.remove(item,do_unlink=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("build","render"))
    parser.add_argument("--views",nargs="*")
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--studio",action="store_true",help="以同一白模保存文件出高分辨率几何审查图")
    parser.add_argument("--path-galleries",action="store_true",help="白模室内的玻璃柜采用路径追踪复核")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.action=="build":
        build()
    else:
        render(args.views,args.quick,args.studio,args.path_galleries)
