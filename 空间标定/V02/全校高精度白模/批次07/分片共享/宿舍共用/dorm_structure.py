"""Physical construction elements shared by narrow student dormitories."""

import math

from white_mesh import Geometry, frame_opening


def suite_bays(length, count, breaks=None):
    if not breaks:
        return [length*i / count for i in range(count+1)]
    if len(breaks) != count+1 or breaks[0] != 0 or breaks[-1] != 1:
        raise ValueError("逐栋开间模板需覆盖所有长边")
    return [length*t for t in breaks]


def slab(builder,z,key,length,depth,holes):
    endpoints=sorted({0.,length,*(u for l,r,a,b in holes for u in (l,r))})
    geom=Geometry()
    for l,r in zip(endpoints,endpoints[1:]):
        u=(l+r)/2
        intervals=sorted((a,b) for xmin,xmax,a,b in holes if xmin < u < xmax)
        v=0.
        for a,b in intervals:
            if a > v + 1e-5:
                geom.box(l,r,v,a,z-.226,z)
            v=max(v,b)
        if depth - v > 1e-5:
            geom.box(l,r,v,depth,z-.226,z)
    obj,points=builder.add(key,geom,"floor","floor",walk="both",src=[builder.tag+"-LEVEL",builder.tag+"-DESIGN"])
    if key=="L1-slab" or key=="L8-slab":
        builder.add_checks(obj,points,(0,5,6))


class StairCore:
    def __init__(self,x,c):
        self.x=x
        self.turn=3.30
        self.lo=2.06
        self.hi=min(c-.95,6.43)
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

    def floor_guard(self,builder,level,z,key,bay_left,bay_right):
        bars, walls = Geometry(), Geometry()
        low_l,low_r=self.x-self.half_width,self.x+self.half_width
        for x in (low_l-.018,low_r+.018):
            bars.tube((x,self.lo+.015,z+1.063),(x,self.hi-.018,z+1.063),.024)
            for i in range(11):
                y=self.lo+.08+(self.hi-self.lo-.16)*i/10.
                bars.tube((x,y,z+.031),(x,y,z+1.059),.013)
        bars.tube((low_l,self.lo-.01,z+1.06),(low_r,self.lo-.01,z+1.06),.024)
        for i in range(17):
            x=low_l+.075+(low_r-low_l-.15)*i/16.
            bars.tube((x,self.lo-.012,z+.03),(x,self.lo-.012,z+1.056),.013)
        bars.tube((self.x,self.hi+.014,z+.038),(self.x,self.hi+.014,z+1.058),.031)
        builder.create(key+"-opening-guard",bars,"railing","metal",walk="obstacle")

    def span_stairs(self,builder,key,z,height,corridor_y):
        # 2 equal 10- or 11-rise flights with correctly sloped undersides.
        n=math.ceil(height/(.174*2.))
        dz=height/(2*n)
        tread=(self.hi-self.turn)/n
        stair,rails=Geometry(),Geometry()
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
                    rails.tube((xh,p,za+(i+1)*dz+.005),(xh,p,za+(i+.53)*dz+1.014),.012)
        rails.tube((low_l+.059,self.lo+.052,z+height*.50+1.01),
                   (low_r-.059,self.lo+.052,z+height*.50+1.01),.025)
        for i in range(19):
            x=low_l+.065+(low_r-low_l-.13)*i/18.
            rails.tube((x,self.lo+.052,z+height*.50+.011),(x,self.lo+.052,z+height*.50+1.01),.012)
        for x in (low_l+.060,low_r-.060):
            rails.tube((x,self.lo+.053,z+height*.5+1.02),(x,self.turn,z+height*.5+1.02),.024)
        builder.create(key+"-treads",stair,"stair","floor",walk="both")
        builder.create(key+"-handrails",rails,"railing","metal",walk="obstacle")
        path=[(self.lane_left,corridor_y,z),(self.lane_left,self.hi+.29,z)]
        path.extend((self.lane_left,self.hi-(i+.5)*tread,z+(i+1)*dz) for i in range(n))
        path.extend([(self.lane_left,self.turn-.48,z+height*.5),(self.lane_right,self.turn-.48,z+height*.5)])
        path.extend((self.lane_right,self.turn+(i+.5)*tread,z+height*.5+(i+1)*dz) for i in range(n))
        path.extend([(self.lane_right,self.hi+.29,z+height),(self.lane_right,corridor_y,z+height)])
        return path


