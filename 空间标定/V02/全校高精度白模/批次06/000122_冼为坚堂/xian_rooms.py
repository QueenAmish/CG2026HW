"""Furnished conference and teaching rooms with portable chronological evidence."""

import math
import sys

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.affinity import translate
from shapely.ops import unary_union

from xian_base import (
    ACADEMIC, CAPACITIES, E, FLOORS, FORM, HERE, KNEE, N, PHOTOS, PROGRAM, ROOF, S, SW, W,
    across, eased_box, loft, prism, rectangle, transformed, tube,
)
from xian_exterior import windows_along

sys.path.insert(0,str(PROGRAM/"批次05/000070_中文堂"))
from zhongwen_furniture import computer, cupboard, desk, door_case, screen, seat

MAIN_Y=-.49
WEST_BRANCH=-28.36


class Room:
    def __init__(self,h,level,i,code,name,kind,heading,a,b,face,depth,door_u=None):
        self.h,self.level,self.code,self.name,self.kind=h,level,code,name,kind
        self.dir,self.a,self.b,self.face=heading,a,b,face
        self.w,self.d=b-a,depth
        self.z=FLOORS[level]
        self.ceil=([*FLOORS.values(),ROOF][i+1])-.195
        self.door_u=door_u
        exact={"LECTURE":("XW-CAP","XW-HALL24","XW-EVENT"),
               "111":("XW-CAP","XW-INNER"),"112":("XW-CAP","XW-INNER"),"117":("XW-CAP","XW-EVENT"),
               "203":("XW-203","XW-EVENT"),"L3-CONFERENCE":("XW-CAP3","XW-INNER")}
        self.sources=exact.get(code,ACADEMIC)
        self.documented=code in exact

    def pose(self,u,v,z):
        if self.dir=="N": return (self.a+u,self.face+v,z)
        if self.dir=="S": return (self.b-u,self.face-v,z)
        if self.dir=="W": return (self.face-v,self.a+u,z)
        return (self.face+v,self.b-u,z)

    def item(self,kind,name,*,fixture=True,walk=None,state="inferred"):
        if walk is None and kind in {"wall","door","equipment","furniture"}:
            walk="obstacle"
        return transformed(self.h.group(f"room.{self.code}.{name}",kind,self.sources,
                                        level=self.level,room=self.code if fixture else None,walk=walk,state=state),self.pose)

    def build(self):
        x=self.w; z=self.z; d=self.d; top=self.ceil
        start=self.door_u if self.door_u is not None else min(1.19,.23*x)
        wdoor=1.53 if self.kind in ("auditorium","conference") else 1.103
        head=z+(2.33 if self.kind=="auditorium" else 2.155)
        pn=box(0,z,x,top).difference(box(start,z-.08,start+wdoor,head))
        walls=self.item("wall","partitions",fixture=False)
        walls("plaster",prism(pn,-.075,.075,"xz"))
        skirt=pn.intersection(box(0,z+.018,x,z+.092))
        walls("warm_stone",prism(skirt,-.096,.095,"xz"))
        for j,u in enumerate((-.041,x-.046)):
            if self.code in ("LECTURE","L3-CONFERENCE"):
                a,b,wide,n,lo=(W,E,.28,13,.90) if j==0 else (KNEE,E,.35,11,.82)
                win=windows_along(a,b,z+lo,min(z+2.29,top-.12),0,wide,n)
                full=box(0,z,d,top)
                cut=unary_union([translate(item,xoff=-self.face) for item in win])
                walls("plaster",prism(full.difference(cut),-.006,.098,"yz",u))
            else:
                rectangle(walls,"plaster",(u,0,u+.082,d),z,top)
            rectangle(walls,"warm_stone",(u-.014,.06,u+.095,d-.03),z+.008,z+.079,.006)
        if self.kind!="auditorium" and (self.kind in ("conference","restroom","store") or self.dir in ("E","W")):
            rectangle(walls,"plaster",(0,d-.083,x,d),z,top)
        soffit=self.item("ceiling","ceiling",fixture=False)
        rectangle(soffit,"plaster",(.029,.027,x-.028,d-.044),top-.022,top+.018)
        if self.documented:
            bet=self.pose(min(x-.16,start+wdoor+.244),-.111,z+1.59)
            title={"LECTURE":"讲学厅","L3-CONFERENCE":"会议室"}.get(self.code,self.code)
            self.h.label(f"ident.{self.code}",title,bet,.134,{"N":"S","S":"N","E":"W","W":"E"}[self.dir],self.sources,self.level)
        if self.code in CAPACITIES:
            tail=schoolroom(self)
        else:
            tail=other_furniture(self)
        opened=self.item("door","open_door",fixture=False)
        if tail[0][0]<start:
            fit=opened
            def reflected(material,mesh,smooth=False):
                verts=[(start*2+wdoor-x,v,k) for x,v,k in mesh["vertices"]]
                return fit(material,{"vertices":verts,"faces":[face[::-1] for face in mesh["faces"]]},smooth)
            opened=reflected
        door_case(opened,start,start+wdoor,z,head)
        lights(self)
        door_x=start+wdoor*.654
        door_y=tail[0][1]
        line=[(door_x,-.70),(door_x,-.36),(door_x,.24),(door_x,door_y),*tail]
        pts=[]
        for u,v in line:
            q=self.pose(u,v,z)
            if not pts or math.dist(q,pts[-1])>.021:pts.append(q)
        self.h.path(f"door_to_function_{self.code}",self.level,pts,.179)
        self.h.room(self.code,self.level,self.name,self.kind,"documented" if self.documented else "inferred")


