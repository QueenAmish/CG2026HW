"""Reopen the 266 master blend and generate neutral review views."""
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
VIS=HERE/"visual"


class Review:
    def __init__(self):
        self.plan=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
        bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
        self.scene=bpy.data.scenes[self.plan["scene"]]
        bpy.context.window.scene=self.scene
        self.camera=self.scene.camera
        self.objects=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
        self.by_id={r["id"]:r for r in self.plan["rooms"]}
        self.basis=self.plan["local_sketch_basis"]
        self.original={o:o.data for o in self.objects}
        self.temporary={}
        self.specifications=[]
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.image_settings.color_mode="RGB"
        self.scene.render.resolution_percentage=100
        self.scene.display.render_aa="16"
        self.scene.world.color=(.71,.73,.75)
        self.scene.view_settings.exposure=.56
        display=self.scene.display.shading
        display.light="STUDIO"
        display.studio_light="paint.sl"
        display.color_type="MATERIAL"
        display.show_shadows=True
        display.show_cavity=True
        display.cavity_type="BOTH"
        display.curvature_ridge_factor=1.23
        display.curvature_valley_factor=.91
        display.cavity_ridge_factor=1.12
        display.cavity_valley_factor=.57
        display.show_specular_highlight=False
        display.background_type="WORLD"
        display.show_object_outline=False

    def world(self,p):
        x,y,z=p
        b=self.basis
        u,v=b["u"],b["v"]
        return Vector((b["origin_xy_m"][0]+x*u[0]+y*v[0],b["origin_xy_m"][1]+x*u[1]+y*v[1],z))

    def clear(self):
        for obj in self.objects:
            obj.hide_render=False
        for obj,new in self.temporary.items():
            obj.data=self.original[obj]
            bpy.data.meshes.remove(new)
        self.temporary.clear()

    def clip_plane(self,loc,vec,keep_positive):
        normal=Vector(vec)
        for o in self.objects:
            if o.hide_render:
                continue
            corner=[o.matrix_world@Vector(v) for v in o.bound_box]
            dots=[normal.dot(a-loc) for a in corner]
            show=max(dots)>=0 if keep_positive else min(dots)<=0
            if not show:
                o.hide_render=True
                continue
            keep_all=min(dots)>=0 if keep_positive else max(dots)<=0
            if keep_all:
                continue
            inv=o.matrix_world.inverted()
            cut_normal=inv.to_3x3()@normal
            mesh=bmesh.new()
            mesh.from_mesh(o.data)
            content=[*mesh.verts,*mesh.edges,*mesh.faces]
            bmesh.ops.bisect_plane(mesh,geom=content,dist=.0007,plane_co=inv@loc,plane_no=cut_normal,
                                  clear_inner=keep_positive,clear_outer=not keep_positive)
            if not mesh.faces:
                o.hide_render=True
            else:
                edited=o.data.copy()
                mesh.to_mesh(edited)
                o.data=edited
                self.temporary[o]=edited
            mesh.free()

    def show_floor(self,level):
        for o in self.objects:
            o.hide_render=o.get("floor_id")!=level
            if o.get("view_group") in ("ceiling","roof_details","roof","entry_joinery"):
                o.hide_render=True

    def show_room(self,level,optional_room=None):
        self.show_floor(level)
        upper = {"L1":"L2","L2":"L3","L3":"L4","L4":"L5","L5":"L6"}.get(level)
        for o in self.objects:
            if o.get("floor_id")==upper and o.get("view_group")=="slab":
                o.hide_render=False
            if o.get("floor_id")==level and o.get("view_group")=="ceiling":
                o.hide_render=False
            if o.get("view_group")=="entry_joinery" and level=="L1":
                o.hide_render=False

    def view(self,name,eye,target,*,scale=None,lens=31,size=(1480,1010),section=None,
             level=None,room=False,only_stairs=False,show_roof=False,absolute_eye=False):
        self.clear()
        interior_views = room or only_stairs
        self.scene.display.shading.light="FLAT" if interior_views else "STUDIO"
        self.scene.display.shading.show_shadows=not interior_views
        self.scene.view_settings.exposure=-.27 if interior_views else (.90 if name in ("north","west") else .73)
        if level:
            self.show_room(level) if room else self.show_floor(level)
        if only_stairs:
            for o in self.objects:
                key=o["component_id"]
                o.hide_render=not("ST-A" in key and o.get("floor_id") in ("L1","L2")
                                 and o.get("view_group") in ("stairs","fitout"))
        if show_roof:
            for o in self.objects:
                o.hide_render=o.get("view_group") not in ("roof","roof_details","wall","external_trim","joinery")
        if section:
            u,v,_=self.world((section[0],section[1],0))
            basis=self.basis["u"] if section[2]=="u" else self.basis["v"]
            self.clip_plane(Vector((u,v,0)),(*basis,0),section[3])
        a=Vector(eye) if absolute_eye else self.world(eye)
        b=self.world(target)
        self.camera.location=a
        delta=b-a
        if abs(delta.x)+abs(delta.y)<.001:
            if name in ("roof","floor_RF"):
                orientation=Matrix.Identity(3).to_quaternion()
            else:
                orientation=Matrix([(*self.basis["u"],0),(*self.basis["v"],0),(0,0,1)]).transposed().to_quaternion()
        else:
            orientation=delta.to_track_quat("-Z","Y")
        self.camera.rotation_euler=orientation.to_euler()
        if scale:
            self.camera.data.type="ORTHO"
            self.camera.data.ortho_scale=scale
        else:
            self.camera.data.type="PERSP"
            self.camera.data.lens=lens
        self.camera.data.clip_start=.06
        self.camera.data.clip_end=540
        width,height=size
        self.scene.render.resolution_x=width
        self.scene.render.resolution_y=height
        self.scene.render.filepath=str(VIS/f"{name}.png")
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        self.specifications.append({"view":name,"camera_xyz":list(a),"target_xyz":list(b),"ortho_scale":scale,
                                    "lens_mm":None if scale else lens,"floor":level,"section":section,
                                    "size_px":list(size)})
        print("266 review saved",name,flush=True)

    def render_all(self,filter_set):
        target=(18.4,31.1,29.2)
        p=self.world(target)
        directional=[("south",(p.x,p.y-130,p.z),68),("east",(p.x+131,p.y,p.z),84),
                     ("north",(p.x,p.y+130,p.z),73),("west",(p.x-131,p.y,p.z),85)]
        commands={}
        for key,position,zoom in directional:
            commands[key]=(position,target,{"scale":zoom,"size":(1530,890),"absolute_eye":True})
        commands.update({
            "exterior":((-57,-54,62),(18.8,27.9,26.7),{"scale":93,"size":(1580,1080)}),
            "roof":((19.9,31.0,112),(19.9,31.0,22),{"scale":77,"size":(1120,1380),"show_roof":True}),
            "roof_parapet":((57,21,66),(21.7,30.2,37.2),{"scale":60,"show_roof":True}),
            "corner_southwest":((-26,-35,31.6),(12.3,12.7,27.1),{"scale":52}),
            "corner_northeast":((66,76,53),(27.1,39.9,28.7),{"scale":64}),
            "same_view_east":((128,-2,73),(22.8,33.6,27.8),{"lens":58,"size":(1600,1000)}),
            "same_view_north":((52,121,76),(23.6,39.1,30.3),{"lens":72,"size":(1530,1020)}),
            "entry":((-13,20.7,17.85),(2.2,18.9,17.65),{"lens":25,"size":(1570,1040)}),
            "wall_site":((-19,3.74,17.9),(2.4,15.6,16.9),{"lens":29,"size":(1510,920)}),
            "section":((-68,22,36),(27.0,30.9,25.7),{"scale":78,"size":(1600,1030),"section":(25.2,0,"u",True)}),
            "section_stair":((18.8,-72,34),(22.0,19.9,25.8),{"scale":52,"size":(1520,1040),"section":(0,11.0,"v",True)}),
            "interior":((-47,-54,74),(19.7,30.3,15.0),{"scale":78,"level":"L1"}),
            "foyer":((3.5,14.8,17.16),(10.16,20.6,17.08),{"lens":25,"level":"L1","room":True}),
            "portrait":((10.48,17.87,17.53),(10.91,21.24,17.10),{"lens":43,"level":"L1","room":True}),
            "auditorium_209":((26.45,44.74,21.64),(26.4,56.9,21.39),{"lens":25,"level":"L2","room":True}),
            "auditorium_209_alt":((30.19,58.84,21.63),(25.48,49.8,21.03),{"lens":27,"level":"L2","room":True}),
            "lecture_415":((2.88,10.65,28.55),(14.1,10.0,28.30),{"lens":25,"level":"L4","room":True}),
            "lecture_416":((36.24,10.23,28.53),(24.5,9.25,28.24),{"lens":25,"level":"L4","room":True}),
            "conference_5":((8.78,14.1,31.64),(8.67,21.18,31.46),{"lens":23,"level":"L5","room":True}),
            "exhibit_L3":((14.7,7.6,25.3),(6.81,5.46,25.05),{"lens":26,"level":"L3","room":True}),
            "stairs":((23.45,19.0,24.7),(32.91,29.53,18.7),{"scale":12,"only_stairs":True}),
        })
        for f in self.plan["levels"]:
            level=f["id"]
            z=f["floor_z_m"]
            for one in (level,):
                options={"scale":74,"size":(1170,1450),"level":one}
                if one=="RF":
                    options.pop("level");options["show_roof"]=True
                commands["floor_"+one]=((19.6,31.4,z+71),(19.6,31.4,z),options)
        for key,(eye,look,opts) in commands.items():
            if filter_set and key not in filter_set:
                continue
            self.view(key,eye,look,**opts)
        self.clear()


if __name__=="__main__":
    VIS.mkdir(exist_ok=True)
    review=Review()
    chosen=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
    review.render_all(chosen)
    log=HERE/"render_views.json"
    previous={r["view"]:r for r in json.loads(log.read_text(encoding="utf-8"))} if chosen and log.is_file() else {}
    previous.update({r["view"]:r for r in review.specifications})
    log.write_text(json.dumps(list(previous.values()),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
