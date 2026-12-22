"""Floor-by-floor room layout, concrete partitions and stepped circulation for this surveyed site."""

import math

from furnish_049 import bar_island, dining_round, hotel_room, meeting_chair, placed, reception_desk, upholstered
from metric_geometry import Face, MeshBuffer, Port
from plan_049 import BAY_EDGES, CORE_STATIONS, ENTRY, LEVELS, RECESS, ROOF, SOURCES, axis_u, label, west

GUEST_SCHEDULE={4:(8,7),5:(15,12),6:(15,12),7:(15,12),8:(15,12),
                9:(18,13),10:(18,13),11:(18,13),12:(18,13),13:(18,13),14:(11,8),15:(11,8)}


def emit(b,key,q,role,source,n=None,walk=None,room=None,state="inferred"):
    if q.faces:
        return b.emit(key,key,q,role,(SOURCES.get(source,source),),state,
                      label(n) if n is not None else "",walk,room)


def side_extent(east,v,n):
    if east:
        room_limit=(17.05 if n>=14 else 18.52 if n>=4 else 20.31)
        if n in (5,6,7,8) and RECESS[0]<v<RECESS[1]:
            room_limit=14.02
        return axis_u(v)+1.23,room_limit
    return west(v,n<=3)+.356,axis_u(v)-1.23


def choices(a,c,count):
    interval=(c-a)/count
    return [(a+i*interval,a+(i+1)*interval) for i in range(count)]


def guest_intervals(n,east):
    a,c=GUEST_SCHEDULE[n]
    if east and n in (5,6,7,8):
        return choices(4.4,59.45,10)+choices(78.3,107.91,5)
    if east:
        grids=[v for v in BAY_EDGES if 5.95<v<94.5]
        if n in (9,10,11,12,13):
            grids=[5.08,*grids,106.8]
            while len(grids)>a+1:
                grids.pop(2 if len(grids)%4==0 else 5)
            return list(zip(grids,grids[1:]))
        return choices(6.40,108.46,a)
    low=c//2
    north=c-low-1
    return [(4.87,7.96)]+choices(17.17,56.19,low)+choices(57.13,91.35,north)


def inner_wall(q,a,c,z,top,apertures=()):
    f=Face(a,c)
    if f.length<.23:
        return
    q.merge(f.wall(z,top,.145,apertures),lambda a,c,z:(a,c,z))
    f.band(q,.03,f.length-.03,z+.024,z+.093,.145,.163,"stone_light")
    return f


def hinged(q,f,opening,z,top):
    a,c=opening
    for at in (a-.031,c+.028):
        f.band(q,at-.027,at+.027,z+.011,top+.047,-.033,.181,"panelling")
    f.band(q,a-.04,c+.048,top+.015,top+.074,-.034,.177,"panelling")
    p=f.p(a+.025,z,0.056)
    end=f.p(a+.165,z,.859)
    span=Face(p[:2],end[:2])
    span.band(q,0,span.length,z+.013,top-.014,-.023,.023,"panelling")
    span.band(q,.085,span.length-.071,z+.15,top-.13,-.029,-.024,"lining")
    span.line(q,[(span.length-.11,z+.94),(span.length-.11,z+1.004)],.024,"metal",d=-.046,n=10)


