"""第二步将米制网格保存为 Blender；第三步从同一保存文件重开后绘制验收视图。"""
from __future__ import annotations

import argparse
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


ROOT=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def basis_from(b):
    u,v=b["u_axis"],b["v_axis"]
    x,y=b["origin_xy"]
    return Matrix(((u[0],v[0],0.,x),(u[1],v[1],0.,y),(0.,0.,1.,0.),(0.,0.,0.,1.)))


def new_group(label,parent):
    group=bpy.data.collections.new(label)
    parent.children.link(group)
    return group


def make_mesh(label,row,materials):
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(row["vertices"],[],row["faces"])
    mesh.update()
    for mat in row["materials"]:
        mesh.materials.append(materials[mat])
    if "face_materials" in row:
        mesh.polygons.foreach_set("material_index",row["face_materials"])
    if row.get("role") in ("landscape","site"):
        for face in mesh.polygons:
            face.use_smooth=True
    elif row.get("extra",{}).get("smooth_sides"):
        for face in mesh.polygons:
            face.use_smooth=abs(face.normal.z)<.25
    return mesh


def metadata(row,item,model):
    for key in ("part_id","entity_id","geometry_revision"):
        item[key]=model[key]
    item["component_id"]=row["id"]
    item["role"]=row["role"]
    item["evidence_state"]=row["state"]
    item["source_ids_json"]=json.dumps(row["sources"],ensure_ascii=False)
    item["level_id"]=row.get("level","shell")
    item["display_option"]=model["display_option"]
    for a,b in (("room","room_id"),("walk","walk_role")):
        if row.get(a):
            item[b]=row[a]
    for k,v in row.get("extra",{}).items():
        item[k]=v


def make_materials(palette):
    result={}
    for key,rgb in palette.items():
        mt=bpy.data.materials.new(key)
        mt.diffuse_color=(*rgb,1.)
        mt.use_nodes=True
        s=mt.node_tree.nodes.get("Principled BSDF")
        s.inputs["Base Color"].default_value=(*rgb,1.)
        s.inputs["Roughness"].default_value=.68
        if key=="glass":
            mt.diffuse_color=(*rgb,.58)
            s.inputs["Transmission Weight"].default_value=.85
            s.inputs["Roughness"].default_value=.13
            s.inputs["IOR"].default_value=1.45
        if key=="water":
            s.inputs["Roughness"].default_value=.24
        if key in ("steel","frame"):
            s.inputs["Metallic"].default_value=.33
        result[key]=mt
    return result


def labels(rows,group,basis,materials,model):
    for possible in ("C:/Windows/Fonts/simhei.ttf","C:/Windows/Fonts/msyh.ttc"):
        f=Path(possible)
        if f.is_file():
            font=bpy.data.fonts.load(str(f),check_existing=True)
            break
    else:
        font=None
    for row in rows:
        curve=bpy.data.curves.new(row["id"],"FONT")
        curve.body=row["chars"]
        curve.size=row["size"]
        curve.align_x="CENTER"
        curve.align_y="CENTER"
        curve.space_line=.97
        curve.extrude=.022
        curve.bevel_depth=.005
        curve.resolution_u=6
        if font:
            curve.font=font
        item=bpy.data.objects.new(row["id"],curve)
        group.objects.link(item)
        mat=Matrix.Rotation(math.pi/2,4,"X")
        if row["direction"]=="E":
            mat=Matrix.Rotation(math.pi/2,4,"Z")@mat
        item.matrix_world=basis@Matrix.Translation(row["pos"])@mat
        item.data.materials.append(materials[row["material"]])
        bpy.context.view_layer.objects.active=item
        item.select_set(True)
        bpy.ops.object.convert(target="MESH")
        item=bpy.context.view_layer.objects.active
        item.select_set(False)
        metadata({"id":row["id"],"role":"sign","state":"photo_estimated",
                  "sources":[row["source"]]},item,model)


def cm(scene,group,basis,name,loc,target,res=(1500,950),ortho=None,lens=None,absolute=False,top=False):
    camera=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,camera)
    group.objects.link(obj)
    a,b=Vector(loc),Vector(target)
    obj.location=a if absolute else basis@a
    if top:
        obj.rotation_euler=basis.to_quaternion().to_euler()
    else:
        direction=b if absolute else basis@b
        obj.rotation_euler=(direction-obj.location).to_track_quat("-Z","Y").to_euler()
    obj["resolution_px"]=res
    camera.clip_start=.042
    camera.clip_end=625.
    if ortho:
        camera.type="ORTHO"
        camera.ortho_scale=ortho
    else:
        camera.lens=lens
    return obj