def service_lift(builder,z,top,shaft,level,tag):
    x0,x1,y0,y1=shaft
    center=(x0+x1)/2.
    inset=Geometry()
    inset.box(x0-.12,x0,y0-.12,y1,z,top)
    inset.box(x1,x1+.12,y0-.12,y1,z,top)
    inset.box(x0,x1,y0-.12,y0,z,top)
    opening=(center-.572,center+.572,z,z+2.22)
    builder.wall_bands(inset,x0,x1,y1,y1+.14,z,top,[opening])
    builder.create(level+"-lift-shaft",inset,"wall","interior",walk="obstacle")
    fixture=Geometry()
    frame_opening(fixture,opening,y1+.126,.044,open_floor=True)
    for x in (center-.511,center+.013):
        fixture.box(x,x+.50,y1+.121,y1+.15,z+.015,z+2.171)
    fixture.chamfer_box(x1+.017,x1+.10,y1+.153,y1+.174,z+1.04,z+1.285,.005)
    fixture.tube((x1+.059,y1+.177,z+1.111),(x1+.059,y1+.194,z+1.111),.014,10)
    fixture.box(center-.165,center+.165,y1+.165,y1+.174,z+2.28,z+2.348)
    room_id=level+"-lift-landing"
    ident=room_id+"-cabinet"
    builder.create(ident,fixture,"equipment","metal",state="documented",src=[tag+"-FIT"],
                   room=room_id,fixture="lift_portal",walk="obstacle")
    return ident