def room_box(b,store,n,east,ends,key,title,use,documented=False):
    a,c=ends
    z=LEVELS[n]
    top=LEVELS.get(n+1,ROOF)-.23
    begin,end=(a+.13,c-.13)
    xb=side_extent(east,begin,n)
    xe=side_extent(east,end,n)
    inner=0 if east else 1
    side=1-inner
    left=(xb[inner],begin)
    right=(xe[inner],end)
    f=Face(left,right)
    gate_y=c-.92 if c-a>3.9 else (a+c)*.5+.21
    gate_s=(gate_y-begin)/(end-begin)*f.length
    width=.98 if n>=4 else 1.53
    p=Port(gate_s-width*.5,gate_s+width*.5,z,z+2.22 if n>=4 else z+2.47)
    wall=store["wall"]
    wall.merge(f.wall(z,top,.144,[p]),lambda x,y,z:(x,y,z))
    hinged(store["doors"],f,(p.left,p.right),z,p.head)
    for coord,u_list,rev in ((a+.03,side_extent(east,a+.03,n),False),(c-.022,side_extent(east,c-.022,n),True)):
        t1,t2=u_list
        start,stop=((t1,coord),(t2,coord))
        if rev:
            start,stop=stop,start
        if east:
            inner_wall(wall,start,stop,z,top)
        else:
            inner_wall(wall,stop,start,z,top)
    g=gate_y
    ix=axis_u(g)+(1.23 if east else -1.23)
    dest=ix+(0.57 if east else -.57)
    b.path(key+" door",label(n),[(axis_u(g),g,z),(ix,g,z),(dest,g,z)],.123)
    rect=tuple((max(xb[0],xe[0])+.26,begin+.07,min(xb[1],xe[1])-.25,end-.073))
    b.room(key,label(n),title,use,rect,"documented_use_approximate_location" if documented else "inferred")
    return rect


def bath_partition(q,n,rect,east):
    x0,a,x1,c=rect
    z=LEVELS[n]
    top=LEVELS.get(n+1,ROOF)-.25
    side=(x0+.23,x0+2.21) if east else (x1-2.21,x1-.23)
    # The bath has its own enclave with the dry-to-wet entry at its inner short side.
    f=Face((side[0],a+2.31),(side[1],a+2.31))
    door=Port(.53,1.36,z,z+2.12)
    q.merge(f.wall(z,top,.105,[door]),lambda x,y,z:(x,y,z))
    adjacent=side[1] if east else side[0]
    inner_wall(q,(adjacent,a+.08),(adjacent,a+2.30),z,top)


def guest_rooms(b,n):
    floor=label(n)
    store={"wall":MeshBuffer(),"doors":MeshBuffer()}
    for east in (True,False):
        values=guest_intervals(n,east)
        for index,(a,c) in enumerate(values):
            key=f"{floor}-{'E' if east else 'W'}-GUEST-{index+1:02d}"
            suite=(east and index==len(values)-1 and n>=5)
            kid=n==4 and (east and index in (1,2,5) or not east and index==4)
            twin=(index%3!=1 and not suite and not kid)
            title=("全景及套房" if suite else "亲子客房" if kid else "双床客房" if twin else "大床客房")
            rect=room_box(b,store,n,east,(a,c),key,title,"guest_room")
            q=MeshBuffer()
            x0,y0,x1,y1=rect
            center=(x0+x1)/2
            hotel_room(q,center,(y0+y1)/2,LEVELS[n],rect,east,twin,suite,kid)
            bath_partition(store["wall"],n,rect,east)
            emit(b,key+" furniture and bath",q,"furniture","use",n,"obstacle",room=key)
    emit(b,floor+"-rooms-walls-and-bath-enclosures",store["wall"],"wall","pending",n,"obstacle")
    emit(b,floor+"-rooms-recessed-corridor-door-leaves",store["doors"],"door","pending",n,"obstacle")


def workbench_group(q,x,y,z):
    q.box(x-.42,x+.42,y-1.18,y+1.18,z+.06,z+.861,"panelling")
    q.box(x-.53,x+.53,y-1.27,y+1.27,z+.864,z+.921,"stone_light")
    for i in range(3):
        yy=y-.74+i*.74
        q.box(x-.325,x+.315,yy-.26,yy+.27,z+.155,z+.72,"equipment")
        q.circle(x-.27,yy+.117,z+.42,z+.48,.11,"frame",14)


