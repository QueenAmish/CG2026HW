"""Render the four facades, source-direction views and fitted rooms from the saved model."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import Frame,PROFILES,suite_list


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


class Review:
    def __init__(self,folder,out,views,reference=None):
        spec=read(folder/"model.json")
        self.view_data=read(reference) if reference else spec
        self.s=PROFILES[self.view_data["building_number"]]
        self.frame=Frame(read(folder/"campus_input.json")["frozen_plan"])
        bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
        self.scene=bpy.context.scene
        self.focus=self.scene.camera
        if not self.focus:
            data=bpy.data.cameras.new("Review lens")
            self.focus=bpy.data.objects.new("Review camera",data)
            self.scene.collection.objects.link(self.focus)
            self.scene.camera=self.focus
        self.render=self.scene.render
        self.render.engine="BLENDER_WORKBENCH"
        self.render.threads_mode="FIXED"
        self.render.threads=2
        self.render.image_settings.file_format="PNG"
        self.render.resolution_percentage=100
        self.workbench=self.scene.display.shading
        self.workbench.studio_light="paint.sl"
        self.workbench.light="STUDIO"
        self.workbench.show_shadows=False
        self.workbench.color_type="MATERIAL"
        self.workbench.show_cavity=True
        self.workbench.cavity_type="BOTH"
        self.workbench.background_type="WORLD"
        if not self.scene.world:
            self.scene.world=bpy.data.worlds.new("Neutral background")
        self.scene.world.color=(.907,.912,.914)
        self.scene.view_settings.view_transform="Standard"
        self.focus.data.clip_start=.035
        self.focus.data.clip_end=850.
        self.out=out
        out.mkdir(parents=True,exist_ok=True)
        self.views=set(views or ())

    def use(self,key):
        return not self.views or key in self.views

    def picture(self,key,eye,at,geometry,lens=28,dim=(1490,960),top=False,indoor=False):
        if not self.use(key):
            return
        a,b=(Vector(self.frame.world(*q)) for q in (eye,at))
        self.focus.location=a
        self.focus.rotation_euler=(b-a).to_track_quat("-Z","Y").to_euler()
        self.focus.data.type=geometry
        if geometry=="ORTHO":
            self.focus.data.ortho_scale=lens
        else:
            self.focus.data.lens=lens
        if top:
            self.focus.rotation_euler=(0,0,math.atan2(self.frame.u[1],self.frame.u[0]))
        self.scene.view_settings.exposure=.25 if indoor else 0.
        self.render.resolution_x,self.render.resolution_y=dim
        self.render.filepath=str(self.out/(key+".png"))
        bpy.ops.render.render(write_still=True)

    def outside(self):
        s=self.s
        w=67.06 if s.number=="168" else 48.69
        d=31.994 if s.number=="168" else 25.946
        z=s.floor
        roof=s.main_roof
        h=(roof+z)/2
        cx,cy=s.entry
        to=(w/2,d/2,h)
        ext=set(self.view_data.get("site_surface_component_ids",()))|{"frozen_terrain_context","terrain_display","reference_terrain"}
        names={
            "south":((w/2,-140,h),to),
            "east":((w+140,d/2,h),to),
            "north":((w/2,140,h),to),
            "west":((-140,d/2,h),to),
        }
        for key,(eye,target) in names.items():
            hidden=[ob for ob in self.scene.objects if ob.get("component_id",ob.name) in ext]
            for ob in hidden:
                ob.hide_render=True
            self.picture(key,eye,target,"ORTHO",max(w+10,(roof-z+8)*1.45))
            for ob in hidden:
                ob.hide_render=False
        views={
            "exterior":((-75,-104,roof+30),(w/2,d/2,h),"ORTHO",w+13),
            "aerial_source_pose":((-159,89,83),(w/2,d/2,h+3),"PERSP",66 if s.number=="168" else 53),
            "corner_northwest":((-11,d+13,roof*.77),(7.6,d-7.5,h+2),"PERSP",27),
            "corner_southeast":((w+11,-13,roof*.72),(w-10,5.2,h+2.3),"PERSP",25),
            "entry":((cx-7.3,cy-12.45,z+1.68),(cx,cy+.74,z+1.29),"PERSP",28),
            "wall_site":((8.6,-4.71,z+2.57),(13.1,.055,z-.02),"PERSP",27),
            "south_bays":((w*.27,-11.3,h+2.98),(w*.265,1.9,h+2.5),"PERSP",25),
            "north_bays":((w*.75,d+11.4,h+3.5),(w*.74,d-.14,h+4.2),"PERSP",27),
            "east_bays":((w+12,d*.39,h+2.93),(w-.81,d*.39,h+1.98),"PERSP",26),
            "west_bays":((-12.71,d*.52,h+2.64),(.14,d*.50,h+2.09),"PERSP",28),
            "roof":((w/2,d/2,128),(w/2,d/2,roof),"ORTHO",w+9),
            "roof_oblique":((-22,61.8,roof+24.4),(w/2,d/2,roof-4),"ORTHO",w+6),
        }
        for key,(eye,target,mode,lens) in views.items():
            self.picture(key,eye,target,mode,lens,top=(key=="roof"))

    def inside(self):
        self.workbench.studio_light="studio.sl"
        s=self.s
        k=3
        z=s.z(k)
        x,y=s.entry
        a,b,c,d=s.cores[0]
        views={
            "stair":((s.branches[0],b-2.24,z+1.59),((a+c)/2,b+2.3,z+2.21),24),
            "stair_detail":((a+1.,b-.52,z+1.29),(a+.45,b+1.17,z+.551),31),
            "lobby":((x-.26,y+2.08,s.floor+1.65),(x-2.62,y+1.63,s.floor+1.24),17),
            "corridor":((s.branches[0]+2.15,s.spine,z+1.65),(s.branches[1],s.spine,z+1.49),20),
        }
        if s.number=="168":
            for name,u in (("west",21.33),("east",48.65)):
                views["lift_"+name]=((u-.75,s.spine,z+1.56),(u,13.2,z+1.34),19)
        items={a.id:a for a in suite_list(s,k)}
        large=items["WN4"] if s.number=="168" else items["SW5"]
        small=items["WS2"] if s.number=="168" else items["NW3"]
        for spec,stem in ((large,"large_suite"),(small,"compact_suite")):
            d=spec.depth
            w=spec.width
            def p(u,v,h):
                return spec.place(u,v,z+h)
            views[stem]=(p(w*.614,.34,1.618),p(w*.572,d-1.92,1.389),18)
            views[stem+"_beds"]=(p(w*.335,d-2.82,1.53),p(w*.21,d-1.25,1.065),18)
        w,d=large.width,large.depth
        q=lambda u,v,h:large.place(u,v,z+h)
        views["interior"]=views["large_suite"]
        views["private_bath"]=(q(min(2.24,w*.38)+.83,1.48,1.51),q(.94,1.54,1.015),16)
        views["balcony"]=(q(w*.66,d-.59,1.49),q(w*.66,d+.95,.96),17)
        for key,(eye,target,lens) in views.items():
            self.picture(key,eye,target,"PERSP",lens,indoor=True,dim=(1400,940))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--views",nargs="+")
    parser.add_argument("--reference",type=Path)
    a=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    root=a.building.resolve()
    r=Review(root,a.out.resolve() if a.out else root/"visual",a.views,a.reference)
    r.outside()
    r.inside()

