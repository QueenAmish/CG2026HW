"""Xichang Hall-specific interiors: main courtyard entry, lecture rooms, and the fifth-floor archive."""
import math

from metric_geometry import Face, MeshBuffer, Port
from settings_071 import EAST_STAIR, ENTRY, FLOORS, WEST_STAIR, level, put


def chair(q,x,y,z,theta=0,lecture=False):
    obj=MeshBuffer()
    depth=.504 if lecture else .45
    obj.cushion(0,0,z+.416,z+.503,.497,depth,.073,"fabric" if lecture else "floor_alt")
    if lecture:
        for s in (-.229,.229):
            obj.box(s-.026,s+.026,-.209,.199,z+.01,z+.059,"metal")
            obj.box(s-.018,s+.018,-.155,-.096,z+.039,z+.713,"post")
            obj.cushion(s,-.055,z+.647,z+.712,.094,.347,.027,"panelling")
        obj.cushion(0,-.212,z+.467,z+1.052,.467,.133,.060,"fabric_shadow")
        obj.cushion(0,-.125,z+.551,z+.992,.437,.04,.017,"fabric")
    else:
        for s in (-.171,.171):
            for t in (-.162,.162):
                obj.tube([(s*1.10,t*1.12,z+.008),(s,t,z+.467)],.020,"post",11)
            obj.tube([(s,-.141,z+.421),(s*1.09,-.227,z+.91)],.021,"frame",11)
        obj.cushion(0,-.226,z+.663,z+.919,.426,.073,.028,"lining")
    a,c=math.cos(theta),math.sin(theta)
    q.merge(obj,lambda u,v,h:(x+u*a-v*c,y+u*c+v*a,h))


def folding_table(q,x,y,z,w,d):
    q.cushion(x,y,z+.712,z+.767,w,d,.041,"panelling")
    for xx in (x-w*.435,x+w*.435):
        q.box(xx-.033,xx+.033,y-d*.40,y+d*.40,z+.025,z+.085,"metal")
        q.tube([(xx,y,z+.064),(xx,y,z+.734)],.023,"post",10)
        for yy in (y-d*.375,y+d*.375):
            q.circle(xx,yy,z+.005,z+.043,.029,"frame",11)
    q.box(x-w*.424,x+w*.424,y+d*.381,y+d*.413,z+.408,z+.711,"lining")


def fixture(b,key,room,mesh,source="XC-INF",role="furniture",blocking="obstacle"):
    data=b.room_index[room]
    put(b,key,mesh,role,source,data["level"],blocking,room)


def wall_segment(b, key, a,c,z,top,floor, door=None,source="XC-INF"):
    f=Face(a,c)
    aperture=[] if door is None else [Port(door-.61,door+.61,z,z+2.22)]
    if aperture and (aperture[0].left<=.08 or aperture[0].right>=f.length-.08):
        raise ValueError((key,door,f.length))
    q=f.wall(z,top,.175,aperture)
    put(b,key,q,"wall",source,floor,"obstacle")
    if door is not None:
        q, hardware=MeshBuffer(),MeshBuffer()
        p=aperture[0]
        for t in (p.left-.075,p.right-.018):
            f.band(q,t,t+.077,z,p.head+.089,-.021,.225,"frame")
        f.band(q,p.left-.075,p.right+.076,p.head-.029,p.head+.092,-.027,.224,"frame")
        f.band(hardware,p.left+.019,p.left+.082,z+.014,p.head-.074,.121,1.135,"panelling")
        f.band(hardware,p.left+.026,p.left+.092,z+.81,z+.852,.984,1.186,"metal")
        put(b,key+"-frame",q,"door_frame",source,floor,"obstacle")
        put(b,key+"-leaf-and-lever",hardware,"door",source,floor,"obstacle")


