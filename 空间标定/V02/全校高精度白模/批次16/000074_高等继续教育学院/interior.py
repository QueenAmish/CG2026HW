"""Seven floor plates, two connected stair cores, and enclosed arts rooms."""
import math
from dataclasses import dataclass

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from exterior import CENTER_HALF_WIDTH, GALLERY_X, PORTAL_Y, regular_window
from fittings import (
    auditorium, control_room, electric_room, ensemble, exhibition, meeting, office,
    piano_room, recording, stockroom, studio, toilet,
)
from geometry import (
    ANNEX_JOIN_Y, ANNEX_WEST_X, EAST_GALLERY_SOURCES,
    Aperture, Frame, Mesh, OUTLINE, PLAN, WALL_TOP, Z, clip_polygon, lerp, omit_rectangle, wall_surface,
)

PLAN_SOURCE = ("DESIGN104", "EXAM104", "SET104")
FOYER_GAP = (-.035, 1.74, 19.74, 26.55)
GALLERY_CENTER_X = 6.28
TREAD_COUNT = 10
TREAD = .28


@dataclass(frozen=True)
class Stair:
    name: str
    center: float
    edge: float
    direction: int

    @property
    def edges(self):
        return (self.center-1.61, self.center+1.61)

    @property
    def landing(self):
        return self.edge-.85*self.direction

    @property
    def shaft(self):
        far=self.edge+self.direction*(TREAD_COUNT*TREAD+1.55)
        return (*self.edges, min(self.edge,far), max(self.edge,far))

    @property
    def lower_x(self):
        return self.center-.808

    @property
    def upper_x(self):
        return self.center+.808


SOUTH = Stair("SOUTH",7.28,8.64,-1)
NORTH = Stair("NORTH",4.84,36.84,1)
STAIRS = (SOUTH, NORTH)
CENTRAL = Stair("CENTRAL", 3.52, 20.82, 1)


def deck_mesh(b, level):
    z=Z[level]
    triangles=tessellate_polygon([[Vector((x,y,0)) for x,y in OUTLINE]])
    polygons=[[OUTLINE[index] for index in panel] for panel in triangles]
    if level >= 2:
        polygons = [piece for poly in polygons for piece in (
            clip_polygon(poly, 1, ANNEX_JOIN_Y, True),
            clip_polygon(clip_polygon(poly, 1, ANNEX_JOIN_Y, False), 0, ANNEX_WEST_X, False),
        ) if piece]
    if level == 6:
        polygons = [cut for poly in polygons
                    for cut in (clip_polygon(poly,1,11.508,False),clip_polygon(poly,1,34.652,True)) if cut]
    if level > 0:
        for stair in STAIRS:
            polygons = omit_rectangle(polygons, stair.shaft)
        if level in (2,3):
            polygons = omit_rectangle(polygons, FOYER_GAP)
        if level == 2:
            polygons = omit_rectangle(polygons, CENTRAL.shaft)
    if level in (2,3,4):
        for ya, yb in ((OUTLINE[2][1], PORTAL_Y-CENTER_HALF_WIDTH), (PORTAL_Y+CENTER_HALF_WIDTH, OUTLINE[1][1])):
            polygons = omit_rectangle(polygons, (-.08,.368,ya,yb))
    slab=Mesh()
    for poly in polygons:
        slab.prism(poly,z-.245,z,"deck")
    if level==4:
        slab.box(-.37,.04,PORTAL_Y-CENTER_HALF_WIDTH,PORTAL_Y+CENTER_HALF_WIDTH,
                 z-.245,z,"deck")
    b.piece(f"L{level+1}-DECK",slab,"floor",f"L{level+1}","inferred",PLAN,walk="support",
            level=level,anchor=level in (0,6))
    if level in (2,3):
        railing=Mesh()
        x1,x2,y1,y2=FOYER_GAP
        for a,c in (((x2-.02,y1),(x2-.02,y2)),((x1+.09,y1),(x2-.02,y1)),((x1+.09,y2),(x2-.02,y2))):
            rail(railing, (*a,z), (*c,z))
        b.piece(f"L{level+1}-FOYER-BALCONY-RAIL",railing,"guardrail",f"L{level+1}",
                "inferred",PLAN_SOURCE,walk="obstacle",level=level)


