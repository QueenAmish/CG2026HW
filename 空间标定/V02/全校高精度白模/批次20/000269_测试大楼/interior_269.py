"""471 room partitions, pedestrian routes and furnishings."""
import math

from metric_geometry import Face, MeshBuffer, Port
from plan_269 import (CAP, ENTRY, FLOORS, LINK_PROGRAM, LINK_ROUTE, N_NORTH, N_ROUTE,
                      N_SOUTH, S_PROGRAM, S_ROUTE, SOUTH, STAIR, level)
from shell_269 import emit


ROOM_BORDER = {"south":13.31,"north-inner":37.19,"north-outer":39.65}


def panel(q,x,y,z,w,h):
    q.box(x-w*.5,x+w*.5,y-.069,y+.056,z,z+h,"lining")
    q.box(x-w*.465,x+w*.465,y-.072,y-.06,z+.025,z+h-.026,"ivory")
    for j in range(5):
        hz=z+.15+j*h*.12
        q.box(x-w*.398,x+w*.375,y-.074,y-.064,hz,hz+.017,"stone_dark")


def chair(q,x,y,z,angle=0,wide=.50,amphitheater=False):
    m=MeshBuffer()
    m.cushion(0,0,.416,.505,wide,.48,.058,"fabric")
    m.cushion(0,.199,.483,.913,wide,.096,.033,"fabric_shadow")
    if amphitheater:
        for a in (-wide*.39,wide*.39):
            m.box(a-.032,a+.032,-.20,.22,.006,.647,"iron")
            m.cushion(a,.035,.632,.691,.083,.405,.025,"panelling")
            m.box(a-.081,a+.079,-.181,.225,.008,.026,"stone_dark")
    else:
        for a in (-wide*.37,wide*.37):
            for c in (-.167,.167):
                m.tube([(a*1.17,c*1.14,0),(a,c,.435)],.02,"iron",9)
            m.tube([(a,.19,.42),(a,.22,.865)],.014,"frame",8)
    cos,sin=math.cos(angle),math.sin(angle)
    q.merge(m,lambda a,b,c:(x+cos*a-sin*b,y+sin*a+cos*b,z+c))


def tabletop(q,x,y,z,w,d,bench=False):
    h=.906 if bench else .757
    q.cushion(x,y,z+h-.04,z+h,w,d,.040,"equipment" if bench else "panelling")
    for x0 in (x-w*.438,x+w*.438):
        for yy in (y-d*.402,y+d*.402):
            q.box(x0-.035,x0+.035,yy-.036,yy+.036,z,z+h-.036,"frame")
            q.box(x0-.041,x0+.041,yy-.042,yy+.042,z,z+.044,"equipment")
        q.box(x0-.027,x0+.028,y-d*.41,y+d*.41,z+.235,z+.269,"frame")
    if bench:
        q.box(x-w*.48,x+w*.47,y-d*.442,y-d*.394,z+.212,z+h-.051,"lining")
    return z+h


def cabinet(q,x,y,z,w=.75,d=.40,h=1.69):
    q.box(x-w*.5,x+w*.5,y-d*.5,y+d*.5,z+.026,z+h,"panelling")
    for k in (-1,1):
        xx=x+k*w*.247
        q.box(xx-w*.241,xx+w*.24,y-d*.56,y-d*.45,z+.061,z+h-.031,"linen")
        q.tube([(x+k*.054,y-d*.61,z+.681),(x+k*.054,y-d*.61,z+.861)],.017,"metal",10)
        q.box(xx-w*.22,xx+w*.23,y-d*.43,y+d*.43,z,z+.061,"lining")


def monitor(q,x,y,z):
    q.box(x-.138,x+.138,y-.110,y+.115,z+.013,z+.044,"frame")
    q.tube([(x,y,z+.032),(x,y+.032,z+.218)],.037,"equipment",10)
    q.box(x-.212,x+.212,y+.005,y+.048,z+.192,z+.469,"equipment")
    q.box(x-.19,x+.19,y+.003,y+.015,z+.207,z+.451,"glass_mid")
    q.box(x-.129,x+.117,y-.258,y-.145,z+.005,z+.031,"lining")


