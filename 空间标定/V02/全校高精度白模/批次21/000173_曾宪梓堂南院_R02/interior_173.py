"""425 interior program with real apertures and source-qualified displays."""
import math
from metric_geometry import Face,MeshBuffer,Port
from plan_173 import CAP,CORRIDOR,E,EAST,FLOORS,MAIN,N,NORTH_DIV,NORTH_ROOMS,SOUTH_DIV,SOUTH_ROOMS,UPPER,level
from fitout_173 import cabinet,chair,exhibit,monitor,optics_asset,panel,tabletop
from skin_173 import emit


def dresser(q,x,y,z):
    h=tabletop(q,x,y,z,1.93,.70,True)
    q.cushion(x,y,h,h+.07,.375,.286,.039,"ceramic")
    q.tube([(x+.16,y+.13,h),(x+.16,y+.128,h+.26),(x+.16,y-.048,h+.24)],.016,"metal")
    return h


def furnish(b,n,rid,a,y0,c,y1,use,side):
    z=FLOORS[n]
    q=MeshBuffer()
    width=c-a
    mid=(a+c)*.5
    away=y1-1.017 if side==1 else y0+1.064
    if use=="lobby":
        for x,y in ((22.92,16.86),(28.19,16.97),(25.49,15.4)):
            if abs(x-MAIN)>.35: exhibit(q,x,y,z)
        for x in (21.73,29.82):
            for iy in range(2):
                y=13.43+iy*2.05
                q.box(x-.047,x+.047,y-.682,y+.682,z+1.09,z+2.314,"lining")
                q.box(x+.046,x+.054,y-.64,y+.64,z+1.17,z+2.243,"ivory")
        for y in (13.06,14.44,15.92,17.43):
            for x in (MAIN-1.62,MAIN+1.61):
                q.box(x-.295,x+.295,y-.107,y+.108,z+2.650,z+2.732,"light")
    elif use=="lab":
        stations=min(5,max(1,int(width/2.18)))
        for j in range(stations):
            x=a+(j+.5)*width/stations
            h=tabletop(q,x,away,z,min(1.63,width/stations-.25),.78,True)
            optics_asset(q,x-.195,away,h,j%3==1)
            if j%2==0:
                monitor(q,x+.309,away,h)
            chair(q,x,away-.63*side,z,math.pi if side==1 else 0)
        if width>7. and y1-y0>5:
            for x in (a+width*.23,a+width*.79):
                w=tabletop(q,x,away-2.14*side,z,1.31,.67,True)
                q.box(x-.192,x+.19,away-2.14*side-.124,away-2.14*side+.13,w,w+.263,"equipment")
        if width>6.0:
            cabinet(q,a+.62,(y0+y1)/2,z,.80,.43)
    elif use in {"meeting","seminar"}:
        y=(y0+y1)*.5+.42*side
        w=min(5.16,width-1.18)
        h=tabletop(q,mid,y,z,w,1.13)
        chair_count=max(1,int(w/1.02))
        for j in range(chair_count):
            x=mid-w*.39+j*w*.78/max(1,chair_count-1)
            for t in (-1,1):
                chair(q,x,y+t*.89,z,0 if t==1 else math.pi)
                q.box(x-.113,x+.116,y+t*.28-.057,y+t*.28+.079,h+.007,h+.022,"ivory")
        edge=away+(.54*side)
        panel(q,mid,edge,z+1.22,min(2.78,width*.57),.87)
        q.box(mid-.112,mid+.115,y-.116,y+.118,h,h+.065,"equipment")
    elif use=="wash":
        for x in (mid-.72,mid+.72):
            yy=away+.083*side
            q.lathe(x,yy,[(z,.145),(z+.07,.181),(z+.389,.243),(z+.463,.247),(z+.456,.199),(z+.35,.127)],"ceramic",30,False,False)
            q.box(x-.225,x+.225,yy-.501,yy-.227,z+.329,z+.792,"ceramic")
        dresser(q,mid,away-1.90*side,z)
        q.box(a+.20,a+.272,away-2.4*side-.629,away-2.4*side+.51,z+.153,z+2.0,"panelling")
    elif use in {"waiting","utility"}:
        if use=="waiting":
            for x in (a+.91,mid,c-.92): chair(q,x,away,z,0,.54)
            tabletop(q,mid,away-.73*side,z,.87,.50)
        else:
            for j in range(min(4,max(1,int(width/1.22)))):
                x=a+.57+j*.91
                cabinet(q,x,away,z,.74,.43)
            if width>5: dresser(q,c-1.61,away-.421*side,z)
    else:
        for x in (a+width*.26,a+width*.73):
            h=tabletop(q,x,away,z,min(1.61,width*.33),.73)
            monitor(q,x,away,h)
            chair(q,x,away-.61*side,z,math.pi if side==1 else 0)
        if width>4.28:
            cabinet(q,a+.57,away-2.14*side,z,.80,.48)
    if use=="lobby":
        ceil=MeshBuffer()
        underside=z+2.727
        for i in range(13):
            x=21.62+i*.648
            for j in range(9):
                y=12.34+j*.651
                ceil.box(x,x+.638,y,y+.642,underside,underside+.041,"stone_light" if (i+j)%8 else "plaster")
        for i in range(14):
            x=21.617+i*.649
            ceil.box(x-.005,x+.007,12.33,18.207,underside-.005,underside+.021,"lining")
        for j in range(10):
            y=12.332+j*.652
            ceil.box(21.614,30.056,y-.006,y+.006,underside-.005,underside+.021,"lining")
        emit(b,"425 atrium hung panels and individual ceiling tee bars",ceil,"ceiling","S425-FRONT","photo_estimated",n,room=rid)
    emit(b,rid+" desks and fittings",q,"furniture","S425-FIT",n=n,walk="obstacle",room=rid)