def rail(mesh,a,c):
    for h, mat, radius in ((.96,"wood",.035),(.53,"frame",.019)):
        mesh.rod((a[0],a[1],a[2]+h),(c[0],c[1],c[2]+h),radius,mat,8)
    n=max(1,math.ceil(math.hypot(c[0]-a[0],c[1]-a[1])/.95))
    for i in range(n+1):
        x,y,z=[lerp(a[k],c[k],i/n) for k in range(3)]
        mesh.rod((x,y,z),(x,y,z+.959),.018,"frame",8)


def stair_segment(b, stair, lower):
    start,finish=Z[lower],Z[lower+1]
    dz=(finish-start)/2
    sign,edge=stair.direction,stair.edge
    end=edge+sign*TREAD_COUNT*TREAD
    back=end+sign*1.55
    treads=Mesh()
    vertices_lower,vertices_upper=[],[]
    for phase, (x1,sg,begin,base) in enumerate(((stair.lower_x,sign,edge,start),
                                                  (stair.upper_x,-sign,end,start+dz))):
        for i in range(TREAD_COUNT):
            a=begin+sg*TREAD*i
            c=a+sg*TREAD
            high=base+dz*(i+1)/TREAD_COUNT
            depth=.195 + dz/TREAD_COUNT
            treads.box(x1-.754,x1+.754,min(a,c),max(a,c),high-depth,high,"deck")
            (vertices_upper if phase else vertices_lower).append((x1,(a+c)/2,high))
        rail_outer=x1-.738 if phase==0 else x1+.738
        side=Mesh()
        rail(side,(rail_outer,begin,base),(rail_outer,begin+sg*TREAD_COUNT*TREAD,base+dz))
        rail_inner=x1+.721 if phase==0 else x1-.721
        rail(side,(rail_inner,begin,base),(rail_inner,begin+sg*TREAD_COUNT*TREAD,base+dz))
        b.piece(f"{stair.name}-STAIR-L{lower+1}-FLIGHT-{phase+1}-RAIL",side,"handrail","Stairs",
                "inferred",PLAN_SOURCE,walk="obstacle",level=lower)
    treads.box(stair.edges[0]+.02,stair.edges[1]-.02,min(end,back),max(end,back),
               start+dz-.20,start+dz,"deck")
    landingrail=Mesh()
    for x in stair.edges:
        rail(landingrail,(x,end,start+dz),(x,back,start+dz))
    rail(landingrail,(stair.edges[0],back,start+dz),(stair.edges[1],back,start+dz))
    b.piece(f"{stair.name}-STAIR-L{lower+1}-MIDLANDING-RAIL",landingrail,"guardrail","Stairs",
            "inferred",PLAN_SOURCE,walk="obstacle",level=lower)
    b.piece(f"{stair.name}-STAIR-L{lower+1}-TREADS-AND-MIDLANDING",treads,"stair","Stairs",
            "inferred",PLAN_SOURCE,walk="support",level=lower,anchor=lower==0)
    mid=end+sign*.69
    return ([(stair.lower_x,stair.landing,start),*vertices_lower,
             (stair.lower_x,mid,start+dz),(stair.upper_x,mid,start+dz),*vertices_upper,
             (stair.upper_x,stair.landing,finish)])