def lights(room):
    add=room.item("equipment","interior_lighting")
    z=room.ceil-.092
    if room.code=="LECTURE":
        for x in np.linspace(1.31,room.w-1.31,7):
            rectangle(add,"plaster",(x-.22,1.77,x+.219,room.d-1.33),z-.040,z+.064,.014)
            for start in np.arange(2.10,room.d-2.36,2.91):
                end=min(start+2.75,room.d-1.70)
                rectangle(add,"metal",(x-.080,start,x+.082,end),z-.053,z-.032,.010)
                rectangle(add,"light",(x-.058,start+.016,x+.059,end-.015),z-.063,z-.051,.004)
        for side in (1.,room.w-1.):
            for y in np.arange(1.5,room.d-.82,2.35):
                rectangle(add,"limestone",(side-.435,y-.069,side+.432,y+.068),z-.095,z-.021,.014)
                rectangle(add,"light",(side-.389,y-.058,side+.389,y+.061),z-.103,z-.092,.004)
        for x in (room.w*.35,room.w*.65):
            for y in np.arange(2.35,room.d-3,3.52):
                rectangle(add,"limestone",(x-.331,y-.38,x+.331,y+.38),z-.045,z+.036,.021)
                rectangle(add,"light",(x-.300,y-.350,x+.300,y+.349),z-.052,z-.040,.012)
        return
    for x in np.linspace(room.w*.21,room.w*.78,max(1,round(room.w/3.5))):
        for y in np.linspace(room.d*.22,room.d*.72,max(1,round(room.d/3.6))):
            rectangle(add,"metal",(x-.467,y-.107,x+.467,y+.107),z-.049,z+.035,.009)
            rectangle(add,"light",(x-.436,y-.079,x+.435,y+.078),z-.056,z-.044,.005)


