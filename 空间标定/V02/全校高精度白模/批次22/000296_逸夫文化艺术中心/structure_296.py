import math

from geometry_296 import Parts, WallLine, hole, rail, rect, wall_line
from round_296 import outline as round_outline


GENERAL=["S-EXAM","S-BASE","S-MAP24"]
MAIN=(.02,.02,54.19,40.23)
COURT=(13.98,13.68,48.28,23.50)
UPPER_EAST=rect(54.19,8.45,67.34,27.075)
LOWER_EAST=[(54.19,8.45),(67.42,8.45),(67.44,16.09),(69.70,16.23),(72.96,17.66),(76.00,20.80),
            (77.14,23.48),(77.08,26.74),(75.01,28.82),(72.55,29.80),(68.88,29.04),(66.58,27.10),(54.19,27.10)]
SITE_FOOTPRINT=[(.02,.02),(54.19,.02),*LOWER_EAST[1:-1],(54.19,27.10),(54.19,40.23),(.02,40.23)]


class Dogleg:
    def __init__(self,key,label,zero,axis,run,well_width,flight_width=1.28):
        self.id=key
        self.label=label
        self.origin=zero
        self.axis=axis
        self.cross=(-axis[1],axis[0])
        self.run=run
        self.well_width=well_width
        self.width=flight_width
        self.first=-(flight_width*.5+.12)
        self.second=flight_width*.5+.12
        self.far=run+.88

    def xy(self,a,b):
        return (self.origin[0]+self.axis[0]*a+self.cross[0]*b,self.origin[1]+self.axis[1]*a+self.cross[1]*b)

    def at(self,a,b,z):
        return (*self.xy(a,b),z)

    @property
    def hole(self):
        pts=[self.xy(a,b) for a in (.03,self.far+.016) for b in (-self.well_width*.5,self.well_width*.5)]
        return (min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts))

    def polygon(self,a,b,lo,hi):
        return [self.xy(x,y) for x,y in ((a,lo),(b,lo),(b,hi),(a,hi))]


STAIRS={
    "E-N":Dogleg("E-N","东北折梯",(50.18,34.40),(0,1),3.70,3.08,1.32),
    "E-S":Dogleg("E-S","东南折梯",(50.30,9.02),(0,-1),3.80,3.12,1.35),
    "W-C":Dogleg("W-C","西中折梯",(8.15,18.77),(-1,0),6.02,4.22,1.70),
}


def cut_surface(batch,bounds, cutouts,z,thickness=.26,finish="tile"):
    u0,v0,u1,v1=bounds
    match=[(max(u0,x0),max(v0,y0),min(u1,x1),min(v1,y1)) for x0,y0,x1,y1 in cutouts
          if u0<x1 and u1>x0 and v0<y1 and v1>y0]
    xs=sorted({u0,u1,*[row[k] for row in match for k in (0,2)]})
    ys=sorted({v0,v1,*[row[k] for row in match for k in (1,3)]})
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(ys,ys[1:]):
            u,v=(a+b)/2,(c+d)/2
            if not any(x0<u<x1 and y0<v<y1 for x0,y0,x1,y1 in match):
                batch.box(a,c,z-thickness,b,d,z,finish)


def floor_frames(builder,levels):
    for i,(level,z) in enumerate(levels.items()):
        zone=f"04 {level} 室内"
        floor=Parts()
        if level=="L6":
            cut_surface(floor,(-.31,12.76,12.68,24.78),[STAIRS["W-C"].hole],z,.29)
            builder.mesh("494.L6.PavilionFloor",floor,zone,"floor","photo_estimated",["S-AIR24","S-DONOR14"],walk="support",level=level)
            continue
        holes=[COURT]
        if i>0:
            holes.extend(st.hole for st in STAIRS.values())
        cut_surface(floor,MAIN,holes,z,.28 if i==0 else .244)
        if i<2:
            floor.prism(round_outline(i==0),z-.265,z,"tile")
        else:
            floor.prism(UPPER_EAST,z-.244,z,"tile")
        builder.mesh(f"494.{level}.FloorRingAndEastWing",floor,zone,"floor","inferred",GENERAL,walk="support",level=level)
        if i>0:
            a,b,c,d=COURT
            for side,(first,last) in enumerate(zip(rect(a,b,c,d),rect(a,b,c,d)[1:]+rect(a,b,c,d)[:1])):
                u0,v0=first; u1,v1=last
                edge=Parts()
                edge.beam((u0,v0,z-.14),(u1,v1,z-.14),.26,.232,"lime")
                builder.mesh(f"494.{level}.CourtEdge{side+1}",edge,zone,"floor_edge","photo_estimated",["S-AIR24","S-MAP24"],level=level)
            for ident,pts in (("S",[(a+.03,b-.055),(c-.03,b-.055)]),("N",[(a+.03,d+.055),(c-.03,d+.055)]),
                              ("W",[(a-.055,b+.03),(a-.055,d-.03)]),("E",[(c+.055,b+.03),(c+.055,d-.03)])):
                rail(builder,f"494.{level}.CourtRail.{ident}",zone,pts,z,1.055,["S-EXAM","S-AIR24"],level,"photo_estimated",.19)


