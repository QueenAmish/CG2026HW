"""Render independent views of the saved 501 model, including reversible sections."""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry_501 import CENTRE, D, L, MATRIX, UX, UY, Z, world


def render(root):
    source = json.loads((root/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    visual=root/"visual"
    visual.mkdir(exist_ok=True)
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.display.render_aa="16"
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=-.10
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.studio_light="paint.sl"
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.curvature_ridge_factor=1.42
    shading.curvature_valley_factor=1.16
    shading.cavity_ridge_factor=1.13
    shading.cavity_valley_factor=1.25
    shading.show_object_outline=False
    shading.background_type="WORLD"
    scene.world.color=(.72,.74,.76)
    cam=scene.camera
    objs=list(bpy.data.collections[source["collection"]].all_objects)

    reference=json.loads((root/"R19.6_北面同机位.json").read_text(encoding="utf-8"))

    def take(name,eye,target,scale=None,size=(1340,860),focal=24,top=False,fitted=False):
        cam.location=world(eye)
        if fitted:
            basis=MATRIX.to_3x3()
            frame=Matrix((basis@Vector(reference["local_right"]),basis@Vector(reference["local_up"]),
                          -(basis@Vector(reference["local_forward"])))).transposed()
            cam.rotation_euler=frame.to_euler()
            cam.location=world(reference["local_eye"])
            cam.data.sensor_fit="HORIZONTAL"
            cam.data.sensor_width=36
            focal=reference["blender_lens_mm_at_sensor36"]
        elif top:
            mat=Matrix(((UX,-UY,0),(UY,UX,0),(0,0,1)))
            cam.rotation_euler=mat.to_euler()
        else:
            cam.rotation_euler=(Vector(world(target))-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.type="PERSP" if scale is None else "ORTHO"
        if scale is not None:
            cam.data.ortho_scale=scale
        cam.data.lens=focal
        cam.data.clip_start=.035
        scene.render.resolution_x,scene.render.resolution_y=size
        scene.render.filepath=str(visual/(name+".png"))
        bpy.ops.render.render(write_still=True)
        print("verified render:",name,flush=True)

    def isolate(visible):
        for obj in objs:
            obj.hide_render = not visible(obj)

    def section(test,planes):
        originals=[]
        for obj in objs:
            obj.hide_render=not test(obj)
            if obj.hide_render:
                continue
            mesh=obj.data
            if not mesh.vertices:
                continue
            bm=bmesh.new()
            bm.from_mesh(mesh)
            for where,direction in planes:
                elements=[*bm.verts,*bm.edges,*bm.faces]
                cuts=bmesh.ops.bisect_plane(bm,geom=elements,dist=.00007,plane_co=where,
                                           plane_no=direction,clear_outer=True)
                candidate=[edge for edge in cuts["geom_cut"] if isinstance(edge,bmesh.types.BMEdge)
                           and edge.is_valid and edge.is_boundary]
                if candidate:
                    bmesh.ops.holes_fill(bm,edges=candidate,sides=0)
            if bm.faces:
                clipped=bpy.data.meshes.new("只读剖视 · "+obj.name)
                bm.to_mesh(clipped)
                for mat in mesh.materials:
                    clipped.materials.append(mat)
                obj.data=clipped
                originals.append((obj,mesh,clipped))
            else:
                obj.hide_render=True
            bm.free()
        return originals

    def reset(originals):
        for obj,mesh,cut in originals:
            obj.data=mesh
            bpy.data.meshes.remove(cut)
        isolate(lambda _: True)

    iso_size=(1360,900)
    across=(CENTRE,D/2,21.6)
    north_eye=(CENTRE,D+50,21.6)
    south_eye=(CENTRE,-50,21.6)
    isolate(lambda o:o.get("role")!="site")
    take("comparison_after",(CENTRE,22,17),(CENTRE,11,20),None,(1440,1080),fitted=True)
    take("north",north_eye,across,43.5,(1510,700))
    take("south",south_eye,across,43.5,(1510,700))
    take("east",(L+51,D/2,21.3),across,18.0,(1050,860))
    take("west",(-49,D/2,21.3),across,18.0,(1050,860))
    take("exterior",(L+9,32.0,31.0),(CENTRE,5.6,20.8),46.0,iso_size)
    take("roof",(CENTRE,D/2,54),(CENTRE,D/2,21.4),43.1,(1440,700),top=True)
    take("corner_NW",(-5.9,17.9,23.6),(6.5,8.0,20.6),17.4,iso_size)
    take("corner_SE",(L+9,-10,22.5),(L-5,2.8,20.6),17.2,iso_size)

    isolate(lambda o:True)
    take("wall_site",(L+8,-5.1,17.9),(L-2,2.8,16.8),13.7,iso_size)
    take("entry",(CENTRE+4.06,20.25,19.00),(CENTRE,10.52,17.93),10.40,iso_size)
    take("north_window_junction",(CENTRE+5.4,15.8,19.8),(CENTRE+3.39,10.93,18.75),
         4.9,(1280,860))
    take("north_dormer_close",(CENTRE+3.9,D+6.7,30.11),(CENTRE,9.56,28.37),7.25,(1280,900))
    take("north_plaques",(CENTRE-.25,19.5,18.11),(CENTRE,11.05,18.59),5.35,(1240,890))
    take("interior",(9.0,1.16,17.84),(12.89,5.09,17.45),None,iso_size,17)
    take("interview_107",(33.7,6.65,17.85),(28.5,2.7,17.2),None,iso_size,17)
    take("microphone_103",(15.2,5.13,17.94),(12.72,5.75,17.64),None,(1080,820),48)
    take("gallery_L2",(3.1,9.60,21.03),(16.6,9.08,20.34),None,(1280,840),20)
    take("gallery_window_inside",(CENTRE+4.20,8.76,20.97),(CENTRE+3.29,10.94,20.63),
         None,(1240,840),18)

    for i,z in enumerate(Z):
        lower=z-.24
        upper=z+1.22
        keep=lambda obj: obj.get("build_group") not in {"roof","site","entry"}
        planes=[((0,0,upper),(0,0,1)),((0,0,lower),(0,0,-1))]
        original=section(keep,planes)
        take(f"floor_L{i+1}",(CENTRE,D/2,41.5),(CENTRE,D/2,z),41.65,(1530,740),top=True)
        reset(original)
    original=section(lambda obj:obj.get("role")!="site", [((0,7.89,0),(0,1,0))])
    take("section",(CENTRE+12,29.8,28.0),(CENTRE,4.6,21.0),43.0,(1500,820))
    take("section_stair",(CENTRE+6,16.7,26.2),(CENTRE,5.7,20.55),12.5,(1150,850))
    take("stair_rail_detail",(22.85,11.60,23.93),(19.33,6.42,21.55),5.6,(1070,810))
    reset(original)

    # Compare the two architectural versions with the identical calibrated camera.
    isolate(lambda o:o.get("role")!="site")
    old=root.parents[1]/"批次31"/root.name/"model.blend"
    if old.is_file():
        isolate(lambda _:False)
        with bpy.data.libraries.load(str(old),link=False) as (_source, export):
            export.collections=["Campus_Model"]
        before=export.collections[0]
        bpy.context.scene.collection.children.link(before)
        bpy.context.view_layer.update()
        for item in list(before.all_objects):
            if item is not None and item.get("role")=="site":
                item.hide_render=True
        take("comparison_before",(CENTRE,22,17),(CENTRE,11,20),None,(1440,1080),fitted=True)
    (root/"视图回读.json").write_text(json.dumps({
        "source":"model.blend","camera_axes":"建筑局部正交四向",
        "comparison_pose_file":"R19.6_北面同机位.json",
        "previous":"批次31 同位组件在 R19.5 的建筑立面",
        "section_clipped_local_y_m":7.89,"floor_cut_above_level_m":1.22,
        "views":sorted(f.name for f in visual.glob("*.png"))
    },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    render(HERE)
