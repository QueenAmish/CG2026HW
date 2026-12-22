"""Render evidence-independent review views after reopening the saved project."""

import argparse
import bmesh
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import BuildingFrame


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Review:
    def __init__(self,root,choices):
        self.root=root
        self.model=read(root/"model.json")
        self.config=read(root/"design.json")
        self.campus=read(root/"campus_input.json")
        self.frame=BuildingFrame(self.campus["frozen_plan"])
        bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
        self.scene=bpy.data.scenes[self.model["scene"]]
        self.scene.render.image_settings.color_mode="RGB"
        self.camera=self.scene.camera
        self.base=self.model["levels"][0]["floor_z_m"]
        self.cap=self.model["design_display_elevations_m"]["highest_roof"]
        self.length,self.depth=self.frame.length,self.frame.depth
        self.choice=set(choices) if choices else None
        self.output=root/"visual"
        self.output.mkdir(exist_ok=True)

    def requested(self,name):
        return self.choice is None or name in self.choice

    def render(self,name,aim,position,*,scale=None,lens=21,res=(1440,900),top=False):
        if not self.requested(name):
            return
        if scale:
            self.camera.data.type="ORTHO"
            self.camera.data.ortho_scale=scale
        else:
            self.camera.data.type="PERSP"
            self.camera.data.lens=lens
        self.camera.location=position
        rotation=(Vector(aim)-Vector(position)).to_track_quat("-Z","Y").to_euler()
        self.camera.rotation_euler=rotation
        if top:
            self.camera.rotation_euler=(0.,0.,math.atan2(self.frame.long[1],self.frame.long[0]))
        self.scene.render.resolution_x,self.scene.render.resolution_y=res
        self.scene.render.filepath=str(self.output/(name+".png"))
        bpy.ops.render.render(write_still=True)

    def wp(self,u,v,z):
        return Vector(self.frame.xyz((u,v,z)))

    def elevations(self):
        mass_v=self.depth/2
        if self.config.get("north_projections"):
            mass_v+=.93
        aim=self.wp(self.length*.5,mass_v,(self.base+self.cap)/2-.30)
        row={
            "south":((0,-135,0),self.length*1.14,(1650,790)),
            "north":((0,135,0),self.length*1.14,(1650,790)),
            "west":((-135,0,0),44.,(1070,860)),
            "east":((135,0,0),44.,(1070,860)),
            "exterior":((61,-103,73),self.length*1.20,(1630,910)),
        }
        for name,(direction,span,res) in row.items():
            self.render(name,aim,aim+Vector(direction),scale=span,res=res)
        roof_z=self.model["design_display_elevations_m"]["main_roof"]
        self.render("roof",self.wp(self.length/2,mass_v,roof_z),
                    self.wp(self.length/2,mass_v,roof_z+108),scale=self.length*1.097,res=(1740,690),top=True)
        self.render("roof_oblique",self.wp(self.length/2,mass_v,roof_z-.7),
                    self.wp(self.length/2,mass_v-26,roof_z+78),scale=self.length*1.13,res=(1740,780))

        for side,center,pos in [
            ("corner_sw",(3.4,1.3,self.base+6.1),(-16,-22,self.base+8.9)),
            ("corner_ne",(self.length-3.3,self.depth+1.07,self.base+6.3),
              (self.length+19,self.depth+19,self.base+9.0)),
            ("wall_site",(self.length-3.3,.25,self.base+.63),(self.length+8.,-12.,self.base+3.8)),
        ]:
            self.render(side,self.wp(*center),self.wp(*pos),scale=(15.5 if side=="wall_site" else 23.4))
        e=self.model["entry_approach"]
        x=self.length*self.config["entry_x_fraction"]
        north = e["facing"]=="north"
        sign=1 if north else -1
        if north:
            face=self.depth
            if "entry_north_projection" in self.config:
                face+=self.config["north_projections"][self.config["entry_north_projection"]]["depth_m"]
        else:
            face=0.
        self.render("entry",self.wp(x,face+sign*1.0,self.base+1.29),
                    self.wp(x+4.8,face+sign*8.7,self.base+3.83),scale=11.9,res=(1440,800))

    def rooms(self):
        z=self.model["levels"][2]["floor_z_m"]
        suite=next(row for row in self.model["rooms"] if row["level"]=="L3" and row["use"]=="dormitory" and
                   .20*self.length<row["local_bounds_m"][0]<.57*self.length)
        left,b,right,c=suite["local_bounds_m"]
        x=(left+right)/2.
        shade=self.scene.display.shading
        original=shade.studio_light,shade.show_shadows
        shade.studio_light="basic.sl"
        shade.show_shadows=False
        self.render("interior",self.wp(x+.18,b+.61,z+1.30),self.wp(x-.05,c-.86,z+1.51),
                    lens=17.5,res=(1470,940))
        self.render("suite_close",self.wp(left+1.05,b+1.34,z+1.25),self.wp(x+.22,b+3.00,z+1.36),
                    lens=25,res=(1440,900))
        self.render("corridor",self.wp(.81*self.length,c+.98,z+1.46),self.wp(.104*self.length,c+.96,z+1.53),
                    lens=20,res=(1440,880))
        i=self.config["lift_index"]
        breaks=self.config.get("bay_breaks")
        u=self.length*((breaks[i]+breaks[i+1])/2 if breaks else (i+.50)/self.config["bays"])
        self.render("lift_close",self.wp(u+.14,c-.079,z+1.30),self.wp(u-1.57,self.depth-.45,z+1.52),
                    lens=17,res=(1440,880))
        self.render("bathroom",self.wp(right-.53,c-.88,z+1.10),self.wp(x-.175,c-.846,z+1.38),
                    lens=18,res=(1310,930))
        shade.studio_light,shade.show_shadows=original

    def floors(self):
        visible = [bpy.data.collections[k] for k in ("Roof_shell","Footing","Ground_and_entries","Ground_reference_context")]
        for layer in visible:
            layer.hide_render=True
        shade=self.scene.display.shading
        original=shade.studio_light,shade.show_shadows
        shade.studio_light="basic.sl"
        shade.show_shadows=False
        for level in self.model["levels"]:
            n=level["id"]
            if not self.requested("floor_"+n):
                continue
            for row in self.model["levels"]:
                bpy.data.collections[row["id"]].hide_render=row["id"]!=n
            # The climbing stairs remain visible in plan, stripped only of the
            # guard rails that hide the cut at plan scale.
            z=level["floor_z_m"]
            self.render("floor_"+n,self.wp(self.length/2,self.depth/2+.62,z),
                        self.wp(self.length/2,self.depth/2+.62,z+92),
                        scale=self.length*1.072,res=(2010,550),top=True)
            if n=="L3":
                self.render("floor_L3_detail",self.wp(self.length*.375,self.depth/2+.46,z),
                            self.wp(self.length*.375,self.depth/2+.46,z+71),
                            scale=26.1,res=(1620,900),top=True)
        for row in self.model["levels"]:
            bpy.data.collections[row["id"]].hide_render=False
        for layer in visible:
            layer.hide_render=False
        shade.studio_light,shade.show_shadows=original

    def section(self):
        if not self.requested("section"):
            return
        # Open the saved mesh at the western stair flight. The clipped geometry
        # is confined to this review session and discarded when Blender exits.
        index=self.config["stair_indices"][0]
        breaks=self.config.get("bay_breaks")
        share=(breaks[index]+breaks[index+1])/2 if breaks else (index+.50)/self.config["bays"]
        u=self.length*share+.11
        co=self.wp(u,self.depth/2,self.base)
        normal=(self.wp(.9*self.length,self.depth/2,self.base)-self.wp(0,self.depth/2,self.base)).normalized()
        bpy.context.view_layer.update()
        for obj in list(self.scene.objects):
            if obj.type!="MESH":
                continue
            corners=[obj.matrix_world@Vector(p) for p in obj.bound_box]
            distances=[(w-co).dot(normal) for w in corners]
            if max(distances)<1e-5:
                obj.hide_render=True
            elif min(distances)<-1e-5:
                # Building meshes only carry translations, nevertheless the
                # transpose handles an arbitrary world transform correctly.
                inv=obj.matrix_world.inverted()
                local_no=(obj.matrix_world.to_3x3().transposed()@normal).normalized()
                bm=bmesh.new()
                bm.from_mesh(obj.data)
                bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00008,plane_co=inv@co,
                                       plane_no=local_no,clear_inner=True,clear_outer=False)
                bm.to_mesh(obj.data)
                bm.free()
        center=self.wp(u,self.depth*.51,self.base+12.5)
        self.render("section",center,self.wp(u-116,self.depth*.49,self.base+12.5),scale=43.,res=(1260,1080))

    def run(self):
        self.elevations()
        self.rooms()
        self.floors()
        self.section()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("building",type=Path)
    p.add_argument("--views",nargs="+")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    Review(a.building.resolve(),a.views).run()
