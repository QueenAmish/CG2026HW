"""Nine levels with physical door openings, fixtures and two continuing stair cores."""

import math

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

from zhongwen_base import (
    ACADEMIC, EAVE, FLOORS, FORM, PASSAGE_Y, STAIR_BACK, STAIR_FRONT, STAIR_TURN, STAIR_X,
    X0, X1, Y0, Y1, inset_form, level_ceiling, prism, rectangle, transform_add, tube,
)
from zhongwen_furniture import door_case, furnish


class Room:
    def __init__(self,h,level,n,code,title,kind,heading,a,b,face,depth):
        self.h,self.level,self.n=h,level,n
        self.code,self.title,self.kind=code,title,kind
        self.a,self.b,self.face=a,b,face
        self.width,self.depth=b-a,depth
        self.z=FLOORS[level]; self.ceiling=level_ceiling(n)
        self.heading=heading
        self.documented=code in ("105","201","203","204","206","207","301","305","402","410","505","510",
                                 "601","602","701","805","912","914","ZW-SHIGUAN","L1-FOYER")
        exact={"105":("ZW-CAP","ZW-HALL24","ZW-HALL25"),"206":("ZW-CAP","ZW-206"),"301":("ZW-CAP","ZW-301"),
               "ZW-SHIGUAN":("ZW-CENTENARY","ZW-MUSEUM","ZW-MUSEUM-DESIGN"),
               "L1-FOYER":("ZW-ENTRY","ZW-CENTENARY"),"701":("ZW-ROOMS","ZW-STUDY"),
               "912":("ZW-FLOOR9",),"914":("ZW-WRITING",)}
        self.sources=exact.get(code,ACADEMIC)
        self.arrangement="photo_estimated" if code in ("105","206","301","L1-FOYER") else "inferred"

    def xy(self,u,v,z):
        if self.heading=="N":
            return self.a+u,self.face+v,z
        if self.heading=="S":
            return self.b-u,self.face-v,z
        if self.heading=="W":
            return self.face-v,self.a+u,z
        return self.face+v,self.b-u,z

    def group(self,key,role,*,walk=None,state="inferred",fixture=None):
        raw=self.h.group(f"room.{self.code}.{key}",role,self.sources,state=state,level=self.level,
                         room=fixture,walk=walk)
        return transform_add(raw,self.xy)

    def fixture(self,role,key,state=None,*,walk=None):
        if walk is None and role in ("furniture","equipment"):
            walk="obstacle"
        return self.group(key,role,walk=walk,state=state or self.arrangement,fixture=self.code)

    def fit(self):
        z,w,d = self.z,self.width,self.depth
        top = self.ceiling
        walls=self.group("partition","wall",walk="obstacle")
        # North and west facade openings stay in the envelope. The other partitions remain editable by room.
        for x in (-.045,w-.041):
            rectangle(walls,"plaster",(x,0,x+.083,d),z,top)
            rectangle(walls,"wall_band",(x-.014,0,x+.097,d),z+.009,z+.085,.005)
        loc=2.2 if self.code=="105" else min(w*.34,max(.66,w*.181))
        d_width=1.57 if self.kind=="auditorium" else 1.21 if self.kind in ("conference","museum") else 1.102
        head=z+2.38 if self.code=="105" else z+2.188
        if self.kind!="foyer":
            sleeve=box(0,z,w,top).difference(box(loc,z-.037,loc+d_width,head))
            walls("plaster",prism(sleeve,-.076,.076,"xz",0))
            band=sleeve.intersection(box(0,z+.013,w,z+.093))
            walls("wall_band",prism(band,-.089,.089,"xz",0))
            door= self.group("open_door","door",walk="obstacle")
            door_case(door,loc,loc+d_width,z,head)
            if self.kind in ("auditorium","conference","museum","toilet","service") or (
                self.level in ("L1","L2","L3") and self.heading in ("W","E")):
                rectangle(walls,"plaster",(0,d-.084,w,d),z,top)
        upper=self.group("soffit","ceiling")
        rectangle(upper,"plaster",(.08,.04,w-.08,d-.044),top-.026,top+.018)
        if self.documented and self.kind not in ("foyer",):
            face=self.xy(min(w-.23,loc+d_width+.235),-.105,z+1.61)
            self.h.label(f"ident.{self.code}",self.code if self.code!="ZW-SHIGUAN" else "系史馆",
                         face,.124,{"N":"S","S":"N","E":"W","W":"E"}[self.heading],
                         self.sources,self.level)
        route=furnish(self)
        if self.kind!="foyer":
            center=loc+d_width*.64
            points=[(center,-.70),(center,-.24),(center,.13),(center,route[0][1]),*route]
        else:
            points=route
        distinct=[]
        for x,y in points:
            p=self.xy(x,y,z)
            if not distinct or math.dist(p,distinct[-1])>.02:
                distinct.append(p)
        self.h.path(f"enter_{self.code}",self.level,distinct,.177)
        self.h.room(self.code,self.level,self.title,self.kind,"documented" if self.documented else "inferred")