def reception_furniture(q,z):
    reception_desk(q,16.72,76.05,z,6.18,.92)
    reception_desk(q,9.51,61.71,z,4.91,.91)
    for x,y,rot in ((15.68,61.75,.07),(15.68,74.69,.11),(19.15,63.0,.07),(18.56,72.63,3.12)):
        seats=MeshBuffer()
        seats.cushion(0,0,.125,.492,2.07,.865,.15,"fabric")
        seats.cushion(0,.36,.43,.91,2.01,.258,.12,"fabric_shadow")
        for h in (-.90,.90):
            seats.cushion(h,-.019,.39,.78,.26,.81,.104,"fabric")
        placed(q,seats,x,y,z,rot)
        q.lathe(x,y-1.18,[(z+.035,.37),(z+.074,.45),(z+.405,.102),(z+.449,.51),(z+.478,.52)],"stone_light",34)
    for n in range(7):
        r=.64+n*.205
        y=67.35
        x=15.32
        for j in range(12):
            a=j*math.tau/12
            xx,yy=x+r*math.cos(a),y+r*math.sin(a)
            z0=z+8.89-.267*n-.11*(j%3)
            q.tube([(xx,yy,z+9.57),(xx,yy,z0+.09)],.009,"metal",6)
            q.lathe(xx,yy,[(z0,.025),(z0+.025,.055),(z0+.17,.055),(z0+.205,.031)],"glass_light",12)


def tables_for(rect,east,z,large,qo):
    x0,v0,x1,v1=rect
    x0,x1=(x0+2.2,x1-1.15) if east else (x0+1.15,x1-2.2)
    dx=3.48 if large else 2.68
    dy=3.27 if large else 2.52
    ncol=max(1,int((x1-x0)/dx))
    nrow=max(1,int((v1-v0-.8)/dy))
    for i in range(ncol):
        x=x0+(x1-x0)*(i+.5)/ncol
        for j in range(nrow):
            y=v0+.40+(v1-v0-.8)*(j+.5)/nrow
            dining_round(qo,x,y,z,8 if large else 4,.90 if large else .63,large)