def optics_asset(q,x,y,z,large=False):
    if large:
        q.cushion(x,y,z+.02,z+.13,.86,.61,.066,"equipment")
        q.lathe(x,y,[(z+.127,.30),(z+.17,.34),(z+.69,.32),(z+.74,.31)],"ivory",32)
        q.lathe(x,y,[(z+.74,.14),(z+.98,.17),(z+1.05,.115)],"equipment",24)
        q.tube([(x+.29,y,z+.46),(x+.55,y,z+.50),(x+.54,y-.2,z+.47)],(.068,.054,.049),"metal",14)
    else:
        q.cushion(x,y,z,z+.069,.32,.42,.052,"ivory")
        q.tube([(x,y+.142,z+.066),(x,y+.142,z+.405),(x,y+.093,z+.445),
                (x,y-.068,z+.402),(x,y-.081,z+.324)],.039,"equipment",12)
        q.circle(x,y-.032,z+.139,z+.190,.084,"frame",24)
        q.tube([(x,y-.073,z+.319),(x,y-.073,z+.26)],.047,"metal",16)
        q.tube([(x-.053,y-.052,z+.444),(x-.057,y-.087,z+.502)],.021,"lining",12)
        q.tube([(x+.054,y-.052,z+.444),(x+.058,y-.087,z+.502)],.021,"lining",12)


def exhibit(q,x,y,z):
    tabletop(q,x,y,z,1.42,.62)
    h=z+.757
    q.box(x-.698,x+.693,y+.175,y+.188,h+.02,h+.48,"glass_light")
    q.box(x-.698,x+.693,y-.281,y-.265,h+.438,h+.472,"glass_light")
    for a in (-.69,0,.69):
        q.box(x+a-.026,x+a+.026,y-.284,y+.192,h,h+.483,"frame")
    for dx in (-.43,.19):
        optics_asset(q,x+dx,y-.051,h)
    panel(q,x,y+.41,z+1.05,1.34,.47)


def fixtures(b,rid,rect,n,use,axis="front"):
    a,b0,c,d=rect
    z=FLOORS[n]
    width=c-a
    center=(a+c)*.5
    depth=d-b0
    if use=="lecture":
        return lecture(b,rid,n)
    q=MeshBuffer()
    if use=="foyer":
        for cx,cy in ((30.94,34.52),(38.18,34.51),(38.90,36.04)):
            exhibit(q,cx,cy,z)
        tabletop(q,31.4,36.46,z,1.2,.61)
        chair(q,31.4,35.99,z)
    elif axis=="link-west" or axis=="link-east":
        x=center
        for k in (0,1,2):
            y=b0+1.19+k*(depth-2.45)/2
            h=tabletop(q,x,y,z,1.36,.71,use=="optics")
            if use in {"optics","lab"}: optics_asset(q,x+.13,y,h)
            elif use=="exhibit": exhibit(q,x,y-.21,z)
            else:
                monitor(q,x,y,h)
                chair(q,x,y-.62,z)
        cabinet(q,a+.57,d-.64,z,.71,.42)
    else:
        away=d-.99 if axis=="north" else b0+1.03
        if use in {"lab","optics"}:
            count=max(1,min(5,int(width/2.52)))
            for row in range(count):
                x=a+(row+.5)*width/count
                h=tabletop(q,x,away,z,min(1.92,width/count-.41),.79,True)
                optics_asset(q,x-.33,away,h,use=="optics" and row%2==0)
                monitor(q,x+.44,away,h)
                side=-1 if axis=="north" else 1
                chair(q,x,away+side*.61,z,0 if side>0 else math.pi)
            if width>6.8 and depth>7.4:
                for n0 in (1,2,3):
                    x=a+n0*width/4.5
                    y=away+2.7
                    h=tabletop(q,x,y,z,1.32,.73,True)
                    q.box(x-.20,x+.12,y-.18,y+.17,h,h+.22,"equipment")
                    chair(q,x,y+.64,z)
        elif use=="meeting":
            y=(b0+d)/2
            w=min(4.8,width-1.07)
            h=tabletop(q,center,y,z,w,1.18)
            for i in range(max(2,int(w/.78))):
                x=center-w*.414+i*w*.828/max(1,int(w/.78)-1)
                for side in (-1,1):
                    chair(q,x,y+side*.92,z,0 if side==1 else math.pi)
                    q.box(x-.103,x+.098,y+side*.31-.087,y+side*.31+.088,h,h+.022,"ivory")
            if width>3.3:
                panel(q,center,d-.50 if axis=="north" else b0+.50,z+1.48,min(1.83,width*.63),.86)
        elif use=="exhibit":
            for x in (a+width*.27,a+width*.72):
                exhibit(q,x,away,z)
        elif use=="utility":
            count=1 if width<3.0 else 3
            for i in range(count):
                cabinet(q,a+.63+i*min(1.01,width*.26),away+.36,z,.69,.42)
            if width>3.0:
                h=tabletop(q,center,away-1.12,z,1.16,.62)
                q.box(center-.29,center+.29,away-1.3,away-1,z+h-z,h+.346,"equipment")
        else:
            count=max(1,min(4,int(width/2.39)))
            for i in range(count):
                x=a+(i+.5)*width/count
                h=tabletop(q,x,away,z,min(1.58,width/count-.36),.73)
                monitor(q,x-.09,away,h)
                sign=-1 if axis=="north" else 1
                chair(q,x,away+.67*sign,z,0 if sign>0 else math.pi)
            if width>3.3 and depth>5.8:
                cabinet(q,a+.81,b0+2.38,z,.69,.42)
    return emit(b,rid+"-fitout",q,"furniture","T471-INTERIOR",n=n,walk="obstacle",room=rid)


