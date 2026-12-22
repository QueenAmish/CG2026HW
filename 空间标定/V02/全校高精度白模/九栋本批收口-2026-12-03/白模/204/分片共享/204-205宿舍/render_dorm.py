"""Render 204/205 acceptance images by reopening the final saved scene."""

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE/"reference"))
import bpy
from mathutils import Quaternion, Vector

from registration import SiteFrame
import render_yard


class Review(render_yard.Review):
    def __init__(self,root,views,output=None,camera_from=None,preview=False):
        opts=render_yard.json.loads((root/"model.json").read_text(encoding="utf-8"))["geometry_design_variant"]
        render_yard.YardPlan=lambda frozen: SiteFrame(frozen,opts)
        super().__init__(root,views)
        if camera_from:
            guide=render_yard.json.loads((camera_from/"model.json").read_text(encoding="utf-8"))
            self.opts=guide["geometry_design_variant"]
            self.model=guide
        self.lift=self.model["elevator_attachment"]
        if output:
            self.visual=output.resolve()
            self.visual.mkdir(exist_ok=True,parents=True)
        self.preview=preview
        self.scene.render.threads_mode="FIXED"
        self.scene.render.threads=2
        self.scene.display.render_aa="8" if preview else "16"
        self.scene.view_settings.view_transform="Standard"
        self.scene.world.color=(.856,.87,.884)
        self.eye.data.clip_start=.026
        self.eye.data.clip_end=480
        self.eye.data.sensor_fit="HORIZONTAL"
        shade=self.scene.display.shading
        preset=HERE/"neutral_review.sl"
        lights=bpy.context.preferences.studio_lights
        if preset.name not in lights:
            lights.load(str(preset),"STUDIO")
        shade.studio_light=preset.name
        shade.show_shadows=False
        shade.cavity_valley_factor=1.09
        shade.cavity_ridge_factor=1.16

    def render(self,name,target,loc,*,res=(1480,920),**kw):
        if self.preview:
            res=tuple(round(v*.66) for v in res)
        super().render(name,target,loc,res=res,**kw)

    def exteriors(self):
        l,d,z=self.l,self.d,self.z
        _,_,_,end=self.lift["local_uv_bounds_m"]
        center=(l/2,end*.39,z+9.25)
        for name,vector,scale,res in (
            ("south",(0,-1,0),46.3,(1540,930)),("north",(0,1,0),46.3,(1540,930)),
            ("west",(-1,0,0),25.5,(1120,1120)),("east",(1,0,0),25.5,(1120,1120))):
            self.render(name,center,(0,0,0),scale=scale,res=res,
                        global_direction=tuple(100*v for v in vector))
        self.render("exterior",center,(l+36,-53,z+38),scale=49.,res=(1500,1000))
        self.render("exterior_north",center,(l+23,end+49,z+34),scale=49.,res=(1500,1000))
        self.render("roof",(l/2,end/2,self.cap),(l/2,end/2,self.cap+62),
                    top=True,scale=43.5,res=(1570,770))
        self.render("roof_detail",(l*.53,end*.37,self.cap+1.),(l*.83,end+19,self.cap+16),scale=29.,res=(1480,920))
        self.aerial()
        tankx=26.58 if self.opts["tag"]=="D204" else 30.65
        self.render("tank_bearing",(tankx,3.18,self.cap+.72),(tankx+6.25,9.75,self.cap+4.3),lens=36,res=(1440,920))
        self.render("rack_and_routing",(6.1,3.1,self.cap+.67),(16.2,8.05,self.cap+4.8),lens=29,res=(1500,920))
        self.render("corner_sw",(3.8,1.82,z+4.13),(-9.6,-12.6,z+6.7),scale=18.4)
        self.render("corner_ne",(l-3.8,self.s-1.17,z+4.27),(l+10.6,self.s+14.4,z+7.32),scale=18.7)
        self.render("wall_site",(l-1.52,.76,z+.59),(l+7.5,-8.9,z+3.2),scale=11.7)
        gate=self.f.door(self.opts)
        self.render("entry",(*gate.station(.74),z+1.46),(*gate.uv(gate.lateral-2.73,7.75),z+2.96),scale=9.4)
        left,_,right,end=self.lift["local_uv_bounds_m"]
        self.render("lift_annex",((left+right)/2,end-1.9,z+5.44),(left-9,end+8,z+10),scale=18.2)
        if self.opts["tag"]=="D204":
            self.render("accessible_ramp",(left-2.21,self.s+3.25,z+.55),
                        (left-7.76,self.s+8.01,z+3.1),scale=11.8)
            if self.model.get("lift_access_ramp"):
                self.render("ramp_from_road",(left-.42,10.8,z+.55),
                            (left-5.83,16.97,z+2.75),lens=24,res=(1550,1000))
                self.render("ramp_landing",(left+1.48,9.00,z+1.32),
                            (left-.51,12.50,z+1.63),lens=17,res=(1550,1000))
                mid=(left+right)/2
                self.render("gallery_to_corridor",(mid-.55,5.15,z+1.44),
                            (mid+.65,8.53,z+1.38),lens=17,res=(1450,960))
        else:
            self.render("gallery_corner",(8.65,self.s-.53,z+7.4),
                        (-6.4,self.s+17.8,z+13.25),scale=18.4)

    def aerial(self):
        if not self.requested("aerial_match"):
            return
        config=render_yard.json.loads((HERE/"aerial_pose_2024.json").read_text("utf-8"))
        x0,y0,x1,y1=config["crop_images"][self.opts["tag"]]
        width,height=config["scene_pixel_size"]
        self.eye.location=Vector(config["camera_xyz_m"])
        direction=Vector(config["aim_xyz_m"])-self.eye.location
        tilt=direction.to_track_quat("-Z","Y")
        self.eye.rotation_euler=(tilt@Quaternion((0.,0.,1.),config["roll_rad"])).to_euler()
        self.eye.data.type="PERSP"
        self.eye.data.lens=config["horizontal_lens_mm_at_sensor_36"]
        self.eye.data.sensor_width=36.0
        image=self.scene.render
        factor=2 if self.preview else 4
        image.resolution_x,image.resolution_y=width*factor,height*factor
        image.use_border=image.use_crop_to_border=True
        image.border_min_x,image.border_max_x=x0/width,x1/width
        image.border_min_y,image.border_max_y=(height-y1)/height,(height-y0)/height
        image.filepath=str(self.visual/"aerial_match.png")
        shading=self.scene.display.shading
        cavity=shading.show_cavity
        shading.show_cavity=False
        bpy.ops.render.render(write_still=True)
        shading.show_cavity=cavity
        image.use_border=image.use_crop_to_border=False

    def interiors(self):
        shades=self.scene.display.shading
        last=shades.studio_light,shades.show_shadows
        shades.studio_light,shades.show_shadows="neutral_review.sl",False
        level="L3"
        z=self.model["levels"][2]["floor_z_m"]
        rooms={r["id"]:r for r in self.model["rooms"]}
        for suffix,view in (("dorm-04","interior"),("dorm-02","single_room")):
            l,_,r,n=rooms[level+"-"+suffix]["local_bounds_m"]
            x=rooms[level+"-"+suffix]["entry_x_m"]
            position=(x+.17,3.14,z+1.67) if suffix.endswith("04") else (l+.87,3.28,z+1.46)
            self.render(view,(l+(r-l)*.45,1.05,z+1.11),position,lens=16.25,res=(1450,970))
        l,_,r,n=rooms[level+"-dorm-04"]["local_bounds_m"]
        self.render("furniture_close",(r-.88,1.54,z+1.31),(l+1.91,2.60,z+1.49),lens=20,res=(1410,940))
        l,s,r,n=rooms[level+"-suite-02-03-bath"]["local_bounds_m"]
        self.render("shared_bath",(l+.69,s+.53,z+1.08),((l+r)*.5,n-.34,z+1.49),lens=14.9,res=(1290,930))
        self.render("corridor",(self.l-2.2,self.f.corridor_y,z+1.48),(5.8,self.f.corridor_y,z+1.52),lens=23)
        if self.opts["tag"]=="D205":
            self.render("open_gallery",(18.7,self.s-1.03,z+1.39),(5.45,self.s-1.81,z+1.54),
                        lens=20.1,res=(1400,940))
        self.render("staircase",(1.048,1.9,z+1.58),(1.081,5.49,z+1.58),lens=20.1)
        if self.model.get("lift_access_ramp"):
            self.render("stair_post", (1.53,3.48,z+.82),(1.07,4.97,z+1.54),lens=24,res=(1350,970))
        left,_,right,_=self.lift["gallery_local_uv_bounds_m"]
        x=(left+right)/2.
        self.render("elevator_cabin",(x+.15,self.lift["shaft_local_uv_bounds_m"][1]+1.58,self.z+1.36),
                    (x,self.lift["shaft_local_uv_bounds_m"][1]-1.31,self.z+1.52),lens=19.1,res=(1310,930))
        shades.studio_light,shades.show_shadows=last

    def plans(self):
        import bpy

        scene_groups=[bpy.data.collections[g] for g in ("Roof_shell","Footing","Ground_and_entries","Ground_reference_context")]
        for group in scene_groups:
            group.hide_render=True
        shades=self.scene.display.shading
        start=shades.studio_light,shades.show_shadows
        shades.studio_light,shades.show_shadows="neutral_review.sl",False
        registered=self.lift["local_uv_bounds_m"]
        y=registered[3]*.5
        for entry in self.model["levels"]:
            level,z=entry["id"],entry["floor_z_m"]
            for row in self.model["levels"]:
                bpy.data.collections[row["id"]].hide_render=row["id"]!=level
            self.render("floor_"+level,(self.l/2,y,z),(self.l/2,y,z+63),scale=self.l*1.076,res=(1770,900),top=True)
            if level=="L3":
                self.render("floor_L3_detail",(10.25,3.4,z),(10.25,3.4,z+56),scale=20.,res=(1490,1070),top=True)
        for group in scene_groups:
            group.hide_render=False
        for row in self.model["levels"]:
            bpy.data.collections[row["id"]].hide_render=False
        shades.studio_light,shades.show_shadows=start


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--camera-from",type=Path)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    review=Review(args.building.resolve(),args.views,args.output,args.camera_from,args.preview)
    review.exteriors()
    review.interiors()
    review.plans()
    review.section()
