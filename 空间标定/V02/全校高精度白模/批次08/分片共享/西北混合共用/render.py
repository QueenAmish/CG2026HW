"""Render review views from the saved white model. Cutaways remain in memory."""

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from frame import BuildingFrame, front_rooms
from mixed import read
from sewing_assembly import origin as sewing_origin


class Review:
    def __init__(self,folder,views):
        self.folder=folder
        self.model=read(folder/"model.json")
        self.opts=read(folder/"design.json")
        self.frame=BuildingFrame(read(folder/"campus_input.json")["frozen_plan"])
        self.w,self.n=self.frame.length,self.frame.depth
        self.base=self.model["levels"][0]["floor_z_m"]
        self.top=self.model["display_parameters"]["display_main_roof_z_m"]
        self.views=set(views or ())
        bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
        self.scene=bpy.data.scenes[self.model["scene"]]
        self.camera=self.scene.camera
        self.shade=self.scene.display.shading
        self.output=folder/"visual"
        self.output.mkdir(exist_ok=True)

    def xyz(self,u,v,z):
        return Vector(self.frame.xyz((u,v,z)))

    def wanted(self,name):
        return not self.views or name in self.views

    def shot(self,name,target,camera,span=None,res=(1440,1040),lens=21,overhead=False):
        if not self.wanted(name):
            return
        self.camera.data.type="ORTHO" if span else "PERSP"
        if span:
            self.camera.data.ortho_scale=span
        else:
            self.camera.data.lens=lens
        self.camera.location=camera
        if overhead:
            self.camera.rotation_euler=(0,0,math.atan2(self.frame.long[1],self.frame.long[0]))
        else:
            self.camera.rotation_euler=(Vector(target)-Vector(camera)).to_track_quat("-Z","Y").to_euler()
        self.scene.render.resolution_x,self.scene.render.resolution_y=res
        self.scene.render.resolution_percentage=100
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.image_settings.color_mode="RGB"
        self.scene.render.filepath=str(self.output/(name+".png"))
        bpy.ops.render.render(write_still=True)

    def exterior(self):
        center=self.xyz(self.w*.5,self.n*.53,(self.top+self.base)*.5)
        for name,direction,span in [
            ("north",(0,110,0),49),("south",(0,-110,0),49),
            ("west",(-110,0,0),43),("east",(110,0,0),43),
            ("exterior",(56,82,63),65),("yard",(48,-86,57),63),
        ]:
            self.shot(name,center,center+Vector(direction),span)
        aim=self.xyz(self.w*.50,self.n*.52,self.top)
        self.shot("roof",aim,aim+Vector((0,0,78)),self.w*1.16,(1430,1050),overhead=True)
        for name,aim,camera,span in [
            ("corner_ne",(self.w-3,self.n-2,self.base+5.1),(self.w+17,self.n+14,self.base+8.7),24),
            ("corner_sw",(6,4,self.base+4.8),(-9,-9,self.base+7.9),24),
            ("wall_site",(self.w*.77,2,self.base+.78),(self.w*.77+11,-10,self.base+2.99),16),
        ]:
            self.shot(name,self.xyz(*aim),self.xyz(*camera),span)
        front=front_rooms(self.opts,self.w)
        entry=next(r["center"] for r in front if r["kind"]=="entry")
        self.shot("street_edge",self.xyz(self.w*.5,self.n+.12,self.base+2.65),
                  self.xyz(self.w*.5,self.n+62,self.base+3.34),self.w*1.08,(1680,775))
        self.shot("entry",self.xyz(entry,self.n-.6,self.base+1.22),self.xyz(entry+4,self.n+9,self.base+2.72),12)
        for item in front:
            if item["kind"]=="entry":
                continue
            center=item["center"]
            self.shot("front_"+item["id"],self.xyz(center,self.n,self.base+1.47),
                      self.xyz(center+2.2,self.n+8.5,self.base+2.42),min(item["right"]-item["left"]+2,16))
            if "letting_area_m2" in item:
                self.shot("threshold_"+item["id"],
                          self.xyz(center-(center-item["left"])*.30,self.n-3.93,self.base+1.24),
                          self.xyz(center+.12,self.n+.68,self.base+1.57),lens=22)

    def interiors(self):
        original=self.shade.studio_light,self.shade.show_shadows
        self.shade.studio_light,self.shade.show_shadows="basic.sl",False
        front=front_rooms(self.opts,self.w)
        for i,r in enumerate(front):
            if r["kind"]=="entry":
                continue
            l,rgt,c=r["left"],r["right"],r["center"]
            top=self.base+1.14
            switch=r["kind"]=="salon" and rgt-l < 17
            target=(l+(min(2.0,(rgt-l)*.34) if not switch else 2.4),self.frame.shop_back+1.9,top)
            camera=(c+.21,self.n-.63,self.base+1.54)
            self.shot("shop_"+r["id"],self.xyz(*target),self.xyz(*camera),lens=18)
            detailname="interior" if i==0 else "detail_"+r["id"]
            if r["kind"]=="market":
                # Distribute focus between a register and one row of merchandise.
                location=(l+.68,self.n-1.52,self.base+1.06)
                observer=(l+4.75,self.n-3.22,self.base+1.55)
            elif r["kind"]=="tailor":
                u,v,h=sewing_origin(l+.305,self.frame.shop_back+.630,self.base)
                location=(u-.070,v-.005,h+.198)
                observer=(u-.37,v+.99,h+.465)
            elif r["kind"]=="locks":
                location=(l+.95,self.frame.shop_back+.77,self.base+1.07)
                observer=(c+.32,self.frame.shop_back+3.85,self.base+1.56)
            elif r["kind"]=="boutique_stationery":
                location=(c-.045,self.n-2.85,self.base+1.01)
                observer=(c+.06,self.n-.61,self.base+1.54)
            else:
                location=(l+.94,self.frame.shop_back+1.56,self.base+1.08)
                observer=(c+.18,self.frame.shop_back+4.82,self.base+1.53)
            if r["kind"]!="entry":
                self.shot(detailname,self.xyz(*location),self.xyz(*observer),
                          lens=38 if r["kind"]=="tailor" else 22)
        l=self.frame.wings[0][0]+.235
        r=self.frame.wings[0][1]-.235
        c=l+(r-l-3.15)*.25
        z=self.model["levels"][3]["floor_z_m"]
        self.shot("apartment",self.xyz(c,1.2,z+1.16),self.xyz(c-.02,5.91,z+1.54),lens=18)
        self.shot("apartment_lounge",self.xyz(l+1.68,5.69,z+1.16),
                  self.xyz(c+.41,3.50,z+1.58),lens=21)
        x=self.frame.cores[0]["x"]-.682
        self.shot("stair",self.xyz(x,8.83,z+.50),self.xyz(x,14.12,z+1.49),lens=18)
        self.shade.studio_light,self.shade.show_shadows=original

    def floors(self):
        hidden = ["Roof_shell","Footing","Ground_and_entries","Ground_reference_context"]
        for key in hidden:
            bpy.data.collections[key].hide_render=True
        original=self.shade.studio_light,self.shade.show_shadows
        self.shade.studio_light,self.shade.show_shadows="basic.sl",False
        for l in self.model["levels"]:
            for row in self.model["levels"]:
                bpy.data.collections["Level_"+row["id"]].hide_render=(row!=l)
            mid=self.xyz(self.w*.5,self.n*.5,l["floor_z_m"])
            self.shot("floor_"+l["id"],mid,mid+Vector((0,0,75)),self.w*1.10,(1550,1060),overhead=True)
        for key in hidden+["Level_"+row["id"] for row in self.model["levels"]]:
            bpy.data.collections[key].hide_render=False
        self.shade.studio_light,self.shade.show_shadows=original

    def section(self):
        if not self.wanted("section"):
            return
        u=self.frame.cores[0]["x"]-.682
        center=self.xyz(u,self.n*.5,self.base+13.1)
        cutting=self.xyz(u,self.n*.5,self.base)
        normal=Vector((*self.frame.long,0))
        bpy.context.view_layer.update()
        for obj in list(self.scene.objects):
            if obj.type!="MESH":
                continue
            distances=[(obj.matrix_world@Vector(p)-cutting).dot(normal) for p in obj.bound_box]
            if max(distances) < 0:
                obj.hide_render=True
            elif min(distances)<0:
                bm=bmesh.new()
                bm.from_mesh(obj.data)
                local_no=(obj.matrix_world.to_3x3().transposed()@normal).normalized()
                bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00008,
                                       plane_co=obj.matrix_world.inverted()@cutting,plane_no=local_no,
                                       clear_inner=True,clear_outer=False)
                bm.to_mesh(obj.data)
                bm.free()
        self.shot("section",center,center-100*normal,43,(1260,1110))

    def run(self):
        self.exterior()
        self.interiors()
        self.floors()
        self.section()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    Review(args.building.resolve(),args.views).run()
