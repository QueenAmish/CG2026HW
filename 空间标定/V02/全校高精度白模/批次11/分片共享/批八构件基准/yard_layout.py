"""Read the frozen U-shaped site and normalize the four local architectural axes."""

from frame import BuildingFrame


class YardPlan(BuildingFrame):
    def __init__(self, outline):
        ring=outline["coordinates"][0]
        if len(ring)!=9 or ring[0]!=ring[-1]:
            raise ValueError("园东宿舍外廓应为有北院的八点封闭环")
        super().__init__({"type":"Polygon","coordinates":[[ring[1],ring[2],ring[3],ring[0],ring[1]]]})
        points=[self.uv(*p) for p in ring[:-1]]
        self.left_wing=(points[6][0]+points[7][0])/2
        self.right_wing=(points[4][0]+points[5][0])/2
        self.spine=(points[5][1]+points[6][1])/2
        self.corridor_south=self.spine-2.04
        self.corridor_y=self.corridor_south+.98
        if not (.12*self.length<self.left_wing<.24*self.length and .79*self.length<self.right_wing<.91*self.length
                and 8.8<self.spine<9.6):
            raise ValueError("北凹院像元拓扑或基准序号待核")
        self.uv_outline=[(0,0),(self.length,0),(self.length,self.depth),
                         (self.right_wing,self.depth),(self.right_wing,self.spine),
                         (self.left_wing,self.spine),(self.left_wing,self.depth),(0,self.depth),(0,0)]

    def door(self, setup):
        return Gate(self,setup)


class Gate:
    def __init__(self,yard,opts):
        self.side=opts["entry_side"]
        self.lateral=yard.length*opts["entry_fraction"] if self.side=="north" else yard.corridor_y
        self.wall=yard.spine if self.side=="north" else 0.
        if self.side not in ("north","west"):
            raise ValueError(f"未知的开门方向 {self.side}")

    def uv(self, sideward, distance):
        return (sideward,self.wall+distance) if self.side=="north" else (-distance,sideward)

    def station(self,d):
        return self.uv(self.lateral,d)

    def coords(self,u,v):
        return (u,v-self.wall) if self.side=="north" else (v,-u)
