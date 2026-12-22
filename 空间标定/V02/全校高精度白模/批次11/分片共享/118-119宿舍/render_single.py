"""Render elevation, terrain, fixtures and sections by reopening the saved model."""

import argparse
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/name) for name in ("批八构件基准","124-125宿舍")]
import render_yard
from plate_layout import PlatePlan

render_yard.YardPlan=PlatePlan


class SingleReview(render_yard.Review):
    def exteriors(self):
        l,d,z=self.l,self.d,self.z
        highest=self.model["design_display_elevations_m"]["highest_roof"]
        target=(l*.5,d*.5,(z+highest)*.5)
        long_span=l*1.19
        for name,sense,span,res in (
            ("south",(0,-100,0),long_span,(1540,960)),("north",(0,100,0),long_span,(1540,960)),
            ("east",(100,0,0),highest-z+7.2,(1080,960)),("west",(-100,0,0),highest-z+7.2,(1080,960)),
        ):
            self.render(name,target,(0,0,0),scale=span,res=res,global_direction=sense)
        self.render("exterior",target,(l+22,-34,z+38),scale=l+8.7,res=(1550,1020))
        self.render("roof",(l*.5,d*.5,highest),(l*.5,d*.5,highest+62),scale=l+4.2,res=(1540,720),top=True)
        self.render("roof_and_site",(l*.5,d*.57,z+6.9),(l+21,d+27,z+41),scale=l+11.,res=(1560,1100))
        self.render("roof_oblique",(l*.29,d*.5,highest-.45),(.64*l,-12,highest+23),scale=23.9,res=(1400,910))
        for name,aim,eye in (
            ("corner_sw",(3.93,1.23,z+5.25),(-11,-12,z+8.93)),
            ("corner_ne",(l-3.22,d-1.41,z+4.87),(l+11,d+13,z+8.47)),
        ):
            self.render(name,aim,eye,scale=18.5,res=(1380,1020))
        self.render("wall_site",(l-1.65,.86,z+.53),(l+8.19,-8.08,z+3.4),scale=12.3,res=(1340,920))
        gate=self.f.door(self.opts)
        self.render("entry",(*gate.station(.94),z+1.328),(*gate.uv(gate.lateral+4.18,8.25),z+3.04),scale=11.7,res=(1340,950))

    def interiors(self):
        shades=self.scene.display.shading
        last=shades.studio_light,shades.show_shadows
        shades.studio_light,shades.show_shadows="studio.sl",False
        level=self.model["levels"][2]
        z=level["floor_z_m"]
        rooms=[row for row in self.model["rooms"] if row["level"]==level["id"]]
        dorm=next(room for room in rooms if room["id"]=="L3-dorm-04")
        left,near,right,far=dorm["local_bounds_m"]
        cx=dorm["entry_x_m"]
        self.render("interior",(cx,near+1.13,z+1.2),(cx,far-.34,z+1.57),lens=16.9,res=(1400,970))
        self.render("furniture_close",(right-.64,2.69,z+1.216),(left+.54,4.47,z+1.56),lens=18.1,res=(1310,920))
        cy=self.opts["corridor_center_m"]
        self.render("corridor",(8.18,cy,z+1.43),(self.l-.87,cy+.15,z+1.56),lens=21,res=(1340,940))
        wet=next(room for room in rooms if room["use"]=="public_bath")
        l,near,r,far=wet["local_bounds_m"]
        x=(l+r)*.5
        self.render("public_bath",(x-.46,1.32,z+1.14),(x+.31,far-.70,z+1.56),lens=17.2,res=(1400,980))
        self.render("public_bath_stalls",(l+.55,1.98,z+1.12),(x+.39,2.29,z+1.51),lens=16.6,res=(1350,935))
        self.render("public_shower",(r-.54,1.93,z+1.28),(x-.18,2.05,z+1.56),lens=16.9,res=(1350,935))
        self.render("stairs",(1.16,2.68,z+1.05),(1.01,5.14,z+1.58),lens=19.5,res=(1340,935))
        management=next(room for room in self.model["rooms"] if room["use"]=="reception")
        a,_,b,edge=management["local_bounds_m"]
        self.render("first_floor_management",((a+b)*.5,2.9,self.z+1.061),((a+b)*.5,edge-.39,self.z+1.54),lens=17.5,res=(1320,930))
        shades.studio_light,shades.show_shadows=last


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    review=SingleReview(args.building.resolve(),args.views)
    review.exteriors()
    review.interiors()
    review.plans()
    review.section()