def padded_lecture_seat(add,x,y,z):
    """Shaped back, upholstered flip seat, steel bracket and arm caps."""
    rectangle(add,"metal",(x-.105,y-.092,x+.106,y+.087),z,z+.034,.020)
    rectangle(add,"metal",(x-.047,y-.051,x+.046,y+.052),z+.026,z+.416,.008)
    rectangle(add,"metal",(x-.193,y-.032,x+.194,y+.063),z+.369,z+.441,.012)
    rectangle(add,"wall_band",(x-.204,y-.174,x+.203,y+.162),z+.410,z+.449,.021)
    rectangle(add,"upholstery",(x-.205,y-.168,x+.204,y+.169),z+.439,z+.495,.038)
    rings=[]
    for h,dy,rx,t in ((.484,-.154,.181,.040),(.535,-.168,.206,.051),(.608,-.189,.222,.070),
                      (.774,-.217,.228,.072),(.856,-.235,.218,.066),(.895,-.244,.193,.044),
                      (.909,-.245,.167,.030)):
        corner=min(.035,t*.32)
        a,b,c,d=x-rx,y+dy-t*.5,x+rx,y+dy+t*.5
        rings.append([(u,v,z+h) for u,v in ((a+corner,b),(c-corner,b),(c,b+corner),(c,d-corner),
                                             (c-corner,d),(a+corner,d),(a,d-corner),(a,b+corner))])
    add("upholstery",loft(rings),True)
    for s in (-1,1):
        a=x+s*.226
        rectangle(add,"metal",(a-.014,y-.141,a+.014,y-.111),z+.404,z+.599,.009)
        rectangle(add,"oak",(a-.031,y-.145,a+.031,y+.129),z+.584,z+.625,.015)
        across(add,"metal",(a-.034,y+.033,z+.418),(a+.034,y+.033,z+.418),.029,12)


