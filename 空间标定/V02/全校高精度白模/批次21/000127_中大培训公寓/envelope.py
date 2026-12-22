"""Envelope of the photographed building, with individual framed wall openings."""
from dataclasses import dataclass
import math

from geometry import Solid, edge_transform, slab, wall
from layout import BUILDING_PLATE, CORE_L, CORE_N, CORE_R, D, ENTRY, LENGTH, LEVELS, ROOF, NORTH_ROOM_BANDS, SOUTH_ROOM_BANDS

NORTH_VIEW = ("G02", "G04", "G05")
GROUND_VIEW = ("F02", "F03", "F05", "F09")
INTERIOR_USE = ("F01", "G02", "G04")
ENTRY_STAY = ENTRY["公寓门厅"]
ENTRY_DINE = ENTRY["餐饮 101–108"]
ENTRY_WORK = ENTRY["学术／后勤 112、113"]
THICKNESS = .255
FOOT = 14.84

@dataclass(frozen=True)
class Facade:
    id: str
    start: tuple
    end: tuple
    miters: tuple
    title: str

    def along(self, q):
        i = 0 if self.start[1] == self.end[1] else 1
        return abs(q - self.start[i])

    def span(self, lo, hi):
        return sorted((self.along(lo), self.along(hi)))

FACADES = (
    Facade("S", (0., 0.), (LENGTH, 0.), (1, 1), "南面"),
    Facade("E", (LENGTH, 0.), (LENGTH, D), (1, 1), "东端墙"),
    Facade("NE", (LENGTH, D), (CORE_R, D), (1, -1), "北面东翼"),
    Facade("ER", (CORE_R, D), (CORE_R, CORE_N), (-1, 1), "凸芯东返墙"),
    Facade("NC", (CORE_R, CORE_N), (CORE_L, CORE_N), (1, 1), "北凸芯实墙"),
    Facade("WR", (CORE_L, CORE_N), (CORE_L, D), (1, -1), "凸芯西返墙"),
    Facade("NW", (CORE_L, D), (0., D), (-1, 1), "北面西翼"),
    Facade("W", (0., D), (0., 0.), (1, 1), "西端墙"),
)

@dataclass(frozen=True)
class Opening:
    id: str
    left: float
    right: float
    bottom: float
    top: float
    kind: str
    divisions: int
    level: str
    sources: tuple
    state: str

    @property
    def cut(self):
        return self.left, self.right, self.bottom, self.top


def open_on(face, id, lo, hi, floor, lower, upper, kind, divisions, sources, state="inferred"):
    left, right = face.span(lo, hi)
    base = LEVELS[floor-1]
    return Opening(id, left, right, base+lower, base+upper, kind, divisions, f"L{floor}", sources, state)