def south_rooms(h,level,n):
    if n==0:
        program=[
            ("L1-01","会务报到及值班","reception",X0+.20,-10.54),
            ("L1-02","展务整理","archive",-10.53,-3.27),
            ("L1-03","接待与会谈","seminar",3.27,10.07),
            ("L1-04","文印及教务","office",10.08,17.24),
            ("L1-05","来访与会务准备","service",17.28,26.17),
        ]
        Room(h,level,n,"L1-FOYER","一层门厅与百年系史展示","foyer","N",-3.26,3.26,-19.71,4.79).fit()
    elif n==1:
        program=[
            ("203","203 教学研讨室","auditorium",X0+.22,-6.29),
            ("204","204 教学研讨室","auditorium",-6.25,5.68),
            ("ZW-SHIGUAN","二楼中文系系史馆","museum",5.73,26.16),
        ]
    elif n==2:
        program=[
            ("L3-01","语言学习资料","study",X0+.21,-11.20),
            ("L3-02","课题教研组","seminar",-11.18,-5.56),
            ("L3-03","中文信息文献室","archive",-5.52,.0),
            ("L3-04","教研合用办公","office",.037,5.44),
            ("L3-05","语言与文学写作讨论","workshop",5.46,10.72),
            ("L3-06","会议准备与茶水","service",10.75,17.41),
            ("L3-07","教学设备保管","service",17.43,26.14),
        ]
    else:
        bounds=np.linspace(X0+.20,X1-.20,7)
        themes={
          "L4":[("402","系务办公室","office"),("410","行政办公室","office")],
          "L5":[("505","505 研讨与办公","seminar"),("510","510 研究与教学","office")],
          "L6":[("601","601 学术讨论室","seminar"),("602","602 教研室","workshop")],
          "L7":[("701","七楼自习室","study")],
          "L8":[("805","805 教研办公","office")],
          "L9":[("912","912 教研办公室","office"),("914","914 会议室","seminar")],
        }[level]
        complements=(("文献整理","archive"),("课题小组","seminar"),("预约讨论","workshop"),
                     ("教员共享办公","office"),("设备与复印","service"),("资料阅览","study"))
        program=[]
        for j,(x0,x1) in enumerate(zip(bounds,bounds[1:])):
            title,use=complements[(j+n)%6]
            code,title,use=themes[j] if j<len(themes) else (f"{level}-S{j+1:02}",title,use)
            program.append((code,title,use,x0,x1))
    for code,name,kind,a,b in program:
        Room(h,level,n,code,name,kind,"S",a,b,-14.93,4.52).fit()


def north_rooms(h,level,n):
    if n==0:
        rows=[("105","105 讲学厅","auditorium",-16.93,16.93)]
    elif n==1:
        rows=[("201","201 教学空间","auditorium",-16.96,-8.52),
              ("206","206 教学空间","auditorium",-8.49,2.77),
              ("207","207 教学空间","auditorium",2.80,16.99)]
    else:
        rows=[("301","301 会议室","conference",-16.97,.27),("305","305 教学研讨室","auditorium",.31,16.98)]
    for code,name,kind,a,b in rows:
        Room(h,level,n,code,name,kind,"N",a,b,-.14,20.33).fit()
    for side,heading,x in (("W","W",-3.13),("E","E",3.12)):
        uses=(("教学准备","service"),("资料阅览","study"),("事务接待","reception")) if side=="W" else (
            ("洗手间","toilet"),("关联系务与借阅","office"),("学术活动物资","archive"))
        for j,((a,b),(name,kind)) in enumerate(zip(((-10.18,-7.13),(-7.10,-4.08),(-4.05,-1.91)),uses)):
            depth=(8.80 if j<2 else 9.92) if kind!="toilet" else 8.80
            Room(h,level,n,f"{level}-{side}C{j+1:02}",name,kind,heading,a,b,x,depth).fit()
    # The mapped south-east lower return has a usable function at each level.
    Room(h,level,n,f"{level}-AE","设备与文献周转","service","N",18.03,26.17,-12.38,3.58).fit()


