"""善思堂 M203 的弧厅、410 个固定座椅与实体通行。"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box

from architecture import hall_outline, opening, wall
from mesh_geometry import axis, cuboid, merge, oriented, panel, strip, tube


AUDITORIUM_SOURCES=["E-2026-ROOM-UNIV","E-M203-PHOTO","E-M203-HIST","E-LAKE"]


def seats_for(a,i):
    count=a["row_counts"][i]
    side=round(count/4)
    middle_count=count-2*side
    pitch=a["seat_pitch_m"]; spine=3.20
    middle=spine+(np.arange(middle_count)-(middle_count-1)/2)*pitch
    gap=1.27
    south=middle[0]-gap-pitch*np.arange(side,0,-1)
    north=middle[-1]+gap+pitch*np.arange(1,side+1)
    result=[(k,float(y)) for k,ys in (("south",south),("middle",middle),("north",north)) for y in ys]
    aisle=(middle[-1]+north[0])*.5
    return result,float(aisle)


def raked(m,a,hall,z):
    start=a["row_start_u"]; pitch=a["row_pitch_m"]
    dz=a["rise_per_row_m"]
    approach=start-pitch/2
    m.vol("M203.tread.front_floor",hall.intersection(box(34.,-18,approach,20.)),
          z-.23,z,"floor","floor","both")
    all_seats=[]
    main_aisle=[]
    for i,count in enumerate(a["row_counts"]):
        x=start+i*pitch
        front=x-pitch*.5; rear=x+pitch*.5
        q=z+i*dz
        if i==len(a["row_counts"])-1:
            rear=60.50
        plate=hall.intersection(box(front,-18.,rear,20.))
        m.vol(f"M203.tread.row_{i+1:02}",plate,13.78,q,"stair","floor","both",{"audience_row":i+1})
        samples,aisle=seats_for(a,i)
        for j,(group,y) in enumerate(samples,1):
            u=x-.0021*(y-3.20)**2
            theta=math.atan2((y-3.20)*.29,u-35.3)-math.pi*.5
            at=(u,y,q)
            if not hall.covers(box(u-.25,y-.25,u+.25,y+.25)):
                raise ValueError(f"{i+1}/{j} chair crosses side wall")
            key=f"M203.fixed_seat.{i+1:02}.{j:02}"
            m.fixture(m.instance(key,"auditorium_chair",at,theta,"furniture","obstacle",
                      {"seat_row":i+1,"seat_index":j,"seat_section":group,"fixed_to_tread":True,
                       "expected_floor_z_m":q}))
            all_seats.append(key)
        main_aisle.append([x+.14,aisle,q])
    assert len(all_seats)==410
    m.rooms["M203"]["seating_mesh_count"]=len(all_seats)
    m.route("M203.raked_north_aisle","L2",main_aisle,.20)


def heavy_speakers(m):
    for i,(x,y) in enumerate(((36.31,8.39),(37.17,.54),(53.90,13.75),(53.24,-9.50)),1):
        parts=[("frame",cuboid((x-.145,y-.155,x+.145,y+.155),18.42,19.05)),
               ("screen",cuboid((x+.141,y-.127,x+.162,y+.127),18.47,18.99)),
               ("steel",tube((x,y,19.05),(x,y,19.33),.023,10))]
        m.fixture(m.many(f"M203.audio_array.{i}",parts,"equipment"))


def stage(m,a,hall,z):
    platform=Polygon([(35.28,.31),(39.55,.31),(39.90,-2.30),(40.26,-2.28),
                      (40.26,8.22),(35.28,8.22)]).intersection(hall)
    zp=a["stage_z_m"]
    m.fixture(m.vol("M203.stage.floor",platform,z,zp,"floor","case","both",
                   {"performance_platform":True}))
    for side,c in (("north",7.40),("south",.67)):
        for k in range(3):
            x=40.26+(2-k)*.302
            q=z+(k+1)*(zp-z)/3
            if side=="north":
                y0,y1=5.27,6.37
            else:
                y0,y1=.47,1.56
            section=box(x,y0,x+.302,y1)
            m.fixture(m.vol(f"M203.stage_access.{side}.{k+1}",section,z-.08,q,
                           "stair","stone","both"))
    # The route starts on the audience floor before the first tread and goes up the stage.
    sz=(zp-z)/3
    m.route("M203.stage_access_north","L2",
      [[41.33,5.82,z],[41.01,5.82,z+sz],[40.70,5.82,z+sz*2],
       [40.40,5.82,zp],[39.97,5.82,zp],[39.40,5.82,zp]],.17)
    m.fixture(m.many("M203.av.framed_wide_screen",[
        ("frame",cuboid((35.38,.56,35.59,7.89),15.26,18.99)),
        ("screen",cuboid((35.595,.68,35.654,7.76),15.35,18.91)),
        ("steel",cuboid((35.628,.71,35.679,7.73),15.36,15.40))],"equipment"))
    m.fixture(m.many("M203.lectern.sloped_console",[
        ("case",cuboid((37.12,1.28,37.79,1.95),zp,zp+.096)),
        ("case",cuboid((37.32,1.41,37.58,1.83),zp+.096,zp+.95)),
        ("frame",panel(Polygon([(0,zp+.88),(.612,zp+.92),(.612,zp+1.055),
                                (0,zp+1.135)]),(37.16,1.28),(37.79,1.28),0.,.72)),
        ("steel",tube((37.41,1.77,zp+1.10),(37.48,1.83,zp+1.31),.016,10))
    ],"furniture","obstacle"))
    for i,yy in enumerate((2.48,6.89),1):
        shape=Polygon([(0,zp+.015),(.36,zp+.015),(.36,zp+.26),(0,zp+.13)])
        m.fixture(m.add(f"M203.monitor_wedge.{i}",panel(shape,(39.37,yy),(40.,yy),-.231,.231),"equipment","frame"))
    m.fixture(m.box("M203.stage.beam",(35.29,.33,35.55,8.07),19.67,20.31,"beam","brick_dark"))
    for i,y in enumerate(np.linspace(.83,7.66,9),1):
        m.fixture(m.add(f"M203.stage.light.{i}",tube((35.75,y,19.88),(35.94,y,19.61),.113,14),"equipment","frame"))


def acoustic_shell(m,a,hall,z):
    # Closed profiles follow the fan-shaped room. Lobby and side route are real wall apertures.
    ring=list(hall.exterior.coords)
    for i,(p,q) in enumerate(zip(ring,ring[1:]),1):
        length=math.dist(p,q)
        if length<.09:
            continue
        opts=[]
        if p[0]<=40.0 and q[0]<=40.0 and p[1]>=8.5 and q[1]>=8.5:
            link=min(length-.23,3.9)
            opts=[opening(link-1.65,link,13.98,16.61,"void","M203_public_double_door")]
        wall(m,f"M203.acoustic.inner_wall.{i:02}",p,q,z,21.10,.14,
             opts,"case",False)
        if opts:
            a,b,_,_,_,_=opts[0]
            for shape,d0,d1,tag in ((box(a+.02,13.99,a+.08,16.51),.015,.68,"a"),
                                     (box(b-.11,13.99,b-.05,16.51),.015,.68,"b")):
                m.add(f"M203.entry_leaf.{tag}",panel(shape,p,q,d0,d1),"door","case","obstacle",
                      {"open_position":True})
            m.add("M203.door.head",panel(box(a-.06,16.51,b+.06,16.62),p,q,-.067,.13),"door","trim","obstacle")
        if not opts and length>1.05:
            count=max(1,round(length/1.10))
            for j in range(count):
                a=(j+.020)*length/count; b=(j+.982)*length/count
                m.add(f"M203.acoustic.panel.{i:02}.{j:02}",oriented(
                    cuboid((a,.068,b,.126),15.37,19.39),p,q),"detail","case")
                m.add(f"M203.acoustic.panel_high.{i:02}.{j:02}",oriented(
                    cuboid((a,.070,b,.116),19.41,20.68),p,q),"detail","plaster")
    m.vol("M203.acoustic.ceiling_panels",hall.buffer(-.11),20.98,21.185,"ceiling","ceiling","obstacle")
    for k,u in enumerate((39.90,44.,48.60,53.80,57.08),1):
        ys=np.linspace(-10.81,15.9,74)
        points=[(u-.0109*(v-3.15)**2,v) for v in ys]
        red=LineString(points).intersection(hall.buffer(-.24))
        if red.is_empty:
            continue
        inner=red.buffer(.104,cap_style="flat")
        outer=red.buffer(.167,cap_style="flat").difference(inner)
        m.fixture(m.vol(f"M203.ceiling.curve_ring.{k}",outer,20.69,20.99,"detail","trim"))
        m.fixture(m.vol(f"M203.ceiling.curve_light.{k}",inner,20.79,20.92,"equipment","light"))
    for k,(x,y) in enumerate(((40.85,-1.76),(43.12,8.98),(46.42,-4.92),(47.97,12.12),
                             (52.34,-7.42),(54.16,12.81),(56.9,1.42),(56.77,6.11))):
        m.fixture(m.add(f"M203.ceiling.downlight.{k+1}",tube((x,y,20.93),(x,y,21.057),.155,14),
                  "equipment","light"))
    heavy_speakers(m)
    for suffix,box_a in (("front",(35.86,8.62,36.19,8.95)),("rear",(57.74,6.44,58.23,6.93))):
        m.fixture(m.box(f"M203.av.patch_cabinet.{suffix}",box_a,14.01 if suffix=="front" else 15.935,
                        15.56 if suffix=="front" else 17.23,"equipment","frame"))


def auditorium(m):
    a=m.data["auditorium"]
    hall=hall_outline(m.data)
    z=m.data["levels"][1]["z"]
    m.rooms["M203"]={"id":"M203","name":"M203 多功能国际会议厅","level":"L2","state":"documented",
                    "use":"assembly","placement_state":"inferred","fixture_ids":[],
                    "published_program_capacity":410,"hall_uv":a["void_uv"]}
    m.edit(AUDITORIUM_SOURCES,"inferred","L2","M203")
    raked(m,a,hall,z)
    m.edit(AUDITORIUM_SOURCES,"photo_estimated","L2","M203")
    stage(m,a,hall,z)
    acoustic_shell(m,a,hall,z)