def flight(builder,st,floor_lower,floor_upper,z0,z1):
    zone=f"04 {floor_upper} 室内"
    source=["S-EXAM","S-AIR24"] if st.id=="W-C" else ["S-EXAM","S-MAP24"]
    prefix=f"494.Stair.{st.id}.{floor_lower}.{floor_upper}"
    count=max(18,2*round((z1-z0)/.345))
    first_count=count//2
    second_count=count-first_count
    step_height=(z1-z0)/count
    mid=z0+first_count*step_height
    run=st.run
    x0,x1=st.first-st.width*.5,st.first+st.width*.5
    y0,y1=st.second-st.width*.5,st.second+st.width*.5
    treads,edge=Parts(),Parts()
    route=[]
    for i in range(first_count):
        a,b=run*i/first_count,run*(i+1)/first_count
        z=z0+(i+1)*step_height
        treads.prism(st.polygon(a,b,x0,x1),z-.23-step_height,z,"concrete")
        edge.beam(st.at(a+.024,x0,z+.007),st.at(a+.024,x1,z+.007),.035,.012,"lime")
        route.append(st.at((a+b)*.5,st.first,z))
    treads.prism(st.polygon(run,st.far,-st.well_width*.5,st.well_width*.5),mid-.24,mid,"concrete")
    route.extend([st.at(run+.39,st.first,mid),st.at(run+.39,st.second,mid)])
    for i in range(second_count):
        b,a=run*(1-i/second_count),run*(1-(i+1)/second_count)
        z=mid+(i+1)*step_height
        treads.prism(st.polygon(a,b,y0,y1),z-.23-step_height,z,"concrete")
        edge.beam(st.at(b-.024,y0,z+.007),st.at(b-.024,y1,z+.007),.035,.012,"lime")
        route.append(st.at((a+b)*.5,st.second,z))
    obj=builder.mesh(prefix+".TreadsAndTurnLanding",treads,zone,"stair","inferred",source,walk="support",level=floor_upper)
    builder.mesh(prefix+".TreadNosing",edge,zone,"stair_finish","inferred",source,level=floor_upper)
    for k,(lateral,zs,zt) in enumerate(((x0+.025,z0,mid),(x1-.025,z0,mid),(y0+.025,z1,mid),(y1-.025,z1,mid))):
        rail(builder,prefix+f".SlopingGuard{k+1}",zone,[st.xy(.10,lateral),st.xy(run-.035,lateral)],
             [zs+(zt-zs)*.10/run,zt],.99,source,floor_upper,"inferred",.21)
    rail(builder,prefix+".LandingGuard",zone,[st.xy(st.far-.03,-st.well_width*.5+.02),st.xy(st.far-.03,st.well_width*.5-.02)],mid,1.04,source,floor_upper,"inferred",.21)
    builder.geometry_qa["stair_support"].append({"kind":"dogleg","id":obj["component_id"],"riser_count":count,"clear_flight_width_m":st.width-.09,
        "riser_m":step_height,"tread_run_m":run/first_count,"stations":[builder.world(p) for p in route]})
    return route


def apron_point(st,side,z):
    return st.at(-.82,st.first if side=="first" else st.second,z)


def draw_stairs(builder,levels):
    plans={}
    for key,st in STAIRS.items():
        covered=list(levels)
        if key!="W-C":
            covered=covered[:-1]
        for bottom,top in zip(covered,covered[1:]):
            z0,z1=levels[bottom],levels[top]
            points=flight(builder,st,bottom,top,z0,z1)
            plans[(key,bottom,top)]=[apron_point(st,"first",z0),*points,apron_point(st,"second",z1)]
    return plans


def lobby_parts(builder,levels):
    # These small independent returns define actual open vestibules around stair mouths.
    core_lines={"E-N":((46.96,33.10),(46.96,39.84)),"E-S":((46.76,.41),(46.76,10.53)),"W-C":((.25,12.38),(7.82,12.38))}
    for i,(key,z) in enumerate(levels.items()):
        if key=="L6":
            break
        group=f"04 {key} 室内"
        next_z=list(levels.values())[i+1]-.26
        for label,(a,b) in core_lines.items():
            segment=WallLine(a,b,.18)
            wall_line(builder,f"494.{key}.CoreReturn.{label}",group,segment,z,next_z,(),
                      sources=["S-EXAM","S-AIR24","S-BASE"],state="inferred",finish="concrete",level=key)
