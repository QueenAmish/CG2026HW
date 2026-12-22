"""Plan frame and 132's explicit attachment dimensions from the verified drawing."""

from yard_layout import YardPlan


class SouthGate:
    side = "south"

    def __init__(self,length,fraction):
        self.lateral=length*fraction
        self.wall=0.

    def uv(self,lateral,distance):
        return lateral,-distance

    def station(self,d):
        return self.uv(self.lateral,d)

    def coords(self,u,v):
        return u,-v


class CourtyardFrame(YardPlan):
    def door(self,settings):
        if settings["entry_side"]=="south":
            return SouthGate(self.length,settings["entry_fraction"])
        return super().door(settings)

    def lift_box(self,spec):
        r=self.right_wing-spec["east_clear_offset_m"]
        l=r-spec["width_m"]
        old=self.spine
        separation=old+spec["gallery_depth_m"]
        north=separation+spec["shaft_depth_m"]
        if not self.left_wing<l<r<self.right_wing or not north<self.depth:
            raise ValueError("核实图的加建尺寸未能落在本栋北凹院内")
        return l,r,old,separation,north


def rectangle(l,r,a,b):
    return [(l,a),(r,a),(r,b),(l,b),(l,a)]


def lift_registered_frame(outline,spec):
    frame=CourtyardFrame(outline)
    l,r,old,_,north=frame.lift_box(spec)
    cut=frame.uv_outline
    frame.uv_outline=[*cut[:5],(r,old),(r,north),(l,north),(l,old),*cut[5:]]
    return frame