def lecture(room):
    w,d,z=room.w,room.d,room.z
    seats=[np.linspace(1.18,2.88,4), np.linspace(4.17,w-4.15,6),np.linspace(w-2.86,w-1.18,4)]
    ys=np.linspace(3.04,min(d-6.31,20.04),15)
    tiers=np.array([z+.050*(len(ys)-i) for i in range(len(ys))])
    breaks=[ys[0]-.58,*((ys[:-1]+ys[1:])*.5),ys[-1]+.674]
    seating_deck=room.item("floor","raked_seating_and_aisles",walk="support",state="photo_estimated")
    for i,(a,b) in enumerate(zip(breaks,breaks[1:])):
        rectangle(seating_deck,"floor_tile",(.879,a,w-.879,b),z-.002,tiers[i])
    stair_end=breaks[0]
    first_stair=1.292
    climb=[]
    center=(seats[0][-1]+seats[1][0])*.5
    for i,(a,b) in enumerate(zip(np.linspace(first_stair,stair_end,6),np.linspace(first_stair,stair_end,6)[1:])):
        top=z+(tiers[0]-z)*(i+1)/5
        rectangle(seating_deck,"stone",(center-.57,a,center+.57,b),z-.002,top)
        climb.append((center,(a+b)*.5,top))
    stops=[(center,1.108,z),*climb,*[(center,y,float(t)) for y,t in zip(ys,tiers)],
           (center,breaks[-1]+.075,z),(center,21.44,z)]
    room.h.path("lecture_actual_stepped_central_aisle","L1",[room.pose(*p) for p in stops],.233)
    for current,y in enumerate(ys):
        for n,x in enumerate(np.concatenate(seats)):
            i=current*14+n+1
            padded_lecture_seat(room.item("furniture",f"seat.{i:03}"),x,y,tiers[current])
    stage=room.item("floor","platform",walk="support",state="photo_estimated")
    at=min(d-4.62,22.80); edge=d-.44
    rim=[(x,at+.36-.47*math.sin(math.pi*(x-1.25)/(w-2.52))) for x in np.linspace(1.25,w-1.27,47)]
    form=Polygon([*rim,(w-1.27,edge),(1.25,edge)])
    stage("floor_tile",prism(form,z+.002,z+.243))
    for x in (1.55,w-2.05):
        rectangle(stage,"limestone",(x,at-.32,x+.52,at+.062),z,z+.123,.014)
    front=room.item("equipment","projector_and_screen",state="photo_estimated")
    flat=room.item("furniture","first_row_captioned_tables",state="photo_estimated")
    ty=ys[-1]+.406
    for a,b in ((1.045,2.88),(4.06,5.85),(6.072,7.90),(w-2.90,w-1.049)):
        desk(flat,(a+b)*.5,ty,tiers[-1],b-a,.422)
        rectangle(flat,"oak",(a+.038,ty+.144,b-.037,ty+.202),tiers[-1]+.065,tiers[-1]+.717,.012)
    screen(front,w*.139,w*.855,d-.472,z+.739,height=min(1.825,room.ceil-z-1.12))
    for x in (1.47,w-1.47):
        rectangle(front,"mullion",(x-.251,d-.86,x+.25,d-.53),z+.77,z+2.45,.032)
        for p in np.arange(z+.955,z+2.414,.102):
            rectangle(front,"metal",(x-.211,d-.887,x+.212,d-.861),p,p+.024,.004)
    x=w*.28;y=d-2.37
    rectangle(front,"oak",(x-.375,y-.315,x+.372,y+.315),z+.243,z+1.23,.029)
    rectangle(front,"oak",(x-.546,y-.373,x+.545,y+.374),z+1.22,z+1.31,.038)
    across(front,"metal",(x+.11,y+.12,z+1.31),(x+.11,y+.141,z+1.51),.016)
    across(front,"metal",(x+.11,y+.141,z+1.51),(x+.08,y-.017,z+1.54),.016)
    av=room.item("equipment","overhead_projection",state="inferred")
    ring_z=room.ceil-.515
    across(av,"metal",(w*.5,16.2,ring_z),(w*.5,16.2,room.ceil),.029)
    rectangle(av,"limestone",(w*.5-.198,16.02,w*.5+.198,16.38),ring_z-.106,ring_z+.025,.021)
    rectangle(av,"mullion",(w*.5-.104,16.368,w*.5+.096,16.435),ring_z-.080,ring_z+.006,.014)
    side=room.item("equipment","acoustic_wall_panels",state="photo_estimated")
    for u,sign in ((.18,1),(w-.18,-1)):
        for y in np.arange(3.14,d-2.08,3.83):
            rectangle(side,"warm_stone",(u-.042,y-.602,u+.046,y-.198),z+.057,room.ceil-.150,.012)
            for y2 in np.arange(y+.71,y+1.092,.041):
                width=.021+((int(y2*100))%3)*.003
                tube_axis=u+.038*math.sin((y2-y)*82+.3*sign)
                across(side,"fabric",(tube_axis,y2,z+.123),(tube_axis,y2,room.ceil-.248),width,10)
            across(side,"metal",(u,y+.68,room.ceil-.241),(u,y+1.13,room.ceil-.241),.019,12)
    h=room.h
    h.inventory[room.code]={"installed_seats":210,"rows":15,"banks":[4,6,4],"source":"XW-CAP"}
    for name,x,door in (("north",.606,.982),("south",w-.606,w-.96)):
        points=[(w*.5,1.14),(x,1.14),(x,8.3),(x,14.4),(x,21.2),(x,d-.72),(door,d-.49)]
        h.path("to_stage_service_"+name,"L1",[room.pose(a,b,z) for a,b in points],.179)
    return [(center,1.108)]