def lecture(b,rid,n):
    z=FLOORS[n]
    stage=MeshBuffer()
    stage.box(-.88,2.69,.91,12.76,z,z+.184,"panelling")
    stage.box(2.69,3.02,1.18,3.42,z,z+.087,"stone_light")
    stage.box(2.69,3.02,9.87,12.12,z,z+.087,"stone_light")
    stage.box(-.873,-.782,2.67,10.54,z+.32,z+2.98,"lining")
    stage.box(-.809,-.769,4.06,8.63,z+1.24,z+2.88,"frame")
    stage.box(-.766,-.743,4.101,8.589,z+1.275,z+2.855,"ivory")
    for lo,hi in ((1.21,2.67),(10.54,12.34)):
        stage.box(-.92,-.762,lo,hi,z+.239,z+2.96,"panelling")
        for j in range(10):
            a=lo+(hi-lo)*j/10
            stage.box(-.774,-.751,a,a+.027,z+.29,z+2.89,"lining")
    stage.box(.570,1.18,3.31,4.015,z+.184,z+1.302,"panelling")
    stage.box(.521,1.307,3.257,4.063,z+1.263,z+1.34,"lining")
    stage.tube([(.93,3.47,z+1.34),(1.04,3.53,z+1.59),(1.16,3.55,z+1.60)],.016,"metal",10)
    emit(b,rid+"-stage-projection-wall-and-lectern",stage,"equipment","T471-HALL","photo_estimated",n,"obstacle",rid)
    furniture=MeshBuffer()
    for j in range(8):
        chair_x=4.37+j*1.46
        for y in (1.82,2.44,3.06,3.68,5.11,5.73,6.35,6.97,7.59,9.02,9.64,10.26,10.88,11.50):
            chair(furniture,chair_x,y,z,-math.pi/2,.54,True)
    emit(b,rid+"-112-display-seats-on-fixed-bases",furniture,"furniture","T471-HALL",n=n,walk="obstacle",room=rid)
    ceiling=MeshBuffer()
    for c in (1.56,4.55,7.35,10.66,14.65,17.61):
        ceiling.box(c-.16,c+.16,.62,13.20,z+2.94,z+3.04,"plaster")
        for y in (2.05,4.56,7.42,10.48):
            ceiling.box(c-.128,c+.13,y-.128,y+.129,z+2.931,z+2.95,"light")
    emit(b,rid+"-beam-coffers-and-inset-downlights",ceiling,"lighting","T471-HALL","photo_estimated",n,room=rid)


def leaf(f,buffer,p,z):
    for x in (p.left,p.right):
        f.band(buffer,x-.035,x+.035,z,z+2.243,-.025,.201,"panelling")
    f.band(buffer,p.left-.035,p.right+.035,z+2.217,z+2.277,-.025,.202,"panelling")
    origin=f.p(p.left+.052,z,.102)
    endpoint=f.p(p.left+.074,z,.978)
    opened=Face(origin[:2],endpoint[:2])
    opened.band(buffer,0,opened.length,z+.03,z+2.214,-.023,.024,"panelling")
    opened.band(buffer,.058,opened.length-.063,z+.22,z+.928,-.037,-.021,"lining")
    opened.line(buffer,[(opened.length-.071,z+.976),(opened.length-.071,z+1.071)],.018,"metal",d=-.044)


