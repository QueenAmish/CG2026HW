"""386 栋逐室家具、设备、实体门洞及 M201 专室。"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import LineString, Polygon, box

from architecture import opening, wall
from mesh_geometry import cuboid, merge, panel, prism, strip, translated, tube


def rounded(bounds,r):
    a,b,c,d=bounds
    return box(a+r,b+r,c-r,d-r).buffer(r,resolution=5)


def backrest(bounds,r,d0,d1,tilt=.0):
    verts,faces=panel(rounded(bounds,r),(0,0),(1,0),d0,d1)
    return ([(x,y+tilt*(z-bounds[1]),z) for x,y,z in verts],faces)


def prototypes(m):
    p=[("steel",prism(rounded((-.214,-.207,.21,.23),.04),.005,.036)),
       ("fabric",prism(rounded((-.227,-.218,.221,.186),.050),.399,.471)),
       ("fabric",backrest((-.22,.512,.22,.867),.066,.147,.212,.095)),
       ("frame",backrest((-.224,.501,.224,.876),.077,.201,.246,.095))]
    for x in (-.191,.191):
        p.append(("steel",tube((x,-.152,.025),(x,-.128,.409),.017,9)))
        p.append(("steel",tube((x,.165,.025),(x,.188,.831),.016,9)))
    m.proto("class_chair",p)
    q=[("frame",prism(rounded((-.241,-.172,.241,.187),.041),.004,.034)),
       ("foam",prism(rounded((-.238,-.211,.238,.212),.064),.420,.508)),
       ("fabric",backrest((-.239,.515,.239,.966),.099,.146,.240,.127)),
       ("case",backrest((-.238,.498,.238,.951),.095,.235,.292,.127))]
    for x in (-.209,.209):
        q.extend([("steel",cuboid((x-.022,-.04,x+.022,.045),.023,.44)),
                 ("steel",cuboid((x-.029,.105,x+.027,.191),.435,.715)),
                 ("case",cuboid((x-.044,-.124,x+.047,.199),.654,.707)),
                 ("steel",tube((x,.095,.0),(x,.095,.048),.022,10))])
    m.proto("auditorium_chair",q)

    m.proto("monitor",[
        ("steel",cuboid((-.14,-.068,.14,.10),.003,.025)),
        ("steel",cuboid((-.025,-.005,.025,.05),.025,.18)),
        ("frame",cuboid((-.248,-.047,.248,.028),.121,.422)),
        ("screen",cuboid((-.224,-.058,.224,-.048),.144,.394))])


def fixture_box(m,tag,bounds,z0,z1,mat="case",role="furniture",walk=None):
    return m.fixture(m.box(tag,bounds,z0,z1,role,mat,walk))


def piece(m,id,prototype,x,y,z,angle=0.,record=True,extra=None):
    tag=m.instance(id,prototype,[x,y,z],angle,"furniture","obstacle" if prototype!="monitor" else None,extra)
    if record:
        m.fixture(tag)
    return tag


def desk(m,id,x0,x1,y,z,depth=.58):
    units=[("case",cuboid((x0,y,x1,y+depth),z+.715,z+.761)),
           ("case",cuboid((x0+.06,y+.027,x1-.06,y+.073),z+.427,z+.711))]
    for x in (x0+.08,x1-.14):
        for yy in (y+.057,y+depth-.121):
            units.append(("steel",cuboid((x,yy,x+.049,yy+.049),z,z+.719)))
    return m.fixture(m.many(id,units,"furniture","obstacle"))


def doorway(m,tag,st,en,station,width,z,side):
    x0,y0=st; x1,y1=en
    length=math.dist(st,en)
    a=(x1-x0)/length; b=(y1-y0)/length
    hinge=(x0+station*a,y0+station*b)
    sign=1 if side in ("N","W") else -1
    direction=(b*sign,-a*sign)
    ang=math.atan2(direction[1],direction[0])
    leaf=translated(cuboid((.027,-.022,width-.077,.027),z+.032,z+2.23),*hinge,angle=ang)
    handle=translated(cuboid((width-.246,-.082,width-.095,-.021),z+1.08,z+1.125),*hinge,angle=ang)
    m.many(tag,[("case",leaf),("steel",handle)],"door","obstacle",{"opens_into_room":True})


def partitions(m,room,z,zc):
    id=room["id"]
    x0,y0,x1,y1=room["bounds_uv"]
    w,h=x1-x0,y1-y0
    group=("lake" if id=="L1-MULTI" else "west" if id=="L2-STORE" else "south" if y0<2.
           else "north" if y0>28.5 and x0<31.0 else "east")
    if id=="L2-FOYER":
        wall(m,f"{id}.left_partition",(x0,y0),(x0,y1-.55),z,zc,.105,mat="plaster")
        return None

    if group in ("south","west","lake"):
        fac=(x0,y1),(x1,y1); side="N"
        doors_station=max(.47,min(1.03,w*.18))
        if id=="L1-MULTI":
            doors_station=.25
    elif group=="north":
        fac=(x0,y0),(x1,y0); side="S"
        doors_station=max(.35,min(1.22,w*.24))
    else:
        fac=(x0,y0),(x0,y1); side="W"
        doors_station=min(max(h*.14,.21),.95)
    clear=1.16 if room["use"] in ("classroom","studio") else 1.02 if h>3.0 else .91
    wall(m,id+".entry_wall",*fac,z,zc,.125,
         [opening(doors_station,doors_station+clear,z,z+2.27,"void",id)],"plaster",True)
    doorway(m,id+".hinged_door",*fac,doors_station,clear,z,side)
    for key,a,b in (("W",(x0,y0),(x0,y1)),("S",(x0,y0),(x1,y0)),
                   ("E",(x1,y0),(x1,y1)),("N",(x0,y1),(x1,y1))):
        if (key==side or (group=="south" and key=="S") or (group=="north" and key=="N") or
             (group=="north" and x0<.5 and key=="W") or (group=="east" and key=="E")):
            continue
        deck_link=[opening(5.21,6.53,z,z+2.32,"void","to_lower_lake_deck")] if id=="L1-MULTI" and key=="E" else []
        wall(m,id+".partition."+key,a,b,z,zc,.115,deck_link,"plaster",trim=bool(deck_link))
        if deck_link:
            doorway(m,id+".lake_deck_door",a,b,5.21,1.32,z,"E")
    ctr=doors_station+clear*.55
    if side=="N":
        x=x0+ctr
        return [[x,y1+.70,z],[x,y1+.27,z],[x,y1-.18,z]]
    if side=="S":
        x=x0+ctr
        return [[x,y0-.68,z],[x,y0-.24,z],[x,y0+.18,z]]
    y=y0+ctr
    return [[x0-.69,y,z],[x0-.24,y,z],[x0+.18,y,z]]


def ceiling(m,room,z):
    x0,y0,x1,y1=room["bounds_uv"]
    w,h=x1-x0,y1-y0
    rid=room["id"]
    m.box(rid+".ceiling",(x0+.045,y0+.045,x1-.045,y1-.045),z,z+.074,"ceiling","ceiling","obstacle")
    if room["use"] in ("classroom","meeting","lab","studio"):
        for i,x in enumerate(np.linspace(x0+w*.22,x1-w*.22,max(2,round(w/3.15)))):
            lamps=[("frame",cuboid((x-.108,y0+.68,x+.108,y1-.68),z-.078,z)),
                   ("light",cuboid((x-.073,y0+.71,x+.073,y1-.71),z-.092,z-.076))]
            m.fixture(m.many(rid+f".linear_light.{i+1}",lamps,"equipment"))
        for yy in np.linspace(y0+1.11,y1-1.12,max(2,round(h/2.22))):
            m.beam(m.key(rid+".ceiling_joint"),(x0+.039,yy),(x1-.039,yy),.013,z-.014,z-.008,"detail","frame")
    else:
        m.fixture(m.box(rid+".ceiling_light",(x0+.41,y0+.44,x0+min(1.34,w-.28),y0+min(1.2,h-.22)),
                        z-.052,z,"equipment","light"))


def av_class(m,r,z,zc,front="S"):
    x0,y0,x1,y1=r["bounds_uv"]
    w,h=x1-x0,y1-y0
    id=r["id"]
    if front=="S":
        cx=(x0+x1)/2
        staff=(cx-.47,y0+1.11,cx+.47,y0+1.72)
        sd=min(w*.41,2.82)
        m.fixture(m.many(id+".presentation_wall",[
          ("frame",cuboid((cx-sd,y0+.32,cx+sd,y0+.41),z+1.00,z+2.6)),
          ("board",cuboid((cx-sd+.065,y0+.42,cx+sd-.065,y0+.45),z+1.08,z+2.51)),
          ("board",cuboid((cx-sd*.65,y0+.53,cx+sd*.65,y0+.557),z+1.26,z+2.78)),
          ("steel",cuboid((cx-sd*.67,y0+.46,cx+sd*.67,y0+.59),z+2.76,z+2.83))
        ],"equipment"))
        px,py=cx,y0+min(4.13,h*.51)
    else:
        cy=(y0+y1)/2
        staff=(x0+1.06,cy-.43,x0+1.51,cy+.43)
        sy=min(h*.40,3.32)
        m.fixture(m.many(id+".presentation_wall",[
            ("frame",cuboid((x0+.12,cy-sy,x0+.22,cy+sy),z+1.02,z+2.60)),
            ("board",cuboid((x0+.23,cy-sy+.06,x0+.27,cy+sy-.06),z+1.11,z+2.54)),
            ("board",cuboid((x0+.33,cy-sy*.61,x0+.368,cy+sy*.61),z+1.27,z+2.72)),
            ("steel",cuboid((x0+.26,cy-sy*.61,x0+.41,cy+sy*.61),z+2.69,z+2.80)),
        ],"equipment"))
        px,py=x0+min(4.20,w*.53),cy
    fixture_box(m,id+".lectern.pedestal",staff,z,z+.97,"case")
    sx,sy,ex,ey=staff
    fixture_box(m,id+".lectern.top",(sx-.063,sy-.063,ex+.063,ey+.063),z+.96,z+1.09,"case")
    fixture_box(m,id+".projector",(px-.179,py-.123,px+.179,py+.131),zc-.254,zc-.13,"frame","equipment")
    m.fixture(m.add(id+".projector_mount",tube((px,py,zc-.15),(px,py,zc+.012),.025,10),"equipment","steel"))
    for j,(x,y) in enumerate(((x0+.82,y0+.56),(x1-.75,y0+.56)),1):
        fixture_box(m,id+f".wall_speaker.{j}",(x-.16,y-.125,x+.16,y+.125),zc-.50,zc-.18,"frame","equipment")


def classroom(m,r,z,zc):
    x0,y0,x1,y1=r["bounds_uv"]
    width,depth=x1-x0,y1-y0
    rid=r["id"]
    n=r.get("program_capacity")
    if not n:
        spec={"M101":78,"M111":64,"M403":92,"M527":94,"M528":72,"M529":42,"M530":42,"M531":48}
        n=spec.get(rid,max(16,min(54,round(width*depth*.47))))
    cols=max(3,math.floor((width-2.55)/.54))
    rows=max(3,math.ceil(n/cols))
    pitch=min(.97,(depth-3.25)/rows)
    rows=max(rows,math.ceil(n/max(min(cols,15),1))) if depth>=10.0 else rows
    pitch=min(.97,(depth-3.02)/rows)
    if pitch<.76:
        rows=max(3,math.floor((depth-3.02)/.76))
        pitch=(depth-3.02)/rows
    if rows*cols<n:
        raise ValueError(f"{rid} fits {rows*cols} of {n}")
    used=0
    for row in range(rows):
        qty=n//rows+(1 if row<n%rows else 0)
        left=qty//2
        right=qty-left
        y=y0+2.21+row*pitch
        inner_x=(x0+x1)/2
        for group,k,end in (("a",left,inner_x-.64),("b",right,inner_x+.64+right*.54)):
            if k==0:
                continue
            xx=end-k*.54
            desk(m,f"{rid}.row_table.{row+1:02}.{group}",xx,end,y,z,depth=.435 if pitch<.91 else .47)
            for i in range(k):
                used+=1
                piece(m,f"{rid}.chair.{used:03}","class_chair",xx+(i+.5)*.54,
                      y+(.695 if pitch<.91 else .764),z,extra={"seat_number":used})
    assert used==n
    m.rooms[rid]["seating_mesh_count"]=used
    av_class(m,r,z,zc)


def m201(m,r,z,zc):
    x0,y0,x1,y1=r["bounds_uv"]
    cx,cy=x0+1.91,(y0+y1)/2
    av_class(m,r,z,zc,"W")
    seats=0
    for row,(rr,n) in enumerate(zip((2.58,3.61,4.64,5.71),(11,13,15,17)),1):
        end=min(1.14,math.asin(min(.96,4.26/rr)))
        v1=np.linspace(-end,-.125,n//2)
        v2=np.linspace(.125,end,n-n//2)
        def polar(radius,t):
            return (cx+radius*math.cos(t),cy+radius*math.sin(t))
        for number,array in enumerate((v1,v2),1):
            theta=np.linspace(array[0]-.034,array[-1]+.035,24)
            arc=[polar(rr-.46,w) for w in theta]
            front=[polar(rr-.70,w) for w in theta]
            m.fixture(m.vol(f"M201.curved_desk.{row}.{number}",strip(arc,.493),z+.71,z+.762,"furniture","case","obstacle"))
            m.fixture(m.vol(f"M201.curved_desk_apron.{row}.{number}",strip(front,.07),z+.40,z+.72,"furniture","case"))
            for k in (2,10,21):
                for rad in (rr-.60,rr-.31):
                    x,y=polar(rad,theta[k])
                    m.add(m.key("M201.curved_desk_leg"),tube((x,y,z),(x,y,z+.727),.029,10),"furniture","steel")
            for w in array:
                x,y=polar(rr,w)
                seats+=1
                piece(m,f"M201.chair.{seats:02}","class_chair",x,y,z,w-math.pi/2,
                      extra={"seat_number":seats})
    assert seats==56
    m.rooms["M201"]["seating_mesh_count"]=seats
    for i in range(5):
        x=x0+.72+i*1.67
        fixture_box(m,f"M201.south_blind.{i}",(x,y0+.057,x+1.11,y0+.107),z+.77,z+zc-z-.28,"fabric","equipment")
    fixture_box(m,"M201.rear_storage",(x1-.49,cy-1.44,x1-.12,cy+1.44),z,z+.92,"case")


def meetings(m,r,z,zc):
    x0,y0,x1,y1=r["bounds_uv"]; rid=r["id"]
    wide=x1-x0; deep=y1-y0; xm=(x0+x1)*.5
    base=box(x0+min(wide*.31,1.67),y0+deep*.20,x1-min(wide*.30,1.65),y1-deep*.20).buffer(.34)
    hollow=base.buffer(-.66)
    table=base.difference(hollow) if rid=="M202" and hollow.area>.15 else base
    m.fixture(m.vol(rid+".meeting_table_top",table,z+.724,z+.784,"furniture","case","obstacle"))
    m.fixture(m.vol(rid+".meeting_table_apron",table.boundary.buffer(.065).intersection(table),
              z+.40,z+.724,"furniture","case"))
    a,b,c,d=base.bounds
    steel=[]
    for x,y in ((a+.35,b+.41),(c-.35,b+.41),(a+.36,d-.42),(c-.36,d-.42)):
        steel.append(("steel",cuboid((x-.036,y-.034,x+.036,y+.034),z,z+.73)))
        steel.append(("steel",cuboid((x-.076,y-.11,x+.076,y+.11),z,z+.041)))
    m.fixture(m.many(rid+".meeting_table_support",steel,"furniture","obstacle"))
    for k,y in enumerate(np.linspace(b+.32,d-.32,max(2,round((d-b)/.92))),1):
        for name,x,angle in (("W",a-.44,math.pi/2),("E",c+.44,-math.pi/2)):
            piece(m,f"{rid}.meeting_chair.{name}.{k}","class_chair",x,y,z,angle)
    for i,x in enumerate(np.linspace(a+.35,c-.34,max(2,round((c-a)/.92))),1):
        piece(m,f"{rid}.meeting_chair.S.{i}","class_chair",x,b-.43,z,math.pi)
        piece(m,f"{rid}.meeting_chair.N.{i}","class_chair",x,d+.43,z)
    fixture_box(m,rid+".display",(xm-min(wide*.31,2.4),y0+.25,xm+min(wide*.31,2.4),y0+.332),
                z+.90,z+2.38,"screen","equipment")
    for i,y in enumerate(np.linspace(b+.20,d-.19,max(2,round((d-b)/1.55))),1):
        for side,x in (("W",a+.20),("E",c-.20)):
            m.fixture(m.add(f"{rid}.gooseneck.{side}.{i}",
                merge([cuboid((x-.07,y-.114,x+.07,y+.11),z+.785,z+.831),
                       tube((x,y,z+.83),(x,y-.105,z+1.05),.014,8)]),"equipment","frame"))
    if rid=="M202":
        for i,y in enumerate(np.linspace(y0+.57,y1-2.0,6),1):
            fixture_box(m,f"{rid}.window_blind.{i}",(x1-.067,y,x1-.016,y+1.12),z+.9,zc-.21,"fabric","equipment")


def office_lab(m,r,z):
    x0,y0,x1,y1=r["bounds_uv"]; rid=r["id"]
    long=x1-x0; dep=y1-y0
    lab=r["use"] in ("lab","equipment")
    count=max(2,round(dep*1.30))
    samples=[(x1-1.06,y) for y in np.linspace(y0+.97,y1-.94,max(2,min(7,count)))]
    if lab and long>7.0:
        samples += [(x0+2.86,y) for y in np.linspace(y0+2.16,y1-.98,5)]
    for i,(x,y) in enumerate(samples,1):
        desk(m,f"{rid}.desk.{i}",x-.67,x+.67,y,z,.56)
        piece(m,f"{rid}.chair.{i}","class_chair",x,y+.84,z)
        piece(m,f"{rid}.display.{i}","monitor",x,y+.24,z+.764)
    fixture_box(m,rid+".drawer",(x1-.64,y0+.38,x1-.18,y0+1.17),z,z+.61,"case")
    fixture_box(m,rid+".tall_support_cabinet",(x1-.71,y1-.59,x1-.17,y1-.19),
                z,z+(1.89 if lab else 1.41),"frame" if lab else "case","equipment" if lab else "furniture")


def storage(m,r,z):
    x0,y0,x1,y1=r["bounds_uv"]; rid=r["id"]
    shelves=[]
    for h in (.19,.61,1.03,1.46,1.87):
        shelves.append(("case",cuboid((x1-.61,y0+.50,x1-.13,y1-.41),z+h,z+h+.047)))
    for y in np.linspace(y0+.52,y1-.48,max(2,round((y1-y0)/1.20))):
        for x in (x1-.59,x1-.14):
            shelves.append(("steel",cuboid((x-.024,y-.024,x+.024,y+.024),z,z+1.94)))
    m.fixture(m.many(rid+".racks",shelves,"furniture","obstacle"))
    for i,y in enumerate(np.linspace(y0+.83,y1-.83,max(2,round((y1-y0)/.81))),1):
        fixture_box(m,rid+f".equipment_case.{i}",(x1-.53,y-.132,x1-.18,y+.132),z+.66,z+.91,"frame","equipment")


def restroom(m,r,z):
    x0,y0,x1,y1=r["bounds_uv"]; rid=r["id"]
    length=y1-y0
    count=max(1,math.floor((length-.25)/1.23))
    for i in range(count):
        y=y0+.49+i*(length-.42)/count
        if y1-y<.48:
            continue
        u=x1-.61
        m.fixture(m.many(f"{rid}.toilet.{i+1}",[
            ("trim",tube((u,y,z+.14),(u,y,z+.43),.235,18,.21)),
            ("trim",cuboid((u+.13,y-.20,u+.39,y+.19),z+.12,z+.76)),
            ("board",tube((u,y,z+.43),(u,y,z+.46),.216,18))
        ],"equipment"))
        yy=y+(length-.42)/(count*2)
        if yy<y1-.05:
            m.box(f"{rid}.privacy_partition.{i}",(x1-1.75,yy-.032,x1-.09,yy+.032),z+.13,z+1.94,
                  "wall","frame","obstacle")
    center=y0+(y1-y0)*.63
    fixture_box(m,rid+".wash_counter",(x0+.13,center-.55,x0+.71,center+.57),z+.70,z+.83,"board","equipment")
    m.fixture(m.add(rid+".tap",tube((x0+.42,center,z+.83),(x0+.42,center,z+1.02),.025,10),"equipment","steel"))


def studio(m,r,z):
    x0,y0,x1,y1=r["bounds_uv"]; rid=r["id"]
    fixture_box(m,rid+".mirror",(x1-.12,y0+.50,x1-.082,y1-.57),z+.66,z+2.62,"glass","equipment")
    m.fixture(m.add(rid+".exercise_bars",merge([tube((x1-.46,y0+.56,z+h),(x1-.46,y1-.62,z+h),.034,11)
                  for h in (.86,1.12)]+[tube((x1-.12,y0+k,z+1.12),(x1-.46,y0+k,z+1.12),.022,9)
                  for k in np.linspace(.83,y1-y0-.87,5)]),"equipment","steel"))
    for i in range(6):
        y=y0+1.1+i*1.05
        fixture_box(m,rid+f".exercise_mat.{i+1}",(x0+2.05,y,x0+3.95,y+.635),z+.004,z+.034,"foam","equipment")
    fixture_box(m,rid+".changing_bench",(x0+.40,y0+.39,x0+2.53,y0+.79),z,z+.49,"case")


def foyer(m,r,z):
    x0,y0,x1,y1=r["bounds_uv"]
    for i,x in enumerate((24.95,27.06,29.15)):
        desk(m,f"L2-FOYER.registration_table.{i+1}",x,x+1.47,4.6,z,.61)
        for j,xx in enumerate((x+.37,x+1.08)):
            piece(m,f"L2-FOYER.registration_chair.{i+1}.{j+1}","class_chair",xx,5.44,z)
    fixture_box(m,"L2-FOYER.seating_bench",(32.92,1.18,33.45,3.78),z,z+.455,"case")
    fixture_box(m,"L2-FOYER.directory.base",(32.89,7.58,33.54,7.98),z,z+.071,"stone","equipment")
    fixture_box(m,"L2-FOYER.directory.panel",(33.10,7.71,33.44,7.78),z+.08,z+1.71,"frame","equipment")


MAP={"M101":["E-M101-PHOTO"],"M102":["E-M102-SCHEDULE"],"M105":["E-ROOMS-GRAD","E-M105-M403-FURN"],
     "M106":["E-ROOMS-GRAD"],"M111":["E-ROOMS-GRAD"],"M201":["E-M201-PHOTO","E-2026-ROOM-UNIV"],
     "M202":["E-M202-PHOTO","E-2026-ROOM-COLLEGE"],"M205":["E-2026-ROOM-COLLEGE"],
     "M403":["E-ROOMS-GRAD","E-M105-M403-FURN"],"L1-MULTI":["E-L1-MULTI"],"L2-FOYER":["E-FOYER","E-GAL-S"]}


def interiors(m):
    prototypes(m)
    for level in m.data["levels"]:
        lid,z=level["id"],level["z"]
        for room in m.data["level_rooms"][lid]:
            rid=room["id"]; state=room["state"]; use=room["use"]
            record={"id":rid,"name":room["name"],"level":lid,"state":state,"use":use,
                    "placement_state":"inferred","fixture_ids":[],"bounds_uv":room["bounds_uv"]}
            if "program_capacity" in room:
                record["published_program_capacity"]=room["program_capacity"]
            m.rooms[rid]=record
            evidence=MAP.get(rid,["E-ROOMS-GRAD","E-2026-ROOM-COLLEGE"] if state=="documented" else ["E-HIST"])
            m.edit(evidence,"inferred",lid,rid)
            ceiling_z=z+(3.02 if lid=="L2" else 2.96 if lid=="L3" else 2.87)
            points=partitions(m,room,z,ceiling_z+.10)
            if points:
                m.route(f"room_opening.{rid}",lid,points,.155)
            if rid!="L2-FOYER":
                ceiling(m,room,ceiling_z)
            if rid in ("M101","M201","M202","L2-FOYER"):
                m.edit(evidence,"photo_estimated",lid,rid)
            if rid=="M201":
                m201(m,room,z,ceiling_z)
            elif use=="classroom":
                classroom(m,room,z,ceiling_z)
            elif use=="meeting":
                meetings(m,room,z,ceiling_z)
            elif use in ("office","lab","equipment"):
                office_lab(m,room,z)
            elif use=="storage":
                storage(m,room,z)
            elif use=="restroom":
                restroom(m,room,z)
            elif use=="studio":
                studio(m,room,z)
            elif use=="lobby":
                foyer(m,room,z)