def openings(face):
    side = face.id
    if side == "NE":
        left, right = ENTRY_DINE-.89, ENTRY_DINE+.89
        yield open_on(face, "shop-west", 34.28, left-.08, 1, .37, 2.56, "store", 5, GROUND_VIEW, "photo_estimated")
        yield open_on(face, "shop-entry", left, right, 1, 0, 2.65, "double", 2, GROUND_VIEW, "photo_estimated")
        yield open_on(face, "shop-east", right+.08, 49.88, 1, .37, 2.56, "store", 6, GROUND_VIEW, "photo_estimated")
    if side == "NC":
        yield open_on(face, "dorm-entry", ENTRY_STAY-.94, ENTRY_STAY+.94, 1, 0, 2.68, "double", 2, ("F01", "F07", "G04"))
        yield open_on(face, "dorm-transom", 24.83, 26.44, 1, 1.06, 2.67, "store", 2, ("F01", "G04"))
    if side == "NW":
        yield open_on(face, "ground-dorm-window", 12.54, 16.27, 1, 1.00, 2.19, "ribbon", 5, ("F01", "G04"))
        yield open_on(face, "office-window-west", .71, 5.12, 1, 1.00, 2.24, "ribbon", 5, ("F06", "G04"))
        yield open_on(face, "office-entry", ENTRY_WORK-.73, ENTRY_WORK+.73, 1, 0, 2.44, "double", 2, ("F06", "G04"))
        yield open_on(face, "office-window-east", 8.26, 11.36, 1, 1.00, 2.24, "ribbon", 4, ("F06", "G04"))
    if side == "S":
        yield open_on(face, "service-exit", 46.19, 47.19, 1, 0, 2.25, "single", 1, ("F03", "F05"))
        yield open_on(face, "aux-exit", 37.48, 38.50, 1, 0, 2.26, "single", 1, ("F01", "G01"))
        for x, name in [(42.84,"dine-side"), (40.85,"dine-light"), (26.94,"store-back"),
                        (21.74,"cleaner-top"), (8.34,"office-south"), (3.54,"meeting-south")]:
            yield open_on(face, name, x-.92, x+.92, 1, 1.0, 2.27, "short", 3, ("F04", "F06"))
    if side in ("NW", "NE"):
        rooms = NORTH_ROOM_BANDS[:2] if side == "NW" else NORTH_ROOM_BANDS[2:]
        for story in range(2, 8):
            for k,(a,b) in enumerate(rooms,1):
                sign = 0.11 if side == "NW" else -0.06
                sep = .5*(a+b)+sign
                for pair,(lo,hi) in enumerate(((a+.43,sep-.12),(sep+.12,b-.43)),1):
                    key = f"L{story}.bay{k}.{pair}"
                    yield open_on(face,key,lo,hi,story,1.03,2.19,"ribbon",4,NORTH_VIEW,"photo_estimated")
    if side == "S":
        for story in range(2,8):
            for k,(a,b) in enumerate(SOUTH_ROOM_BANDS,1):
                sep=.5*(a+b)
                for pair,(lo,hi) in enumerate(((a+.66,sep-.32),(sep+.29,b-.56)),1):
                    yield open_on(face,f"L{story}.room{k}.{pair}",lo,hi,story,1.11,2.17,"ribbon",3,INTERIOR_USE)
            yield open_on(face,f"L{story}.service-sash", 34.62,35.85,story,1.35,2.16,"short",2,INTERIOR_USE)
    if side == "E":
        for story in range(2,8):
            yield open_on(face,f"L{story}.short-upper",1.65,3.36,story,1.36,2.28,"short",3,INTERIOR_USE)
    if side == "W":
        for story in range(2,8):
            yield open_on(face,f"L{story}.landing-west",4.66,6.17,story,1.23,2.16,"short",2,INTERIOR_USE)
    if side == "ER":
        for story in (2,3,4,5,6,7):
            yield open_on(face,f"L{story}.head-slot",11.2,12.45,story,1.47,2.27,"short",2,INTERIOR_USE)
    if side == "WR":
        for story in (3,5,7):
            yield open_on(face,f"L{story}.long-slot",11.93,12.68,story,.83,2.25,"short",1,INTERIOR_USE)