def build_stairs_and_decks(b, entry, court_access):
    for level in range(len(Z)):
        deck_mesh(b,level)
    b.path("WEST-ENTRY-TO-L2-FOYER", 1, entry, .28)
    entry_by_level = {}
    descent = None
    for stair in STAIRS:
        flights = [stair_segment(b, stair, lower) for lower in range(len(Z)-1)]
        at_entry_level = entry + [(GALLERY_CENTER_X, stair.landing, Z[1])]
        from_landing = at_entry_level + [(stair.upper_x, stair.landing, Z[1])]
        downstairs = from_landing + list(reversed(flights[0]))
        b.path(f"ENTRY-L1-{stair.name}-CORE", 0, downstairs)
        if stair is NORTH:
            descent = downstairs
            entry_by_level[1] = from_landing

        b.path(f"ENTRY-L2-{stair.name}-CORE", 1, from_landing)
        upstairs = at_entry_level
        for level in range(2,len(Z)):
            upstairs = upstairs + flights[level-1]
            z = Z[level]
            extension = [(9.04, stair.landing, z)] if stair is SOUTH else [
                (7.22, stair.landing, z), (10.0, stair.landing, z)]
            b.path(f"ENTRY-L{level+1}-{stair.name}-CORE",level,upstairs+extension)

        for level in range(1,len(Z)):
            z = Z[level]
            x1,x2,y1,y2 = stair.shaft
            inner = stair.edge + stair.direction*.08
            beyond = stair.edge + stair.direction*(TREAD_COUNT*TREAD+1.40)
            barrier = Mesh()
            for x in (x1+.014,x2-.014):
                rail(barrier,(x,inner,z),(x,beyond,z))
            rail(barrier,(x1+.014,beyond,z),(x2-.014,beyond,z))
            if level == len(Z)-1:
                rail(barrier,(x1+.014,inner,z),(stair.upper_x-.68,inner,z))
                rail(barrier,(stair.upper_x+.68,inner,z),(x2-.014,inner,z))
            b.piece(f"{stair.name}-STAIR-L{level+1}-SHAFT-RAIL",barrier,"guardrail","Stairs",
                    "inferred",PLAN_SOURCE,walk="obstacle",level=level)

    north_route=court_access["N"]+[(NORTH.lower_x,NORTH.landing,Z[0])]
    south_route=court_access["S"]+[(9.08,9.61,Z[0]),(8.96,SOUTH.landing,Z[0]),
                                  (SOUTH.lower_x,SOUTH.landing,Z[0])]
    b.path("EAST-COURT-TO-NORTH-STAIR",0,north_route,.22)
    b.path("EAST-COURT-TO-SOUTH-STAIR",0,south_route,.22)
    b.path("MAIN-FOYER-TO-EAST-COURT",0,descent+list(reversed(north_route)),.22)
    history_link = stair_segment(b,CENTRAL,1)
    central_entry = (GALLERY_CENTER_X, CENTRAL.landing, Z[1])
    b.path("CENTRAL-L2-L3-LINK", 2, entry_by_level[1]+[
        (GALLERY_CENTER_X,NORTH.landing,Z[1]), central_entry,
        *history_link, (GALLERY_CENTER_X,CENTRAL.landing,Z[2]),
    ])
    x1,x2,y1,y2 = CENTRAL.shaft
    rails = Mesh()
    for x in (x1+.023,x2-.023):
        rail(rails,(x,y1+.08,Z[2]),(x,y2-.05,Z[2]))
    rail(rails,(x1+.023,y2-.05,Z[2]),(x2-.023,y2-.05,Z[2]))
    b.piece("CENTRAL-STAIR-L3-SHAFT-RAIL", rails, "guardrail", "Stairs", "inferred",
            PLAN_SOURCE, walk="obstacle", level=2)


def wing_services(b, level, room_db):
    b.room("南翼楼梯和上落平台","CIRC-S","stairwell",level,(5.62,8.94,4.25,10.14))
    b.room("北翼楼梯和上落平台","CIRC-N","stairwell",level,(3.2,6.45,35.1,41.15))
    b.room("北翼内院侧外廊","N-CORRIDOR","corridor",level,(6.6,33.52,34.98,37.35))
    if level < 6:
        b.room("西横段的内院侧外廊","LINK","corridor",level,(4.81,7.78,11.52,34.63))
    if level == 6:
        b.room("西横段屋顶过渡平台","LINK-TERRACE","corridor",level,(4.81,7.78,11.52,34.63))
    if level != 1:
        lane_start=10.14 if level==2 else 8.48
        b.room("南翼内院侧外廊","S-CORRIDOR","corridor",level,(8.92,33.53,lane_start,11.49))
    room_db.add("南翼卫生间","WC","toilet",(.44,3.72,1.31,4.74),"N",2.14,ycorr=5.70)
    if level < 2:
        room_db.add("南附体小展室","ANNEX","exhibition",(7.06,17.81,-5.58,2.38),
                    "N",9.87,ycorr=3.52)


KITS = {
    "office": office, "reception": lambda b,r,bd,z: office(b,r,bd,z,True), "piano": piano_room,
    "workshop": studio, "lab": lambda b,r,bd,z: studio(b,r,bd,z,True),
    "exhibition": exhibition, "seminar": meeting, "store": stockroom, "toilet": toilet,
    "auditorium": auditorium, "electric_piano": electric_room, "rehearsal": ensemble,
    "recording": recording, "control": control_room,
}


