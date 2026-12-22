"""Closed switchback stairs adapted from batch 07 dorm_structure.py."""

import math

from white_mesh import Geometry

class StairCore:
    def __init__(self,x,low,turn,high):
        self.x=x
        self.turn=turn
        self.lo=low
        self.hi=high
        self.half_width=1.375
        self.lane_left=x-.682
        self.lane_right=x+.682

    @property
    def hole(self):
        return self.x-self.half_width, self.x+self.half_width, self.lo, self.hi

    def openings(self,z):
        return [
            (u-.511,u+.511,z,z+2.26)
            for u in (self.lane_left,self.lane_right)
        ]

    @staticmethod
    def rail_shoe(geometry,x,y,z):
        geometry.chamfer_box(x-.036,x+.036,y-.033,y+.033,z-.004,z+.032,.008)

    def floor_guard(self,builder,level,z,key,bay_left,bay_right):
        bars = Geometry()
        anchored = builder.tag=="D204"
        low_l,low_r=self.x-self.half_width,self.x+self.half_width
        for x in (low_l-.018,low_r+.018):
            bars.tube((x,self.lo+.015,z+1.063),(x,self.hi-.018,z+1.063),.024)
            for i in range(11):
                y=self.lo+.08+(self.hi-self.lo-.16)*i/10.
                bars.tube((x,y,z+.031),(x,y,z+1.059),.013)
                if anchored:
                    self.rail_shoe(bars,x,y,z)
        bars.tube((low_l,self.lo-.01,z+1.06),(low_r,self.lo-.01,z+1.06),.024)
        for i in range(17):
            x=low_l+.075+(low_r-low_l-.15)*i/16.
            bars.tube((x,self.lo-.012,z+.03),(x,self.lo-.012,z+1.056),.013)
            if anchored:
                self.rail_shoe(bars,x,self.lo-.012,z)
        foot=z
        if anchored:
            self.rail_shoe(bars,self.x,self.hi+.014,z)
            foot=z-.009
        bars.tube((self.x,self.hi+.014,foot+.038),(self.x,self.hi+.014,z+1.058),.031)
        source=["D204-ACCESS-DESIGN"] if anchored else None
        builder.create(key+"-opening-guard",bars,"railing","metal",walk="obstacle",src=source)

    def span_stairs(self,builder,key,z,height,corridor_y):
        # 2 equal 10- or 11-rise flights with correctly sloped undersides.
        n=math.ceil(height/(.174*2.))
        dz=height/(2*n)
        tread=(self.hi-self.turn)/n
        stair,rails=Geometry(),Geometry()
        anchored=builder.tag=="D204"
        low_l,low_r=self.x-self.half_width,self.x+self.half_width
        stair.box(low_l,low_r,self.lo,self.turn,z+height*.5-.175,z+height*.5)
        for left,x,dy in [(True,self.lane_left,-1),(False,self.lane_right,1)]:
            za=z if left else z+height*.5
            sy=self.hi if left else self.turn
            xa,xb=x-.642,x+.642
            for i in range(n):
                a,b=sy+dy*tread*i,sy+dy*tread*(i+1)
                y0,y1=sorted((a,b))
                top=za+(i+1)*dz
                # Independent closed wedges. Adjacent treads have visibly cut risers.
                top_points=[(xa,y0,top),(xb,y0,top),(xb,y1,top),(xa,y1,top)]
                low0=za+(i+(.0 if dy>0 else 1.0))*dz-.212
                low1=za+(i+(1.0 if dy>0 else .0))*dz-.212
                bot_points=[(xa,y0,low0),(xb,y0,low0),(xb,y1,low1),(xa,y1,low1)]
                stair.push(bot_points+top_points,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            for xh in (xa+.061,xb-.062):
                dy_all=dy*(self.hi-self.turn)
                rails.tube((xh,sy,za+1.016),(xh,sy+dy_all,za+n*dz+1.016),.026,12)
                for i in range(n):
                    p=sy+dy*tread*(i+.53)
                    foot=za+(i+1)*dz
                    rails.tube((xh,p,foot+.005),(xh,p,za+(i+.53)*dz+1.014),.012)
                    if anchored:
                        self.rail_shoe(rails,xh,p,foot)
        rails.tube((low_l+.059,self.lo+.052,z+height*.50+1.01),
                   (low_r-.059,self.lo+.052,z+height*.50+1.01),.025)
        for i in range(19):
            x=low_l+.065+(low_r-low_l-.13)*i/18.
            foot=z+height*.5
            rails.tube((x,self.lo+.052,foot+.011),(x,self.lo+.052,foot+1.01),.012)
            if anchored:
                self.rail_shoe(rails,x,self.lo+.052,foot)
        for x in (low_l+.060,low_r-.060):
            rails.tube((x,self.lo+.053,z+height*.5+1.02),(x,self.turn,z+height*.5+1.02),.024)
        builder.create(key+"-treads",stair,"stair","floor",walk="both")
        source=["D204-ACCESS-DESIGN"] if anchored else None
        builder.create(key+"-handrails",rails,"railing","metal",walk="obstacle",src=source)
        path=[(self.lane_left,corridor_y,z),(self.lane_left,self.hi+.29,z)]
        path.extend((self.lane_left,self.hi-(i+.5)*tread,z+(i+1)*dz) for i in range(n))
        path.extend([(self.lane_left,self.turn-.48,z+height*.5),(self.lane_right,self.turn-.48,z+height*.5)])
        path.extend((self.lane_right,self.turn+(i+.5)*tread,z+height*.5+(i+1)*dz) for i in range(n))
        path.extend([(self.lane_right,self.hi+.29,z+height),(self.lane_right,corridor_y,z+height)])
        return path