def framed_opening(building, prefix, shape, transform, group):
    left,right,bottom,top=shape.cut
    state,sources=shape.state,shape.sources
    zkerf = .006
    edge = .044 if shape.kind in ("ribbon","short") else .061
    depth = .118
    props={"state":state, "sources":sources, "level":shape.level}
    frame=Solid()
    frame.transformed_box(left+zkerf,left+edge,depth,depth+.068,bottom+zkerf,top-zkerf,"frame",transform)
    frame.transformed_box(right-edge,right-zkerf,depth,depth+.068,bottom+zkerf,top-zkerf,"frame",transform)
    frame.transformed_box(left+edge,right-edge,depth,depth+.068,top-edge,top-zkerf,"frame",transform)
    if shape.kind in ("single","double"):
        building.add(prefix+".frame", "门框双侧及门楣", frame, "door_frame", group, walk="obstacle", **props)
        doors=2 if shape.kind=="double" else 1
        usable=(right-left-2*edge)/doors
        panel=Solid()
        for i in range(doors):
            angle=math.radians(86 if i==0 else 94)
            x_hinge=left+edge+.006 if i==0 else right-edge-.006
            sign=1 if i==0 else -1
            direction=-1 if shape.id=="aux-exit" else 1
            def swing(local_s, t, z):
                return transform(x_hinge+sign*(math.cos(angle)*local_s+t),
                                 depth+.052+direction*math.sin(angle)*local_s,z)
            leaf_end=usable-.024
            for a,b in ((0,.051),(leaf_end-.048,leaf_end)):
                panel.transformed_box(a,b,0,.037,bottom+.015,min(top-.07,bottom+2.18),"frame",swing)
            panel.transformed_box(.052,leaf_end-.049,0,.036,bottom+.017,bottom+.119,"metal" if "metal" in building.material else "frame",swing)
            cap=min(top-.06,bottom+2.20)
            panel.transformed_box(.052,leaf_end-.049,0,.034,cap-.052,cap,"frame",swing)
            panel.transformed_box(.051,leaf_end-.048,.010,.027,bottom+.118,cap-.051,"glass",swing)
            pa=swing(leaf_end-.16,.066,bottom+.88)
            pb=swing(leaf_end-.16,.066,bottom+1.13)
            panel.beam(pa,pb,.015,"rail")
        transom = min(top-.061,bottom+2.23)
        if top-transom>.15:
            panel.transformed_box(left+edge,right-edge,depth+.022,depth+.058,transom,transom+.035,"frame",transform)
            panel.transformed_box(left+edge,right-edge,depth+.024,depth+.041,transom+.036,top-.062,"glass",transform)
        building.add(prefix+".opened", "独立启扇和拉手", panel, "door", group, walk="obstacle", **props)
        return
    frame.transformed_box(left+edge,right-edge,depth,depth+.068,bottom+zkerf,bottom+edge,"frame",transform)
    glass=Solid()
    span=(right-left-2*edge)/shape.divisions
    for n in range(shape.divisions):
        a=left+edge+span*n
        b=a+span
        setback=.028 if n%2 else .043
        glass.transformed_box(a+.016,b-.016,depth+setback,depth+setback+.015,bottom+edge,top-edge,"glass",transform)
        if n:
            frame.transformed_box(a-.015,a+.015,depth+.005,depth+.079,bottom+edge,top-edge,"frame",transform)
        if shape.kind=="store":
            frame.transformed_box(a+.016,b-.016,depth+.012,depth+.077,top-.37,top-.339,"frame",transform)
        if n%2==0 and shape.kind!="store":
            frame.transformed_box(a+.075,a+.092,depth-.004,depth+.038,bottom+.46,bottom+.60,"rail",transform)
    building.add(prefix+".frame","后退框扇、开启分格及拉手",frame,"window_frame",group,walk="obstacle",**props)
    building.add(prefix+".glass","嵌入玻璃",glass,"window",group,walk="obstacle",**props)
    sill=Solid()
    run=right-left
    if run>.30:
        sill.transformed_box(left+.009,right-.009,-.075,depth+.04,bottom-.047,bottom-.011,"soffit",transform)
        sill.transformed_box(left+.009,right-.009,-.076,-.041,bottom-.075,bottom-.044,"reveal",transform)
        building.add(prefix+".sill","独立窗台和垂边",sill,"window_sill",group,**props)