def opening(f,q,p,z):
    for x in (p.left,p.right):
        f.band(q,x-.036,x+.035,z,z+2.176,-.032,.206,"panelling")
    f.band(q,p.left-.03,p.right+.03,z+2.154,z+2.221,-.037,.205,"panelling")
    p0=f.p(p.left+.039,z,.101)
    p1=f.p(p.left+.064,z,.921)
    turn=Face(p0[:2],p1[:2])
    turn.band(q,.018,turn.length-.006,z+.024,z+2.148,-.024,.027,"panelling")
    for hh in (z+.202,z+1.488):
        turn.band(q,.109,turn.length-.123,hh,hh+.355,-.035,-.022,"lining")
    turn.line(q,[(turn.length-.068,z+.94),(turn.length-.067,z+1.034)],.014,"metal",d=-.052)


def group_rooms(b,n,rows,side):
    if not rows: return
    z=FLOORS[n]
    y=NORTH_DIV if side==1 else SOUTH_DIV
    if n==6: outer=UPPER[3]-.273 if side==1 else UPPER[1]+.265
    else: outer=N-.266 if side==1 else .265
    ceiling=FLOORS.get(n+1,CAP)-.217
    walls, doors=MeshBuffer(),MeshBuffer()
    endpoints=set()
    for i,(a,c,title,use) in enumerate(rows):
        center=MAIN if use=="lobby" else (a+c)*.5
        f=Face((a,y),(c,y)) if side==1 else Face((c,y),(a,y))
        t=abs(center-f.center[0])
        half=(1.5 if use=="lobby" else (.65 if use in {"meeting","seminar"} else .487))
        slot=Port(t-half,t+half,z,z+2.201)
        walls.merge(f.wall(z,ceiling,.166,[slot]),lambda x,y,z:(x,y,z))
        if use!="lobby": opening(f,doors,slot,z)
        for x in (a,c):
            if x in endpoints: continue
            endpoints.add(x)
            fwall=Face((x,outer),(x,y+.008)) if side==-1 else Face((x,y-.011),(x,outer))
            walls.merge(fwall.wall(z,ceiling,.145,[]),lambda a,b,c:(a,b,c))
        rid=f"425-{level(n)}-{'north' if side==1 else 'south'}-{i+1:02d}"
        rect=(a+.19,min(y,outer)+.184,c-.16,max(y,outer)-.167)
        b.room(rid,level(n),title,use,rect,"documented_use_approximate_location" if use=="lobby" or (n==1 and use=="meeting") else "inferred")
        furnish(b,n,rid,*rect,use,side)
        b.path(rid+" room approach",level(n),[(center,CORRIDOR,z),(center,y+.22*side,z),(center,y+.85*side,z)],.14)
    emit(b,f"425-{level(n)}-{'north' if side==1 else 'south'} partition walls",walls,"wall",n=n,walk="obstacle")
    emit(b,f"425-{level(n)}-{'north' if side==1 else 'south'} open door leaves",doors,"door",n=n,walk="obstacle")


def build_program(b):
    for n,z in FLOORS.items():
        group_rooms(b,n,NORTH_ROOMS[n],1)
        group_rooms(b,n,SOUTH_ROOMS[n],-1)
        a,c=(21.81,33.46) if n==6 else (.91,54.06)
        b.path(f"{level(n)} horizontal open gallery",level(n),[(a,CORRIDOR,z),(24.82,CORRIDOR,z),(c,CORRIDOR,z)],.17)
        b.path(f"{level(n)} centre stair approach",level(n),[(24.82,CORRIDOR,z),(24.82,6.54,z),(24.82,3.33,z)],.13)
        if n<=5:
            b.path(f"{level(n)} west stair approach",level(n),[(.93,CORRIDOR,z),(.93,5.85,z),(.93,2.74,z)],.12)
