"""Render orthographies, photographed directions and genuine cutaways after reopening."""

from argparse import ArgumentParser
from math import atan2
import json
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixtures import RoomFrame
from frame116 import Dorm116Plan
from yard_layout import YardPlan


class Review:
    def __init__(self,folder,output,selected,quick):
        self.folder=folder
        self.out=output or folder/"visual"
        self.out.mkdir(parents=True,exist_ok=True)
        self.data=json.loads((folder/"model.json").read_text(encoding="utf-8"))
        self.inputs=json.loads((folder/"campus_input.json").read_text(encoding="utf-8"))
        self.tag=self.data["geometry_design_variant"]["tag"]
        frame=YardPlan if self.tag=="D117" else Dorm116Plan
        self.frame=frame(self.inputs["frozen_plan"])
        self.frame.door(self.data["geometry_design_variant"])
        self.l,self.d=self.frame.length,self.frame.depth
        self.s=self.frame.spine
        self.base=self.data["levels"][0]["floor_z_m"]
        self.top=self.data["design_display_elevations_m"]["highest_roof"]
        self.rooms={r["id"]:r for r in self.data["rooms"]}
        if "render_rooms" not in self.data and self.tag=="D117":
            four="L3-dorm-south-04"
            two="L3-dorm-south-01"
            if two in self.rooms and four in self.rooms:
                for key in (four,two):
                    room=self.rooms[key]
                    a,b,c,d=room["local_bounds_m"]
                    room["room_frame"]={"location":[a,c,d+.136,-1],
                                        "canonical_depth_m":d+.136-b,
                                        "door_lateral_m":c-room["entry_x_m"]}
                self.data["render_rooms"]={"four":four,"two":two}
        if "render_rooms" not in self.data and self.tag=="D116":
            single="L3-dorm-south-04"
            north="L3-dorm-north-04"
            if single in self.rooms and north in self.rooms:
                for key,direction in ((single,-1),(north,1)):
                    room=self.rooms[key]
                    a,b,c,d=room["local_bounds_m"]
                    threshold=d+.143 if direction<0 else b-.143
                    depth=threshold-b if direction<0 else d-threshold
                    desk=room["entry_x_m"]
                    room["room_frame"]={"location":[a,c,threshold,direction],
                                        "canonical_depth_m":depth,
                                        "door_lateral_m":c-desk if direction<0 else desk-a}
                self.data["render_rooms"]={"single":single,"north":north}
        self.levels={r["id"]:r["floor_z_m"] for r in self.data["levels"]}
        self.selected=set(selected or ())
        self.quick=quick
        self.open()

    def open(self):
        bpy.ops.wm.open_mainfile(filepath=str(self.folder/"model.blend"),load_ui=False)
        self.scene=bpy.context.scene
        self.camera=self.scene.camera
        self.scene.display.render_aa="8" if self.quick else "16"
        self.scene.render.resolution_percentage=69 if self.quick else 100
        self.scene.render.image_settings.file_format="PNG"

    def active(self,key):
        return not self.selected or key in self.selected

    def world(self,point):
        return Vector(self.frame.xyz(point))

    def draw(self,key,aim,eye=None,orth=None,lens=26,vector=None,res=(1520,940),top=False):
        if not self.active(key):
            return
        aim=self.world(aim)
        position=aim+Vector(vector) if vector else self.world(eye)
        self.camera.location=position
        self.camera.data.type="ORTHO" if orth else "PERSP"
        self.camera.data.ortho_scale=orth or 1.
        self.camera.data.lens=lens
        self.camera.rotation_euler=(aim-position).to_track_quat("-Z","Y").to_euler()
        if top:
            self.camera.rotation_euler=(0.,0.,atan2(self.frame.long[1],self.frame.long[0]))
        self.scene.render.resolution_x,self.scene.render.resolution_y=res
        self.scene.render.filepath=str(self.out/(key+".png"))
        bpy.ops.render.render(write_still=True)

    def exteriors(self):
        self.scene.display.shading.studio_light="paint.sl"
        self.scene.display.shading.show_shadows=False
        c=(self.l*.5,self.d*.5,(self.base+self.top)*.5)
        for name,vector,scale in [
            ("north",(0,100,0),self.l+8),("south",(0,-100,0),self.l+8),
            ("east",(105,0,0),self.d+16),("west",(-105,0,0),self.d+16)]:
            self.draw(name,c,orth=scale,vector=vector,res=(1510,865))
        self.draw("exterior",c,(self.l+34,self.d+38,self.top+33),orth=self.l*1.326)
        self.draw("roof",(self.l/2,self.d/2,self.base),(self.l/2,self.d/2,self.top+90),
                  orth=self.l*1.255,top=True,res=(1580,920))
        self.draw("roof_oblique",(self.l/2,self.d/2,self.top-.72),
                  (self.l+14,-22,self.top+22),orth=self.l*1.18)
        self.draw("corner_sw",(4.05,2.08,self.base+4.20),(-13,-16,self.base+8.46),orth=18.3)
        self.draw("corner_ne",(self.l-2.72,self.d-2.88,self.base+5.2),
                  (self.l+16,self.d+19,self.top-2),orth=24)
        if self.tag=="D117":
            e=self.frame.right_wing
            self.draw("north_photo_view",(e-6.23,self.s,self.base+5.41),
                      (e-2.20,self.s+8.60,self.base+1.57),lens=16.65,res=(1000,1330))
            self.draw("court_junction",(e-1.82,self.s+.31,self.base+5.13),
                      (e-9.52,self.s+9.31,self.base+5.58),lens=24)
            x=self.data["entry_approach"].get("lateral_m",self.frame.door(self.data["geometry_design_variant"]).lateral)
            self.draw("entry",(x,self.s+1.03,self.base+1.83),(x+5.9,self.s+8.22,self.base+2.42),lens=25.1)
            self.draw("wall_site",(x+.6,self.s+2.17,self.base+.46),
                      (x+6.3,self.s+9.01,self.base+2.92),orth=11.0)
        else:
            self.draw("entry",(self.l+.14,self.d/2,self.base+1.57),(self.l+12.7,self.d/2-3.16,self.base+2.7),lens=24)
            self.draw("wall_site",(self.l+.22,5.61,self.base+.44),(self.l+9.07,1.19,self.base+2.94),orth=11.4)
            self.draw("roof_tile_detail",(self.l-5.2,self.d*.41,self.top-.64),
                      (self.l+6.3,-3.1,self.top+7.1),orth=17.65)
            self.draw("eave_junction",(self.l-.57,1.03,self.top-1.83),
                      (self.l+8.8,-6.6,self.top+.55),orth=7.4)
            self.aerial_116()

    def aerial_116(self):
        if not self.active("roof_aerial_match"):
            return
        params=json.loads(Path(__file__).with_name("roof_116_reference_pose.json").read_text("utf-8"))
        w,h=params["frame_size_px"]
        x0,y0,x1,y1=params["render_crop_px"]
        self.camera.location=Vector(params["observer_world_xyz_m"])
        forward=Vector(params["aim_world_xyz_m"])-self.camera.location
        frame=forward.to_track_quat("-Z","Y")
        self.camera.rotation_euler=(frame@Quaternion((0,0,1),params["roll_rad"])).to_euler()
        self.camera.data.sensor_fit="HORIZONTAL"
        self.camera.data.sensor_width=params["camera_sensor_width_mm"]
        self.camera.data.type="PERSP"
        self.camera.data.lens=params["estimated_focal_length_mm"]
        props=self.scene.render
        saved_percentage=props.resolution_percentage
        props.resolution_x,props.resolution_y=w*3,h*3
        props.resolution_percentage=100
        props.use_border=props.use_crop_to_border=True
        props.border_min_x,props.border_max_x=x0/w,x1/w
        props.border_min_y,props.border_max_y=(h-y1)/h,(h-y0)/h
        props.filepath=str(self.out/"roof_aerial_match.png")
        bpy.ops.render.render(write_still=True)
        props.use_border=props.use_crop_to_border=False
        props.resolution_percentage=saved_percentage

    def room_view(self,view,key,aim,eye,lens=23,res=(1370,1000)):
        room=self.rooms[key]
        f=room["room_frame"]
        z=self.levels[room["level"]]
        frame=RoomFrame(*f["location"],z)
        w=frame.width
        target=frame.xyz((aim[0]*w,aim[1],aim[2]))
        position=frame.xyz((eye[0]*w,eye[1],eye[2]))
        self.draw(view,target,position,lens=lens,res=res)

    def interiors(self):
        shade=self.scene.display.shading
        shade.studio_light="studio.sl"
        shade.show_shadows=False
        if "render_rooms" not in self.data:
            return
        views=self.data["render_rooms"]
        z=self.levels["L3"]
        if self.tag=="D117":
            four=views["four"]
            depth=self.rooms[four]["room_frame"]["canonical_depth_m"]
            door=self.rooms[four]["room_frame"]["door_lateral_m"]
            width=abs(self.rooms[four]["room_frame"]["location"][1]-self.rooms[four]["room_frame"]["location"][0])
            self.room_view("interior",four,(.610,depth-.66,1.51),(.577,.867,1.55),17.5)
            self.room_view("four_room_from_window",four,(.48,.78,1.29),(.42,depth-.68,1.49),22.4)
            self.room_view("furniture_close",four,(.19,4.40,1.46),(.53,1.23,1.56),27.8)
            self.room_view("locker_and_ladder",four,(.874,1.44,1.30),(.523,.958,1.53),18.9)
            self.room_view("two_bed_suite",views["two"],(.53,5.54,1.16),(.51,-.24,1.59),22.7)
            self.room_view("private_bath",four,(.139,1.42,1.03),(.467,.91,1.38),15.7)
            self.draw("corridor",(self.l*.50,self.s-.83,z+1.38),
                      (self.l*.82,self.s-.95,z+1.58),lens=22.6)
            self.draw("lift_open_car",(5.35,self.s+2.43,z+1.28),(5.17,self.s-.19,z+1.44),lens=24.)
            self.draw("stairs",(2.24,self.s+3.36,z+1.75),(.98,self.s+.28,z+1.53),lens=21.9)
        else:
            key=views["single"]
            self.room_view("interior",key,(.48,3.85,1.15),(.49,-.30,1.51),19.9)
            self.room_view("furniture_close",key,(.75,3.66,1.11),(.52,1.04,1.45),25.1)
            self.room_view("single_room_from_window",key,(.79,.64,1.34),(.49,4.21,1.53),21.5)
            self.room_view("north_room",views["north"],(.51,3.8,1.18),(.50,-.26,1.51),20.7)
            self.draw("corridor",(13.5,self.d*.5,z+1.27),(self.l-1.2,self.d*.5-.09,z+1.56),lens=22.2)
            self.draw("stairs",(1.95,8.88,z+1.79),(.99,5.76,z+1.57),lens=20.8)
            self.draw("public_bath",(self.l-3.2,9.81,z+1.12),(self.l-2.68,7.62,z+1.52),lens=17.1)
            self.draw("public_wc_stall",(self.l-1.79,self.d-.70,z+.88),(self.l-2.10,9.88,z+1.43),lens=20.8)
            self.draw("public_shower_stall",(self.l-3.79,.61,z+1.03),(self.l-3.64,2.24,z+1.42),lens=18.5)
            self.draw("public_shower",(self.l-2.64,1.75,z+1.28),(self.l-3.15,4.90,z+1.54),lens=17.6)

    def clip(self,obj,point,normal,clear_outer,fill=False):
        mw=obj.matrix_world
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        cut=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00003,
                     plane_co=mw.inverted()@point,plane_no=(mw.to_3x3().transposed()@normal).normalized(),
                     clear_outer=clear_outer,clear_inner=not clear_outer)
        if fill:
            edges=[x for x in cut["geom_cut"] if isinstance(x,bmesh.types.BMEdge) and x.is_boundary]
            if edges:
                bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        bm.to_mesh(obj.data)
        bm.free()

    def plans(self):
        if not any(self.active("floor_"+level) for level in self.levels):
            return
        for key in ("Roof_shell","Ground_and_entries","Ground_reference_context","Footing"):
            bpy.data.collections[key].hide_render=True
        shade=self.scene.display.shading
        shade.studio_light="paint.sl"
        shade.show_shadows=False
        self.scene.view_settings.view_transform="Standard"
        tone={"floor":(.87,.87,.85),"interior":(.045,.057,.061),"facing":(.04,.052,.054),
              "structure":(.21,.25,.27),"bed":(.24,.25,.25),"linen":(.36,.38,.39),
              "furniture":(.22,.27,.28),"desk":(.24,.27,.28),"case":(.23,.27,.28),
              "seat_metal":(.12,.18,.21),"ceramic":(.47,.50,.52),"door":(.16,.23,.25)}
        for id,rgb in tone.items():
            if mat:=bpy.data.materials.get(id):
                mat.diffuse_color=(*rgb,1)
        plan_col=bpy.data.collections["Review"]
        for n,(level,z) in enumerate(self.levels.items(),1):
            if not self.active("floor_"+level):
                continue
            for key in self.levels:
                bpy.data.collections[key].hide_render=(key!=level)
            native=bpy.data.collections[level]
            lower=[]
            if n>1:
                for obj in bpy.data.collections[f"L{n-1}"].objects:
                    if "-stair-" in obj.name and obj.get("role") in ("stair","handrail","structure","tread_nosing"):
                        plan_col.objects.link(obj)
                        lower.append(obj)
            bpy.context.view_layer.update()
            originals={}
            for obj in native.objects:
                if obj.type!="MESH":
                    continue
                if obj.get("role") in ("masonry_facing","light_fixture","ceiling","floor_finish") or any(t in obj.get("fixture_kind","") for t in ("fan","light","wall-AC")):
                    obj.hide_render=True
                    continue
                if obj.get("role") in ("wall","door","window_frame") or "-stair-" in obj.name:
                    originals[obj]=obj.data
                    obj.data=obj.data.copy()
                    self.clip(obj,Vector((obj.location.x,obj.location.y,z+1.37)),Vector((0,0,1)),True,fill=True)
            self.draw("floor_"+level,(self.l*.5,self.d*.5,z),(self.l*.5,self.d*.5,z+60),
                      orth=self.l*1.12,top=True,res=(1570,1010))
            for obj,mesh in originals.items():
                temporary=obj.data
                obj.data=mesh
                bpy.data.meshes.remove(temporary)
            for obj in lower:
                plan_col.objects.unlink(obj)

    def sections(self):
        z=(self.base+self.top)*.5
        for name,normal,height,aim,eye,span in (
            ("section","y",3.60,(self.l*.50,self.d*.5,z),(self.l*.50,-82,z+1.4),self.l*1.14),
            ("section_stair","x",1.58,(2.,self.s+2.1 if self.tag=="D117" else 8.0,z),
             (-65,self.s+1.5 if self.tag=="D117" else 7.94,z+1),22.5)
        ):
            if not self.active(name):
                continue
            self.open()
            self.scene.display.shading.studio_light="paint.sl"
            base=(height,0,self.base) if normal=="x" else (0,height,self.base)
            outer=(height+1,0,self.base) if normal=="x" else (0,height+1,self.base)
            boundary=self.world(base)
            plane=(self.world(outer)-boundary).normalized()
            bpy.context.view_layer.update()
            for obj in self.scene.objects:
                if obj.type!="MESH":
                    continue
                if obj.get("role") in ("masonry_facing","floor_finish"):
                    obj.hide_render=True
                    continue
                dots=[(obj.matrix_world@Vector(p)-boundary).dot(plane) for p in obj.bound_box]
                if max(dots)<0:
                    obj.hide_render=True
                elif min(dots)<0:
                    self.clip(obj,boundary,plane,False,fill=True)
            self.draw(name,aim,eye,orth=span,res=(1540,970))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("building",type=Path)
    p.add_argument("--output",type=Path)
    p.add_argument("--views",nargs="+")
    p.add_argument("--quick",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    review=Review(args.building.resolve(),args.output.resolve() if args.output else None,args.views,args.quick)
    review.exteriors()
    review.interiors()
    review.plans()
    review.sections()


