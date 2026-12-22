"""Render the south residence variants from the same saved model used for checks."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"批八构件基准"))
from render_yard import Review


class SouthReview(Review):
    def interiors(self):
        if self.opts["bath_layout"]=="public":
            super().interiors()
            room=next(r for r in self.model["rooms"] if r["use"]=="electrical")
            l,_,r,c=room["local_bounds_m"]
            u=(l+r)/2
            shading=self.scene.display.shading
            original=shading.studio_light,shading.show_shadows
            shading.studio_light,shading.show_shadows="studio.sl",False
            self.render("electrical",(l+1.02,2.08,self.z+1.24),(u+.37,c-.45,self.z+1.61),lens=17.5)
            shading.studio_light,shading.show_shadows=original
            return
        shading=self.scene.display.shading
        old=shading.studio_light,shading.show_shadows
        shading.studio_light,shading.show_shadows="studio.sl",False
        z=self.model["levels"][2]["floor_z_m"]
        suite=next(r for r in self.model["rooms"] if r["level"]=="L3" and
                   r["use"]=="dormitory" and .305*self.l<r["local_bounds_m"][0]<.67*self.l)
        l,_,r,c=suite["local_bounds_m"]
        mid=(l+r)/2
        door=r-1.805
        self.render("interior",(mid,.99,z+1.37),(door-.035,c-.45,z+1.58),lens=17)
        self.render("furniture_close",(l+1.06,2.86,z+1.21),(mid+.66,4.25,z+1.63),lens=23)
        bath=next(x for x in self.model["rooms"] if x["id"]==suite["private_bathroom_id"])
        a,b,d,e=bath["local_bounds_m"]
        center=(a+d)/2
        self.render("private_bath",(center,e-.59,z+1.25),(center,b-.785,z+1.52),lens=16)
        self.render("private_bath_entry",(center,b+.48,z+1.04),(mid+.37,3.32,z+1.58),lens=20)
        self.render("private_bath_fittings",(d-.33,b+.93,z+1.16),(a+.38,b+1.86,z+1.43),
                    lens=19,res=(1430,970))
        self.render("corridor",(self.l*.83,self.f.corridor_y,z+1.53),
                    (7.12,self.f.corridor_y+.095,z+1.522),lens=21.)
        self.render("stairs",(2.43,self.s+3.29,z+2.38),(1.11,self.s+.40,z+1.55),lens=19.)
        self.render("laundry",(6.00,self.s+5.39,z+1.13),(5.11,self.s+.73,z+1.63),lens=18.)
        shading.studio_light,shading.show_shadows=old

    def exteriors(self):
        super().exteriors()
        if self.model.get("north_bike_shelter_designs"):
            self.render("bike_shelters",(self.l*.48,self.s+2.39,self.z+1.52),
                        (self.l*.48-8.10,self.s+23.8,self.z+6.72),scale=32.4,res=(1500,940))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    review=SouthReview(args.building.resolve(),args.views)
    review.exteriors()
    review.interiors()
    review.plans()
    review.section()
