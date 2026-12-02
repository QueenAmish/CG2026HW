"""Build, save and render an actual editable Blender exercise for Lingnan Hall."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE=Path(__file__).resolve().parent
PALETTE={
    "limestone":(.78,.776,.747),"plinth":(.519,.53,.517),"terrain":(.63,.643,.605),"mullion":(.456,.476,.471),
    "curtain_glass":(.72,.781,.785),"curtain_soft":(.690,.739,.756),"curtain_clear":(.790,.828,.829),
    "oak":(.716,.690,.645),"metal":(.478,.50,.476),"plaster":(.855,.847,.814),"floor_tile":(.79,.791,.757),
    "terrazzo":(.540,.567,.551),"stone":(.622,.639,.616),"roof_deck":(.642,.647,.622),
    "roof_band":(.761,.777,.738),"skylight":(.772,.824,.846),"roof_joint":(.500,.553,.546),
    "light":(.909,.895,.840),"wall_band":(.690,.667,.628),"display":(.66,.713,.718),
    "paper":(.906,.877,.832),"upholstery":(.749,.746,.709),"glass":(.832,.855,.849),
    "sculpture":(.753,.739,.692),"relief":(.695,.677,.631),"letter":(.863,.835,.782),
}
GLASSES={"curtain_glass","curtain_soft","curtain_clear","glass","skylight"}
INTERIORS={"interior","atrium_light","piano","meeting_104","cafe","lecture_302","lecture_302_screen"}
ELEVATIONS={"north","south","east","west"}


def scene_data():
    m=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as f:
        return m,json.load(f)


def add_collection(root,name):
    child=root.children.get(name)
    if child is None:
        child=bpy.data.collections.new(name)
        root.children.link(child)
    return child


def shade(name):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*PALETTE[name],1.)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=mat.diffuse_color
    shader.inputs["Roughness"].default_value=.235 if name in GLASSES else .73
    if name in GLASSES:
        shader.inputs["Transmission Weight"].default_value=.92 if name in {"glass","curtain_clear","skylight"} else .77
        shader.inputs["IOR"].default_value=1.42
    if name=="light":
        shader.inputs["Emission Color"].default_value=(1.,.98,.92,1.)
        shader.inputs["Emission Strength"].default_value=.65
    return mat


def mesh_label(row,dest,font):
    data=bpy.data.curves.new(row["id"],"FONT")
    data.body=row["text"]
    if font is not None:
        data.font=font
    data.align_x="CENTER";data.align_y="CENTER"
    data.size=row["size"];data.extrude=.0047;data.bevel_depth=.0011
    item=bpy.data.objects.new(row["id"],data)
    dest.objects.link(item)
    right=Vector((*row["right"],0));up=Vector((0,0,1))
    mat=Matrix((right,up,right.cross(up))).transposed().to_4x4()
    mat.translation=Vector(row["xyz"])
    item.matrix_world=mat
    bpy.ops.object.select_all(action="DESELECT")
    item.select_set(True)
    bpy.context.view_layer.objects.active=item
    bpy.ops.object.convert(target="MESH")
    return bpy.context.view_layer.objects.active


def put(row,root,model,palette,font):
    level=row["level"]
    sub=add_collection(root,"楼层 · "+level if level else "外壳、室外和入口")
    if "text" in row:
        item=mesh_label(row,sub,font)
    else:
        mesh=bpy.data.meshes.new(row["id"])
        mesh.from_pydata(row["vertices"],[],row["faces"])
        mesh.update()
        item=bpy.data.objects.new(row["id"],mesh)
        sub.objects.link(item)
        if row["smooth"]:
            mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
        if row["id"].startswith("guardian.") and ".body/" in row["id"]:
            mod=item.modifiers.new("连续石刻体","REMESH")
            mod.mode="VOXEL"
            mod.voxel_size=.009
            mod.use_smooth_shade=True
            bpy.context.view_layer.objects.active=item
            bpy.ops.object.modifier_apply(modifier=mod.name)
    for key in ("part_id","entity_id","geometry_revision"):
        item[key]=model[key]
    item["component_id"]=row["id"];item["role"]=row["role"];item["evidence_state"]=row["state"]
    item["source_ids_json"]=json.dumps(row["sources"],ensure_ascii=False)
    if row["walk"]:item["walk_role"]=row["walk"]
    if row["room"]:item["room_id"]=row["room"]
    if level:item["level"]=level
    item.data.materials.append(palette[row["material"]])
    return item


def camera(root,name,row):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    root.objects.link(obj)
    obj.location=row["eye"]
    direction=Vector(row["target"])-obj.location
    if abs(direction.z)<direction.length*.9998:
        obj.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    data.clip_start=.021;data.clip_end=250.
    if row["scale"] is not None:
        data.type="ORTHO";data.ortho_scale=row["scale"]
    else:
        data.type="PERSP";data.lens=row["lens"]
    return obj


def display(scene,inside=False):
    scene.render.engine="BLENDER_WORKBENCH"
    s=scene.display.shading
    s.type="SOLID";s.light="STUDIO";s.color_type="MATERIAL"
    s.studio_light="paint.sl" if inside else "studio.sl"
    s.studiolight_rotate_z=.26
    s.background_type="WORLD"
    s.show_shadows=False
    s.show_cavity=True;s.cavity_type="BOTH"
    s.cavity_ridge_factor=.76;s.cavity_valley_factor=.77
    s.curvature_ridge_factor=.54;s.curvature_valley_factor=.79
    s.show_specular_highlight=True
    scene.view_settings.view_transform="Standard" if inside else "AgX"
    scene.display.render_aa="32"


def area(root,name,energy,xyz,target,size):
    light=bpy.data.lights.new(name,"AREA")
    light.energy=energy;light.shape="DISK";light.size=size
    ob=bpy.data.objects.new(name,light)
    root.objects.link(ob)
    ob.location=xyz
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    return ob


def build():
    model,raw=scene_data()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=model["scene"]
    scene.unit_settings.system="METRIC";scene.unit_settings.scale_length=1.
    scene.world=bpy.data.worlds.new("灰阶日间白模")
    scene.world.color=(.79,.794,.785);scene.world.use_nodes=True
    b=scene.world.node_tree.nodes.get("Background")
    b.inputs["Color"].default_value=(.82,.86,.92,1)
    b.inputs["Strength"].default_value=.41
    palette={n:shade(n) for n in PALETTE}
    model_root=add_collection(scene.collection,"Campus_Model")
    refs=add_collection(scene.collection,"Review_Reference")
    review=add_collection(scene.collection,"Review_Cameras")
    lights=add_collection(scene.collection,"Review_Lighting")
    fontfile=Path("C:/Windows/Fonts/msyh.ttc")
    font=bpy.data.fonts.load(str(fontfile)) if fontfile.exists() else None
    for row in raw["parts"]:
        put(row,refs if row["role"]=="context" else model_root,model,palette,font)
    for key,row in raw["views"].items():
        camera(review,key,row)
    sun=bpy.data.lights.new("北庭日光","SUN")
    sun.energy=2.1; sun.angle=math.radians(13)
    light=bpy.data.objects.new("北庭日光",sun)
    lights.objects.link(light)
    light.rotation_euler=(.47,.49,.33)
    a=Vector(raw["views"]["exterior"]["target"])
    area(lights,"屋面补光",1500,a+Vector((4,8,21)),a,14)
    scene.camera=review.objects["exterior"]
    scene["horizontal_crs"]="EPSG:32649"
    scene["vertical_datum"]="EGM2008 campus display frame"
    scene["scope"]="white model with photograph-estimated and inferred dimensions"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_x=1380;scene.render.resolution_y=920
    display(scene)
    for screen in bpy.data.screens:
        for region in screen.areas:
            if region.type=="VIEW_3D":
                rv=region.spaces.active.region_3d
                rv.view_location=a;rv.view_distance=57.
                rv.view_rotation=scene.camera.rotation_euler.to_quaternion()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)


def cut_preview(objects,z):
    import bmesh
    for ob in objects:
        bid=ob["component_id"]
        if ob.get("role") in ("roof","site","foundation") or bid.startswith("lecture.302.suspended"):
            ob.hide_render=True
            continue
        pts=[ob.matrix_world@Vector(v) for v in ob.bound_box]
        if min(v.z for v in pts)>=z:
            ob.hide_render=True
        elif max(v.z for v in pts)>z:
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.0002,
                                  plane_co=ob.matrix_world.inverted()@Vector((0,0,z)),
                                  plane_no=(ob.matrix_world.to_3x3().transposed()@Vector((0,0,1))).normalized(),
                                  clear_outer=True)
            g=ob.data.copy();bm.to_mesh(g);bm.free()
            ob.data=g


def select(objects,level,key,cut):
    for ob in objects:
        bid=ob["component_id"]
        if key in ELEVATIONS:
            visible=ob.get("level") is None and not bid.startswith(("site.blended","atrium.columns","guardian.")) and (
                ob.get("role")!="foundation" or bid.startswith("facade."))
        elif level:
            visible=ob.get("level")==level and not (bid.endswith(("/light",)) or bid.startswith("lecture.302.suspended"))
        else:
            visible=True
        ob.hide_render=not visible
    if cut is not None:
        cut_preview(objects,cut)


def render(selected=None,quick=False,cycles=False):
    model,raw=scene_data()
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    root=bpy.data.collections["Campus_Model"]
    ref=bpy.data.collections["Review_Reference"]
    light=bpy.data.collections["Review_Lighting"]
    dst=HERE/"visual"
    dst.mkdir(exist_ok=True)
    keys=selected or list(raw["views"])
    keys=sorted(keys,key=lambda k:k=="section")
    for key in keys:
        row=raw["views"][key]
        select(list(root.all_objects),row["level"],key,row["cut"])
        ref.hide_render=key in ELEVATIONS or bool(row["cut"] or row["level"])
        scene.camera=bpy.data.objects[key]
        lamps=[]
        if cycles and not row["technical"]:
            scene.render.engine="CYCLES"
            scene.cycles.samples=18;scene.cycles.use_denoising=True
            scene.view_settings.view_transform="AgX"
            if key in INTERIORS:
                eye=Vector(row["eye"]);center=Vector(row["target"])
                lamps.append(area(light,"室内校验光",370,eye+Vector((.6,-.3,1.4)),center,4.2))
                lamps.append(area(light,"室内反光",230,eye.lerp(center,.76)+Vector((.2,.6,1.)),center,3.9))
        else:
            display(scene,key in INTERIORS)
        scene.render.resolution_x,scene.render.resolution_y=row["pixels"]
        scene.render.resolution_percentage=67 if quick else 100
        scene.render.filepath=str(dst/(key+("_快速" if quick else "")+".png"))
        bpy.ops.render.render(write_still=True)
        for lamp in lamps:
            bpy.data.objects.remove(lamp,do_unlink=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","render"])
    p.add_argument("--views",nargs="*")
    p.add_argument("--quick",action="store_true")
    p.add_argument("--cycles",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        build()
    else:
        render(args.views,args.quick,args.cycles)