def build_walls(building):
    foundation=slab(BUILDING_PLATE, (),14.63,15.041,"plinth")
    building.add("EX.foot","实体基底",foundation,"foundation","exterior",sources=("G01",))
    for face in FACADES:
        row=list(openings(face))
        material="secondary" if face.id=="NC" else "walls"
        section, at=wall(face.start,face.end,FOOT,ROOF-.20,THICKNESS,[item.cut for item in row],material,face.miters)
        state="photo_estimated" if face.id in ("NC","NW","NE") else "inferred"
        building.add("EX."+face.id+".skin",face.title+"实体墙",section,"wall","exterior",walk="obstacle",
                    state=state,sources=NORTH_VIEW if state=="photo_estimated" else INTERIOR_USE)
        for item in row:
            framed_opening(building,"EX."+face.id+"."+item.id,item,at,"exterior")
        length,_=edge_transform(face.start,face.end)
        if face.id in ("S","NE","NW","E","W"):
            stripe=Solid()
            for z in LEVELS[1:]:
                stripe.transformed_box(.096,length-.098,-.064,-.007,z+.53,z+.61,"soffit",at)
                if face.id in ("NE","NW"):
                    stripe.transformed_box(.085,length-.085,-.042,-.004,z+2.34,z+2.39,"reveal",at)
            building.add("EX."+face.id+".courses","外墙横带叠线",stripe,"stringcourse","exterior",
                        state=state,sources=NORTH_VIEW if state=="photo_estimated" else INTERIOR_USE)
        if face.id=="NC":
            raised=Solid()
            for s0,s1,reach in [(2.18,2.38,.055),(13.66,14.05,.17)]:
                raised.transformed_box(s0,s1,-reach,-.003,15.34,ROOF-.205,"secondary",at)
            building.add("EX.NC.edge-ribs","北凸芯连续薄竖棱",raised,"pilaster","exterior",
                        state="photo_estimated",sources=NORTH_VIEW)

    fascia=Solid()
    fascia.box(34.11,50.07,D+.007,D+.101,17.98,18.36,"secondary")
    fascia.box(34.07,50.11,D+.007,D+.126,18.36,18.42,"soffit")
    fascia.box(34.31,ENTRY_DINE-.96,D+.007,D+.043,15.25,15.59,"plinth")
    fascia.box(ENTRY_DINE+.96,49.94,D+.007,D+.043,15.25,15.59,"plinth")
    building.add("EX.shop.fascia","餐饮门头压线与裙墙",fascia,"stringcourse","exterior",
                state="photo_estimated",sources=GROUND_VIEW)

    # In the aerial view the line of the eaves passes across the two wall returns.
    coping=slab(((-.095,LENGTH+.095,-.095,D+.095),(CORE_L-.095,CORE_R+.095,D+.095,CORE_N+.092)),(),
                ROOF-.205,ROOF,"soffit")
    building.add("RF.plate","连续平屋面及薄檐口",coping,"roof_slab","roof",sources=NORTH_VIEW,walk="support")
    head=Solid()
    head.box(18.13,20.29,12.12,13.92,ROOF,ROOF+1.21,"walls")
    head.box(18.02,20.39,12.03,14.02,ROOF+1.21,ROOF+1.32,"soffit")
    head.box(29.51,31.07,11.42,13.18,ROOF,ROOF+.63,"secondary")
    head.box(29.45,31.13,11.34,13.23,ROOF+.63,ROOF+.75,"soffit")
    building.add("RF.core-equipment","屋面小高体和设备罩",head,"roof","roof",sources=NORTH_VIEW)

    equipment=Solid()
    for u,v in ((23.15,10.22),(24.24,9.63),(25.0,9.39)):
        equipment.box(u-.41,u+.41,v-.32,v+.32,ROOF,ROOF+.14,"concrete")
        equipment.box(u-.34,u+.34,v-.26,v+.26,ROOF+.14,ROOF+.50,"case")
        for i in range(5):
            equipment.box(u-.23,u+.23,v-.265,v-.262,ROOF+.20+.05*i,ROOF+.213+.05*i,"rail")
    for x0,y0 in ((5.4,3.12),(39.15,7.42)):
        equipment.box(x0-.10,x0+.10,y0-.12,y0+.12,ROOF,ROOF+.11,"plinth")
        equipment.beam((x0,y0,ROOF+.1),(x0,y0,ROOF+.78),.043,"steel")
    building.add("RF.devices","屋面设备和接触台座",equipment,"rooftop_equipment","roof",state="inferred",sources=NORTH_VIEW)
    for face in FACADES:
        length,at=edge_transform(face.start,face.end)
        # Corners join on continuous cap strips. The rods are set back from the roof edge.
        cap=Solid()
        cap.transformed_box(.026,length-.026,.057,.267,ROOF,ROOF+.247,"concrete",at)
        cap.transformed_box(.012,length-.012,.039,.283,ROOF+.247,ROOF+.284,"soffit",at)
        building.add("RF."+face.id+".coping",face.title+"矮实护边",cap,"parapet","roof",
                     state="photo_estimated" if face.id in ("NC","NE","NW") else "inferred",sources=NORTH_VIEW)
        rail=Solid()
        corner_start=face.miters[0]*.165
        corner_end=length-face.miters[1]*.165
        for z in (ROOF+.46,ROOF+.707,ROOF+1.02):
            rail.beam(at(corner_start,.165,z),at(corner_end,.165,z),.018,"rail")
        n=max(3,int(length/1.55)+1)
        for i in range(n):
            s=.235+(length-.47)*i/(n-1)
            rail.beam(at(s,.165,ROOF+.284),at(s,.165,ROOF+1.039),.0195,"rail")
            rail.transformed_box(s-.044,s+.044,.122,.21,ROOF+.282,ROOF+.305,"steel",at)
        building.add("RF."+face.id+".guard",face.title+"屋顶细杆和足座",rail,"guardrail","roof",
                     walk="obstacle",state="photo_estimated" if face.id in ("NC","NE","NW") else "inferred",sources=NORTH_VIEW)
