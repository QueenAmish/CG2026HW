"""由 386 栋的各翼、窗口和屋段构成外壳及实体楼梯。"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient

from mesh_geometry import axis, cuboid, merge, oriented, panel, ring_points, strip, tube, union


COURT_POINTS=[(29.86,14.37),(30.00,32.04),(17.76,32.14),(17.70,26.04),(4.81,26.14),(4.70,14.58)]
COURT=Polygon(ring_points(COURT_POINTS,.8,5))
OUTER=[(-2.66,0),(39.70,0),(39.70,44.57),(14.94,44.57),(14.94,38.20),
       (.04,38.20),(.04,16.84),(-7.18,16.84),(-7.18,3.20),(-2.66,3.20)]
MASTER=Polygon(OUTER).difference(COURT)
NORTH=MASTER.intersection(union([box(.04,26.02,17.70,38.20),box(17.70,32.02,30.,44.57),
                                 box(14.94,38.18,30.,44.57)]))
SIXTH=MASTER.intersection(union([box(-2.66,0,39.70,14.55),box(-7.18,3.20,4.72,16.84),
                                 box(29.92,14.53,39.70,44.57)]))
WEST_VOID=box(-2.26,4.78,3.47,10.53)
EAST_VOID=box(36.03,36.58,43.,43.06)
LAKE_ROOM=box(40.02,-3.,48.22,8.68)
ARC_BODY_INSET=1.20


def opening(a,b,z0,z1,kind="window",tag=None):
    return a,b,z0,z1,kind,tag


def wall(m,id,start,end,z0,z1,width,opens=(),mat="brick",trim=False):
    """沿轴线生成有厚度的门窗洞口、框扇、窗台和立体收口。"""
    _,_,length=axis(start,end)
    section=box(0,z0,length,z1)
    kept=[]
    for a,b,low,high,kind,tag in opens:
        hole=box(a,low,b,high).intersection(section)
        if hole.is_empty:
            continue
        section=section.difference(hole)
        kept.append((a,b,low,high,kind,tag))
    d=-width*.42
    m.add(id,panel(section,start,end,d,width*.58),"wall",mat,"obstacle")
    for i,(a,b,lo,hi,kind,tag) in enumerate(kept,1):
        if kind=="void":
            if trim:
                for sub,x,y,low,high in (("lhs",a-.071,a,lo,hi),("rhs",b,b+.071,lo,hi),
                                         ("lintel",a,b,hi,hi+.071)):
                    m.add(f"{id}.door_reveal.{i}.{sub}",panel(box(x,low,y,high),start,end,d-.042,d+.32),
                          "detail","trim")
            continue
        depth=-width*.25
        t=.044 if kind in ("glazing","tower") else .065
        inner=box(a+t,lo+t,b-t,hi-t)
        edge=box(a-.012,lo-.012,b+.012,hi+.012)
        frame=edge.difference(inner)
        pieces=[("frame",panel(frame,start,end,depth-.042,depth+.065))]
        div=max(1,round((b-a)/(1.03 if kind in ("tower","glazing") else 1.32)))
        for x in np.linspace(a+t,b-t,div+1)[1:-1]:
            pieces.append(("frame",panel(box(x-.021,lo+t,x+.021,hi-t),start,end,depth-.04,depth+.055)))
        if hi-lo>1.28:
            h=lo+(hi-lo)*(.40 if kind=="tower" else .52)
            pieces.append(("frame",panel(box(a+t,h-.024,b-t,h+.024),start,end,depth-.043,depth+.056)))
        if hi-lo>2.81:
            h=lo+(hi-lo)*.69
            pieces.append(("frame",panel(box(a+t,h-.021,b-t,h+.021),start,end,depth-.04,depth+.050)))
        m.many(f"{id}.frame.{i:02}",pieces,"window","obstacle")
        m.add(f"{id}.pane.{i:02}",panel(inner,start,end,depth+.017,depth+.029),"window","glass","obstacle",
              {"opening_id":tag or f"{id}-{i}"})
        if trim:
            m.add(f"{id}.reveal.{i:02}",panel(edge.buffer(.091,join_style="mitre").difference(edge),
                                               start,end,d-.047,d+.021),"detail","trim")
        if kind=="window":
            m.add(f"{id}.sill.{i:02}",panel(box(a-.13,lo-.12,b+.13,lo-.022),start,end,d-.23,d+.52),
                  "detail","stone")


def band(m,id,start,end,z0,z1,width=.19,mat="trim",offset=.16):
    _,_,length=axis(start,end)
    m.add(id,oriented(cuboid((0,-offset-width,length,-offset),z0,z1),start,end),"detail",mat)


def piers(m,id,start,end,stations,z0,z1,width=.23,depth=.28):
    for i,s in enumerate(stations):
        m.add(f"{id}.{i:02}",oriented(cuboid((s-width/2,-depth,s+width/2,-.09),z0,z1),
              start,end),"detail","trim")


def condensers(m,id,start,end,stations,z,depth_shift=0.):
    def placed(bounds,z0,z1):
        x0,y0,x1,y1=bounds
        return oriented(cuboid((x0,y0-depth_shift,x1,y1-depth_shift),z0,z1),start,end)
    for i,s in enumerate(stations):
        parts=[("trim",placed((s,-.66,s+.72,-.245),z,z+.47)),
               ("frame",placed((s+.08,-.685,s+.62,-.659),z+.08,z+.39))]
        for j in range(8):
            gx=s+.11+j*.067
            parts.append(("trim",placed((gx,-.699,gx+.015,-.681),z+.094,z+.39)))
        for x in (s+.06,s+.61):
            parts.append(("steel",placed((x,-.68,x+.067,-.12),z-.10,z-.053)))
        m.many(f"{id}.{i:02}",parts,"equipment")


SOUTH_RIBBON_STATIONS=(.49,4.32,8.24,12.18,16.14,20.09,24.04,28.00,31.82)


def south_ribbon(m,lid,z,top):
    """The white edge in the south photographs runs in front of the steel frames."""
    a,b=(4.81,0),(36.52,0)
    band(m,f"S.{lid}.ribbon.beam_soffit",a,b,z+.23,z+.51,width=.51,mat="stone",offset=.15)
    band(m,f"S.{lid}.ribbon.lintel",a,b,z+2.649,z+2.89,width=.36,mat="trim",offset=.13)
    band(m,f"S.{lid}.ribbon.ledge_face",a,b,z+.49,z+.704,width=.64,mat="trim",offset=.127)
    band(m,f"S.{lid}.ribbon.drip_edge",a,b,z+.46,z+.495,width=.056,mat="trim",offset=.747)
    band(m,f"S.{lid}.ribbon.recessed_spandrel",a,b,z+.705,z+.836,width=.063,mat="brick_dark",offset=.132)
    piers(m,f"S.{lid}.ribbon.front_pier",(4.56,0),(39.70,0),SOUTH_RIBBON_STATIONS,
          z+.319,33.013 if lid=="L6" else top+.251,width=.264,depth=.555)
    for k,(low,high) in enumerate(((.70,.807),(1.43,1.53),(2.19,2.29)),1):
        band(m,f"S.{lid}.ribbon.east_end_fins.{k}",(36.53,0),(39.70,0),z+low,z+high,
             width=.18,offset=.14)


def hall_outline(data):
    base=Polygon(data["auditorium"]["void_uv"])
    body=circle_arc()(ARC_BODY_INSET)
    inner=Polygon([(39.70,-5.62),*body,(39.70,9.12)]).buffer(-.31)
    use=inner.union(box(34.9,-.03,40.33,10.79))
    return orient(base.intersection(use),sign=1.)


def floors(m):
    d=m.data
    hall=hall_outline(d)
    for i,row in enumerate(d["levels"]):
        z=row["z"]; lid=row["id"]
        m.edit(["E-GIS","E-HIST","E-COURT"],level=lid)
        shape=(MASTER if i<5 else SIXTH).difference(EAST_VOID)
        if i:
            shape=shape.difference(WEST_VOID)
        if i==0:
            link=Polygon([(37.3,9.05),(39.55,8.48),(41.13,8.48),(41.13,9.82),(39.5,11.05),(37.3,11.05)])
            shape=shape.difference(box(-7.20,3.20,-2.58,16.83)).union(LAKE_ROOM).union(link)
        elif i==1:
            shape=shape.difference(hall)
        elif i==2:
            shape=shape.difference(hall.buffer(.12))
        m.vol(f"slab.{lid}.main",shape,z-.29,z,"floor","floor","both")
        m.vol(f"stair.east.bridge.{lid}",box(32.95,34.6,36.13,36.58).difference(shape),
              z-.26,z,"stair","stone","both")
        if i:
            m.edit("E-COURT","photo_estimated",lid)
            edge=COURT.buffer(.17).difference(COURT.buffer(-.023)).intersection(shape.buffer(.08))
            m.vol(f"court.{lid}.parapet",edge,z,z+.98,"handrail","trim","obstacle")
            cap=COURT.buffer(.20).difference(COURT.buffer(-.06)).intersection(shape.buffer(.11))
            m.vol(f"court.{lid}.parapet_cap",cap,z+.98,z+1.052,"detail","stone")
        if i<5:
            m.edit("E-COURT","photo_estimated",lid)
            for j,(x,y) in enumerate([(6.25,10.43),(14.35,10.43),(24.59,10.43),(32.72,13.83),
                                      (33.20,22.23),(33.20,31.10),(18.32,35.25),(3.35,29.13)]):
                if shape.covers(Point(x,y)):
                    m.box(f"court.{lid}.pier.{j+1:02}",(x-.10,y-.10,x+.10,y+.10),
                          z,d["levels"][i+1]["z"]-.28,"column","brick","obstacle")


def facades(m):
    levels=m.data["levels"]
    for i,row in enumerate(levels):
        z=row["z"]; lid=row["id"]; top=levels[i+1]["z"] if i<5 else 32.28
        m.edit(["E-GAL-S","E-OPENING-2002"],"photo_estimated",lid)
        south=((4.56,0),(39.70,0))
        if i==0:
            ranges=[(1.,1.7),(4.2,2.25),(8.10,2.45),(13.11,2.83),(17.35,2.85),
                    (21.10,2.66),(25.22,2.18),(31.45,2.80)]
            wins=[opening(a,a+w,z+.64,z+2.74) for a,w in ranges]
            wins.append(opening(27.56,29.90,z,z+2.49,"void","covered_ground_access"))
        elif i==1:
            wins=[opening(.72,3.63,z+.79,z+2.97),opening(4.60,8.25,z+.79,z+2.97),
                 opening(8.94,12.31,z+.29,z+3.35,"glazing"),
                 opening(12.35,17.70,z,z+3.37,"void","south_l2_main_entry"),
                 opening(17.72,22.82,z+.26,z+3.35,"glazing"),opening(22.88,25.65,z+.26,z+3.35,"glazing"),
                 opening(26.12,28.73,z+.26,z+3.35,"glazing")]
        else:
            wins=[opening(a+.133,b-.135,z+.838,z+2.652,"glazing")
                  for a,b in zip(SOUTH_RIBBON_STATIONS,SOUTH_RIBBON_STATIONS[1:])]
        wall(m,f"S.{lid}.body",*south,z-.025 if i==0 else z,top,.36,wins,trim=i<2)
        if i==0:
            band(m,f"S.{lid}.horizontal_course",*south,z+.28,z+.46,.13)
        if i>=2:
            south_ribbon(m,lid,z,top)
        if i in (0,2,3,4,5):
            condensers(m,f"S.{lid}.ac_bracket",*south,
                       (3.10,9.32,14.51,22.66,27.09) if i%2 else (3.51,8.90,13.43,20.89,24.25,30.06),
                       z+(.36 if i==0 else .713),depth_shift=.275 if i>=2 else 0.)
        m.edit(["E-GAL-W","E-GAL-SW","E-DRONE"],"photo_estimated",lid)
        frame_stage=((-2.66,0),(4.56,0))
        wall(m,f"tower.{lid}.south_glazing",*frame_stage,z,top,.24,
             [opening(1.22,3.18,z+.20,top-.22,"tower"),
              opening(5.31,6.45,z+.71,z+2.55,"window")],"brick_dark")
        wall(m,f"tower.{lid}.west_return",(-2.66,3.21),(-2.66,0),z,top,.22,
             [opening(.32,2.70,z+.23,top-.24,"tower")],"brick_dark")
        band(m,f"tower.{lid}.beam",*frame_stage,z+.08,z+.27,.11)
        if i:
            for name,start,end in (("south",(-7.18,3.20),(-2.66,3.20)),
                                   ("west",(-7.18,16.84),(-7.18,3.20)),
                                   ("north",(.04,16.84),(-7.18,16.84))):
                ll=math.dist(start,end)
                bays=[opening(x,x+1.45,z+.81,z+2.51) for x in
                      np.linspace(.49,ll-2.,4 if ll>10 else 2)]
                wall(m,f"W.{lid}.{name}",start,end,z,31.85 if i==5 else top,.32,bays,trim=True)
                band(m,f"W.{lid}.{name}.course",start,end,z+.18,z+.32,.12)
        else:
            for j,(x,y) in enumerate([(-6.94,3.4),(-6.94,8.),(-6.94,12.3),(-6.94,16.61),(-3.,16.58)]):
                m.box(f"W.L1.gray_pier.{j+1}",(x-.24,y-.22,x+.24,y+.22),z-.46,levels[1]["z"]-.28,
                       "column","brick_dark","obstacle")
            band(m,"W.L1.gray_west_girder",(-7.16,16.84),(-7.16,3.20),13.20,13.70,.23,"stone",-.18)
            band(m,"W.L1.gray_north_girder",(-7.16,16.84),(-2.75,16.84),13.20,13.70,.23,"stone",-.18)
        m.edit(["E-DRONE","E-ORTHO","E-COURT"],"inferred",lid)
        if i<5:
            ncap=28.82 if i==4 else top
            nspans=[("outer_w",(14.94,38.2),(.04,38.2),(.8,4.42,8.07,11.72)),
                    ("step",(14.94,44.57),(14.94,38.2),(.65,3.6)),
                    ("outer_n",(30.,44.57),(14.94,44.57),(.83,4.61,8.42,12.07)),
                    ("return",(.04,38.2),(.04,16.84),(1.14,5.08,9.20,13.36,17.92))]
            for name,start,end,xs in nspans:
                ll=math.dist(start,end)
                o=[opening(x,min(x+(1.65 if name=="step" else 2.37),ll-.46),z+.78,z+2.43) for x in xs]
                if name=="return" and i==0:
                    o[2]=opening(9.20,11.06,z,z+2.38,"void","west_court_secondary")
                wall(m,f"N.{lid}.{name}",start,end,z if i else z-.04,ncap,.35,o,trim=True)
                band(m,f"N.{lid}.{name}.ledge",start,end,z+.13,z+.31,.17)
                if name=="outer_n" and i>=2:
                    piers(m,f"N.{lid}.rise",start,end,(.41,8.04,14.58),z+.27,ncap)
        m.edit(["E-LAKE","E-ORTHO","E-DRONE"],"photo_estimated",lid)
        en=((39.70,44.57),(30,44.57))
        ew=((39.70,9.1),(39.70,33.46))
        et=32.25 if i==5 else top
        wall(m,f"E.{lid}.north_end",*en,z,et,.34,
             [opening(.75,2.72,z+.83,z+2.60,"tower"),opening(4.35,7.82,z+.78,z+2.57)],trim=True)
        wall(m,f"E.{lid}.lake_bays",*ew,z,et,.33,
             [opening(s,s+2.74,z+(.69 if i else .49),z+2.56) for s in (1.1,5.15,9.78,14.55,19.02)],trim=True)
        band(m,f"E.{lid}.lake_ledge",*ew,z+.16,z+.31,.17)
        if i>=2:
            condensers(m,f"E.{lid}.ac",*ew,(4.4,12.78,18.),z+.31)
        if i not in (1,2):
            windows=[opening(1.21,3.72,z+.77,z+2.58),opening(5.14,7.85,z+.77,z+2.57)] if i else [
                opening(2.90,5.40,z,z+2.50,"void","lake_room_low_connection")]
            wall(m,f"E.{lid}.head_above_annex",(39.70,0),(39.70,9.10),z if i!=3 else 22.0,et,.35,
                 windows,trim=i!=0)
        for k,x,y in ((0,35.86,36.03),(1,39.62,33.65),(2,39.60,43.28)):
            m.box(f"E.{lid}.stair_pier.{k}",(x-.185,y-.27,x+.185,y+.27),z,et,"column","trim","obstacle")


def portal(m):
    m.edit(["E-GAL-S","E-GAL-SW","E-OPENING-2002"],"photo_estimated","portal")
    edge=(5.65,-2.82),(36.74,-2.82)
    wins=[opening(2.04,3.29,14.15,20.12,"void"),
          opening(7.88,19.68,13.98,20.18,"void","double_height_portal"),
          opening(22.15,24.16,14.16,20.16,"void"),
          opening(26.06,28.72,14.16,20.10,"void")]
    wall(m,"entry.brick_portal",*edge,13.83,21.18,.49,wins)
    band(m,"entry.portal_parapet",*edge,21.18,21.62,.66,"trim",-.17)
    band(m,"entry.portal_header_edge",*edge,20.86,21.01,.025,"stone",.209)
    for x in (13.61,25.27):
        m.box(f"entry.glass_hood.girder.{x}",(x-.17,-3.02,x+.17,.06),17.93,18.22,"beam","trim")
    m.box("entry.glass_hood.beam",(13.45,-2.41,25.35,-2.20),17.93,18.23,"beam","trim")
    for i in range(8):
        x=13.45+i*1.66
        m.box(f"entry.glass_hood.rib.{i}",(x,-2.21,x+.065,-.21),18.12,18.22,"detail","frame")
    m.box("entry.glass_hood.glazing",(13.54,-2.21,25.30,-.48),18.199,18.238,"window","glass")
    for side,x in (("left",16.88),("right",22.06)):
        m.many(f"entry.main_door.{side}",[
            ("frame",cuboid((x,-.28,x+.081,.61),13.98,16.69)),
            ("glass",cuboid((x+.028,-.245,x+.057,.574),14.12,16.56)),
            ("steel",cuboid((x-.015,.47,x+.024,.58),14.97,15.22))
        ],"door","obstacle",{"entry":"south_clay_gate","stays_open":True})
    m.box("entry.bottom_track",(16.88,-.16,22.31,.14),13.932,13.98,"threshold","stone","support")
    m.box("entry.main_frame_top",(16.89,-.16,22.29,.19),16.70,16.83,"door","frame","obstacle")
    m.labels.extend([
        {"id":"sign.entry_name","chars":"堂思善","pos":[20.05,-3.083,20.70],"direction":"S","size":.58,"material":"frame","source":"E-GAL-S"},
        {"id":"sign.mba_vertical","chars":"管\n理\n学\n院\nM B A\n大\n楼","pos":[11.00,-3.085,17.96],"direction":"S","size":.58,"material":"frame","source":"E-GAL-S"}])
    m.add("entry.ring.relief",tube((11,-3.105,20.29),(11,-3.18,20.29),.26,28),"sign","trim")
    m.box("entry.landing",(5.65,-7.05,36.75,0),13.59,13.98,"floor","stone","both")
    for i,x in enumerate((6.07,13.25,25.75,36.33),1):
        m.box(f"entry.plaza_pier.{i}",(x-.24,-6.96,x+.24,-6.43),10.01,13.59,"column","brick")
        m.box(f"entry.plaza_pier.{i}.base",(x-.35,-7.1,x+.35,-6.29),9.91,10.37,"foundation","stone")
    for name,x in (("left",30.51),("right",37.32)):
        m.box(f"entry.covered_first_floor.portal_{name}",(x-.24,-4.41,x+.24,-.9),10.30,13.59,"wall","brick","obstacle")
    m.box("entry.covered_first_floor",(30.27,-4.6,37.57,.0),10.09,10.30,"floor","paving","both")
    m.box("entry.covered_first_floor.header",(30.27,-4.4,37.57,-3.96),12.85,13.59,"beam","brick","obstacle")



def arc_steps(m):
    a=m.data["arrival"]
    z0,zt,n=a["lower_stair_z"],a["upper_stair_z"],a["outer_stair_treads"]
    y0,y1=a["launch_uv"][1],a["stair_top_uv"][1]
    run=(y1-y0)/n
    mid=a["south_entry_uv"][0]
    points=[]
    m.edit(["E-GAL-S","E-GAL-SW","E-OPENING-2002","E-GROUND"],"photo_estimated","site")
    for step in range(n):
        z=z0+(step+1)*(zt-z0)/n
        p=y0+step*run
        q=y1 if step==n-1 else p+run
        xs=np.linspace(5.66+(step/n)*.88,30.97-(step/n)*.84,38)
        def curve(x):
            t=(x-mid)/11.64
            return 1.42*t*t+.19*t
        front=[(x,min(y1-.081,p+curve(x)) if step==n-1 else p+curve(x)) for x in xs]
        back=[(x,q+(0 if step==n-1 else curve(x))) for x in reversed(xs)]
        if step==n-1:
            # Continue the last tread to the straight slab without an overlapping surface.
            back=[(x,y1) for x in reversed(xs)]
        m.vol(f"entry.arc_stair.tread.{step+1:02}",Polygon(front+back),9.64,z,"stair","stone","both",
              {"tread_number":step+1})
        points.append([mid,(p+q)*.5+.004,z])
    cheek=Polygon([(y0+.65,9.75),(y1-.02,9.75),(y1+.01,14.67),(y1-1.43,14.41),(y0+.65,10.44)])
    for x in (5.64,30.97):
        m.add(f"entry.arc_stair.cheek.{x}",panel(cheek,(x,0),(x,1),-.21,.21),"wall","trim","obstacle")
    for j in range(17):
        y=-5.7+j*.311
        h=10.30+(j+1)*(13.98-10.30)/17
        m.box(f"entry.west_side_step.{j+1:02}",(3.75,y,5.43,y+.311),9.94,h,"stair","stone","both")
    m.box("entry.west_side_step.landing",(3.73,-.413,5.65,0),13.70,13.98,"stair","stone","both")
    return points


def handrail(m,id,start,end,z_start,z_end,r=.034,max_spacing=1.19):
    count=max(2,math.ceil(math.dist(start,end)/max_spacing)+1)
    a=(start[0],start[1],z_start)
    b=(end[0],end[1],z_end)
    parts=[("steel",tube(a,b,r,10))]
    for t in np.linspace(0,1,count):
        x,y=(p+float(t)*(q-p) for p,q in zip(start,end))
        z=z_start+t*(z_end-z_start)
        parts.append(("steel",tube((x,y,z-.94),(x,y,z-.02),r*.66,9)))
    return m.many(id,parts,"handrail","obstacle")


def switchback(m,kind,lid,z0,z1):
    western=kind=="west"
    middle=6.53 if western else 39.50
    start=10.53 if western else 36.60
    centers=(-.84,1.93) if western else (40.82,38.01)
    width=1.83 if western else 1.62
    count=round((z1-z0)/.161)
    n0=count//2
    rise=(z1-z0)/count
    direction=1 if western else -1
    prefix=f"stairs.{kind}.{lid}"
    m.edit(["E-GAL-SW","E-COURT"] if western else ["E-LAKE","E-DRONE"],"inferred",lid)
    stops=[]
    for run,n,xc,ya,yb in ((1,n0,centers[0],start,middle),(2,count-n0,centers[1],middle,start)):
        seq=[]
        for j in range(n):
            a=ya+(yb-ya)*j/n
            b=ya+(yb-ya)*(j+1)/n
            z=z0+(j+1+(0 if run==1 else n0))*rise
            m.box(f"{prefix}.run{run}.step{j+1:02}",(xc-width/2,min(a,b),xc+width/2,max(a,b)),
                  z-.24,z,"stair","stone","both",{"riser":rise})
            seq.append([xc,(a+b)*.5,z])
        for wing,x in (("out",xc-width*.51),("in",xc+width*.51)):
            handrail(m,f"{prefix}.run{run}.{wing}_rail",(x,ya),(x,yb),seq[0][2]+.97,seq[-1][2]+.97)
        for j,x in enumerate((xc-width*.31,xc+width*.31),1):
            a=seq[0][2]; b=seq[-1][2]
            web=Polygon([(ya,a-.36),(yb,b-.36),(yb,b-.164),(ya,a-.169)])
            m.add(f"{prefix}.run{run}.bearing_stringer.{j}",panel(web,(x,0),(x,1),-.095,.095),
                  "stair","stone","obstacle")
        stops.append(seq)
    middle_far=middle-direction*1.72
    y_mid=middle-direction*1.17
    xlo,xhi=min(centers)-width*.58,max(centers)+width*.58
    zmid=z0+n0*rise
    m.box(f"{prefix}.mid_platform",(xlo,min(middle_far,middle),xhi,max(middle_far,middle)),zmid-.285,zmid,
          "stair","stone","both")
    m.beam(f"{prefix}.platform.bearing_beam",(xlo,middle-direction*.26),(xhi,middle-direction*.26),
           .31,zmid-.42,zmid-.278,"beam","stone","obstacle")
    handrail(m,f"{prefix}.mid_guard",(xlo,middle_far),(xhi,middle_far),zmid+1.0,zmid+1.0)
    yland=11.42 if western else 35.94
    return [[centers[0],yland,z0],*stops[0],[centers[0],y_mid,zmid],
            [centers[1],y_mid,zmid],*stops[1],[centers[1],yland,z1]]


def stairs(m):
    levels=m.data["levels"]
    west={}
    east={}
    for low,high in zip(levels,levels[1:]):
        key=(low["id"],high["id"])
        west[key]=switchback(m,"west",low["id"],low["z"],high["z"])
        east[key]=switchback(m,"east",low["id"],low["z"],high["z"])
    for level in levels:
        lid,z=level["id"],level["z"]
        m.edit(["E-LAKE","E-DRONE"],"inferred",lid)
        ext=box(36,34.8,42.02,36.60).difference(MASTER.difference(EAST_VOID))
        m.vol(f"stairs.east.arrival.{lid}",ext,z-.26,z,"stair","stone","both")
    m.edit(["E-LAKE","E-DRONE"],"photo_estimated","shell")
    for k,(low,high) in enumerate(zip(levels,levels[1:])):
        z,nxt=low["z"],high["z"]
        zm=z+(nxt-z)*.48
        for j,(va,vb,za,zb) in enumerate(((35.0,39.56,z,zm),(39.56,41.66,zm,zm))):
            profile=Polygon([(va,za-.23),(vb,zb-.23),(vb,zb+.52),(va,za+.52)])
            m.add(f"stairs.east.saw_fascia.{k}.{j}",panel(profile,(41.78,0),(41.78,1),-.11,.11),
                  "stair","trim","obstacle")
        for x,y in ((38.15,43.06),(41.74,41.14)):
            m.box(f"stairs.east.bearing.{k}.{x}",(x-.18,y-.18,x+.18,y+.18),z-.33,nxt-.22,
                  "column","trim","obstacle")
    m.box("stairs.east.bearing.base_1",(41.47,40.88,42.02,41.39),8.16,10.30,"foundation","stone")
    m.box("stairs.east.bearing.base_2",(37.89,42.80,38.43,43.33),8.19,10.30,"foundation","stone")
    return west,east


def roof(m):
    m.edit(["E-GAL-S","E-DRONE","E-ORTHO"],"photo_estimated","roof")
    tower=box(-2.66,.0,4.49,9.75)
    south=MASTER.intersection(box(-2.66,0,39.70,14.37)).difference(tower).difference(box(-7.2,3.20,-2.66,16.84))
    east=MASTER.intersection(box(30.,14.37,39.70,44.57)).difference(EAST_VOID)
    w=MASTER.difference(union([south,east,NORTH,tower,EAST_VOID]))
    for name,shape,z in (("south",south,32.28),("east",east,32.25),("north_step",NORTH,28.82),("west_link",w,31.85)):
        m.vol(f"roof.{name}.slab",shape,z-.34,z,"roof","roof","obstacle")
        rim=shape.boundary.buffer(.083,join_style="mitre").intersection(shape.buffer(.039))
        cap=z+(.76 if name=="north_step" else .61)
        m.vol(f"roof.{name}.parapet",rim,z,cap,"roof","brick","obstacle")
        m.vol(f"roof.{name}.capping",rim.buffer(.052,join_style="mitre"),cap,cap+.09,"roof","trim")
    m.box("roof.south.overhang",(4.56,-.96,39.92,.72),33.00,33.24,"roof","trim","obstacle")
    for i,x in enumerate(np.linspace(5.38,38.83,10),1):
        g=Polygon([(-.87,33.),(.10,33.),(.10,32.26),(-.13,32.26)])
        m.add(f"roof.south.bracket.{i:02}",panel(g,(x,0),(x,1),-.095,.095),"detail","trim")
    for key,rail,shift,positions in (
            ("south",((5.54,2.0),(38.45,2.0)),(0,6.45),[(x,2.) for x in np.linspace(6,37.5,9)]),
            ("east",((33.86,14.95),(33.86,34.23)),(4.41,0),[(33.86,y) for y in np.linspace(15.53,33.1,7)])):
        shifted=[(x+shift[0],y+shift[1]) for x,y in rail]
        m.beam(f"roof.{key}.trellis.beam0",*rail,.20,32.70,32.89,"roof","trim")
        m.beam(f"roof.{key}.trellis.beam1",*shifted,.18,32.72,32.88,"roof","trim")
        for i,(x,y) in enumerate(positions):
            end=(x+shift[0],y+shift[1])
            m.beam(f"roof.{key}.trellis.cross.{i}",(x,y),end,.22,32.70,32.90,"roof","trim")
            for j,(u,v) in enumerate(((x,y),end)):
                m.box(f"roof.{key}.trellis.post.{i}.{j}",(u-.107,v-.107,u+.107,v+.107),32.24,32.70,
                      "column","trim")
    m.box("roof.east.stair_head",(35.60,36.54,42.72,43.22),32.10,32.31,"roof","trim")
    m.box("roof.east.stair_head.return",(39.76,41.50,42.21,43.04),32.31,34.15,"wall","brick","obstacle")
    for i,(x,y,z) in enumerate(((7.34,35.36,28.82),(23.95,40.82,28.82),(35.01,27.45,32.25),(29.19,4.31,32.28))):
        m.many(f"roof.vent.{i}",[
            ("stone",cuboid((x-.51,y-.45,x+.51,y+.45),z,z+.24)),
            ("steel",tube((x,y,z+.24),(x,y,z+.74),.32,16)),
            ("trim",tube((x,y,z+.73),(x,y,z+.86),.42,16,.36))
        ],"equipment")
    m.edit(["E-GAL-W","E-OPENING-2002","E-DRONE"],"photo_estimated","roof")
    m.vol("roof.wave.brick_base",tower,32.17,33.57,"roof","brick","obstacle")
    m.vol("roof.wave.base_edge",tower.buffer(.12,join_style="mitre"),33.55,33.76,"roof","stone")
    ys=np.linspace(-.44,10.19,29)
    def wave(y):
        t=(y+.44)/10.63
        return 35.02+1.11*(3*t*t-2*t*t*t)-.18*math.sin(2*math.pi*t)
    vertices=[]
    for y in ys:
        for z in (wave(y)-.153,wave(y)):
            for x in (-2.98,4.83):
                vertices.append((x,y,z))
    faces=[]
    for i in range(len(ys)-1):
        j=4*i;k=j+4
        faces.extend([(j+2,j+3,k+3,k+2),(j+1,j,k,k+1),(j,k,k+2,j+2),(j+3,k+3,k+1,j+1)])
    faces.extend([(0,2,3,1),(len(vertices)-4,len(vertices)-3,len(vertices)-1,len(vertices)-2)])
    m.add("roof.wave.curved_metal_top",(vertices,faces),"roof","trim","obstacle")
    for x in (-2.70,4.48):
        for i,y in enumerate(np.linspace(.08,9.64,13),1):
            m.box(f"roof.wave.mullion.{x}.{i}",(x-.041,y-.039,x+.041,y+.039),33.74,wave(y)-.129,
                  "window","frame","obstacle")
        for i,(a,b) in enumerate(zip(ys[1:-2],ys[2:-1])):
            profile=Polygon([(a,33.82),(b,33.82),(b,wave(b)-.17),(a,wave(a)-.17)])
            m.add(f"roof.wave.glass.{x}.{i}",panel(profile,(x,0),(x,1),-.014,.014),"window","glass")
    for ident,y in (("s",.08),("n",9.64)):
        wall(m,f"roof.wave.end.{ident}",(-2.68,y),(4.48,y),33.74,wave(y)-.152,.14,
             [opening(.20,6.94,33.83,wave(y)-.206,"tower")],"frame")


def circle_arc():
    rim=np.array([(55.116,-14.566),(59.415,-6.592),(61.132,2.291),(60.287,10.553),(57.200,18.255)])
    a=np.c_[rim[:,0]*2,rim[:,1]*2,np.ones(len(rim))]
    cx,cy,rterm=np.linalg.lstsq(a,np.sum(rim**2,axis=1),rcond=None)[0]
    r=math.sqrt(rterm+cx**2+cy**2)
    angles=np.linspace(*np.arctan2(rim[[0,-1],1]-cy,rim[[0,-1],0]-cx),33)
    def trace(inset):
        return [(cx+(r-inset)*math.cos(w),cy+(r-inset)*math.sin(w)) for w in angles]
    return trace


def annex(m):
    arc=circle_arc()
    curb=arc(0.)
    body=arc(ARC_BODY_INSET)
    glassrim=arc(2.85)
    sroot,nroot=(39.70,-5.62),(39.70,9.12)
    plan=Polygon([sroot,*curb,nroot])
    inner=Polygon([sroot,*body,nroot])
    upper=Polygon([(40.30,-4.90),*glassrim,(40.31,8.93)])
    m.edit(["E-LAKE","E-ORTHO","E-GROUND"],"photo_estimated","L1")
    m.vol("lake.arc.supporting_deck",plan,13.57,13.78,"floor","stone","both")
    m.vol("lake.arc.apron_coping",plan.difference(inner),13.98,14.16,"balcony","trim","obstacle")
    m.vol("lake.arc.apron_floor",plan.difference(inner.buffer(-.32)),10.13,10.30,"floor","stone","both")
    handrail(m,"lake.arc.lower_deck.link_guard.s",(48.22,2.11),(52.36,2.11),11.25,11.25)
    handrail(m,"lake.arc.lower_deck.link_guard.n",(48.22,3.79),(52.36,3.79),11.25,11.25)
    for idx,i in enumerate((2,7,12,16,20,25,30),1):
        x,y=arc(1.55)[i]
        foot=8.40 if i>=12 else 8.72
        m.add(f"lake.arc.round_column.{idx:02}",tube((x,y,foot),(x,y,13.63),.244,20),
              "column","stone","obstacle")
        m.add(f"lake.arc.round_column_cap.{idx:02}",tube((x,y,13.39),(x,y,13.62),.387,18),
              "detail","trim")
        m.add(f"lake.arc.underwater_footing.{idx:02}",tube((x,y,foot-.30),(x,y,foot+.12),.39,18),
              "foundation","stone","obstacle",{"water_support":True,"lower_support_z":foot-.30})
    p=arc(5.06)[16]
    for idx,i in enumerate((7,25),1):
        x,y=arc(1.85)[i]
        m.add(f"lake.arc.diagonal_brace.{idx}",tube((*p,10.31),(x,y,13.62),.182,10),
              "column","trim","obstacle")
    circle=Point(55.33,2.94)
    lower=circle.buffer(3.10,resolution=18).intersection(plan)
    lake_room_plinth=box(40.02,-3.,48.22,8.68).difference(box(40.31,-2.77,47.96,8.43))
    m.vol("lake.arc.lower_room_plinth",lake_room_plinth,9.16,10.014,"foundation","stone","obstacle",
          {"floor_connection":"slab.L1.main","lake_side_base":True})
    for j,x in enumerate((49.52,51.80),1):
        m.add(f"lake.arc.lower_deck.pier.{j}",tube((x,2.95,8.82),(x,2.95,10.106),.143,18),
              "foundation","stone","obstacle",{"deck_support":True})
    m.vol("lake.arc.lower_deck_link",box(48.22,2.09,52.43,3.81).difference(lower),
          10.097,10.30,"floor","stone","both")
    m.vol("lake.arc.round_landing",lower,9.70,10.30,"floor","trim","both")
    guard=strip(arc(1.12),.172)
    m.vol("lake.arc.low_guard",guard,10.30,11.14,"handrail","trim","obstacle")
    m.vol("lake.arc.low_guard_coping",guard.buffer(.037),11.14,11.23,"detail","stone")

    m.edit(["E-LAKE","E-ORTHO"],"photo_estimated","annex")
    m.vol("lake.arc.facade.brick_sweep",strip(body,.44),14.16,21.19,"wall","brick","obstacle",
          extra={"smooth_sides":True})
    m.vol("lake.arc.facade.lower_edge",strip(arc(1.095),.39),14.27,14.60,"detail","brick_dark",
          extra={"smooth_sides":True})
    for j,z in enumerate((15.70,16.56,17.43,18.29,19.28),1):
        for side,line in (("s",body[1:10]),("n",body[23:32])):
            m.vol(f"lake.arc.facade.{side}_horizontal_course.{j}",strip(line,.68),z,z+.106,"detail","trim",
                  extra={"smooth_sides":True})
    m.box("lake.arc.facade.sign_panel",(59.54,-2.02,60.18,7.75),16.56,19.74,"detail","brick_dark")
    m.box("lake.arc.facade.sign_head",(59.51,-2.16,60.30,7.90),19.74,19.91,"detail","trim")
    m.box("lake.arc.facade.sign_sill",(59.51,-2.16,60.30,7.90),16.38,16.56,"detail","trim")
    for y in (-1.94,7.67):
        m.box(f"lake.arc.facade.sign_jamb.{y}",(59.55,y-.084,60.243,y+.084),16.53,19.75,"detail","trim")
    m.labels.extend([
        {"id":"sign.lake_school","chars":"中山大学管理学院","pos":[60.208,2.86,18.49],"direction":"E","size":.55,"material":"frame","source":"E-LAKE"},
        {"id":"sign.lake_sysbs","chars":"SYSBS","pos":[60.218,2.86,17.74],"direction":"E","size":.41,"material":"frame","source":"E-LAKE"}])
    m.vol("lake.arc.low_roof",plan,21.19,21.63,"roof","roof","obstacle")
    m.vol("lake.arc.low_roof_edge",strip(curb,.27),21.63,21.80,"roof","trim")
    m.vol("lake.arc.raised_roof",upper.buffer(.37,join_style="round"),23.25,23.60,"roof","roof","obstacle")
    for j,(p,q) in enumerate(zip(glassrim,glassrim[1:]),1):
        ll=math.dist(p,q); x,y=p
        m.add(f"lake.arc.roof_glass.{j:02}",panel(box(.017,21.72,ll-.017,23.23),p,q,-.024,.024),
              "window","glass")
        m.box(f"lake.arc.roof_glass_post.{j:02}",(x-.044,y-.044,x+.044,y+.044),21.62,23.25,
              "window","frame","obstacle")
    m.vol("lake.arc.roof_glass_sill",strip(glassrim,.14),21.63,21.75,"window","trim")
    m.vol("lake.arc.roof_glass_head",strip(glassrim,.14),23.17,23.27,"window","trim")
    returns=[((40.30,-4.90),glassrim[0]),(glassrim[-1],(40.31,8.93)),((40.31,8.93),(40.30,-4.90))]
    for j,(p,q) in enumerate(returns,1):
        ll=math.dist(p,q)
        cuts=np.linspace(.33,ll-.33,max(2,round(ll/1.34)))
        bays=[opening(x+.037,y-.037,21.77,23.15,"glazing") for x,y in zip(cuts,cuts[1:])]
        wall(m,f"lake.arc.roof_clerestory_return.{j}",p,q,21.61,23.26,.225,bays,"trim",False)
    for i,(a,b) in enumerate(((sroot,body[0]),(body[-1],nroot)),1):
        ll=math.dist(a,b)
        wall(m,f"lake.arc.endwall.{i}",a,b,13.98,21.20,.34,
             [opening(h,h+1.59,16.1,19.71) for h in np.linspace(.75,ll-2.40,4)],trim=True)
    return plan