class Rooms:
    def __init__(self,b,level):
        self.b,self.level = b,level
        self.z=Z[level]
        self.height=(Z[level+1] if level+1<len(Z) else WALL_TOP)-self.z-.245
        self.seen=set()

    def add(self,name,code,use,bounds,door,station=None,*,omit=(),ycorr=None,xcorr=None,
            sources=None,state="inferred",secondary=None,observe=None,fixture=True,gallery_window=None,rehearsal_lights=(),**extras):
        a,c,y1,y2=bounds
        level,z=self.level,self.z
        row=self.b.room(name,code,use,level,bounds,sources or ("SET104",),state,primary_door_side=door,**extras)
        edges={"W":((a,y1),(a,y2),(-1,0),y1), "E":((c,y1),(c,y2),(1,0),y1),
               "S":((a,y1),(c,y1),(0,-1),a), "N":((a,y2),(c,y2),(0,1),a)}
        for face,(p,q,out,baseline) in edges.items():
            key=tuple(round(value,4) for pt in (p,q) for value in pt)
            if face in omit or key in self.seen:
                continue
            self.seen.add(key)
            frame=Frame(p,q,out)
            slots=[]
            if face == door:
                positions=(station,secondary) if secondary is not None else (station,)
                slots=[Aperture(t-baseline-.515,t-baseline+.515,z,z+2.13) for t in positions]
            if observe==face:
                slots.append(Aperture(1.18,3.68,z+1.02,z+2.17))
            chamber_windows=[]
            if rehearsal_lights and face=="N":
                chamber_windows=[Aperture(left-baseline,right-baseline,z+.86,z+2.44)
                                  for left,right in rehearsal_lights]
                slots.extend(chamber_windows)
            opening=None
            if gallery_window and face=="S":
                left,right=gallery_window
                opening=Aperture(left-baseline,right-baseline,z+.89,z+1.43)
                slots.append(opening)
            wall=wall_surface(frame,z,z+self.height,.136,slots,material="wall",out=.068)
            ident=row["id"]+"-PARTITION-"+face
            self.b.piece(ident,wall,"wall",row["level"],"inferred",PLAN_SOURCE,walk="obstacle",level=level)
            for j,slot in enumerate(slots,1):
                if slot is opening:
                    regular_window(self.b,ident+"-LOW-GALLERY-LIGHT",frame,slot,2,level,
                                   "photo_estimated",("AIR104-21","SET104"))
                elif slot in chamber_windows:
                    regular_window(self.b,ident+f"-REHEARSAL-LIGHT-{j}",frame,slot,3,level,
                                   "photo_estimated",("REH303","SET104"))
                elif slot.bottom > z+.2:
                    regular_window(self.b,ident+"-DOUBLE-OBSERVATION",frame,slot,2,level,
                                   "inferred",("ROOMS104","SET104"))
                else:
                    self.door(row,frame,slot,ident+f"-DOOR-{j}")
                    t=(slot.t1+slot.t2)/2
                    p1=frame.xyz(t,z,-.61)
                    p2=frame.xyz(t,z,.25)
                    p3=(xcorr if xcorr is not None else p2[0], ycorr if ycorr is not None else p2[1],z)
                    path_id=ident+f"-WALK-{j}"
                    self.b.path(path_id,level,[p3,p2,p1],.18)
                    row.setdefault("door_access_paths",[]).append(path_id)
        if fixture:
            KITS[use](self.b,row,bounds,z)
        return row

    def door(self,row,frame,slot,ident):
        m,leaf=Mesh(),Mesh()
        z=self.z
        for a in (slot.t1,slot.t2-.044):
            frame.rect(m,a,a+.044,z,z+2.113,.095,-.091,"frame")
        frame.rect(m,slot.t1,slot.t2,z+2.085,z+2.14,.093,-.089,"frame")
        a,c=slot.t1+.055,slot.t1+.107
        profile=[frame.xyz(a,z+.023,.011),frame.xyz(c,z+.023,-.906),
                 frame.xyz(c,z+2.066,-.906),frame.xyz(a,z+2.066,.011)]
        leaf.extrude(profile, (.032*frame.ux,.032*frame.uy,0),"wood")
        leaf.rod(frame.xyz(c+.032,z+.895,-.874),frame.xyz(c+.033,z+1.098,-.874),.018,"frame",8)
        self.b.piece(ident+"-FRAME",m,"door_frame",row["level"],"inferred",PLAN_SOURCE,
                     walk="obstacle",level=self.level)
        self.b.piece(ident+"-LEAF",leaf,"door",row["level"],"inferred",PLAN_SOURCE,
                     walk="obstacle",level=self.level)

    def wing(self,side,a,c,name,code,use,**extras):
        y1,y2,door,corr=(37.34,42.13,"S",35.99) if side=="N" else (4.11,8.45,"N",9.65)
        entry_at=extras.pop("door_station",a+(c-a)*.46)
        outer=("N",) if side=="N" else ("S",)
        if c>33.50:
            outer=(*outer,"E")
        return self.add(name,code,use,(a,c,y1,y2),door,entry_at,omit=outer,ycorr=corr,**extras)

    def spine(self,a,c,name,code,use):
        self.add(name,code,use,(1.83,4.79,a,c),"E",(a+c)/2,xcorr=GALLERY_CENTER_X)