def conference_room(q,rect,east,z,profile):
    x0,a,x1,c=rect
    if profile=="banquet":
        tables_for(rect,east,z,True,q)
        return
    x_center=(x0+x1)*.5
    stage_y=a+1.15
    left,right=x0+1.70,x1-.65
    if not east:
        left,right=x0+.60,x1-1.70
    ncol=max(3,int((right-left)/.67))
    if ncol%2:
        ncol-=1
    span=(right-left-.95)*.5
    chair=meeting_chair()
    q.box(left-.28,right+.23,a+.18,a+1.85,z+.014,z+.245,"panelling")
    q.box(left-.275,right+.226,a+1.81,a+1.864,z+.163,z+.223,"stone")
    q.box(left+.05,right-.09,a+.175,a+.238,z+.72,z+2.78,"frame")
    q.box(left+.125,right-.164,a+.236,a+.258,z+.762,z+2.731,"ivory")
    q.box(right-.960,right-.364,a+.79,a+1.207,z+.244,z+1.46,"lining")
    q.box(right-1.010,right-.322,a+.751,a+1.254,z+1.458,z+1.531,"stone_light")
    q.tube([(right-.54,a+1.02,z+1.49),(right-.54,a+1.02,z+1.63),(right-.54,a+1.09,z+1.62)],.013,"metal",9)
    for row in range(max(2,min(14,int((c-a-3.7)/1.35)))):
        yy=stage_y+1.95+row*1.29
        if yy>c-1.05:
            break
        for quadrant,xedge in enumerate((left,left+span+.95)):
            if profile!="theatre":
                q.box(xedge+.052,xedge+span-.065,yy-.285,yy+.263,z+.696,z+.754,"lining")
                for x in (xedge+.18,xedge+span-.18):
                    q.box(x-.031,x+.031,yy-.20,yy+.191,z+.011,z+.694,"metal")
            for i in range(ncol//2):
                xx=xedge+span*(i+.5)/(ncol//2)
                placed(q,chair,xx,yy+(.24 if profile=="theatre" else .54),z,0)
    # Raised acoustic panels and a deep, two-part ceiling light frame.
    for x in (left-.45,right+.51):
        for j in range(max(1,int((c-a)/1.55))):
            yy=a+.48+j*1.50
            if yy>c-.38:
                break
            q.box(x-.073,x+.073,yy-.359,yy+.597,z+.52,z+3.12,"panelling")
            for y in (yy-.19,yy+.11,yy+.41):
                q.box(x-.085,x+.089,y-.021,y+.021,z+.59,z+2.99,"joint")
    for j in range(max(1,int((c-a)/3.28))):
        yy=a+1.89+j*3.26
        if c-yy<.26:
            break
        for x in (left+.145,right-.125):
            q.box(x-.088,x+.088,yy-.94,yy+.94,z+3.272,z+3.375,"stone_light")
        for y in (yy-.93,yy+.93):
            q.box(left+.09,right-.071,y-.072,y+.071,z+3.272,z+3.375,"stone_light")
        q.box(left+.32,right-.30,yy-.629,yy+.623,z+3.34,z+3.383,"light")
        for x in (left+.17,right-.16):
            q.tube([(x,yy,z+3.37),(x,yy,min(z+4.95,18.91))],.031,"metal",10)
    for x in (left+.22,right-.22):
        q.box(x-.118,x+.123,a+.25,a+.44,z+1.45,z+2.47,"frame")

def solid_uses(b,n):
    z=LEVELS[n]
    store={"wall":MeshBuffer(),"doors":MeshBuffer()}
    if n==0:
        list_e=[(4,35,"车库区南段","parking"),(36,62,"车库区中段","parking"),
                (63,80,"后勤接收","service"),(81,105,"车库区北段","parking")]
        list_w=[(18,37,"储藏与布草","service"),(38,56,"通风机房","service"),
                (57,74,"水泵及设备间","service"),(75,91,"洗消和平层后勤","service")]
    elif n==1:
        list_e=[(4,32,"临湖南侧西餐厅","western"),(33,52,"咖啡及自习","cafe"),
                (53,61,"西餐后勤","bar"),(77.2,89,"北侧候座展区","cafe"),(91,109,"会务接待","bar")]
        list_w=[(4.1,8.1,"理疗值班","spa"),*[(a,c,f"静逸理疗 {j+1}","spa") for j,(a,c) in enumerate(choices(16.7,57.8,8))],
                (58.2,64.7,"双人理疗一","spa"),(65.4,72.2,"双人理疗二","spa"),(73.0,91.2,"一层布草与准备","service")]
    elif n==2:
        list_e=[(4,53,"中餐厅主厅","banquet"),(54,60,"迎宾茶水","bar"),(76,89,"餐饮包厢组","banquet"),(90,108,"中餐局部厅","banquet")]
        list_w=[(4.3,8,"餐饮设备","service"),(17,32,"热加工后厨","kitchen"),(33,45,"备餐与洗消","kitchen"),
                (46,62,"209 就餐包房","banquet"),(63,77,"二楼小宴厅","banquet"),(78,91,"烹饪辅助","kitchen")]
    else:
        list_e=[(4,19,"多功能厅","theatre"),(20,42,"1 号会议厅","theatre"),(43,54,"2 号会议室","meeting"),
                (55,67,"3 号会议室","meeting"),(68,79,"4 号会议室","meeting"),
                (80,92,"5 号会议室","meeting"),(93,107.5,"6 号会议室","meeting")]
        list_w=[(18,29,"7 号会议室","meeting"),(30,40,"8 号会议室","meeting"),(41,53,"9 号会议厅","banquet"),
                (54,64,"10 号会议厅","meeting"),(65,77,"11 号会议厅","banquet"),
                (78,88,"活动及配套餐区","banquet")]
    for east,room_table in ((True,list_e),(False,list_w)):
        for i,(a,c,title,use) in enumerate(room_table):
            key=f"{label(n)}-{'E' if east else 'W'}-PROGRAM-{i+1:02d}"
            rect=room_box(b,store,n,east,(a,c),key,title,use,n>0)
            x0,v0,x1,v1=rect
            q=MeshBuffer()
            if use in {"western","cafe","banquet"}:
                tables_for(rect,east,z,use=="banquet",q)
            elif use in {"meeting","theatre"}:
                conference_room(q,rect,east,z,use)
            elif use=="spa":
                x0=(x0+x1)/2
                for v in ([v0+1.40,v1-1.66] if "双人" in title else [(v0+v1)/2]):
                    q.cushion(x0,v,z+.326,z+.584,.835,1.94,.102,"linen")
                    q.cushion(x0,v+.69,z+.586,z+.661,.69,.334,.069,"fabric")
                    q.box(x0-.33,x0+.36,v-.81,v+.79,z+.018,z+.341,"panelling")
                    q.circle(x0+.84,v-.49,z+.21,z+.241,.39,"stone",22)
                    q.tube([(x0+.84,v-.49,z+.025),(x0+.84,v-.49,z+.221)],.032,"metal")
            else:
                for v in (v0+1.63,v1-1.75):
                    workbench_group(q,(x0+x1)/2,v,z)
                if use=="parking":
                    for j in range(max(1,int((v1-v0)/2.85))):
                        v=v0+.3+j*2.80
                        q.box(x0+.67,x1-.63,v-.018,v+.022,z+.002,z+.011,"ivory")
                        q.box(x0+.67,x0+.86,v+.38,v+2.13,z+.008,z+.123,"stone")
                if use in ("bar","kitchen"):
                    bar_island(q,(x0+x1)/2,(v0+v1)/2,z,min(5.02,v1-v0-1.04))
            emit(b,key+"-equipment",q,"furniture","restaurant" if n in (1,2) else "meeting",n,
                 "obstacle",room=key)
    if n==1:
        key="L1-HOTEL-FOYER"
        b.room(key,label(n),"通高酒店门厅","reception",(8.2,60.7,20.7,76.4),"documented_use_approximate_location")
        q=MeshBuffer()
        reception_furniture(q,z)
        emit(b,"day-lit-lobby-reception-and-suspended-glass-chandeliers",q,"furniture","lobby",n,None,room=key)
    emit(b,label(n)+"-public-partitions",store["wall"],"wall","pending",n,"obstacle")
    emit(b,label(n)+"-public-access-leaves",store["doors"],"door","pending",n,"obstacle")


def lobby_panelling(b):
    floor=LEVELS[1]
    q=MeshBuffer()
    for x,y in ((12.43,62.17),(12.43,73.50),(19.81,61.88),(19.81,73.88)):
        q.lathe(x,y,[(floor,.42),(floor+.12,.445),(floor+.18,.38),(floor+4.62,.345),
                    (floor+8.82,.39),(floor+9.72,.43)],"stone_light",36)
        for i in range(18):
            h=floor+.23+i*.50
            q.lathe(x,y,[(h,.356),(h+.027,.357),(h+.039,.351)],"joint",36,False,False)
    # Shafts, tall wall fields and stone panel edges visible inside the double-height foyer.
    for (a,c,wall_y) in ((13.06,19.71,75.36),(13.02,18.9,61.32)):
        for ix in range(7):
            x=a+ix*(c-a)/7
            x2=x+(c-a)/7-.026
            for iz in range(12):
                hz=floor+.185+iz*.713
                q.box(x,x2,wall_y-.066,wall_y-.031,hz,hz+.673,"lining" if (ix+iz)%5 else "stone_light")
        for i in range(4):
            x=a+.35+i*(c-a-.60)/3
            q.box(x-.08,x+.08,wall_y-.09,wall_y-.035,floor+.26,floor+8.65,"stone")
    screen=MeshBuffer()
    y=75.28
    a,c=15.35,18.05
    for x in (a,c):
        screen.box(x-.12,x+.12,y-.102,y-.021,floor+2.12,floor+7.39,"panelling")
    for z in (floor+2.17,floor+7.37):
        screen.box(a,c,y-.102,y-.021,z-.074,z+.074,"panelling")
    for i in range(5):
        for j in range(8):
            x=a+.28+i*.531
            z=floor+2.51+j*.620
            offsets=[(0,.208),(.148,.146),(.208,0),(.148,-.146),(0,-.208),(-.148,-.146),(-.208,0),(-.148,.146),(0,.208)]
            screen.tube([(x+dx,y-.13,z+dz) for dx,dz in offsets],.025,"panelling",8)
    for x in (14.16,18.77):
        q.box(x-.092,x+.094,75.141,75.279,floor+2.72,floor+3.08,"stone_dark")
        q.cushion(x,75.02,floor+2.85,floor+3.011,.224,.17,.048,"light")
    for i in range(9):
        x=13.11+i*.82
        for j in range(14):
            y=61.35+j*.986
            q.box(x,x+.808,y,y+.972,floor+.002,floor+.011,"floor_alt" if (i+j)%4==0 else "stone_light")
    emit(b,"lobby-stone-columns-panelled-wall-and-floor-joints",q,"detail","lobby",1)
    emit(b,"lobby-relief-screen-with-separate-cells",screen,"detail","lobby",1)


def north_guest_services(b,n):
    z=LEVELS[n]
    top=LEVELS.get(n+1,ROOF)-.23
    floor=label(n)
    storage={"wall":MeshBuffer(),"doors":MeshBuffer()}
    key=floor+"-guest-linen"
    rect=room_box(b,storage,n,False,(101.89,107.46),key,"布草与楼层服务","linen")
    x0,y0,x1,y1=rect
    q=MeshBuffer()
    for x in (x0+.78,x0+2.57,x0+4.23):
        for y in (y0+1.58,y0+3.02,y0+4.04):
            q.box(x-.47,x+.45,y-.47,y+.47,z+.052,z+.102,"metal")
            for u in (x-.443,x+.427):
                for v in (y-.425,y+.447):
                    q.box(u-.027,u+.028,v-.029,v+.025,z+.01,z+1.935,"metal")
            for height in (.54,1.03,1.51):
                q.box(x-.438,x+.437,y-.42,y+.444,z+height,z+height+.053,"panelling")
                q.cushion(x,y,z+height+.06,z+height+.144,.66,.59,.046,"linen")
    for x in (x0+6.17,x0+7.59):
        q.box(x-.29,x+.29,y0+.416,y0+1.139,z+.12,z+.93,"lining")
        for v in (y0+.51,y0+1.06):
            for u in (x-.22,x+.22):
                q.circle(u,v,z+.011,z+.101,.054,"frame",12)
    emit(b,key+" shelving and wheeled linen carts",q,"equipment","pending",n,"obstacle",room=key)

    if n>=4:
        lobby=floor+"-curved-observation-room"
        b.room(lobby,floor,"北弧候座及观景区","north_lounge",(-8.8,109.55,8.8,114.23),"inferred")
        f=Face((-8.84,109.20),(9.74,109.20))
        door=Port(6.80,9.16,z,z+2.39)
        storage["wall"].merge(f.wall(z,top,.18,[door]),lambda a,c,z:(a,c,z))
        hinged(storage["doors"],f,(door.left,door.right),z,door.head)
        seats=MeshBuffer()
        for x,y,turn in ((-5.7,111.18,0),(5.3,111.32,math.pi),(-5.83,113.08,math.pi),(4.35,113.37,0)):
            placed(seats,upholstered(False),x-.42,y,z,turn)
            placed(seats,upholstered(False),x+.42,y,z,turn)
            seats.lathe(x,y-.72*math.cos(turn),[(z+.02,.22),(z+.05,.269),(z+.443,.064),(z+.463,.318)],"panelling",25)
        seats.box(7.31,8.52,109.59,110.07,z+.022,z+.78,"panelling")
        seats.box(7.29,8.54,109.54,110.11,z+.772,z+.83,"stone_light")
        for x in (7.53,8.18):
            seats.lathe(x,109.83,[(z+.834,.072),(z+.858,.083),(z+1.038,.058)],"ceramic",18)
        b.path(lobby+" door and lounge",floor,[(axis_u(107.6),107.60,z),(-1.1,108.54,z),(-1.1,110.84,z)],.13)
        emit(b,lobby+" lounge seats and table service",seats,"furniture","north",n,"obstacle",room=lobby)
    emit(b,floor+"-north-room-separations",storage["wall"],"wall","pending",n,"obstacle")
    emit(b,floor+"-north-lounge-and-linen-leaves",storage["doors"],"door","pending",n,"obstacle")


def lift_bank(b,n):
    z=LEVELS[n]
    top=LEVELS.get(n+1,ROOF)-.25
    key=label(n)+"-north-vertical-service"
    b.room(key,label(n),"客梯候梯区","lift_lobby",(-12.43,96.66,-6.0,101.48),"inferred")
    q,cabin=MeshBuffer(),MeshBuffer()
    # Shaft and two real-scale recesses are modeled in the project coordinates as a static floor view.
    for i,v in enumerate((96.88,99.43)):
        y1=v+1.97
        q.box(-12.35,-12.16,v,y1,z,top,"panelling")
        q.box(-12.16,-9.48,v-.14,v+.015,z,top,"panelling")
        q.box(-12.16,-9.48,y1-.018,y1+.114,z,top,"panelling")
        q.box(-9.57,-9.33,v+.01,v+.28,z,z+2.65,"metal")
        q.box(-9.57,-9.33,y1-.28,y1-.016,z,z+2.65,"metal")
        q.box(-9.59,-9.31,v+.02,y1-.03,z+2.39,z+2.62,"stone_light")
        cabin.box(-9.555,-9.46,v+.277,v+.986,z+.046,z+2.383,"panelling")
        cabin.box(-9.555,-9.46,v+1.004,y1-.275,z+.046,z+2.383,"panelling")
        cabin.box(-9.37,-9.325,y1+.03,y1+.159,z+1.006,z+1.263,"frame")
        cabin.circle(-9.304,y1+.095,z+1.108,z+1.124,.023,"light",14)
        cabin.box(-9.44,-9.36,v+.79,v+1.13,z+2.483,z+2.575,"frame")
    emit(b,key+" shaft surrounds and actual landing reveals",q,"wall","pending",n,"obstacle")
    emit(b,key+" twin lift doors with call plates",cabin,"equipment","pending",n,"obstacle",room=key)
    b.path(key+" lift lobby access",label(n),[(axis_u(100.89),100.89,z),(-5.14,100.89,z),(-8.96,100.89,z)],.145)


def passage(b,n):
    z=LEVELS[n]
    q=MeshBuffer()
    stations=[(axis_u(v),v,z) for v in (4.85,8.4,13.0,21.2,32.3,46.5,58.2,67.6,79.7,88.6,96.3,107.4)]
    for j,v in enumerate(range(6,109,4)):
        x=axis_u(v)
        q.box(x-.098,x+.098,v-.52,v+.53,z+2.749,z+2.791,"light")
        if j%3==0:
            q.box(x-.58,x-.24,v-.18,v+.18,z+2.735,z+2.774,"metal")
    emit(b,label(n)+"-corridor-linear-diffusers-and-lights",q,"lighting","pending",n)
    b.path(label(n)+" axial guest or public corridor",label(n),stations,.17)


def generate(b):
    lobby_panelling(b)
    for n in LEVELS:
        if n>=4:
            guest_rooms(b,n)
        else:
            solid_uses(b,n)
        if n>=4:
            north_guest_services(b,n)
        lift_bank(b,n)
        passage(b,n)

