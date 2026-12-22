"""Build the individually sourced north-pair variants on the checked U-plan code."""

import json

import bpy

from build_yard import Yard, camera_preview
from white_mesh import Geometry


class NorthYard(Yard):
    def __init__(self, folder, scene):
        super().__init__(folder,scene)
        if self.opt["furniture_variant"]=="135-photo-millwork":
            self.loft=self.photo_millwork()

    def photo_millwork(self):
        components=[]
        for source,kind,material in self.loft:
            geom=Geometry()
            geom.add_mirrored(source,lambda p:(.975*p[0],.988*p[1],.996*p[2]))
            if kind=="bed":
                # The older continuous horizontal guard and shallow end-frame panel
                # follow the photographed metal racks and preserve a clear ladder.
                geom.tube((.894,.733,1.998),(.894,1.954,1.998),.014)
                geom.chamfer_box(.153,.767,.029,.069,1.942,2.062,.016)
                for y in (.701,1.060,1.431,1.801):
                    geom.tube((.895,y,1.902),(.895,y,2.109),.010,8)
            if kind=="desk":
                geom.chamfer_box(.368,.624,1.585,1.882,.512,.693,.016)
                geom.tube((.629,1.656,.602),(.629,1.820,.602),.012)
            if kind=="wardrobe":
                geom.chamfer_box(.163,.504,.088,.293,.046,.104,.012)
            components.append((geom,kind,material))
        return tuple(components)

    def roof(self):
        super().roof()
        location=self.opt.get("roof_open_service_rack")
        if location:
            x=self.l*location[0]
            y=self.s*location[1]
            z=self.top
            g=Geometry()
            for x1 in (x-.86,x+.86):
                for y1 in (y-.624,y+.624):
                    g.chamfer_box(x1-.095,x1+.095,y1-.103,y1+.103,z,z+.098,.013)
                    g.tube((x1,y1,z+.081),(x1,y1,z+.536),.029)
            for xx in (x-.86,x+.86):
                g.tube((xx,y-.624,z+.536),(xx,y+.624,z+.536),.028)
                g.tube((xx,y-.624,z+.117),(xx,y+.624,z+.509),.014)
            for yy in (y-.624,y+.624):
                g.tube((x-.861,yy,z+.536),(x+.861,yy,z+.536),.028)
            for yy in (y-.39,y-.175,y+.077,y+.319):
                g.tube((x-.851,yy,z+.523),(x+.851,yy,z+.523),.018,10)
            g.tube((x-.85,y-.626,z+.52),(x+.838,y+.603,z+.52),.017)
            self.b.create("roof-open-service-frame",g,"equipment","metal",
                          state="photo_estimated",src=[self.b.tag+"-ROOF",self.b.tag+"-DESIGN"])


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="Courtyard Dorm White Model"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    dorm=NorthYard(folder,scene)
    data=dorm.run()
    camera_preview(dorm,scene)
    scene["part_id"]=data["part_id"]
    scene["display_name"]=data["display_name"]
    scene["design_footprint_basis"]="Frozen and separately normalized U-footprint"
    scene["elevation_state"]="inferred"
    (folder/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"model.blend"),compress=True)
    print(data["display_name"],data["dorm_capacity_basis"])