def build_rooms(b):
    south_standard = {
        0: [(9.15,16.38,"学院接待","S-RECEPTION","reception"),(16.38,24.40,"小型展陈","S-EXHIBIT","exhibition"),
            (24.40,33.59,"教具库","S-STORE","store")],
        3: [(9.22,14.17,"钢琴小课","S-PIANO-1","piano"),(14.17,19.28,"声乐小课","S-VOICE","workshop"),
            (19.28,25.59,"器乐合奏","S-ENSEMBLE","seminar"),(25.59,33.59,"乐器器材间","S-STORE","store")],
        4: [(9.28,15.08,"室内乐排演","S-CHAMBER","piano"),(15.08,21.67,"艺术理论教室","S-THEORY","seminar"),
            (21.67,28.06,"打击乐教具间","S-INSTRUMENTS","store"),(28.06,33.59,"排演准备","S-WORK","workshop")],
        5: [(9.23,15.05,"声乐教研","S-VOICE","office"),(15.05,21.80,"乐谱资料室","S-SCORES","store"),
            (21.80,27.58,"教研小组讨论","S-SEMINAR","seminar"),(27.58,33.59,"琴房","S-PIANO","piano")],
        6: [(9.18,15.43,"录音备用琴房","S-PIANO","piano"),(15.43,21.57,"乐器收藏","S-STORAGE","store"),
            (21.57,27.09,"音乐美学讨论","S-SEMINAR","seminar"),(27.09,33.59,"制作实验辅助","S-LAB","lab")],
    }
    north_standard = {
        0: [(7.45,13.30,"收发和保洁","N-SERVICE","store"),(13.30,24.10,"作品陈列","N-GALLERY","exhibition"),
            (24.10,33.59,"绘画工坊方案","N-WORKSHOP","workshop")],
        1: [(7.40,13.15,"报告厅接待","N-RECEPTION","office"),(13.15,21.70,"排演研讨教室","N-SEMINAR","seminar"),
            (21.70,28.45,"艺术教学","N-PRACTICE","piano"),(28.45,33.59,"器材库","N-STORE","store")],
        3: [(7.47,13.91,"钢琴个别课","N-PIANO-1","piano"),(13.91,19.60,"钢琴小组课","N-PIANO-2","piano"),
            (19.60,26.13,"器乐教室","N-PRACTICE","workshop"),(26.13,33.59,"视唱研讨","N-SEMINAR","seminar")],
        4: [(7.51,14.09,"艺术理论研习","N-SEMINAR","seminar"),(14.09,26.36,"电子音乐制作实验室方案","N-LAB","lab"),
            (26.36,33.59,"教学资料库","N-STORE","store")],
        5: [(7.49,13.75,"教务办公室","N-OFFICE","office"),(13.75,21.42,"会议室","N-MEETING","seminar"),
            (21.42,25.81,"档案","N-ARCHIVE","store")],
    }
    for level in range(len(Z)):
        rooms=Rooms(b,level)
        wing_services(b,level,rooms)
        z=Z[level]
        b.path(f"L{level+1}-NORTH-CORRIDOR",level,[(6.88,35.99,z),(20.0,35.99,z),(33.30,35.99,z)])
        b.path(f"L{level+1}-TOILET-LANDING",level,[(6.25,9.45,z),(4.95,9.45,z),
                                                     (4.95,5.70,z),(2.14,5.70,z)])
        if level < 2:
            b.path(f"L{level+1}-ANNEX-LANDING",level,[(4.95,5.70,z),(4.95,3.52,z),(9.87,3.52,z)])
        if level in (0, 1, 2, 3, 5, 6):
            b.path(f"L{level+1}-WEST-GALLERY",level,[(GALLERY_CENTER_X,SOUTH.landing,z),
                                                    (GALLERY_CENTER_X,NORTH.landing,z)])
        if level == 4:
            b.path("L5-WEST-SOUTH-STOP",level,[(GALLERY_CENTER_X,SOUTH.landing,z),
                                                (GALLERY_CENTER_X,PORTAL_Y-.46,z)])
            b.path("L5-WEST-NORTH-STOP",level,[(GALLERY_CENTER_X,NORTH.landing,z),
                                                (GALLERY_CENTER_X,PORTAL_Y+.46,z)])
            divider = Frame((4.79,PORTAL_Y),(GALLERY_X+.01,PORTAL_Y),(0,1))
            b.piece("L5-CENTRAL-GALLERY-DIVIDER",wall_surface(divider,z,Z[5]-.18,.16,()),
                    "wall", "L5", "inferred", EAST_GALLERY_SOURCES, walk="obstacle", level=level)
        if level==2:
            b.path("L3-SOUTH-CORRIDOR",level,[(8.84,9.49,z),(8.84,10.72,z),(33.28,10.72,z)])
            b.path("L3-SOUTH-STORE-ACCESS",level,[(25.4,10.72,z),(25.4,9.65,z)])
            b.path("L3-303-TO-OPEN-CENTRE",level,[(11.13,10.71,z),(11.13,9.30,z),
                                                 (11.13,7.04,z),(16.80,7.04,z)],.22)
        elif level!=1:
            b.path(f"L{level+1}-SOUTH-CORRIDOR",level,[(8.96,9.49,z),(9.04,9.65,z),(33.28,9.65,z)])
        for a,c,name,code,use in south_standard.get(level,()):
            rooms.wing("S",a,c,name,code,use)
        north_l6_lights={"N-MEETING":(14.16,16.53),"N-ARCHIVE":(24.14,25.40)}
        for a,c,name,code,use in north_standard.get(level,()):
            borrowed_light=north_l6_lights.get(code) if level==5 else None
            rooms.wing("N",a,c,name,code,use,gallery_window=borrowed_light)
        if level==1:
            b.room("西门厅与上下层挑空","FOYER","circulation",1,(1.4,7.9,19.74,26.55))
        if level==1:
            rooms.add("206 报告厅","206","auditorium",(10.23,33.59,4.11,11.16),"W",7.46,
                      omit=("E","N","S"),xcorr=9.24,secondary=9.91,
                      sources=("ROOMS104","AUD206","AUD206-24"),state="documented",capacity=154)
        if level == 2:
            rooms.wing("N",7.51,27.51,"301 电钢琴室","301","electric_piano",
                       state="documented",sources=("ROOMS104","EXAM104"),capacity=40,
                       electric_piano_master=1,electric_piano_student=12,layout_state="inferred")
            rooms.wing("N",27.51,33.59,"乐器及电教器材间","N-STORE","store")
            rooms.add("303 排练厅","303","rehearsal",(9.20,22.90,3.84,10.06),"N",11.13,
                      secondary=22.01,omit=("S",),ycorr=10.72,
                      rehearsal_lights=((12.49,14.76),(16.68,18.62)),state="documented",
                      sources=("ROOMS104","REH303"),capacity=50,layout_state="inferred",
                      modeled_gallery_clear_width_m=1.42)
            rooms.wing("S",22.90,33.59,"排练准备与分谱","S-PREP","store")
        if level==5:
            rooms.wing("N",25.81,33.59,"610 研究生教育办公室","610","office",
                       state="documented",sources=("ROOM610","ARTADDR"))
        if level==6:
            rooms.wing("N",7.49,12.12,"录音运维间","N-SERVICE","store")
            rooms.wing("N",12.12,23.80,"701 录音室","701","recording",sources=("ROOMS104","AUDIO104","SET104"),
                       state="documented",observe="E",door_station=15.12,secondary=16.72,
                           room_number_assignment_state="inferred")
            rooms.wing("N",23.80,33.59,"702 监听控制室","702","control",sources=("ROOMS104","AUDIO104","SET104"),
                       state="documented",door_station=26.37,secondary=30.21,
                           room_number_assignment_state="inferred")
        if level<6:
            for a,c,name,code,use in (
                (12.30,19.29,"南端资料与教具","C-S","store"),
                (26.87,33.96,"北端工作与等候","C-N","seminar"),
            ):
                rooms.spine(a,c,name,code,use)
        if level in (3, 5):
            rooms.spine(19.29,26.87,"中部艺术研习室","C-MIDDLE","seminar")
        if level == 4:
            rooms.spine(19.29,PORTAL_Y,"中部南端艺术研习室","C-MIDDLE","seminar")
            rooms.spine(PORTAL_Y,26.87,"中部北端艺术研习室","C-MIDDLE-N","seminar")
