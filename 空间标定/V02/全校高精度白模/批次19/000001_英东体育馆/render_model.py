"""Independently reopen the delivered model to render every named review view."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector


VIEWS={
    "south":((0,-101,23.55),(0,0,23.55),78,27,(1550,860)),
    "east":((114,-3.4,23.05),(0,-3.4,23.05),59,34,(1500,870)),
    "north":((0,106,23.50),(0,0,23.50),77,34,(1550,860)),
    "west":((-107,-3.5,23.10),(0,-3.5,23.10),62,31,(1500,870)),
    "exterior":((74,-95,66),(0,-3.5,19.25),94,33,(1600,1060)),
    "wall_site":((49,-48,27.0),(22,-15.8,19.4),48,32,(1530,1010)),
    "roof":((0,0,122),(0,0,20),82,34,(1500,1220)),
    "corner_southeast":((52,-44,35.5),(23,-11.,20.9),48,30,(1490,1020)),
    "corner_northwest":((-46,37,32.5),(-16,14.8,20.01),54,28,(1480,1020)),
    "south_entry":((27.3,-25.25,19.55),(22,-15.51,18.67),None,29,(1450,1000)),
    "west_entry":((-43.6,-17.8,23.48),(-33.8,-6.68,18.41),None,26,(1450,1000)),
    "west_stair_support":((-34.8,-13.91,17.62),(-34.20,-6.2,17.58),None,24,(1450,1000)),
    "west_wall_joint_no_shadow":((-43.6,-17.8,23.48),(-33.8,-6.68,18.41),None,26,(1450,1000)),
    "east_entry":((45.2,-17.03,24.56),(34.16,-6.3,18.75),None,29,(1460,1000)),
    "south_same_view":((.1,-37.53,18.68),(0,-15.50,22.79),None,25,(1500,1000)),
    "south_2021_view":((.9,-44.40,17.78),(0,-15.49,22.65),None,24,(1500,1020)),
    "annex_north":((30,43.0,27.0),(6.11,16.32,19.50),57,32,(1470,1000)),
    "interior":((8.46,-12.93,18.19),(9.02,11.4,20.28),None,17.8,(1580,1050)),
    "court_other_half":((-8.48,12.66,18.04),(-8.9,-9.9,20.42),None,16.9,(1510,1010)),
    "arena_net_detail":((13.60,-7.15,18.23),(11.93,1.93,19.42),None,23,(1430,970)),
    "space_frame":((14.55,-8.64,20.03),(1.42,4.20,27.75),None,18,(1510,1010)),
    "pingpong":((24.31,-3.72,21.74),(24.79,11.0,22.13),None,17.1,(1490,1020)),
    "table_detail":((27.83,.47,22.05),(24.32,3.31,21.04),None,27,(1450,990)),
    "team_room":((-25.18,6.08,18.24),(-19.01,9.24,17.93),None,18.8,(1490,1010)),
    "west_training":((-22.83,-3.67,21.88),(-25.18,11.79,21.92),None,19,(1460,1010)),
    "north_service":((3.9,18.45,18.33),(6.66,21.54,17.92),None,19,(1420,970)),
    "section":((2.5,-101.0,23.90),(2.5,0,23.90),82,32,(1600,920)),
    "section_south_north":((-104,-2.4,23.5),(0,-2.4,23.5),75,32,(1550,930)),
    "floor_L1":((0,-1.83,114),(0,-1.83,16.5),83,32,(1500,1190)),
    "floor_L2":((0,-.38,115),(0,-.38,19.3),83.5,32,(1500,1190)),
}

FOREGROUND_DEPTH={"north":78.90,"west":66.82,"east":73.58}

TRIM_CUTS={
    "section":("v",-7.02,1),
    "section_south_north":("u",-4.82,1),
    "floor_L1":("z",18.23,-1),
    "floor_L2":("z",22.37,-1),
}


class Review:
    def __init__(self,folder):
        self.folder=folder
        self.stage=folder/"visual"
        self.stage.mkdir(exist_ok=True)
        self.model=json.loads((folder/"model.json").read_text(encoding="utf8"))
        self.angle=math.radians(self.model["axis_rotation_from_east_deg"])
        self.u=Vector((math.cos(self.angle),math.sin(self.angle),0.0))
        self.v=Vector((-math.sin(self.angle),math.cos(self.angle),0.0))
        self.n=Vector((0.,0.,1.))
        self.anchor=Vector((*self.model["world_axis_anchor_m"],0.))
        self.scene=bpy.data.scenes[self.model["scene"]]
        self.camera=self.scene.camera
        self.root=bpy.data.collections["Campus_Model"]
        self.original={ob.name:(ob.data,ob.hide_render) for ob in self.root.all_objects if ob.type=="MESH"}
        self.section_object=None
        self.scene.render.engine="BLENDER_WORKBENCH"
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.image_settings.color_mode="RGB"
        self.scene.render.resolution_percentage=100
        self.scene.render.film_transparent=False
        self.scene.display.render_aa="16"
        self.shading=self.scene.display.shading
        self.shading.light="STUDIO"
        self.shading.studio_light="paint.sl"
        self.shading.use_studiolight_view_rotation=False
        self.shading.color_type="MATERIAL"
        self.shading.show_backface_culling=False
        self.shading.background_type="WORLD"
        self.shading.show_cavity=True
        self.shading.cavity_type="BOTH"
        self.shading.cavity_ridge_factor=1.05
        self.shading.cavity_valley_factor=1.05
        self.shading.curvature_ridge_factor=1.07
        self.shading.curvature_valley_factor=.80
        self.shading.show_object_outline=False
        self.scene.world.color=(.81,.825,.807)
        self.scene.view_settings.view_transform="Standard"
        self.scene.view_settings.look="None"
        self.scene.view_settings.exposure=.05
        self.camera.data.clip_start=.036
        self.camera.data.clip_end=450.

    def vec(self,p):
        return self.anchor+self.u*p[0]+self.v*p[1]+self.n*p[2]

    def discard_work(self):
        if self.section_object is not None:
            mesh=self.section_object.data
            bpy.data.objects.remove(self.section_object,do_unlink=True)
            bpy.data.meshes.remove(mesh)
            self.section_object=None
        for name,(mesh,visible) in self.original.items():
            ob=bpy.data.objects[name]
            if ob.data!=mesh:
                copy=ob.data
                ob.data=mesh
                bpy.data.meshes.remove(copy)
            ob.hide_render=visible

    def section_caps(self,axis,cut,s):
        direction={"u":self.u,"v":self.v,"z":self.n}[axis]*s
        plane=direction*(cut*s)+self.anchor
        solids={"floor","wall","roof","site_retaining","column","canopy","landing","stair"}
        all_coords,all_faces=[],[]
        for ob in self.root.all_objects:
            if ob.hide_render or ob.get("role") not in solids:
                continue
            matrix=ob.matrix_world
            values=[direction.dot(matrix@Vector(p)-plane) for p in ob.bound_box]
            if not min(values)<0.<max(values):
                continue
            coords=[matrix@q.co for q in ob.data.vertices]
            d=[direction.dot(p-plane) for p in coords]
            joints={}
            for poly in ob.data.polygons:
                ids=list(poly.vertices)
                intersections=[]
                for a,b in zip(ids,ids[1:]+ids[:1]):
                    if (d[a]<0.)!=(d[b]<0.):
                        p=coords[a].lerp(coords[b],d[a]/(d[a]-d[b]))+direction*.0275
                        intersections.append(tuple(round(float(v),5) for v in p))
                if len(intersections)==2 and intersections[0]!=intersections[1]:
                    a,b=intersections
                    joints.setdefault(a,set()).add(b)
                    joints.setdefault(b,set()).add(a)
            walked=set()
            for p0,edges in joints.items():
                if p0 in walked or len(edges)!=2:
                    continue
                loop=[p0]
                prev=None
                p=p0
                for _ in range(len(joints)):
                    nexts=joints[p]
                    if len(nexts)!=2:
                        break
                    q=next(k for k in nexts if k!=prev)
                    if q==p0:
                        if len(loop)>=3:
                            index=len(all_coords)
                            all_faces.append(tuple(range(index,index+len(loop))))
                            all_coords.extend(loop)
                        break
                    if q in loop:
                        break
                    loop.append(q)
                    prev,p=p,q
                walked.update(loop)
        if all_faces:
            mesh=bpy.data.meshes.new("Temporary cut plane faces")
            mesh.from_pydata(all_coords,(),all_faces)
            cap=bpy.data.objects.new("Temporary cut plane faces",mesh)
            self.scene.collection.children["Review_Context"].objects.link(cap)
            material=bpy.data.materials.get("Section review surface")
            if material is None:
                material=bpy.data.materials.new("Section review surface")
                material.diffuse_color=(.37,.40,.382,1.)
            mesh.materials.append(material)
            self.section_object=cap

    def draw(self,name):
        self.discard_work()
        position,target,scale,lens,size=VIEWS[name]
        interior={"interior","court_other_half","arena_net_detail","space_frame","pingpong","table_detail","team_room","west_training","north_service"}
        if name in interior:
            for ob in self.root.all_objects:
                if ob.get("is_glass"):
                    ob.hide_render=True
        if name.startswith("floor") or name.startswith("section"):
            if name.startswith("floor"):
                for ob in self.root.all_objects:
                    if ob.get("acceptance_layer") in {"roof","hall_high"}:
                        ob.hide_render=True
                    if name=="floor_L2" and ob.get("role") in {"site","site_trim","site_plinth","site_retaining"}:
                        ob.hide_render=True
                    if ob.get("component_id","").startswith("302-HALL-DIVIDER-"):
                        ob.hide_render=True
            self.section_caps(*TRIM_CUTS[name])
        data=self.camera.data
        self.camera.location=self.vec(position)
        self.camera.rotation_euler=(self.vec(target)-self.camera.location).to_track_quat("-Z","Y").to_euler()
        data.type="ORTHO" if scale else "PERSP"
        if name in TRIM_CUTS:
            axis,cut,sgn=TRIM_CUTS[name]
            camera_along=position[{"u":0,"v":1,"z":2}[axis]]
            data.clip_start=(cut-camera_along)*sgn
        else:
            data.clip_start=FOREGROUND_DEPTH.get(name,.036)
        data.lens=lens
        if scale:
            data.ortho_scale=scale
        self.shading.show_shadows=not name.startswith("floor") and name not in interior and name!="west_wall_joint_no_shadow"
        self.shading.studio_light="studio.sl" if name in interior else "paint.sl"
        self.scene.view_settings.exposure=.30 if name in interior else .09
        self.shading.studiolight_rotate_z=.29 if name in interior else .12
        self.scene.render.resolution_x,self.scene.render.resolution_y=size
        path=self.stage/(name+".png")
        self.scene.render.filepath=str(path)
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        return {
            "file":f"visual/{name}.png","camera_location_uvz_m":position,"camera_aim_uvz_m":target,
            "orthographic_width_m":scale,"lens_mm":lens,"resolution_px":list(size),
            "section_cut_basis":TRIM_CUTS.get(name),"presentation_foreground_clip_m":FOREGROUND_DEPTH.get(name),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()
        }


def run(folder,names):
    now=time.perf_counter()
    blend=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    task=Review(folder)
    checks=[task.draw(name) for name in names]
    task.discard_work()
    result={
        "source_model_sha256":hashlib.sha256(blend.read_bytes()).hexdigest(),
        "scene":task.scene.name,"how":"重新打开同一最终保存文件。剖面及平面用固定正交近裁切，在独立临时集合补真实网格交线所围剖面；照片视角使用Review_Context相机。",
        "elapsed_seconds":round(time.perf_counter()-now,3),"views":checks
    }
    manifest=folder/"验收视图来源.json"
    if manifest.exists() and len(names)!=len(VIEWS):
        previous=json.loads(manifest.read_text(encoding="utf8"))
        if previous["source_model_sha256"]==result["source_model_sha256"]:
            combined={r["file"]:r for r in previous["views"]+checks}
            result["views"]=[combined[f"visual/{name}.png"] for name in VIEWS if f"visual/{name}.png" in combined]
            result["elapsed_seconds"]+=previous.get("elapsed_seconds",0.)
    if len(result["views"])==len(VIEWS):
        manifest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("views",len(checks),result["elapsed_seconds"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("views",nargs="*",choices=VIEWS)
    opts=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    run(opts.directory.resolve(),opts.views or VIEWS)

