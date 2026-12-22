"""Render compass elevations and interior checks from a read-only saved 357 model."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


def config(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=82
    scene.render.film_transparent=False
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard"
    scene.view_settings.exposure=.28
    scene.display.render_aa="16"
    s=scene.display.shading
    s.light="STUDIO"
    s.studiolight_rotate_z=.23
    s.color_type="MATERIAL"
    s.show_shadows=False
    s.show_specular_highlight=True
    s.show_cavity=True
    s.cavity_type="BOTH"
    s.curvature_ridge_factor=1.0
    s.curvature_valley_factor=1.1
    s.cavity_ridge_factor=1.0
    s.cavity_valley_factor=1.05
    s.background_type="WORLD"
    scene.world.color=(.81,.81,.79)


class CameraRig:
    def __init__(self, scene, data):
        self.scene=scene
        self.camera=scene.camera
        angles=data["axes"]
        angle=math.radians(angles["u_clockwise_from_east_deg"])
        self.east,self.south=(math.cos(angle),-math.sin(angle)),(-math.sin(angle),-math.cos(angle))
        self.origin=angles["origin_xy_m"]
        self.views={}
        self.out=None

    def world(self,u,v,z):
        return Vector((self.origin[0]+u*self.east[0]+v*self.south[0],
                       self.origin[1]+u*self.east[1]+v*self.south[1],z))

    def orientation(self,eye,target,scale=None,lens=None,world=False,plan=False):
        p,q=(Vector(eye),Vector(target)) if world else (self.world(*eye),self.world(*target))
        self.camera.location=p
        if plan:
            right=Vector((*self.east,0.))
            up=Vector((-self.south[0],-self.south[1],0.))
            backward=Vector((0.,0.,1.))
            self.camera.rotation_euler=Matrix((right,up,backward)).transposed().to_euler()
        else:
            self.camera.rotation_euler=(q-p).to_track_quat("-Z","Y").to_euler()
        data=self.camera.data
        data.clip_start=.035
        data.clip_end=350
        if scale is not None:
            data.type="ORTHO"
            data.ortho_scale=scale
        else:
            data.type="PERSP"
            data.lens=lens

    def render(self,name,spec,res=(1120,780)):
        self.orientation(**spec)
        scene=self.scene
        scene.render.resolution_x,scene.render.resolution_y=res
        filename=self.out/f"{name}.png"
        scene.render.filepath=str(filename)
        bpy.ops.render.render(write_still=True)
        self.views[name]={"camera_world":list(self.camera.location),"target":spec["target"],"view":spec,
                          "size_px":list(res),"file_sha256":digest(filename)}


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def ortho(eye,target,scale,world=False,plan=False):
    return dict(eye=eye,target=target,scale=scale,world=world,plan=plan)


def perspective(eye,target,lens):
    return dict(eye=eye,target=target,lens=lens)


def planes(rig,only=None):
    target=(493.3,320.5,17.3)
    views={
        "south":ortho((493.3,230,17.3),target,61.,True),
        "east":ortho((580,320.5,17.3),target,60.,True),
        "north":ortho((493.3,401,17.3),target,61.,True),
        "west":ortho((415,320.5,17.3),target,59.,True),
        "exterior":ortho((-35,-50,43),(24,15,15.7),67.),
        "roof":ortho((24.7,16.72,96),(24.7,16.72,17.9),68.4,plan=True),
        "wall_site":ortho((-11.8,-15.3,18.5),(7.2,2.8,12.32),27.4),
        "same_view_air21":ortho((-55,4.0,56),(21.8,14.8,17.2),57.),
        "northwest_turn":ortho((-17,-22.2,23.2),(8.11,4.5,15.86),29.5),
        "southeast_turn":ortho((59.0,57.4,31.8),(37.1,29.27,15.6),30.2),
        "north_entry":ortho((2.7,-17.0,17.17),(7.82,-.54,13.78),20.),
        "south_entry":ortho((30.66,44.4,18.45),(27.20,33.24,13.68),19.9),
        "north_door_fittings":perspective((10.82,-4.82,14.37),(7.72,.32,13.58),32.),
        "south_door_fittings":perspective((28.90,38.25,14.42),(27.28,33.78,13.54),29.),
        "west_windows":ortho((-14.4,15.5,16.8),(4.0,13.2,16.84),24.3),
        "interior":perspective((12.93,18.62,13.92),(19.1,22.94,13.78),21.0),
        "first_stall_line":perspective((31.98,18.83,14.05),(33.95,11.83,13.88),18.6),
        "first_bread_workstation":perspective((36.29,5.77,14.12),(38.45,6.86,13.56),19.4),
        "second_noodle_counter":perspective((36.65,12.85,17.72),(37.29,7.34,17.32),22.5),
        "wash_room":perspective((35.53,24.63,14.05),(40.64,25.87,13.48),17.8),
        "stair":perspective((6.055,5.00,13.73),(6.45,8.64,14.29),19.5),
        "airwell":perspective((28.66,15.86,18.47),(30.67,8.43,15.83),18.),
        "third_staff_plant":perspective((25.03,6.76,21.24),(27.89,2.99,21.03),18.5),
        "third_exhaust_fittings":perspective((27.63,5.39,21.10),(26.10,2.68,21.12),21.4),
    }
    for key,view in views.items():
        if only is None or key in only:
            rig.render(key,view)


def floor(rig,models,level):
    visibility={o:o.hide_render for o in rig.scene.objects}
    original={}
    cut=bpy.data.materials.get("357 · deep")
    for o in rig.scene.objects:
        lv=o.get("level")
        o.hide_render=(o not in models or lv!=level or o.get("cut_group")=="overhead" or o.get("role")=="foundation")
        if o!=rig.camera and not o.hide_render and o.get("role")=="wall":
            original[o]=o.data
            m=o.data.copy()
            m.materials.append(cut)
            for face in m.polygons:
                if face.normal.z>.89:
                    face.material_index=len(m.materials)-1
            o.data=m
    rig.camera.hide_render=False
    third=level=="L3"
    target=(17.48,9.78,19.7) if third else (24.64,17.26,12.26 if level=="L1" else 16.03)
    u,v,z=target
    rig.render(f"floor_{level}",ortho((u,v,z+88),target,37.5 if third else 55.5,plan=True),res=(1080,1000))
    for o,mesh in original.items():
        temp=o.data
        o.data=mesh
        bpy.data.meshes.remove(temp)
    for o,v in visibility.items():
        o.hide_render=v


def section(rig,models):
    # Cut west of the second flight. Sliced meshes exist in memory for the view.
    axis=Vector((*rig.east,0.))
    cut=rig.world(6.91,0,0)
    old={}
    vis={}
    for ob in models:
        if ob.type!="MESH":
            continue
        vis[ob]=ob.hide_render
        if ob.get("cut_group")=="overhead":
            ob.hide_render=True
            continue
        lengths=[(ob.matrix_world@p.co-cut).dot(axis) for p in ob.data.vertices]
        if max(lengths,default=-1) < 0.0:
            ob.hide_render=True
        elif min(lengths,default=1) < 0.0:
            old[ob]=ob.data
            mesh=ob.data.copy()
            bm=bmesh.new()
            bm.from_mesh(mesh)
            data=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.0001,
                                       plane_co=ob.matrix_world.inverted()@cut,
                                       plane_no=ob.matrix_world.to_3x3().transposed()@axis,
                                       clear_inner=True, clear_outer=False)
            edges=[e for e in data["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edges and ob.get("role") not in {"site","reference"}:
                fill=bmesh.ops.holes_fill(bm,edges=edges,sides=0)
                cut_mat=bpy.data.materials.get("357 · reveal")
                if cut_mat is not None:
                    mesh.materials.append(cut_mat)
                    for face in fill["faces"]:
                        face.material_index=len(mesh.materials)-1
            bm.to_mesh(mesh)
            bm.free()
            ob.data=mesh
    rig.render("section",ortho((-38,25.3,28.9),(23.7,15.1,16.0),61.8),res=(1250,850))
    for ob,mesh in old.items():
        temp=ob.data
        ob.data=mesh
        bpy.data.meshes.remove(temp)
    for ob,v in vis.items():
        ob.hide_render=v


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--only",nargs="+")
    p.add_argument("--out",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    root=args.directory.resolve()
    path=root/"model.blend"
    ref=digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    config(scene)
    plan=json.loads((root/"design_357.json").read_text(encoding="utf-8"))
    rig=CameraRig(scene,plan)
    rig.out=args.out.resolve() if args.out else root/"visual"
    rig.out.mkdir(parents=True,exist_ok=True)
    parts=list(bpy.data.collections["Campus_Model"].all_objects)
    selected=set(args.only) if args.only else None
    if not selected or "section" in selected:
        section(rig,list(scene.objects))
    for level in ["L1","L2","L3"]:
        if not selected or f"floor_{level}" in selected:
            floor(rig,parts,level)
    planes(rig,selected)
    if digest(path)!=ref:
        raise RuntimeError("Rendered file was modified")
    if not selected:
        report={"saved_blender_sha256":ref,"render_engine":scene.render.engine,"views":rig.views}
        (root/"render_source_357.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()