def room_shell(b,name,n,rect,side,station,source,omit=()):
    x0,y0,x1,y1=rect
    shape=((x0,y0),(x1,y0),(x1,y1),(x0,y1))
    labels=("S","E","N","W")
    for i,(a,c) in enumerate(zip(shape,shape[1:]+shape[:1])):
        k=labels[i]
        if k in omit:
            continue
        door=None
        if k==side:
            door=station-x0 if k=="S" else x1-station if k=="N" else station-y0 if k=="E" else y1-station
        wall_segment(b,f"{name}-inner-{k}",a,c,FLOORS[n],FLOORS[n]+2.97,level(n),door,source)


def record_room(b,id,n,label,use,rect,source,side,station,omit=(),documented=False,gate=True):
    b.room(id,level(n),label,use,rect,"documented_use_approximate_location" if documented else "inferred")
    b.room_index[id]["source_id"]=source
    room_shell(b,id,n,rect,side,station,source,omit)
    if gate:
        x0,y0,x1,y1=rect
        if side=="S":
            points=[(station,y0-.95),(station,y0+.39),(station,y0+1.14)]
        elif side=="N":
            points=[(station,y1+.74),(station,y1-.40),(station,y1-1.20)]
        elif side=="E":
            points=[(x1+1.12,station),(x1-.36,station),(x1-1.10,station)]
        else:
            points=[(x0-1.12,station),(x0+.36,station),(x0+1.11,station)]
        b.path(id+" doorway",level(n),[(x,y,FLOORS[n]) for x,y in points],.115)


def teaching(b,id,rect,z,capacity,source,conference=False,wide=False):
    x0,y0,x1,y1=rect
    q=MeshBuffer()
    width=x1-x0
    depth=y1-y0
    columns=10 if wide else 5
    rows=math.ceil(capacity/columns)
    sx=(width-2.25)/columns
    sy=min(1.13,(depth-4.2)/max(1,rows))
    for r in range(rows):
        yy=y0+1.76+r*sy
        count=min(columns,capacity-r*columns)
        if wide:
            middle=(x1+x0)*.5
            for k in range(count):
                side=-1 if k<5 else 1
                col=k if k<5 else k-5
                xx=middle+side*(.894+col*min(sx,.78))
                chair(q,xx,yy,z)
            folding_table(q,middle-2.4,yy+.37,z,3.02,.487)
            folding_table(q,middle+2.4,yy+.37,z,3.02,.487)
        else:
            for k in range(count):
                xx=x0+1.20+k*sx
                chair(q,xx,yy,z)
            folding_table(q,x0+width*.48,yy+.37,z,width*.68,.46)
    q.box(x0+.56,x0+1.48,y1-1.33,y1-.76,z+.012,z+1.16,"panelling")
    q.box(x0+width*.20,x1-width*.20,y1-.234,y1-.199,z+1.04,z+2.53,"ivory")
    q.circle(x0+width*.5,y0+depth*.61,z+2.72,z+2.826,.223,"equipment",24)
    fixture(b,id+"-seating-tables-and-multimedia",id,q,source)