def schoolroom(room):
    w,d,z=room.w,room.d,room.z
    if room.code=="LECTURE":
        return lecture(room)
    nrow,nper={"111":(4,13),"112":(5,6),"117":(4,15),"L3-CONFERENCE":(6,10)}[room.code]
    rows=np.linspace(1.34 if d<8 else 2.40,d-1.28 if d<8 else d-4.04,nrow)
    left=nper//2
    seats=np.r_[np.linspace(.49,w*.5-.648,left),np.linspace(w*.5+.654,w-.51,nper-left)]
    body=room.item("furniture","interpretation_and_tables")
    n=0
    for row,y in enumerate(rows):
        for k,x in enumerate(seats):
            n+=1
            if n>CAPACITIES[room.code]:continue
            if k<left:
                pitch=(seats[left-1]-seats[0])/max(1,left-1)
            else:
                pitch=(seats[-1]-seats[left])/max(1,nper-left-1)
            ww=min(.537,pitch-.028)
            seat(room.item("furniture",f"seat.{n:03}"),x,y,z,width=ww)
            desk(body,x,y+.341,z,min(.58,pitch-.024),.25)
    av=room.item("equipment","multimedia_wall")
    screen(av,w*.18,w*.82,d-.217,z+.993,height=min(1.15,room.ceil-z-1.214))
    for x in (w*.118,w*.886):
        rectangle(av,"oak",(x-.245,d-.59,x+.245,d-.173),z+.010,z+1.13,.035)
        rectangle(av,"metal",(x-.166,d-.612,x+.164,d-.561),z+.70,z+.97,.011)
    if d>8:
        x=w*.21;y=d-1.29
        desk(body,x,y,z,1.28,.62,drawers=True)
        computer(body,x,y,z)
        for x in (w*.37,w*.63):
            cupboard(body,x-.53,x+.52,d-.39,.294,z,books=True,top=1.21)
    room.h.inventory[room.code]={"installed_seats":CAPACITIES[room.code],"rows":nrow,
                                 "source":"XW-CAP3" if room.code=="L3-CONFERENCE" else "XW-CAP"}
    return [(w*.5,.89),(w*.5,d-.91 if d<8 else d-2.38)]


def other_furniture(room):
    w,d,z=room.w,room.d,room.z
    main=room.item("furniture","functional_joinery")
    if room.kind=="restroom":
        for x in np.linspace(.72,w-.73,max(1,int(w/1.2))):
            oval=Point(x,d-.887).buffer(.204,quad_segs=18)
            main("limestone",prism(oval.difference(Point(x,d-.91).buffer(.136,quad_segs=16)),z+.268,z+.462))
            rectangle(main,"limestone",(x-.213,d-.629,x+.218,d-.27),z+.012,z+.764,.037)
            rectangle(main,"warm_stone",(x+.432,d-1.5,x+.47,d-.193),z+.025,z+2.06,.008)
        for x in np.linspace(.66,w-.65,max(1,int(w/1.5))):
            b=Point(x,d-2.32).buffer(.15,quad_segs=16)
            main("stone",prism(b.difference(Point(x,d-2.32).buffer(.107,quad_segs=16)),z+.83,z+.895))
            rectangle(main,"oak",(x-.25,d-2.58,x+.243,d-2.08),z+.066,z+.825,.013)
        return [(min(w*.49,max(.44,w-.45)),.84),(w*.50,min(1.43,d*.31))]
    if room.kind in ("seminar","study","archive"):
        c=w*.50
        v=max(2.47,d*.60)
        size=min(w*.61,3.99)
        desk(main,c,v,z,size,min(.82,d*.24),drawers=room.kind=="archive")
        for j,x in enumerate(np.linspace(c-size*.35,c+size*.35,max(2,min(5,int(size/.62))))):
            for sign in (-1,1):
                seat(room.item("furniture",f"discussion.{j}.{sign}"),x,v+sign*.646,z,angle=0. if sign<0 else math.pi)
            rectangle(main,"paper",(x-.123,v-.115,x+.126,v+.114),z+.755,z+.779,.012)
        if d-v>1.17:
            cupboard(main,.38,w-.39,d-.189,.32,z,books=True,top=1.65)
    elif room.kind=="store":
        for x in np.linspace(.65,w-.62,max(1,int(w/1.5))):
            cupboard(main,x-.448,x+.448,d-.212,.441,z,books=False)
        x=w*.56
        desk(main,x,d*.63,z,min(1.2,w*.41),.55,drawers=True)
        rectangle(main,"metal",(x-.30,d*.63-.19,x+.29,d*.63+.17),z+.755,z+1.065,.023)
    else:
        for j,x in enumerate(np.linspace(w*.27,w*.72,2 if w>4.1 else 1)):
            y=d-(1.04+j*.24)
            desk(main,x,y,z,min(1.24,w*.44),.613,drawers=True)
            computer(main,x,y,z)
            seat(room.item("furniture",f"office_chair.{j}"),x,y-.67,z,width=.523)
        cupboard(main,.34,min(2.7,w-.37),d-.25,.32,z,books=room.kind!="service")
    return [(w*.5,.83),(w*.5,min(1.39,d*.31))]


