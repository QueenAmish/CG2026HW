"""Review the stored dorm mesh by elevation, room, floor, terrace, and actual section."""

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from yard_layout import YardPlan


class Review:
    def __init__(self,root,view_filter=None):
        self.root=root
        self.filter=set(view_filter) if view_filter else None
        self.visual=root/"visual"
        self.visual.mkdir(exist_ok=True)
        self.model=json.loads((root/"model.json").read_text(encoding="utf-8"))
        self.opts=self.model["geometry_design_variant"]
        inputs=json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
        self.f=YardPlan(inputs["frozen_plan"])
        self.l,self.d,self.s=self.f.length,self.f.depth,self.f.spine
        self.z=self.model["levels"][0]["floor_z_m"]
        self.cap=self.model["design_display_elevations_m"]["main_roof"]
        bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
        self.scene=bpy.data.scenes[self.model["scene"]]
        self.eye=self.scene.camera

    def requested(self,name):
        return self.filter is None or name in self.filter

    def point(self,xyz):
        return Vector(self.f.xyz(xyz))

    def render(self,name,target,eye,scale=None,lens=22,res=(1480,920),top=False,global_direction=None):
        if not self.requested(name):
            return
        aim=self.point(target)
        camera=aim+Vector(global_direction) if global_direction else self.point(eye)
        self.eye.location=camera
        self.eye.data.type="ORTHO" if scale else "PERSP"
        if scale:
            self.eye.data.ortho_scale=scale
        else:
            self.eye.data.lens=lens
        self.eye.rotation_euler=(aim-camera).to_track_quat("-Z","Y").to_euler()
        if top:
            self.eye.rotation_euler=(0,0,math.atan2(self.f.long[1],self.f.long[0]))
        self.scene.render.resolution_x,self.scene.render.resolution_y=res
        self.scene.render.filepath=str(self.visual/(name+".png"))
        bpy.ops.render.render(write_still=True)

    def exteriors(self):
        l,d,z=self.l,self.d,self.z
        aim=(l*.5,d*.48,z+8.64)
        for name,delta,span,res in [
            ("south",(0,-100,0),54.,(1540,810)),("north",(0,100,0),54.,(1540,810)),
            ("west",(-100,0,0),37.,(1110,900)),("east",(100,0,0),37.,(1110,900)),
        ]:
            self.render(name,aim,(0,0,0),scale=span,res=res,global_direction=delta)
        self.render("exterior",aim,(l+38,-80,z+61),scale=60.,res=(1530,940))
        self.render("courtyard",(l*.5,self.s+1.0,z+8.3),(l*.56,d+70,z+43),scale=59.,res=(1520,940))
        self.render("roof",(l*.5,d*.5,self.cap),(l*.5,d*.5,self.cap+96),scale=54.,res=(1520,780),top=True)
        self.render("roof_oblique",(l*.5,d*.5,self.cap-1.),(l*.5,-18,self.cap+71),scale=55.,res=(1520,780))
        for name,pt,pos in [
            ("corner_sw",(4.0,2.2,z+4.7),(-12,-17,z+8.9)),
            ("corner_se",(l-4.0,2.2,z+4.7),(l+12,-17,z+8.4)),
            ("corner_ne",(l-3.8,d-2.8,z+4.55),(l+11,d+16,z+9.2)),
            ("corner_nw",(3.8,d-2.8,z+4.55),(-11,d+16,z+9.2)),
        ]:
            self.render(name,pt,pos,scale=23.1,res=(1350,870))
        self.render("wall_site",(l-1.52,1.47,z+.58),(l+11.5,-14.7,z+3.253),scale=15.7)
        gate=self.f.door(self.opts)
        self.render("entry",(*gate.station(.75),z+1.46),(*gate.uv(gate.lateral+4.58,8.77),z+3.24),scale=11.8)

    def interiors(self):
        shades=self.scene.display.shading
        base=shades.studio_light,shades.show_shadows
        shades.studio_light="studio.sl"
        shades.show_shadows=False
        floor=self.model["levels"][2]["floor_z_m"]
        room=next(r for r in self.model["rooms"] if r["level"]=="L3" and
                  r["use"]=="dormitory" and .28*self.l<r["local_bounds_m"][0]<.54*self.l)
        l,_,r,c=room["local_bounds_m"]
        x=(l+r)/2.
        self.render("interior",(x,.95,floor+1.355),(x-.06,c-.09,floor+1.558),lens=17.,res=(1450,925))
        self.render("furniture_close",(l+1.06,2.78,floor+1.172),(x+.72,4.67,floor+1.59),lens=21.,res=(1430,940))
        self.render("corridor",(self.l*.83,self.f.corridor_y,floor+1.53),
                    (7.12,self.f.corridor_y+.095,floor+1.522),lens=21.)
        self.render("public_toilet",(6.18,self.s+4.60,floor+1.09),(5.18,self.s+.559,floor+1.55),
                    lens=16.75,res=(1400,950))
        self.render("public_shower",(self.f.right_wing+1.92,self.s+4.55,floor+1.23),
                    (self.f.right_wing+1.86,self.s+.566,floor+1.57),lens=16.5,res=(1400,950))
        self.render("public_shower_stall",(self.l-3.65,self.s+1.877,floor+1.33),
                    (self.l-5.51,self.s+1.933,floor+1.56),lens=19,res=(1190,930))
        self.render("stairs",(2.43,self.s+3.29,floor+2.38),(1.11,self.s+.40,floor+1.55),lens=19.,res=(1420,940))
        shades.studio_light,shades.show_shadows=base

    def plans(self):
        hide=[bpy.data.collections[x] for x in ("Roof_shell","Footing","Ground_and_entries","Ground_reference_context")]
        for g in hide:
            g.hide_render=True
        shades=self.scene.display.shading
        base=shades.studio_light,shades.show_shadows
        shades.studio_light="studio.sl"
        shades.show_shadows=False
        levels=self.model["levels"]
        for level in levels:
            level_id=level["id"]
            if not self.requested("floor_"+level_id) and not (level_id=="L3" and self.requested("floor_L3_detail")):
                continue
            for row in levels:
                bpy.data.collections[row["id"]].hide_render=row["id"]!=level_id
            z=level["floor_z_m"]
            self.render("floor_"+level_id,(self.l/2,self.d*.48,z),(self.l/2,self.d*.48,z+63),
                        scale=self.l*1.076,res=(1770,770),top=True)
            if level_id=="L3":
                self.render("floor_L3_detail",(10.25,self.d*.5,z),(10.25,self.d*.5,z+56),
                            scale=23.8,res=(1490,1070),top=True)
        for row in levels:
            bpy.data.collections[row["id"]].hide_render=False
        for g in hide:
            g.hide_render=False
        shades.studio_light,shades.show_shadows=base

    def section(self):
        if not self.requested("section"):
            return
        origin=self.point((1.811,self.d*.50,self.z))
        vector=(self.point((2.811,self.d*.5,self.z))-origin).normalized()
        bpy.context.view_layer.update()
        for obj in self.scene.objects:
            if obj.type!="MESH":
                continue
            points=[obj.matrix_world@Vector(p) for p in obj.bound_box]
            dist=[(p-origin).dot(vector) for p in points]
            if max(dist)<1e-5:
                obj.hide_render=True
            elif min(dist)<-1e-5:
                rev=obj.matrix_world.inverted()
                local=(obj.matrix_world.to_3x3().transposed()@vector).normalized()
                b=bmesh.new()
                b.from_mesh(obj.data)
                bmesh.ops.bisect_plane(b,geom=[*b.verts,*b.edges,*b.faces],dist=.00008,plane_co=rev@origin,
                                       plane_no=local,clear_inner=True,clear_outer=False)
                b.to_mesh(obj.data)
                b.free()
        self.render("section",(1.811,self.d*.54,self.z+8.83),(-79,self.d*.54,self.z+8.83),scale=32.0,res=(1220,1020))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    p=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    r=Review(p.building.resolve(),p.views)
    r.exteriors()
    r.interiors()
    r.plans()
    r.section()