def offices(b,id,rect,z,kind):
    x0,y0,x1,y1=rect
    q=MeshBuffer()
    if kind=="sanitary":
        for yy in (y0+.79,y0+2.28):
            q.cushion(x0+.73,yy,z+.012,z+.302,.451,.688,.12,"ceramic")
            q.lathe(x0+.73,yy,[(z+.282,.192),(z+.395,.222),(z+.425,.183)],"ceramic",20)
            q.box(x0+.50,x0+.95,yy+.183,yy+.41,z+.41,z+.768,"ceramic")
            q.box(x0+.48,x0+1.54,yy+.545,yy+.602,z+.008,z+1.75,"plaster")
        q.box(x0+.22,x0+1.99,y1-.603,y1-.076,z+.815,z+.911,"stone")
        for x in (x0+.62,x0+1.48):
            q.lathe(x,y1-.35,[(z+.841,.195),(z+.907,.232),(z+.963,.201)],"ceramic",24)
            q.tube([(x,y1-.157,z+.9),(x,y1-.157,z+1.08),(x,y1-.255,z+1.13)],.017,"metal",9)
    elif kind=="library":
        for yy in (y1-.57,y1-1.08):
            for xx in (x0+.41,x1-1.86):
                q.box(xx-.022,xx+.037,yy-.31,yy+.08,z+.01,z+2.19,"panelling")
                for shelf in range(5):
                    h=z+.25+shelf*.385
                    q.box(xx,xx+1.09,yy-.303,yy+.06,h-.019,h+.021,"panelling")
                    for k in range(10):
                        x=xx+.043+k*.094
                        q.box(x,x+.067,yy-.263,yy+.012,h+.024,h+.29+(k%3)*.028,"fabric_shadow")
        cx=(x0+x1)/2
        folding_table(q,cx,y0+1.57,z,min(1.66,x1-x0-1),.754)
        chair(q,cx,y0+2.25,z,math.pi)
    elif kind=="equipment":
        for cx in (x0+.59,x1-.56):
            q.box(cx-.252,cx+.252,y1-.77,y1-.19,z+.013,z+1.829,"equipment")
            for k in range(12):
                h=z+.18+k*.125
                q.box(cx-.193,cx+.193,y1-.774,y1-.731,h,h+.082,"frame")
                q.circle(cx+.125,y1-.758,h+.066,h+.075,.011,"metal",8)
        q.box(x0+.34,x1-.34,y1-1.26,y1-.852,z+.014,z+.451,"panelling")
    else:
        cx=(x0+x1)/2
        yy=y0+.76 if y1-y0<4.5 else y0+1.04
        for xx in (cx-.67,cx+.65):
            xx=max(x0+.67,min(x1-.67,xx))
            folding_table(q,xx,yy,z,1.18,.503)
            q.box(xx-.199,xx+.199,yy+.09,yy+.143,z+.88,z+1.17,"frame")
            q.box(xx-.117,xx+.116,yy+.15,yy+.29,z+.762,z+.807,"frame")
            chair(q,xx,yy+.59,z,math.pi)
        q.box(x1-.66,x1-.152,y1-.65,y1-.188,z+.01,z+1.16,"lining")
        for k in range(4):
            h=z+.13+k*.241
            q.box(x1-.61,x1-.184,y1-.674,y1-.66,h,h+.01,"post")
    fixture(b,id+"-use-fittings",id,q)


def archive(b,n,rect):
    id="history-5"
    z=FLOORS[n]
    x0,y0,x1,y1=rect
    record_room(b,id,n,"哲学系系史馆","exhibition",rect,"XC-MUSEUM","N",25.78,("S",),True)
    q=MeshBuffer()
    for i in range(6):
        x=x0+.28+i*3.17
        q.box(x,x+2.76,y1-.69,y1-.243,z+.013,z+.849,"panelling")
        q.box(x-.047,x+2.807,y1-.728,y1-.209,z+.824,z+.887,"stone_light")
        q.box(x-.034,x+2.803,y1-.708,y1-.21,z+1.135,z+1.15,"glass_light")
        for xx in (x-.026,x+2.785):
            q.box(xx,xx+.022,y1-.717,y1-.21,z+.86,z+1.154,"glass_light")
        for j in range(3):
            at=x+.145+.89*j
            q.box(at,at+.67,y1-.615,y1-.326,z+.882,z+.927,"ivory")
            q.box(at,at+.598,y1-.255,y1-.237,z+1.26,z+2.323,"plaster")
            for k in range(9):
                h=z+1.44+k*.053
                q.box(at+.039,at+.45,y1-.267,y1-.25,h,h+.009,"stone_dark")
        q.box(x+.07,x+2.69,y1-.58,y1-.542,z+2.555,z+2.594,"light")
    screen_x=x0+1.26
    for i in range(10):
        y=y0+.25+i*.265
        for j in range(8):
            h=z+.41+j*.266
            q.tube([(screen_x,y,h),(screen_x,y+.252,h+.252)],.026,"lining",7)
            q.tube([(screen_x,y+.013,h+.252),(screen_x,y+.252,h+.011)],.022,"lining",7)
    for k in range(43):
        x=x0+.20+k*.452
        q.box(x,x+.071,y0+.27,y1-.702,z+2.648,z+2.758,"panelling")
    q.box(x1-.322,x1-.298,y0+.24,y1-.29,z+.39,z+2.47,"panelling")
    for k in range(5):
        y=y0+.48+k*1.109
        q.box(x1-.348,x1-.313,y,y+.865,z+1.32,z+2.23,"ivory")
        for j in range(8):
            h=z+1.49+j*.064
            q.box(x1-.379,x1-.345,y+.06,y+.729,h,h+.010,"stone_dark")
    fixture(b,"history-museum-built-cases-and-perforated-screen",id,q,"XC-MUSEUM-2026",blocking="ignore")