def cameras(scene,group,basis,levels):
    for key,p in {"south":(224.,260.,21.80),"east":(325.,369.,21.80),
                  "north":(224.,485.,21.80),"west":(109.,369.,21.80)}.items():
        cm(scene,group,basis,key,p,(224.,369.,21.80),ortho=78.,absolute=True)
    poses={
      "exterior":((72,-61,49),(27,15.5,21.3),(1560,1070),94.,None),
      "wall_site":((85,-19,23),(49.9,4.4,13.1),(1500,960),54.,None),
      "entry_front":((20.5,-39.0,15.75),(20.7,4.2,22.20),(1500,990),None,28.0),
      "entrance_threshold":((18,-6.63,15.29),(19.06,5.28,15.26),(1450,880),None,20.2),
      "corner_SW":((-18,-16,22.7),(11.5,6.1,22.2),(1500,970),71.,None),
      "corner_NE":((67,64,42),(23.5,28.1,21.6),(1500,1000),69.4,None),
      "lake_view":((108,3.1,19.8),(43.4,10.1,20.8),(1500,970),None,32.5),
      "lake_piers":((71,-4,12.78),(53.6,4.1,11.33),(1500,900),None,29.7),
      "court_gallery":((27.3,17.4,23.33),(12.4,25.7,17.9),(1500,980),None,18.5),
      "roof_wave_detail":((-16,0.1,38.92),(0.94,5.74,34.0),(1400,920),None,37.0),
      "section":((37,-80,37.0),(24,18.0,19.5),(1500,990),78.5,None),
      "interior":((55.98,10.53,17.08),(38.60,3.71,16.41),(1500,940),None,18.35),
      "M203_reverse":((36.36,3.34,16.05),(56.33,3.74,15.34),(1500,944),None,18.3),
      "M203_section":((50.02,-47.1,22.9),(47.65,6.62,16.96),(1400,880),32.,None),
      "M203_fixed_seats":((52.34,8.44,16.12),(54.66,7.43,15.74),(1360,870),None,34.5),
      "M201":((13.61,9.20,15.87),(6.25,5.14,15.55),(1440,900),None,18.75),
      "M202":((36.29,29.91,15.79),(36.30,18.03,15.23),(1440,900),None,19.0),
      "M101":((18.95,9.44,12.15),(12.84,1.74,11.91),(1430,890),None,18.1),
      "foyer":((19.25,8.16,15.74),(25.65,-.77,15.49),(1450,880),None,20.0),
      "west_stair":((3.69,15.10,16.67),(-.11,7.06,15.48),(1380,940),None,18.9),
    }
    for name,(loc,target,res,ortho,lens) in poses.items():
        cm(scene,group,basis,name,loc,target,res,ortho=ortho,lens=lens)
    cm(scene,group,basis,"roof",(24.7,15.74,112.),(24.7,15.74,22.0),(1500,1400),ortho=80.4,top=True)
    for lev in levels:
        z=lev["floor_z_m"]
        cm(scene,group,basis,"floor_"+lev["id"],(25.8,17.23,z+64),(25.8,17.23,z),
           (1500,1350),ortho=76.6,top=True)