def roof_shell(builder,top,frame,opts):
    length,depth=frame.length,frame.depth
    builder.active_floor=builder.roof
    membrane=Geometry()
    membrane.box(0,length,0,depth,top-.255,top)
    for projection in opts.get("north_projections",[]):
        x=length*projection["x_fraction"]
        w=projection.get("width_m",length*projection.get("width_fraction",0.))
        d=depth+projection["depth_m"]
        membrane.box(x-w/2,x+w/2,depth,d,top-.255,top)
    builder.create("roof-deck",membrane,"roof","roof",state="photo_estimated",
                   src=[builder.tag+"-ROOF",builder.tag+"-DESIGN"],walk="both")
    border=Geometry()
    for a,b in [(0.,.18),(depth-.18,depth)]:
        border.box(0,length,a,b,top,top+.76)
        border.chamfer_box(-.032,length+.032,a-.045,b+.045,top+.76,top+.815,.022)
    for u,v in [(0.,.18),(length-.18,length)]:
        border.box(u,v,.18,depth-.18,top,top+.76)
        border.chamfer_box(u-.045,v+.045,.225,depth-.225,top+.760,top+.815,.021)
    for projection in opts.get("north_projections",[]):
        x=length*projection["x_fraction"]
        w=projection.get("width_m",length*projection.get("width_fraction",0.))
        d=depth+projection["depth_m"]
        border.box(x-w/2,x+w/2,d-.173,d,top,top+.73)
        border.box(x-w/2,x-w/2+.18,depth,d-.173,top,top+.73)
        border.box(x+w/2-.18,x+w/2,depth,d-.173,top,top+.73)
    builder.create("roof-parapet",border,"roof","plaster",walk="obstacle")
    details=Geometry()
    for y in (2.52,4.95,7.32):
        details.box(.29,length-.292,y,y+.016,top,top+.008)
    for x in (length*.18, length*.40,length*.61,length*.79):
        details.box(x,x+.017,.29,depth-.29,top,top+.01)
    builder.create("roof-membrane-seams",details,"roof","base")
    for i,pos in enumerate(opts["roof_heads"]):
        center=length*pos
        x0,x1=center-2.11,center+2.11
        proj=next((p for p in opts.get("north_projections",[]) if abs(pos-p["x_fraction"])<.002),None)
        y0,y1=(depth+.24,depth+proj["depth_m"]-.2) if proj else (depth-3.07,depth-.083)
        top_h=top+(2.39 if i==0 else 2.49)
        houses=Geometry()
        # The south-facing maintenance recess is a real reveal.
        door=(center-.50,center+.50,top,top+2.03)
        builder.wall_bands(houses,x0,x1,y0,y0+.195,top,top_h,[door])
        houses.box(x0,x1,y1-.174,y1,top,top_h)
        houses.box(x0,x0+.19,y0+.195,y1-.174,top,top_h)
        houses.box(x1-.19,x1,y0+.195,y1-.174,top,top_h)
        houses.chamfer_box(x0-.159,x1+.156,y0-.16,y1+.12,top_h,top_h+.132,.028)
        builder.create(f"roof-overrun-{i+1}",houses,"roof","plaster",state="photo_estimated",
                       src=[builder.tag+"-ROOF",builder.tag+"-DESIGN"],walk="obstacle")
        hardware=Geometry()
        frame_opening(hardware,door,y0+.07,.094,open_floor=True)
        hardware.box(center-.442,center+.44,y0+.116,y0+.156,top+.014,top+1.988)
        hardware.tube((center+.304,y0+.091,top+.988),(center+.431,y0+.091,top+.988),.016)
        for t in range(5):
            hardware.box(center+.67,center+1.52,y0-.009,y0+.003,top+1.71+t*.095,top+1.754+t*.095)
        builder.create(f"roof-overrun-hardware-{i+1}",hardware,"equipment","metal")
    pipes=Geometry()
    for pos in (.12,.32,.52,.69,.87):
        x=length*pos
        y=depth*.61
        pipes.chamfer_box(x-.210,x+.21,y-.24,y+.24,top,top+.17,.042)
        pipes.tube((x,y,top+.17),(x,y,top+.51),.102,14)
        pipes.tube((x,y,top+.49),(x,y,top+.545),.157,16,.145)
    builder.create("roof-drain-and-vents",pipes,"equipment","structure")
    for i,spec in enumerate(opts.get("roof_round_fixtures",()),1):
        x=length*spec["x_fraction"]
        y=depth*spec["depth_fraction"]
        rad,h=spec["radius_m"],spec["height_m"]
        profile=Geometry()
        for angle in (math.pi*.25,math.pi*.75,math.pi*1.25,math.pi*1.75):
            u,v=x+.72*rad*math.cos(angle),y+.72*rad*math.sin(angle)
            profile.chamfer_box(u-.156,u+.156,v-.136,v+.136,top,top+.156,.027)
        profile.tube((x,y,top+.150),(x,y,top+.246),rad*.89,32,rad)
        profile.tube((x,y,top+.246),(x,y,top+h-.093),rad,32,rad*.99)
        profile.tube((x,y,top+h-.095),(x,y,top+h),rad*.99,32,rad*.86)
        profile.tube((x,y,top+h),(x,y,top+h+.028),rad*.29,22,rad*.29)
        profile.tube((x-rad,y,top+.32),(x-rad-.29,y,top+.32),.027)
        profile.tube((x-rad-.29,y,top+.32),(x-rad-.29,y,top+.069),.027)
        profile.tube((x-rad-.29,y,top+.069),(x-rad-.37,y-.58,top+.069),.027)
        pipe_x,pipe_y=x-rad-.33,y-.34
        profile.chamfer_box(pipe_x-.079,pipe_x+.079,pipe_y-.071,pipe_y+.071,top,top+.068,.012)
        builder.create(f"roof-round-equipment-{i}",profile,"equipment","structure",state="photo_estimated",
                       src=[builder.tag+"-ROOF",builder.tag+"-DESIGN"],fixture="roof_service_profile",walk="obstacle")