def west_wing(h,level,n):
    zones1=[("文字与图像整理","workshop"),("古籍文献讨论","seminar"),("通识资料","study"),("学术资料整理","archive"),
            ("教研办公室","office"),("渠联行政","office")]
    zones2=[("研讨阅览","seminar"),("个人教研","office"),("学术小组办公","office"),("共享写作","workshop"),
            ("语言文献复印","service"),("教研阅读","study")]
    bounds=np.linspace(-4.57,Y1-.38,7)
    for j,(a,b) in enumerate(zip(bounds,bounds[1:])):
        for heading,x,d,zones in (("W",-12.72,4.58,zones1),("E",-9.83,4.16,zones2)):
            title,use=zones[(j+n)%len(zones)]
            Room(h,level,n,f"{level}-{heading}{j+1:02}",title,use,heading,a,b,x,d).fit()


def circulation(h):
    z_values=list(FLOORS.items())
    shaft_plan=unary_union([box(a,STAIR_FRONT,b,STAIR_BACK) for a,b in STAIR_X.values()])
    elevator=(.91,3.57,-11.41,-8.77)
    for index,(level,floor) in enumerate(z_values):
        up=z_values[index+1][1] if index+1<len(z_values) else EAVE
        inside=inset_form(index,.090)
        if 0 < index < 6:
            # The lower south classroom walls sit behind the colonnade. Keep floor noses behind their glazing.
            inside=inside.difference(box(-11.85,Y0-.12,11.85,Y0+.956))
        slab=inside.difference(shaft_plan) if index else inside
        shell=h.group(f"structural.{level}.slab","floor",ACADEMIC,level=level,walk="support")
        anchors=shell("floor_tile",prism(slab,floor-.173,floor))
        if index in (0,3,8):
            h.anchors(anchors,(0,len(h.rows[anchors]["vertices"])//2))
        hall_id=f"{level}-CIRC"
        tech=h.group(f"circulation.{level}.fixtures","equipment",ACADEMIC,level=level,room=hall_id,walk="obstacle")
        trans=h.group(f"circulation.{level}.elevator","equipment",ACADEMIC,level=level,room=hall_id,walk="obstacle")
        ceiling=h.group(f"circulation.{level}.soffit","ceiling",ACADEMIC,level=level)
        for x in np.arange(-16.7,25.4 if index<3 else 16.,3.59):
            rectangle(tech,"plaster",(x-.829,PASSAGE_Y-.159,x+.829,PASSAGE_Y+.159),up-.35,up-.274,.018)
            rectangle(tech,"light",(x-.80,PASSAGE_Y-.132,x+.80,PASSAGE_Y+.13),up-.367,up-.348,.007)
        x0,x1,y0,y1=elevator
        # Lift enclosure is kept on the same axis each level, slightly aside the central passage.
        rectangle(trans,"plaster",(x0,y0,x1,y1),floor,up-.168)
        for a,b in ((x0+.371,x0+.414),(x1-.415,x1-.371)):
            rectangle(trans,"stone",(a,y0-.053,b,y0+.012),floor,floor+2.266,.008)
        for a,b in ((x0+.426,(x0+x1)*.5-.015),((x0+x1)*.5+.016,x1-.429)):
            rectangle(trans,"mullion",(a,y0-.046,b,y0-.012),floor+.039,floor+2.237,.013)
        rectangle(trans,"masonry_edge",(x1-.279,y0-.055,x1-.209,y0+.009),floor+1.06,floor+1.266,.009)
        rectangle(ceiling,"plaster",(-16.99,-15.04,26.08 if index<3 else 17.19,-12.69),up-.205,up-.176)
        walkway_right=25.9 if index<3 else 16.67
        h.path(f"main_passage_{level}",level,[(s,PASSAGE_Y,floor) for s in (-16.55,-11.24,-5.0,0.,5.0,11.2,walkway_right)],.278)
        if index<3:
            h.path(f"north_connection_{level}",level,[(-.20,y,floor) for y in (PASSAGE_Y,-11.8,-9.5,-6.36,-3.20,-.84)],.25)
            h.path(f"north_cross_corridor_{level}",level,[(x,-.845,floor) for x in (-16.21,-10.55,0,8.53,16.10)],.213)
            for x in (-11.9,0.,11.91):
                lamps=tech
                rectangle(lamps,"light",(x-.46,-1.42,x+.45,-1.18),up-.36,up-.29,.019)
        else:
            corridor=-11.26
            pts=[(corridor,y,floor) for y in (PASSAGE_Y,-11.80,-8.70,-5.81,-3.42,3.54,8.2,13.27,18.55,20.19)]
            h.path(f"northwest_gallery_{level}",level,pts,.244)
            for y in np.arange(-5,20.,3.75):
                rectangle(tech,"light",(corridor-.183,y-.71,corridor+.187,y+.713),up-.389,up-.281,.014)
        for side,(a,b) in STAIR_X.items():
            middle=(a+b)*.5
            cx1=(a+.104+middle-.081)*.5
            cx2=(middle+.081+b-.104)*.5
            h.path(f"connect_{side}_{level}",level,[(cx1,PASSAGE_Y,floor),(cx1,STAIR_FRONT-.085,floor)],.224)
            rails=h.group(f"stairs.{side}.{level}.guard","railing",ACADEMIC,level=level,walk="obstacle")
            guards=h.group(f"stairs.{side}.{level}.wall_returns","wall",ACADEMIC,level=level,walk="obstacle")
            for x in (a-.039,b+.029):
                rectangle(guards,"plaster",(x-.062,STAIR_FRONT+.029,x+.063,STAIR_BACK+.05),floor,up-.20)
            if index:
                rectangle(guards,"plaster",(a,STAIR_BACK-.016,b,STAIR_BACK+.07),floor,up-.199)
                if side=="east" and index>=3:
                    for x in (a+.033,b-.030):
                        rails("metal",tube([(x,STAIR_FRONT+.046,floor+.949),(x,STAIR_BACK-.079,floor+.949)],.023,12),True)
            if index==len(z_values)-1:
                # Landing gate across the upper end of the unused ascent opening.
                rectangle(guards,"mullion",(a,STAIR_FRONT+.025,middle,STAIR_FRONT+.077),floor,floor+1.04,.008)
                continue
            count=math.ceil((up-floor)*.5/.165)
            stair=h.group(f"stairs.{side}.{level}.treads","stair",ACADEMIC,level=level,walk="support")
            mid=floor+(up-floor)*.5
            fine=(STAIR_TURN-STAIR_FRONT)/count
            points=[(cx1,PASSAGE_Y,floor),(cx1,STAIR_FRONT-.084,floor)]
            top1=[];top2=[]
            for step in range(count):
                y=STAIR_FRONT+fine*step
                top=floor+(mid-floor)*(step+1)/count
                rectangle(stair,"stone",(a+.064,y,middle-.052,y+fine),top-.253,top)
                top1.append((y+fine*.5,top))
                points.append((cx1,y+fine*.5,top))
            rectangle(stair,"stone",(a+.061,STAIR_TURN,b-.067,STAIR_BACK+.016),mid-.254,mid)
            points.extend(((cx1,STAIR_TURN+.32,mid),(cx1,STAIR_BACK-.44,mid),
                           (cx2,STAIR_BACK-.44,mid),(cx2,STAIR_TURN+.32,mid)))
            for step in range(count):
                y=STAIR_TURN-fine*step
                top=mid+(up-mid)*(step+1)/count
                rectangle(stair,"stone",(middle+.052,y-fine,b-.061,y),top-.253,top)
                top2.append((y-fine*.5,top))
                points.append((cx2,y-fine*.5,top))
            points.extend(((cx2,STAIR_FRONT-.093,up),(cx2,PASSAGE_Y,up)))
            h.path(f"climb_{side}_{level}_{z_values[index+1][0]}",level,points,.244)
            for x,tops in ((a+.106,top1),(b-.104,top2)):
                rail=[(x,y,z+.949) for y,z in tops]
                rails("metal",tube(rail,.025,12),True)
                for y,z in tops[1::3]:
                    rails("metal",tube([(x,y,z),(x,y,z+.957)],.019,10),True)
            for x,tops in ((middle-.103,top1),(middle+.103,top2)):
                r=[(x,y,z+.941) for y,z in tops]
                rails("metal",tube(r,.024,11),True)
                for y,z in tops[1::3]:
                    rails("metal",tube([(x,y,z),(x,y,z+.946)],.018,10),True)
        h.room(hall_id,level,"公共通廊、双楼梯与电梯前室","circulation")


def interiors(h):
    circulation(h)
    for i,level in enumerate(FLOORS):
        south_rooms(h,level,i)
        if i<3:
            north_rooms(h,level,i)
        else:
            west_wing(h,level,i)