def roomrow(b, rows, group, n):
    if not rows: return
    z=FLOORS[n]
    ceiling=FLOORS.get(n+1,CAP)-.215
    cross=ROOM_BORDER[group]
    into_north=group=="north-outer"
    if group=="south": far=.684
    elif group=="north-inner": far=31.331
    else: far=46.716
    walls,doors=MeshBuffer(),MeshBuffer()
    ends=set()
    for index,(a,c,title,use) in enumerate(rows):
        if c-a<.6: continue
        near=.20
        # The courtyard main entry continues straight through its interior arcade.
        if use=="foyer":
            center=ENTRY
            half=1.25
        elif use=="lecture":
            center=17.29
            half=.82
        else:
            center=(a+c)*.5
            half=.45 if c-a<3.0 else .55
        f=Face((a,cross),(c,cross)) if into_north else Face((c,cross),(a,cross))
        mid=math.dist(f.center,(center,cross))
        hole=Port(mid-half,mid+half,z,z+2.24)
        walls.merge(f.wall(z,ceiling,.179,[hole]),lambda u,v,w:(u,v,w))
        if use!="foyer": leaf(f,doors,hole,z)
        for x in (a,c):
            if x not in ends:
                ends.add(x)
                side=Face((x,cross+.01),(x,far)) if into_north else Face((x,far),(x,cross-.01))
                walls.merge(side.wall(z,ceiling,.142,[]),lambda u,v,w:(u,v,w))
        rid=f"471-{level(n)}-{group}-{index+1:02d}"
        rect=(a+.152,min(cross,far)+.14,c-.14,max(cross,far)-.14)
        b.room(rid,level(n),title,use,rect,"documented_use_approximate_location" if use in {"foyer","lecture"} else "inferred")
        fixtures(b,rid,rect,n,use,"north" if into_north else "front")
        if group=="south": outside=S_ROUTE
        else: outside=N_ROUTE
        sign=1 if into_north else -1
        b.path(rid+" through opening",level(n),[(center,outside,z),(center,cross+.23*sign,z),(center,cross+.87*sign,z)],.15)
        if use=="lecture":
            b.path("L4 lecture audience aisle",level(n),[(center,12.44,z),(center,8.34,z),(3.55,8.34,z)],.21)
    emit(b,f"471-{level(n)}-{group}-divided-room-shells",walls,"wall","T471-FAB",n=n,walk="obstacle")
    emit(b,f"471-{level(n)}-{group}-open-room-doors",doors,"door","T471-FAB",n=n,walk="obstacle")


def linkrooms(b,n):
    z=FLOORS[n]
    ceiling=FLOORS[n+1]-.215
    edges=(("west",42.18,39.02,18.28,29.75,26.12),("east",46.72,49.41,19.06,30.43,23.51))
    walls, doors=MeshBuffer(),MeshBuffer()
    for index,(name,x,xouter,y0,y1,d0) in enumerate(edges):
        y=d0+([0,.36,-.17,.27][n-1])
        f=Face((x,y0),(x,y1)) if name=="west" else Face((x,y1),(x,y0))
        mid=abs(y-f.center[1])
        hole=Port(mid-.52,mid+.52,z,z+2.24)
        walls.merge(f.wall(z,ceiling,.174,[hole]),lambda u,v,w:(u,v,w))
        leaf(f,doors,hole,z)
        for yy in (y0,y1):
            side=Face((min(x,xouter),yy),(max(x,xouter),yy))
            walls.merge(side.wall(z,ceiling,.131,[]),lambda u,v,w:(u,v,w))
        rid=f"471-{level(n)}-east-link-{name}"
        title,use=LINK_PROGRAM[n][index]
        rect=(min(x,xouter)+.17,y0+.17,max(x,xouter)-.16,y1-.18)
        b.room(rid,level(n),title,use,rect)
        fixtures(b,rid,rect,n,use,"link-"+name)
        e=-1 if name=="west" else 1
        b.path(rid+" threshold path",level(n),[(LINK_ROUTE,y,z),(x+e*.23,y,z),(x+e*.44,y,z)],.12)
    emit(b,f"471-{level(n)}-link-internal-walls",walls,"wall","T471-FAB",n=n,walk="obstacle")
    emit(b,f"471-{level(n)}-link-open-doors",doors,"door","T471-FAB",n=n,walk="obstacle")


def build_rooms(b):
    for n,z in FLOORS.items():
        roomrow(b,S_PROGRAM[n],"south",n)
        roomrow(b,N_SOUTH.get(n,[]),"north-inner",n)
        roomrow(b,N_NORTH.get(n,[]),"north-outer",n)
        b.path(f"{level(n)} South circulation",level(n),[(.1,S_ROUTE,z),(20.62,S_ROUTE,z),(35.48,S_ROUTE,z),(47.62,S_ROUTE,z)],.19)
        b.path(f"{level(n)} South stair access",level(n),[(35.48,S_ROUTE,z),(35.48,11.78,z),(35.48,8.92,z)],.12)
        if n<=5:
            x0=.83 if n<=2 else 29.17
            b.path(f"{level(n)} North circulation",level(n),[(x0,N_ROUTE,z),(31.50,N_ROUTE,z),(LINK_ROUTE,N_ROUTE,z),(55.18,N_ROUTE,z)],.15)
            b.path(f"{level(n)} North stair access",level(n),[(31.50,N_ROUTE,z),(31.50,41.24,z),(31.50,44.59,z)],.12)
        if n<=4:
            linkrooms(b,n)
            b.path(f"{level(n)} Walk between wings",level(n),[(LINK_ROUTE,S_ROUTE,z),(LINK_ROUTE,22.6,z),
                    (LINK_ROUTE,30.26,z),(LINK_ROUTE,N_ROUTE,z)],.18)