def shading(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    sh=scene.display.shading
    sh.light="STUDIO"
    sh.studio_light="studio.sl"
    sh.color_type="MATERIAL"
    sh.show_shadows=True
    sh.show_cavity=True
    sh.cavity_type="BOTH"
    sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.05
    sh.cavity_ridge_factor=1.33
    sh.cavity_valley_factor=1.15
    sh.show_specular_highlight=True
    sh.show_object_outline=False
    sh.background_type="WORLD"
    if scene.world is None:
        scene.world=bpy.data.worlds.new("Neutral surround")
    scene.world.color=(.72,.73,.708)
    scene.display.render_aa="16"
    scene.view_settings.view_transform="Standard"
    scene.view_settings.exposure=.57
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=29
    scene.render.resolution_percentage=100


def build(model):
    with gzip.open(ROOT/"model_meshes.json.gz","rt",encoding="utf8") as f:
        data=json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=model["scene"]
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene["display_option"]=model["display_option"]
    scene["identities"]=json.dumps({k:model[k] for k in ("part_id","entity_id","geometry_revision")})
    base=new_group("Campus_Model",scene.collection)
    staging=new_group("审阅相机与场地参考",scene.collection)
    context=new_group("归属 387 的连续参考地面",staging)
    planting=new_group("内庭景观参考",staging)
    planting.hide_render=True
    planting.hide_viewport=True
    view=new_group("验收视角",staging)
    buckets={l["id"]:new_group(l["id"],base) for l in model["levels"]}
    for key,label in (("shell","外壳"),("roof","屋面"),("annex","临湖弧翼"),("portal","入口砖框"),("site","场地")):
        buckets[key]=new_group(label,base)
    basis=basis_from(model["basis"])
    mats=make_materials(data["materials"])
    meshlets={name:make_mesh(name,row,mats) for name,row in data["prototypes"].items()}
    for row in data["rows"]:
        mat=basis
        if "prototype" in row:
            mesh=meshlets[row["prototype"]]
            mat=mat@Matrix.Translation(row["origin"])@Matrix.Rotation(row["angle"],4,"Z")
        else:
            mesh=make_mesh(row["id"],row,mats)
        item=bpy.data.objects.new(row["id"],mesh)
        fallback=buckets.get(row["level"],buckets["shell"])
        notes=row.get("extra",{})
        group=planting if notes.get("reference_vegetation") else context if notes.get("outside_Campus_Model") else fallback
        group.objects.link(item)
        item.matrix_world=mat
        if group==fallback:
            metadata(row,item,model)
    labels(data["labels"],buckets["shell"],basis,mats,model)
    cameras(scene,view,basis,model["levels"])
    shading(scene)
    scene.camera=bpy.data.objects["exterior"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_distance=85.
                area.spaces.active.region_3d.view_location=basis@Vector((24.,17.0,21.0))
                area.spaces.active.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                area.spaces.active.shading.type="SOLID"
                area.spaces.active.shading.color_type="MATERIAL"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print("Saved",ROOT/"model.blend",len(base.all_objects),"model objects")


def cut_by_plane(objects,basis,y,select=lambda ob: True):
    p_world=basis@Vector((0,y,0))
    norm=basis.to_3x3()@Vector((0,1,0))
    restore=[]
    for obj in objects:
        before=obj.hide_render
        if not select(obj):
            obj.hide_render=True
            restore.append((obj,before,None))
            continue
        depths=[(obj.matrix_world@Vector(p)-p_world).dot(norm) for p in obj.bound_box]
        if max(depths)<-.001:
            obj.hide_render=True
            restore.append((obj,before,None))
        elif min(depths)<-.009 and max(depths)>.009:
            was_mesh=obj.data
            now_mesh=obj.data.copy()
            obj.data=now_mesh
            inv=obj.matrix_world.inverted()
            p=inv@p_world
            normal=(obj.matrix_world.to_3x3().transposed()@norm).normalized()
            mesh=bmesh.new()
            mesh.from_mesh(now_mesh)
            result=bmesh.ops.bisect_plane(mesh,geom=[*mesh.verts,*mesh.edges,*mesh.faces],
                      dist=.00025,plane_co=p,plane_no=normal,clear_inner=True,clear_outer=False)
            rims=[x for x in result["geom_cut"] if isinstance(x,bmesh.types.BMEdge) and x.is_valid and len(x.link_faces)==1]
            if rims:
                bmesh.ops.holes_fill(mesh,edges=rims,sides=0)
            mesh.to_mesh(now_mesh)
            mesh.free()
            restore.append((obj,before,was_mesh))
    return restore


def restore_visibility(changes):
    for obj,display,mesh in changes:
        obj.hide_render=display
        if mesh is not None:
            unused=obj.data
            obj.data=mesh
            bpy.data.meshes.remove(unused)


def floor_visibility(items,lid):
    retain=[]
    for ob in items:
        current=ob.get("level_id")
        name=ob.get("component_id","")
        room=ob.get("room_id")
        keep=current==lid
        if current==lid and (ob.get("role")=="ceiling" or "ceiling" in name or "projector" in name):
            keep=False
        if lid=="L2" and room=="M203":
            if ("wall" in name or "tread." in name or "fixed_seat." in name or "stage" in name):
                keep=True
            if "beam" in name or "stage.light" in name:
                keep=False
        if lid=="L1" and name.startswith("lake.arc.supporting"):
            keep=False
        if keep!=(not ob.hide_render):
            retain.append((ob,ob.hide_render,None))
            ob.hide_render=not keep
    return retain


def renders(model, requested):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    basis=basis_from(model["basis"])
    dest=ROOT/"visual"
    dest.mkdir(exist_ok=True)
    objects=[obj for obj in scene.objects if obj.type=="MESH"]
    views=requested or sorted(obj.name for obj in scene.objects if obj.type=="CAMERA")
    for tag in views:
        scene.display.shading.show_shadows=not tag.startswith("floor_")
        if tag.startswith("floor_"):
            st=floor_visibility(objects,tag[6:])
        elif tag=="section":
            st=cut_by_plane(objects,basis,5.25)
        elif tag=="M203_section":
            st=cut_by_plane(objects,basis,3.55,
               select=lambda obj: obj.get("room_id")=="M203" or obj.name.startswith(("lake.arc.","site.lake")))
        else:
            st=[]
        try:
            view=bpy.data.objects[tag]
            scene.camera=view
            scene.render.resolution_x=int(view["resolution_px"][0])
            scene.render.resolution_y=int(view["resolution_px"][1])
            scene.render.filepath=str(dest/(tag+".png"))
            bpy.ops.render.render(write_still=True)
            print(f"view {tag}",flush=True)
        finally:
            restore_visibility(st)
    return len(views)


def main():
    cmd=argparse.ArgumentParser()
    cmd.add_argument("--render",action="store_true")
    cmd.add_argument("--views",default="")
    args=cmd.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    model=read(ROOT/"model.json")
    if args.render:
        count=renders(model,args.views.split(",") if args.views else [])
        print(f"{count} reopened views")
    else:
        build(model)


if __name__=="__main__":
    main()