def auditorium(b):
    rect=(23.13,1.02,57.02,17.32)
    id="801-hall"
    n=7
    z=FLOORS[n]
    record_room(b,id,n,"801 讲学厅","auditorium",rect,"XC-801","E",9.14,("N","S"),True,gate=False)
    seat, fittings, lighting=MeshBuffer(),MeshBuffer(),MeshBuffer()
    for i in range(12):
        x=33.18+i*1.25
        for sign in (-1,1):
            for j in range(10):
                y=9.11+sign*(1.019+j*.601)
                chair(seat,x,y,z,math.pi/2,True)
    fittings.box(23.45,29.92,2.08,16.08,z+.002,z+.405,"floor_alt")
    for j in range(2):
        lo=29.9+j*.34
        fittings.box(lo,lo+.333,8.53,10.14,z,z+.30-j*.15,"lining")
    fittings.box(23.55,23.702,3.13,15.11,z+1.19,z+3.37,"ivory")
    fittings.box(28.72,29.29,12.22,13.20,z+.408,z+1.512,"panelling")
    fittings.cushion(29.05,12.70,z+1.44,z+1.536,.763,1.217,.062,"lining")
    for side in (-1,1):
        y=9.11+side*6.54
        fittings.box(23.69,23.85,y-.313,y+.304,z+2.15,z+2.615,"frame")
        span=[(29.73-.63*math.sin(math.pi*k/16),9.11+side*(1.04+k*.406)) for k in range(17)]
        for (x,y),(a,c) in zip(span,span[1:]):
            f=Face((x,y),(a,c))
            f.band(fittings,0,f.length,z+.016,z+.943,-.042,.04,"panelling")
            f.band(fittings,0,f.length,z+.905,z+.957,-.064,.06,"lining")
    for x in (27.41,32.23,38.10,44.09,49.25,54.01):
        for sign in (-1,1):
            y=9.12+sign*7.38
            lighting.box(x-.201,x+.205,y-.111,y+.111,z+3.886,z+3.96,"light")
            for k in range(11):
                xx=x-.715+k*.137
                lighting.tube([(xx,y,z+.37),(xx,y,z+3.32)],.056,"linen",8)
    lighting.box(25.22,54.49,1.33,1.417,z+3.824,z+3.925,"light")
    lighting.box(25.22,54.49,16.93,17.016,z+3.824,z+3.925,"light")
    lighting.box(41.69,42.22,8.816,9.416,z+3.45,z+3.634,"equipment")
    fixture(b,"801-all-240-supported-folding-seats",id,seat,"XC-801")
    fixture(b,"801-stage-and-shaped-front-panels",id,fittings,"XC-801-STAGE")
    fixture(b,"801-side-curtains-coved-light-and-beam",id,lighting,"XC-801-STAGE","lighting","ignore")
    b.path("801 rear door and central aisle",level(n),[(58.25,9.14,z),(56.72,9.14,z),(51.11,9.14,z),
           (46.23,9.14,z),(40.12,9.14,z),(32.44,9.14,z)],.20)


