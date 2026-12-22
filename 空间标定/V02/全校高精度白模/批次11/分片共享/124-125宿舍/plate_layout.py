"""Rectangular building plan and entry coordinates for the two four-person dorms."""

from frame import BuildingFrame


class PlatePlan(BuildingFrame):
    def __init__(self, outline):
        super().__init__(outline)
        self.spine=self.depth
        self.corridor_south=9.18
        self.corridor_y=10.56
        self.uv_outline=[(0,0),(self.length,0),(self.length,self.depth),(0,self.depth),(0,0)]

    def door(self,opts):
        return Gate(self,opts)


class Gate:
    def __init__(self,plan,opts):
        self.side=opts["entry_side"]
        if self.side=="north":
            self.lateral=plan.length*opts["entry_fraction"]
            self.wall=plan.depth
        elif self.side=="west":
            self.lateral=plan.corridor_y
            self.wall=0.
        else:
            raise ValueError("长板宿舍入口仅支持本片的北向、西向")
    
    def uv(self,u,d):
        return (u,self.wall+d) if self.side=="north" else (-d,u)

    def station(self,d):
        return self.uv(self.lateral,d)

    def coords(self,u,v):
        return (u,v-self.wall) if self.side=="north" else (v,-u)
