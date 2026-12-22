"""Review the saved long-block models in local views and campus-axis elevations."""

import argparse
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/"批八构件基准")]
import render_yard
from plate_layout import PlatePlan

# Keep the standard review mechanics. Both towers use a rectangular site frame.
render_yard.YardPlan=PlatePlan


class GalleryReview(render_yard.Review):
    def render(self,name,target,eye,**options):
        if name=="section":
            focus=self.z+(self.cap-self.z)*.46
            target=(*target[:2],focus)
            eye=(*eye[:2],focus)
            options.update(scale=34,res=(1250,1080))
        super().render(name,target,eye,**options)

    def exteriors(self):
        l,d,z=self.l,self.d,self.z
        mid=(l*.5,d*.45,(self.cap+z)*.5+.25)
        for name,delta,span,res in [
            ("south",(0,-100,0),56,(1660,1050)),
            ("north",(0,100,0),56,(1660,1050)),
            ("west",(-100,0,0),34,(1280,1040)),
            ("east",(100,0,0),34,(1280,1040)),
        ]:
            self.render(name,mid,(0,0,0),scale=span,res=res,global_direction=delta)
        self.render("exterior",mid,(l+37,-68,z+54),scale=61,res=(1560,1010))
        self.render("roof",(l*.5,d*.5,self.cap),(l*.5,d*.5,self.cap+85),
                    scale=53,res=(1560,750),top=True)
        self.render("roof_oblique",(l*.52,d*.5,self.cap-.15),(l*.52,-19,self.cap+55),
                    scale=55,res=(1570,900))
        for name,target,eye in [
            ("corner_sw",(3.5,1.85,z+4.75),(-12,-16,z+8.7)),
            ("corner_ne",(l-3.7,d-.4,z+4.55),(l+12,d+19,z+8.9)),
            ("north_detail",(l*.59,d-.49,z+9.1),(l*.595,d+34,z+9.4)),
        ]:
            self.render(name,target,eye,scale=20.9,res=(1450,990))
        self.render("wall_site",(l-1.75,1.55,z+.54),(l+9.9,-11.6,z+2.98),
                    scale=13.7,res=(1430,970))
        gate=self.f.door(self.opts)
        self.render("entry",(*gate.station(.83),z+1.3),(*gate.uv(gate.lateral+4.55,8.25),z+2.78),
                    scale=11.9,res=(1430,960))

    def interiors(self):
        shade=self.scene.display.shading
        saved=shade.studio_light,shade.show_shadows
        shade.studio_light,shade.show_shadows="studio.sl",False
        floor=self.model["levels"][2]["floor_z_m"]
        use=lambda key: next(r for r in self.model["rooms"] if r["id"]==key)
        suite=use("L3-dormitory-04")
        l,_,r,c=suite["local_bounds_m"]
        mid=(l+r)*.5
        self.render("interior",(mid,2.27,floor+1.12),(suite["entry_x_m"],6.47,floor+1.55),
                    lens=17,res=(1480,990))
        self.render("furniture_close",(l+1.84,4.83,floor+1.23),(mid+.10,2.815,floor+1.57),
                    lens=18,res=(1440,960))
        bath=use(suite["private_bathroom_id"])
        left,near,right,far=bath["local_bounds_m"]
        bathroom_x=(left+right)*.5
        self.render("private_bath",(bathroom_x-.08,far-.57,floor+1.06),
                    (bathroom_x+.12,near+.28,floor+1.57),lens=14.8,res=(1280,1030))
        self.render("private_bath_entry",(bathroom_x,near-.12,floor+1.13),
                    (right-.16,far-.775,floor+1.52),lens=16.7,res=(1280,1030))
        self.render("balcony",(r-.62,.63,floor+1.08),(l+.68,.92,floor+1.52),
                    lens=17.3,res=(1360,995))
        self.render("balcony_entry",(mid+.2,.644,floor+1.07),(mid,3.08,floor+1.57),
                    lens=18.5,res=(1350,930))
        shaft=self.l*self.opts["lift_fraction"]
        self.render("elevator",(shaft,8.20,floor+1.15),(shaft+1.89,12.135,floor+1.65),
                    lens=19.2,res=(1410,960))
        self.render("elevator_car",(shaft,7.05,floor+1.24),(shaft+.27,9.77,floor+1.63),
                    lens=18,res=(1380,985))
        self.render("housekeeping",(shaft+.51,3.395,floor+1.22),(shaft-1.48,5.99,floor+1.56),
                    lens=18.3,res=(1390,955))
        self.render("corridor",(6.8,self.f.corridor_y+.05,floor+1.51),
                    (self.l*.843,self.f.corridor_y,floor+1.57),lens=20.8,res=(1420,960))
        self.render("stairs",(1.1,5.41,floor+1.13),(2.41,8.035,floor+1.58),
                    lens=18,res=(1420,950))
        if self.opts["first_floor_beds"]=="none_listed":
            self.render("luggage_storage",(11.25,4.62,self.z+1.20),(9.75,9.07,self.z+1.60),
                        lens=19.5,res=(1390,950))
        else:
            ground=use("L1-dormitory-08")
            x=(ground["local_bounds_m"][0]+ground["local_bounds_m"][2])*.5
            self.render("first_floor_dorm",(x,2.20,self.z+1.12),(ground["entry_x_m"],6.46,self.z+1.57),
                        lens=17.6,res=(1440,950))
            self.render("first_floor_recharge",(8.196,self.d-.54,self.z+1.12),(11.4,self.d-3.89,self.z+1.63),
                        lens=18.2,res=(1420,950))
        shade.studio_light,shade.show_shadows=saved

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    review=GalleryReview(args.building.resolve(),args.views)
    review.exteriors()
    review.interiors()
    review.plans()
    review.section()