def meeting(b,id,n,rect,capacity):
    z=FLOORS[n]
    x0,y0,x1,y1=rect
    q=MeshBuffer()
    cx,cy=(x0+x1)*.5,(y0+y1)*.5
    bx,by=min((x1-x0)-1.4,4.5),min((y1-y0)-2.45,2.12)
    q.cushion(cx,cy,z+.724,z+.796,bx,by,.269,"panelling")
    for a in (cx-bx*.325,cx+bx*.325):
        q.box(a-.061,a+.061,cy-.58,cy+.58,z+.013,z+.754,"post")
    for sign in (-1,1):
        for k in range(max(2,int(bx/.63))):
            xx=cx-bx*.38+bx*.76*(k/(max(2,int(bx/.63))-1))
            chair(q,xx,cy+sign*(by*.50+.43),z,math.pi if sign>0 else 0)
    q.box(cx-.91,cx+.906,y0+.112,y0+.147,z+1.09,z+2.035,"glass_light")
    q.box(cx-.103,cx+.102,cy-.100,cy+.12,z+.798,z+.844,"metal")
    b.room_index[id]["documented_event_capacity"]=capacity
    fixture(b,id+"-meeting-suite",id,q,"XC-ROOMS")


def build_rooms(b):
    z=FLOORS[0]
    b.room("L1-foyer","L1","锡昌堂大堂","reception",(28.9,.53,44.1,9.34),"documented_use_approximate_location")
    q=MeshBuffer()
    q.cushion(30.58,3.67,z+.009,z+.875,2.24,.64,.082,"panelling")
    q.box(30.615,31.397,3.421,3.706,z+.901,z+1.20,"frame")
    q.cushion(41.83,3.23,z+.028,z+.461,2.23,.671,.067,"fabric")
    q.cushion(41.86,3.48,z+.439,z+.981,2.23,.19,.060,"fabric_shadow")
    q.box(42.17,42.231,5.41,7.63,z+.52,z+2.56,"panelling")
    q.box(42.13,42.176,5.57,7.46,z+.64,z+2.46,"stone_light")
    for n in range(21):
        h=z+.79+n*.073
        q.box(42.106,42.131,5.76,7.19-(n%3)*.061,h,h+.019,"stone_dark")
    fixture(b,"entry-service-bench-and-stone-inscription","L1-foyer",q,"XC-OPEN")

    record_room(b,"103-hall",0,"103 讲学厅","auditorium",(1.11,1.10,14.62,17.98),"XC-103",
                "E",9.48,("N","S","W"),True)
    teaching(b,"103-hall",(1.11,1.10,14.62,17.98),z,90,"XC-103",wide=True)
    record_room(b,"L1-multifunction",0,"首层多功能厅","meeting",(22.71,10.65,34.66,17.83),"XC-ROOMS",
                "S",25.83,("N",),True)
    teaching(b,"L1-multifunction",(22.71,10.65,34.66,17.83),z,50,"XC-ROOMS",wide=True)
    record_room(b,"L1-service",0,"访客服务与资料领取","office",(35.11,10.65,46.04,17.83),"XC-INF",
                "S",37.81,("N",))
    offices(b,"L1-service",(35.11,10.65,46.04,17.83),z,"office")

    codes=("202","203","204","208","209","210")
    for i,(a,c) in enumerate(((1.21,8.21),(8.51,15.51),(15.82,22.82),
                               (23.12,30.12),(30.46,37.46),(37.82,44.82))):
        rect=(a,10.79,c,17.92)
        id=f"{codes[i]}-class"
        record_room(b,id,1,f"{codes[i]} 研讨课室","classroom",rect,"XC-ROOMS",
                    "S",a+1.31,("N",),True)
        teaching(b,id,rect,FLOORS[1],20,"XC-ROOMS")

    upper_functions={
        2:("哲学期刊与资料","图书整理","学术研究","学务办公室","小组讨论","典籍阅览"),
        3:("马克思主义哲学研究","编辑与教研办公室","逻辑与认知研讨","古代哲学资料","教学备课","哲学阅读"),
        5:("西学东渐资料服务","近代哲学研究","公共档案阅览","博士研究工作","学术行政与咨询","计算与设备"),
        6:("伦理学研究","国际合作洽谈","哲学系教研与资料","综合办公室","理论研究小组","会议准备"),
    }
    for n, labels in upper_functions.items():
        for i,name in enumerate(labels):
            a=1.13+i*8.07
            rect=(a,10.82,a+7.71,17.78)
            id=f"{level(n)}-work-{i+1:02d}"
            record_room(b,id,n,name,"research",rect,"XC-OPEN","S",a+1.19,("N",))
            kind="library" if any(k in name for k in ("资料","档案","典籍","阅读","期刊","图书")) else "equipment" if "设备" in name else "office"
            offices(b,id,rect,FLOORS[n],kind)

    southern_program={
        1:("课前备课与候课","教学设备与保洁","小型讨论课室","课室器材与受理","阅读讨论"),
        2:("古籍整理","工作间","教学案例整理","逻辑和认知讨论","资料阅览"),
        3:("中国哲学办公","典籍复印服务","伦理讨论","西学东渐文献服务","来访研修"),
        4:("系期资料","展品暂存"),
        5:("学术答疑","学科资料","学生讨论","会议准备","书籍展示"),
        6:("文件存放","教师办公室","学生研究工位","哲学读书小组","国际事务"),
    }
    spans=((1.28,7.28),(7.68,14.38),(22.81,28.91),(29.25,35.29),(35.72,40.42))
    for n,names in southern_program.items():
        for i,(name,(a,c)) in enumerate(zip(names,spans)):
            rect=(a,.83,c,7.61)
            id=f"{level(n)}-south-space-{i+1}"
            record_room(b,id,n,name,"office",rect,"XC-INF","N",a+2.26,("S",))
            mode="library" if any(k in name for k in ("古籍","典籍","文献","资料","书籍","展品")) else "equipment" if "设备" in name else "office"
            offices(b,id,rect,FLOORS[n],mode)

    rooms=[("504",20,(2.0,10.74,12.92,17.86)),("513",12,(13.29,10.74,23.88,17.86)),
           ("515",35,(24.24,10.74,43.81,17.86))]
    for key,cap,rect in rooms:
        id=f"{key}-meeting"
        record_room(b,id,4,f"{key} 会议室","seminar",rect,"XC-ROOMS","S",rect[0]+1.48,("N",),True)
        meeting(b,id,4,rect,cap)
    rect=(22.65,.85,42.85,7.83)
    archive(b,4,rect)
    rect=(54.1,-3.75,61.01,1.22)
    record_room(b,"727-meeting",6,"727 会议室","seminar",rect,"XC-ROOMS","W",-1.51,("E",),True)
    meeting(b,"727-meeting",6,rect,25)

    for n in range(7):
        z=FLOORS[n]
        for label,x0,x1,side in (("west",47.10,51.89,"E"),("east",54.05,60.62,"W")):
            for k,(a,c) in enumerate(((-16.89,-11.60),(-9.66,-5.12),(-4.73,.15))):
                if label=="east" and (k==0 or n==6 and k==2):
                    continue
                id=f"{level(n)}-wing-{label}-{k+1}"
                typ="sanitary" if label=="west" and k==0 else "equipment" if k==1 and n==0 else "office"
                description={"sanitary":"盥洗与保洁","equipment":"会务设备","office":"小组办公与研读"}[typ]
                omit=("E",) if label=="east" else ("W",)
                rect=(x0,a,x1,c)
                record_room(b,id,n,description,typ,rect,"XC-INF",side,a+1.20,omit)
                offices(b,id,rect,z,typ)
    for n in (7,):
        for i,(a,c,name,kind) in enumerate(((1.28,8.58,"讲学厅候场和茶歇","office"),(9.01,14.17,"讲学活动设备准备","equipment"),
                                           (15.01,21.49,"讲学会务与转播控制","equipment"))):
            rect=(a,10.82,c,17.78)
            id=f"{level(n)}-auditorium-support-{i+1}"
            record_room(b,id,n,name,"office",rect,"XC-801-STAGE","S",a+1.31,("N",))
            offices(b,id,rect,FLOORS[n],kind)
    auditorium(b)