def rooms(h):
    for i,level in enumerate(FLOORS):
        if i==0:
            specs=[
                ("111","111 多媒体室","classroom","N",-29.45,-20.20,.839,5.04,None),
                ("117","117 多媒体室","classroom","N",-20.10,-8.42,.839,5.04,None),
                ("L1-STAGE-PREP","会务及会议设备","store","N",-8.36,-3.05,.839,5.04,None),
                ("112","112 多媒体室","classroom","S",-29.49,-22.09,-6.82,6.30,5.45),
                ("LECTURE","一楼讲学厅","auditorium","E",-5.98,5.92,-2.88,27.14,5.45),
                ("L1-AV","讲学厅音视频控制","store","E",.04,5.91,24.26,5.33,.25),
                ("L1-CHEST","舞台物资","store","E",-5.96,-.04,24.26,5.33,4.18),
            ]
        elif i==1:
            north=[("203","203 学术研讨","seminar"),("L2N2","基础学科学组办公","office"),("L2N3","报告与资料阅览","study"),
                   ("L2N4","课题研究","office"),("L2N5","研究通讯与资料","archive"),("L2N6","会务讨论","seminar"),
                   ("L2N7","小组合作","office"),("L2N8","教师及秘书办公","office")]
            edges=[-29.52,-22.92,-16.05,-9.29,-2.72,4.71,12.55,21.25,29.67]
            specs=[(c,t,u,"N",a+.030,b-.030,.86,5.064,None) for (c,t,u),a,b in zip(north,edges,edges[1:])]
            specs.extend(south_services(level,False))
        else:
            north=[("L3N1","研究交流与读书","study"),("L3N2","学术会务","office"),
                   ("L3N3","交流与会议秘书","office"),("L3N4","研究成果展示与资料","archive"),("L3N5","事务办公","office")]
            edges=[-29.57,-22.84,-15.94,-9.31,-2.87,2.62]
            specs=[(c,t,u,"N",a+.035,b-.027,.88,5.039,None) for (c,t,u),a,b in zip(north,edges,edges[1:])]
            specs.extend(south_services(level,True))
            specs.append(("L3-CONFERENCE","三楼会议室","conference","E",-5.97,5.925,2.79,26.82,5.45))
        for spec in specs:
            Room(h,level,i,*spec).build()


def south_services(level,limited):
    rooms=[
        (f"{level}STUDY","研讨与交换资料","seminar","S",-21.58,-15.38,-1.76,4.16,None),
        (f"{level}STORAGE","书刊和会议设备","store","S",-15.27,-10.67,-1.76,4.16,None),
        (f"{level}WC","公共洗手与维护","restroom","S",-10.57,-7.84,-1.76,4.16,None),
        (f"{level}W-ANNEX","专业文献阅览","study","S",-29.53,-22.05,-6.82,6.22,5.48),
    ]
    if not limited:
        bounds=[-2.81,4.48,12.01,20.16,29.54]
        uses=[("物理论文讨论","seminar"),("授课与演示设备","store"),("学术资料档案","archive"),("合作研究办公室","office")]
    else:
        bounds=[-2.71,2.57]
        uses=[("会议准备与出版","store")]
    for k,((name,use),a,b) in enumerate(zip(uses,bounds,bounds[1:])):
        rooms.append((f"{level}S{k+1}",name,use,"S",a+.025,b-.025,-1.765,4.15,None))
    return rooms
