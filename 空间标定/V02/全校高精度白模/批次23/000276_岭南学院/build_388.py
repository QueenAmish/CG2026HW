"""Assemble 388 from the framed site plan and historic arched frontage."""
import gzip,json,sys
from math import ceil,cos,pi,sin,atan2,degrees
from pathlib import Path

import bpy

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from metric_geometry import Builder,Face,MeshBuffer,Port,basic_rails,materials
from plan_388 import O,U,V,TRANSFORM,FLOORS,EAVES,TOP,STAIR,RUN,PROGRAM,CENTER,L,W,world,label
from decks_267 import plates,surface_tree,section_height
from room_388 import furnish

def emit(b,key,name,mesh,role,source="388-program",n=None,state="inferred",walk=None,room=None):
    return b.emit("388-"+key,name,mesh,role,(source,),state,label(n) if n else "",walk,room)


def curved_window(f,p,detail,front,fan=False):
    a,c,z,h=p.left,p.right,p.bottom,p.head
    size=c-a
    for s,t in ((a-.027,a+.065),(c-.065,c+.027)):
        f.band(detail,s,t,z,h,.150,.253,"wood_frame")
    f.band(detail,a,c,z-.014,z+.079,.10,.24,"wood_frame")
    if fan:
        f.fan(detail,(a+c)*.5,h,size*.5,p.rise,.136,27,"brick",-.028)
        f.fan(detail,(a+c)*.5,h,size*.5-.13,p.rise-.065,.055,58,"wood_frame",.162)
        f.fan(detail,(a+c)*.5,h,size*.27,p.rise*.44,.026,40,"metal",.128)
        f.fan(detail,(a+c)*.5,h,size*.103,p.rise*.158,.029,23,"metal",.128)
        for i in range(1,12):
            angle=i*pi/12
            x=(a+c)*.5
            r=size*.5-.102
            f.line(detail,[(x+r*.18*cos(angle),h+p.rise*.15*sin(angle)),
                           (x+r*cos(angle),h+(p.rise-.041)*sin(angle))],.015,"metal",.16,10)
            if front and 1<i<11:
                xc=x+r*.68*cos(angle)
                zc=h+p.rise*.66*sin(angle)
                f.line(detail,[(xc+.037*cos(j*2*pi/16),zc+.047*sin(j*2*pi/16)) for j in range(17)],.008,"metal",.167,9)
        f.prism(detail,[(a+.077,h+.019),(c-.077,h+.019)]+[((a+c)*.5+(size*.5-.082)*cos(j*pi/29),h+(p.rise-.052)*sin(j*pi/29)) for j in range(1,30)],.213,.222,"glass")
        f.band(detail,a+.035,c-.035,h-.042,h+.031,.12,.239,"wood_frame")
    else:
        f.band(detail,a-.039,c+.035,h-.049,h+.035,.11,.24,"wood_frame")
        for i in range(7):
            xx=a+(c-a)*i/7
            f.band(detail,xx+.014,xx+(c-a)/7-.015,h+.011,h+.117,-.016,.032,"brick")
    cols=4 if fan else 2 if size<1.05 else 3
    for i in range(cols):
        s=a+i*size/cols
        t=a+(i+1)*size/cols
        if i:
            f.band(detail,s-.032,s+.031,z+.045,h-.023,.133,.238,"wood_frame")
        for j in range(3):
            low=z+(h-z)*j/3
            top=z+(h-z)*(j+1)/3
            f.band(detail,s+.039,t-.042,low+.036,top-.031,.205,.218,"glass")
            if j:
                f.band(detail,s+.017,t-.018,low-.026,low+.027,.13,.238,"wood_frame")
            if fan and front:
                f.line(detail,[(s+.065,low+.073),((s+t)*.5,low+(top-low)*.76),(t-.065,low+.073)],
                  .009,"metal",.172,10)
    f.band(detail,a-.075,c+.075,z-.069,z-.006,-.084,.20,"brick")
    f.band(detail,a-.103,c+.103,z-.095,z-.060,-.108,.12,"stone_dark")


def ceramic(f,q,s,z,width=.248):
    """Open eight-petal ceramic block with square arrises and a recessed radial wheel."""
    a,b=s-width/2,s+width/2
    c,d=z-width/2,z+width/2
    for i,j,k,l in [(a,b,c,c+.024),(a,b,d-.024,d),(a,a+.024,c+.023,d-.023),(b-.024,b,c+.023,d-.023)]:
        f.band(q,i,j,k,l,-.034,.089,"ceramic_light")
    curve=[(s+(.067+.023*cos(8*t))*cos(t),z+(.067+.023*cos(8*t))*sin(t)) for t in [i*pi/44 for i in range(89)]]
    f.line(q,curve,.013,"ceramic_light",.034,9)
    for i in range(8):
        t=(i+.5)*pi/4
        f.line(q,[(s+.079*cos(t),z+.079*sin(t)),(s+.110*cos(t),z+.110*sin(t))],.011,"ceramic_light",.033,9)


def frontface(b,face,positions,u_from_s,z,zt,key):
    ports=[]
    q,ornament=MeshBuffer(),MeshBuffer()
    for u,kind,width in positions:
        s=u_from_s(u)
        a,c=s-width/2,s+width/2
        if kind=="narrow":
            p=Port(a,c,z+1.01,z+2.51)
            ports.append(p)
            curved_window(face,p,q,True)
        elif kind=="entry":
            p=Port(a,c,z,z+2.16,.81)
            ports.append(p)
            for t,k in ((a-.046,a+.11),(c-.11,c+.046)):
                face.band(q,t,k,z,z+2.171,.11,.34,"wood_frame")
            face.band(q,a+.04,c-.04,z+2.095,z+2.174,.105,.346,"wood_frame")
            face.fan(q,s,z+2.16,width*.5,.81,.165,31,"brick",-.021)
            face.fan(q,s,z+2.16,width*.5-.07,.75,.044,58,"wood_frame",.10)
            face.fan(q,s,z+2.16,width*.265,.39,.027,47,"metal",.022)
            face.fan(q,s,z+2.16,width*.119,.17,.024,37,"metal",.022)
            for j in range(1,12):
                angle=j*pi/12
                face.line(q,[(s+width*.11*cos(angle),z+2.16+.157*sin(angle)),
                             (s+(width*.5-.078)*cos(angle),z+2.16+.753*sin(angle))],.014,"metal",.050,13)
            face.prism(q,[(a+.07,z+2.175),(c-.07,z+2.175)]+[(s+(width*.5-.074)*cos(j*pi/37),z+2.17+.76*sin(j*pi/37)) for j in range(1,38)],.267,.280,"glass")
            leaf=(width-.27)*.5
            for flip,x in [(1,a+.098),(-1,c-.098)]:
                def axes(u,h,v):
                    return face.p(x+flip*(.15*u+v*.99),h,.336+.99*u-.15*v)
                for a0,c0,lo,hi in [(0,.11,.020,2.073),(leaf-.094,leaf,.02,2.073),(.11,leaf-.094,.018,.169),(.11,leaf-.094,1.966,2.077)]:
                    q.prism([(a0,z+lo),(c0,z+lo),(c0,z+hi),(a0,z+hi)],-.035,.033,"wood_frame",matrix=axes,flip=flip>0)
                for j in range(3):
                    low=z+.182+j*.593
                    q.prism([(.119,low),(leaf-.104,low),(leaf-.104,low+.521),(.119,low+.521)],-.027,.023,"wood_panel",matrix=axes,flip=flip>0)
                q.tube([axes(leaf-.15,z+1.05,.045),axes(leaf-.15,z+1.19,.045)],.017,"metal",13)
            for flip,t in [(1,a+.073),(-1,c-.073)]:
                for j in range(5):
                    u=t+flip*(j*.025)
                    v=.071+j*.041
                    face.line(q,[(u,z+.049),(u,z+2.14)],.011,"metal",v,10)
                    if j:
                        for h in (z+.55,z+1.47):
                            face.line(q,[(u-flip*.024,h-.115),(u,h),(u-flip*.024,h+.115)],.009,"metal",v-.02,9)
        else:
            p=Port(a,c,z+.976,z+2.33,.63 if kind=="arch_small" else .73)
            ports.append(p)
            curved_window(face,p,q,True,True)
        if kind!="entry":
            vent=width-.135
            l,r=s-vent/2,s+vent/2
            lo,hi=z+.219,z+.659
            ports.append(Port(l,r,lo,hi))
            n=1 if width<.7 else max(4,round(width/.29))
            for i in range(n):
                ss=l+(r-l)*(i+.5)/n
                x,y,_=face.p(ss,0,.057)
                q.lathe(x,y,[(lo,.079),(lo+.035,.073),(lo+.082,.056),(lo+.116,.065),(lo+.183,.085),
                  (lo+.252,.070),(lo+.311,.047),(hi-.041,.055),(hi-.015,.068),(hi,.071)],"ceramic_light",24)
            face.band(q,l,r,lo-.055,lo,-.062,.182,"brick")
            face.band(q,l-.02,r+.02,hi,hi+.119,-.056,.186,"brick")
            face.band(q,l,r,lo,hi,.259,.287,"wood_frame")
        if kind in ("arch","arch_small") and key=="west-middle":
            p0,p1=s-.896,s+.896
            ports.append(Port(p0,p1,z+3.281,z+3.807))
            face.band(ornament,p0,p1,z+3.281,z+3.806,.244,.266,"joint")
            face.band(ornament,p0-.027,p1+.027,z+3.24,z+3.281,-.032,.085,"brick")
            for j in range(7):
                for row in (0,1):
                    ceramic(face,ornament,s+(j-3)*.253,z+3.42+row*.255)
        if kind=="narrow":
            ports.append(Port(s-.128,s+.128,z+2.818,z+3.067))
            face.band(ornament,s-.128,s+.128,z+2.817,z+3.067,.205,.225,"joint")
            ceramic(face,ornament,s,z+2.943,.237)
    solid=face.wall(z,zt,.345,ports,masonry=True)
    # Brick build-up and dressed coping complete the edges of each parapet segment.
    face.band(ornament,0,face.length,zt-.102,zt+.010,-.078,.411,"brick")
    face.band(ornament,0,face.length,zt+.012,zt+.054,-.103,.443,"stone_dark")
    for i in range(ceil(face.length/.119)):
        a=max(0,i*.119+.003)
        c=min(face.length,a+.114)
        if c>a+.015:
            face.band(ornament,a,c,zt-.201,zt-.107,-.032,.012,"brick")
    emit(b,key+"-wall","388 lower brick arcade and open reveals",solid,"wall","388-west",1,"photo_estimated","obstacle")
    if q.faces:
        emit(b,key+"-infill","388 doors, radial fanlights, lattices and ceramic balusters",q,"door" if any(x[1]=="entry" for x in positions) else "window","388-west",1,"photo_estimated","obstacle")
    emit(b,key+"-details","388 parapet raised courses and ceramic openwork",ornament,"moulding","388-west",1,"photo_estimated")


def elevations(b,packet):
    z=FLOORS[1]
    for i,(a,c) in enumerate(zip(packet["ground_outline"],packet["ground_outline"][1:]+packet["ground_outline"][:1])):
        f=Face(a,c)
        if abs(a[1]-c[1])<.001 and a[1]>W-.43:
            if f.length>10:
                setout=[(6.21,"arch",1.79),(7.99,"narrow",.57),(CENTER,"entry",1.66),(11.69,"narrow",.57),(13.40,"arch",1.82)]
                key="west-middle"
            else:
                setout=[((a[0]+c[0])/2,"arch_small",1.44)]
                key=f"west-return-{i}"
            frontface(b,f,setout,lambda x:a[0]-x,z,13.87,key)
            continue
        q=MeshBuffer()
        ports=[]
        if abs(a[1]-c[1])<.005 and a[1]<.10:
            stations=((2.2,1.61),(6.06,1.38),(9.62,1.54),(13.51,1.65),(17.02,1.5))
            ports=[Port(s-w/2,s+w/2,z+.895,z+2.39,.54 if i==0 else 0) for s,w in stations]
        elif f.length>10:
            ports=[Port(s-w/2,s+w/2,z+1.005,z+2.51,.38 if j==1 else 0) for j,(s,w) in enumerate([(2.42,1.22),(5.80,1.44),(9.35,.92)])]
        wall=f.wall(z,13.82,.34,ports,masonry=True)
        for p in ports:
            curved_window(f,p,q,False,bool(p.rise))
        f.band(q,0,f.length,13.80,13.901,-.067,.365,"stone_dark")
        f.band(q,0,f.length,z+.012,z+.103,-.052,.035,"stone")
        emit(b,f"l1-side-{i}","388 lower side or rear fired-brick bays",wall,"wall","388-program",1,"inferred","obstacle")
        emit(b,f"l1-side-finish-{i}","388 matching joined corner sills, reveals and copings",q,"window","388-program",1,"inferred","obstacle")

    u0,u1,v0,v1=TOP
    ring=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        f=Face(a,c)
        for n in (2,3):
            z=FLOORS[n]
            high=FLOORS.get(n+1,EAVES)
            q=MeshBuffer()
            if i==2:
                raw=[(2.35,1.63),(6.01,1.75),(9.79,1.67)]
            elif i==0:
                raw=[(1.62,1.08),(4.60,1.38),(7.69,1.41),(10.95,1.12)]
            elif i==1:
                raw=[(2.22,.96),(6.17,.95)]
            else:
                raw=[(2.0,1.2),(4.56,.82),(6.90,1.05)]
            ports=[Port(s-w/2,s+w/2,z+(.86 if n==2 else .73),z+(2.13 if n==2 else 2.28)) for s,w in raw]
            wall=f.wall(z,high,.295,ports,masonry=True)
            for p in ports:
                curved_window(f,p,q,False)
            if n==3:
                f.band(q,0,f.length,high-.128,high+.024,-.044,.11,"stone")
                f.band(q,0,f.length,high-.091,high-.055,-.081,.097,"brick")
            if i==2 and n==2:
                p=ports[1]
                f.band(q,p.left-.50,p.right+.50,p.head+.075,p.head+.19,-.57,.075,"stone_dark")
                f.band(q,p.left-.53,p.right+.54,p.head+.165,p.head+.229,-.60,.078,"tile")
            emit(b,f"upper-wall-{n}-{i}","388 setback upper brick wall",wall,"wall","388-west" if i==2 else "388-map",n,"photo_estimated" if i==2 else "inferred","obstacle")
            emit(b,f"upper-finish-{n}-{i}","388 upper sash pockets and trimmed sills",q,"window","388-west" if i==2 else "388-map",n,"photo_estimated" if i==2 else "inferred","obstacle")



def partition(b,key,start,end,n,station=None,opening=1.15):
    z=FLOORS[n]
    high=FLOORS.get(n+1,EAVES)-.222
    f=Face(start,end)
    cut=[]
    if station is not None:
        s=(station[0]-start[0])*f.u[0]+(station[1]-start[1])*f.u[1]
        cut=[Port(s-opening/2,s+opening/2,z,z+2.19)]
    q=f.wall(z,high,.14,cut)
    emit(b,f"part-{n}-{key}",f"388 restored room partition {key}",q,"wall",n=n,walk="obstacle")
    q=MeshBuffer()
    intervals=[(0,f.length)] if not cut else [(0,cut[0].left),(cut[0].right,f.length)]
    for u,v in intervals:
        for p,r in ((-.024,-.001),(.146,.161)):
            f.band(q,u,v,z+.008,z+.109,p,r,"wood_frame")
    if cut:
        p=cut[0]
        for u,v in [(p.left-.045,p.left+.068),(p.right-.068,p.right+.045)]:
            f.band(q,u,v,z,z+2.219,-.037,.183,"wood_frame")
        f.band(q,p.left,p.right,z+2.109,z+2.224,-.039,.184,"wood_frame")
        def basis(x,h,d):
            return f.p(p.left+.08+x*.102+d*.994,h,.15+x*.995-d*.102)
        w=opening-.149
        q.prism([(0,z+.015),(w,z+.015),(w,z+2.077),(0,z+2.077)],-.037,.032,"wood_frame",matrix=basis,flip=True)
        for j in range(3):
            h=z+.125+j*.631
            q.prism([(.093,h),(w-.081,h),(w-.081,h+.502),(.093,h+.502)],-.047,-.035,"wood_panel",matrix=basis,flip=True)
        q.tube([basis(w-.14,z+.985,-.064),basis(w-.14,z+1.08,-.064)],.012,"metal",13)
    if q.faces:
        emit(b,f"door-{n}-{key}",f"388 hardwood trim and fitted open leaf {key}",q,"door" if cut else "moulding",n=n,walk="obstacle")


def rooms(b,n):
    z=FLOORS[n]
    p=lambda name,coords:b.path(f"388-L{n}-{name}",label(n),[(a,c,z) for a,c in coords],.155)
    if n==1:
        partition(b,"104-room-line",(.31,4.72),(8.80,4.72),n,(6.05,4.72))
        partition(b,"104-lobby-return",(8.80,4.72),(8.80,.27),n)
        partition(b,"reception-line",(.30,7.68),(8.70,7.68),n,(5.82,7.68))
        partition(b,"reception-door-side",(8.70,11.57),(8.70,7.68),n)
        partition(b,"north-office-line",(19.23,4.70),(11.22,4.70),n,(14.99,4.70))
        partition(b,"north-office-return",(11.22,4.70),(11.22,.29),n)
        partition(b,"toilet-doorway",(8.80,3.84),(11.22,3.84),n,(9.49,3.84),.97)
        partition(b,"archive-line",(11.27,8.14),(19.23,8.14),n,(16.31,8.14))
        partition(b,"archive-lobby-return",(11.27,8.14),(11.27,11.56),n)
        p("entry-to-primary-stair",[(CENTER,11.65),(CENTER,6.0),(11.05,6.0),(11.05,5.18)])
        p("104-from-main-hall",[(CENTER,5.84),(6.05,5.84),(6.05,4.38)])
        p("west-guest-reception",[(CENTER,6.05),(5.82,6.05),(5.82,7.94)])
        p("research-office",[(CENTER,5.97),(16.08,5.97),(15.03,5.48),(14.99,4.53)])
        p("north-archive",[(CENTER,6.04),(16.31,6.04),(16.31,8.20),(16.31,8.37)])
        p("main-floor-sanitary",[(CENTER,5.98),(9.49,4.63),(9.49,3.67)])
    else:
        partition(b,"south-seminar", (3.72,5.25),(9.83,5.25),n,(5.73,5.25))
        partition(b,"south-seminar-east-return",(9.83,1.25),(9.83,5.25),n)
        partition(b,"east-meeting",(9.83,4.22),(15.70,4.22),n,(11.00,4.22))
        partition(b,"west-office",(3.72,7.38),(8.71,7.38),n,(5.81,7.38))
        partition(b,"west-office-return",(8.71,9.29),(8.71,7.38),n)
        p("stair-to-upper-hall",[(11.02,7.11),(10.49,6.13),(7.63,6.13),(5.81,6.13)])
        p("upper-seminar",[(5.73,6.14),(5.73,4.99)])
        p("upper-west-reception",[(5.81,6.15),(5.81,7.58)])
        p("east-office",[(10.54,6.17),(10.97,5.03),(11.00,4.03)])
    for key,name,use,rect,source in PROGRAM[n]:
        room=f"388-L{n}-{key}"
        b.room(room,label(n),name,use,rect,"documented_use_approximate_location" if source in {"388-room104","388-room2"} else "inferred")
        furnish(b,n,room,name,use,rect,z,source)
    q=MeshBuffer()
    for a,y in [(5.41,2.74),(8.12,2.63),(10.35,5.98),(13.15,2.34),(6.43,8.66)]:
        h=FLOORS.get(n+1,EAVES)-.22
        q.box(a-.47,a+.47,y-.106,y+.106,h-.107,h-.065,"plaster")
        q.box(a-.452,a+.452,y-.087,y+.087,h-.117,h-.102,"light")
    emit(b,f"floor-lights-{n}","388 room and hall solid lamp fittings",q,"lighting",n=n)


def stair(b,n):
    left,right,bottom,top=STAIR
    a,c,y0,y1=RUN
    z,t=FLOORS[n],FLOORS[n+1]
    mid=(z+t)/2
    w=.485
    rise=(t-z)*.5
    count=ceil(rise/.179)
    q,guards=MeshBuffer(),MeshBuffer()
    route=[(11.03,y0,z)]
    for i,(u,v,low,high,y) in enumerate([(a,c,z,mid,y0),(c,a,mid,t,y1)]):
        dx=(v-u)/count
        for j in range(count):
            aa=u+dx*j
            cc=aa+dx
            grade=low+(high-low)*(j+1)/count
            q.box(min(aa,cc),max(aa,cc),y-w,y+w,grade-.197,grade,"stone")
            q.box(aa-.012,aa+.016,y-w,y+w,grade-.036,grade-.002,"stone_dark")
            route.append(((aa+cc)/2,y,grade))
        q.prism([(u,low-.075),(v,high-.075),(v,high-.251),(u,low-.251)],y-w+.025,y+w-.025,"stone_dark",
            matrix=lambda x,h,d:(x,d,h),flip=True)
        side=y-w+.009 if i==0 else y+w-.009
        for j in range(count+1):
            f=j/count
            x=u+(v-u)*f
            h=low+(high-low)*f
            q.circle(x,side,h+.04,h+.066,.030,"stone_dark",14)
            guards.lathe(x,side,[(h+.049,.026),(h+.11,.02),(h+.75,.013),(h+.91,.023)],"wood_frame",16)
        guards.tube([(u,side,low+.917),(v,side,high+.917)],.041,"wood_panel",20)
        if i==0:
            x=(c+right)*.5
            route.extend([(x,y0,mid),(x,y1,mid)])
    q.box(c-.014,right+.038,y0-w,y1+w,mid-.220,mid,"stone")
    q.box(c-.014,right+.038,y0-w,y1+w,mid-.252,mid-.201,"stone_dark")
    q.box(left-.121,a+.02,y0-w,y0+w,z-.20,z,"stone")
    q.box(left-.121,a+.02,y1-w,y1+w,t-.20,t,"stone")
    basic_rails(guards,(right-.041,y0-w),(right-.041,y1+w),mid,.923,.144)
    basic_rails(guards,(c+.095,y0+w),(c+.095,y1-w),mid,.923,.144)
    route.append((11.03,y1,t))
    emit(b,f"stair-{n}",f"388 centre stair {n} to {n+1} with continuous slab and mid platform",q,"stair",n=n,walk="support")
    emit(b,f"stair-guard-{n}",f"388 stairs hardwood profile and short newels",guards,"railing",n=n,walk="obstacle")
    b.path(f"388 stair {n} to {n+1}",label(n+1),route,.155)


def shell_roof(b):
    u0,u1,v0,v1=TOP
    lo,hi=u0-.66,u1+.66
    a,c=v0-.64,v1+.63
    ym=(a+c)*.5
    q,flutes,edge=MeshBuffer(),MeshBuffer(),MeshBuffer()
    eave=EAVES+.118
    zridge=eave+1.56
    for sign,yedge in [(-1,a),(1,c)]:
        def pt(s,t):
            back=1-t
            left=lo+.69*t
            right=hi-.69*t
            x=left+(right-left)*s
            y=yedge+(ym-yedge)*t
            curl=.14*(abs(2*s-1)**4)*(back**2.4)
            z=eave+1.56*(t**1.47)+curl
            return x,y,z
        m,k=50,26
        verts=[pt(i/m,j/k) for j in range(k+1) for i in range(m+1)]
        faces=[(j*(m+1)+i,j*(m+1)+i+1,(j+1)*(m+1)+i+1,(j+1)*(m+1)+i) for j in range(k) for i in range(m)]
        count=len(verts)
        closed=faces+[tuple(x+count for x in reversed(f)) for f in faces]
        border=[k0 for k0 in range(m+1)]+[j*(m+1)+m for j in range(1,k+1)]+[k*(m+1)+i for i in range(m-1,-1,-1)]+[j*(m+1) for j in range(k-1,0,-1)]
        closed.extend((j,i,i+count,j+count) for j,i in zip(border,border[1:]+border[:1]))
        stable=verts+[(x,y,z-.123) for x,y,z in verts]
        q.add(stable,closed if sign==-1 else [list(reversed(f)) for f in closed],"roof")
        for i in range(68):
            s=(i+.49)/68
            row=[(x,y,z+.030) for x,y,z in [pt(s,j/26) for j in range(27)]]
            flutes.tube(row,.047,"tile",10)
            x,y,z=pt(s,0)
            flutes.tube([(x,y+sign*.024,z+.021),(x,y+sign*.094,z+.024)],.052,"ridge",14)
        drip=[pt(i/51,0) for i in range(52)]
        for dy,dz,r,mat in [(.025,-.009,.057,"tile"),(.068,-.100,.042,"wood_frame"),(-.04,-.163,.051,"wood_panel")]:
            edge.tube([(x,y+sign*dy,z+dz) for x,y,z in drip],r,mat,14)
        for i in range(22):
            x,y,z=pt((i+.55)/22,0)
            yy=v0+.044 if sign==-1 else v1-.044
            edge.tube([(x,yy,eave-.265),(x,y-sign*.09,z-.15)],.038,"wood_frame",10)
    ridge_a=lo+.69
    ridge_b=hi-.69
    edge.tube([(ridge_a-.20,ym,zridge+.15),(ridge_a+.26,ym,zridge+.116),
               (ridge_b-.27,ym,zridge+.116),(ridge_b+.20,ym,zridge+.15)],.096,"ridge",20)
    for x,sign in [(ridge_a,-1),(ridge_b,1)]:
        q.prism([(a,eave-.25),(c,eave-.25),(ym,zridge-.10)],x-.088,x+.088,"brick",matrix=lambda y,z,x:(x,y,z),flip=False)
        edge.tube([(x,aa,zz) for aa,zz in [(a,eave+.16),(a+(ym-a)*.28,eave+.28),(ym,zridge+.13),
                                            (c-(c-ym)*.29,eave+.27),(c,eave+.16)]],.054,"ridge",14)
    emit(b,"roof-shell","388 two roof slopes and solid gable returns",q,"roof","388-roof",state="photo_estimated")
    emit(b,"roof-tile","388 full lane of editable tile barrels and round drip caps",flutes,"roof_tile","388-west",state="photo_estimated")
    emit(b,"roof-edges","388 sill brackets, layered eave and ridge",edge,"roof_detail","388-west",state="photo_estimated")



def letters(b,text,h,x,y,z,finish,key,max_width=None):
    # Convert typographic outlines to editable mesh so the exported file has no font dependency.
    f=bpy.data.curves.new(key,"FONT")
    f.body=text
    f.size=h
    f.align_x="CENTER"
    f.extrude=.0029
    f.bevel_depth=.0007
    path=Path("C:/Windows/Fonts/msyh.ttc")
    if path.exists():
        f.font=bpy.data.fonts.load(str(path),check_existing=True)
    temp=bpy.data.objects.new("temporary 388 lettering",f)
    bpy.context.scene.collection.objects.link(temp)
    bpy.context.view_layer.update()
    ev=temp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    font_mesh=ev.to_mesh()
    q=MeshBuffer()
    coords=[v.co.copy() for v in font_mesh.vertices]
    polygons=[tuple(p.vertices) for p in font_mesh.polygons]
    ev.to_mesh_clear()
    bpy.data.objects.remove(temp,do_unlink=True)
    bpy.data.curves.remove(f)
    if not coords:
        return
    width=max(v.x for v in coords)-min(v.x for v in coords)
    factor=min(1.,max_width/width) if max_width and width>0 else 1.
    q.add([(x-u[0]*factor,y+u[2],z+u[1]*factor) for u in coords],polygons,finish)
    emit(b,key,f"388 {text}",q,"inscription","388-sign",1,"photo_estimated")


def plaque(b):
    q=MeshBuffer()
    y=11.896
    z=FLOORS[1]
    q.box(CENTER-1.18,CENTER+1.18,y-.023,y+.020,z+3.315,z+3.718,"stone_light")
    q.box(CENTER-.992,CENTER+.992,y-.023,y+.015,z+3.319,z+3.342,"plaster")
    q.box(CENTER-1.255,CENTER+1.257,y-.017,y+.056,z+3.732,z+3.812,"brick")
    q.box(CENTER-1.14,CENTER+1.16,y-.016,y+.052,z+3.250,z+3.305,"brick")
    q.box(CENTER-.97-.157,CENTER-.97+.15,y-.012,y+.029,z+1.88,z+2.07,"joint")
    emit(b,"ma-name-plaque","388 inscribed white stone tablet, soldier lintel and number plate",q,"sign","388-sign",1,"photo_estimated")
    letters(b,"所待招彪應馬",.218,CENTER,y+.018,z+3.454,"stone_dark","stone-lettering",2.05)
    letters(b,"嶺南（大學）學院",.267,CENTER,y+.019,z+3.056,"wood_frame","school-lettering",2.72)
    letters(b,"388",.097,CENTER-1.01,y+.031,z+1.921,"plaster","number",.197)
    q=MeshBuffer()
    for u in (CENTER-1.151,CENTER+1.135):
        axis=(u,y+.15)
        h=z+2.21
        q.tube([(u,y-.023,h-.07),(u,y+.079,h-.14),(u,y+.221,h-.106),(u,y+.237,h+.005)],.025,"metal",14)
        q.lathe(*axis,[(h+.0,.045),(h+.045,.072),(h+.083,.094),(h+.256,.131),(h+.278,.130)],"glass_light",8)
        for i in range(4):
            a=i*pi/2+pi/4
            q.tube([(u+.066*cos(a),y+.15+.066*sin(a),h+.05),(u+.132*cos(a),y+.15+.132*sin(a),h+.271)],.012,"wood_frame",10)
        q.lathe(*axis,[(h+.268,.142),(h+.291,.141),(h+.327,.101),(h+.370,.031),(h+.391,.024)],"metal",16)
    emit(b,"wall-entry-lamps","388 paired entry lanterns and authentic curved arm profiles",q,"lighting","388-porch2011",1,"photo_estimated")


def site(b,packet):
    z=FLOORS[1]
    p=packet["site"]
    q=MeshBuffer()
    q.add(p["vertices"],p["faces"],"site",True)
    emit(b,"site","388 localized pavement-to-subgrade transition",q,"site","388-site",walk="support")
    tree=surface_tree(p["vertices"],p["faces"])
    ref=json.load(gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8"))
    reference=surface_tree(ref["vertices"],ref["faces"])
    def height(x,y):
        v=section_height(tree,x,y)
        return section_height(reference,*world(x,y,0)[:2]) if v is None else v
    ring=packet["ground_outline"]
    foot=MeshBuffer()
    records=[]
    for a,c in zip(ring,ring[1:]+ring[:1]):
        f=Face(a,c)
        count=ceil(f.length/.35)
        for i in range(count):
            aa=f.length*i/count
            cc=f.length*(i+1)/count
            left=min(z-.019,height(*f.p(aa,0,-.058)[:2])-.05)
            right=min(z-.019,height(*f.p(cc,0,-.058)[:2])-.05)
            f.prism(foot,[(aa,left),(cc,right),(cc,z),(aa,z)],-.074,.173,"stone")
        x,y,_=f.p(f.length*.42,0,-.175)
        records.append((x,y,height(x,y)))
    emit(b,"edge-plinth","388 stepped base with grade-dependent embed",foot,"foundation","388-site",walk="obstacle")
    q=MeshBuffer()
    first=12.90
    y1=12.47
    h=height(CENTER,first+.019)+.010
    mids=(h+z)/2
    if not .031<z-h<=.60:
        raise ValueError(f"Unsupported entry approach height {h:.3f}")
    q.box(CENTER-1.031,CENTER+1.031,11.79,y1,h-.16,z,"stone_light")
    q.box(CENTER-1.082,CENTER+1.082,y1,first,h-.16,mids,"stone_light")
    q.box(CENTER-1.08,CENTER+1.08,first-.039,first,mids-.037,mids-.005,"stone_dark")
    q.box(CENTER-1.031,CENTER+1.031,y1-.035,y1,z-.038,z-.005,"stone_dark")
    emit(b,"portal-treads","388 two signed entrance treads and landing",q,"stair","388-west",1,"photo_estimated","support")
    terrace=MeshBuffer()
    sample=[]
    for j in range(36):
        y=first+(16.4-first)*j/36
        end=first+(16.4-first)*(j+1)/36
        for i in range(14):
            a=CENTER-1.10+i*.157
            c=CENTER-1.10+(i+1)*.157
            pts=[(u,v,height(u,v)+.014) for u,v in [(a,y),(c,y),(c,end),(a,end)]]
            terrace.add(pts,[(0,1,2,3)],"walk")
    for y in (16.25,15.65,15.0,14.3,13.52,12.96):
        sample.append((CENTER,y,height(CENTER,y)+.014))
    curb=MeshBuffer()
    for x in (CENTER-1.129,CENTER+1.129):
        for j in range(15):
            a=13.002+j*.169
            c=a+.163
            ground_a=height(x,a)
            ground_c=height(x,c)
            f=Face((x,a),(x,c))
            f.prism(curb,[(0,ground_a-.055),(f.length,ground_c-.055),
                         (f.length,ground_c+.049),(0,ground_a+.049)],-.035,.042,"stone")
    emit(b,"side-curbs","388 recessed approach side border curb",curb,"site_detail","388-west",1,"photo_estimated")
    emit(b,"approach-path","388 contiguous approach from the campus route",terrace,"site_path","388-site",1,walk="support")
    steps=[(CENTER,(y1+first)*.5,mids),(CENTER,12.22,z),(CENTER,11.72,z)]
    b.path("388 main outdoor walkway and both entrance steps","L1",sample+steps,.195)
    records+=steps[:2]+[sample[0]]
    metric=[a[2]-r for a,r in zip(p["vertices"],p["reference_z"])]
    cut=fill=0.
    for f in p["faces"]:
        a,c,d=[p["vertices"][i] for i in f]
        area=abs((c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0]))/2
        delta=sum(metric[i] for i in f)/3
        cut-=area*min(0,delta)
        fill+=area*max(0,delta)
    return [dict(id=f"388-contact-{i+1}",xyz=b.xyz(x)) for i,x in enumerate(records)],{
        "approx_cut_m3":cut,"approx_fill_m3":fill,"max_cut_m":-min(metric),"max_fill_m":max(metric),
        "reference_kind":"frozen campus display surface","method":"local reversible approach and bounded transition"}


def main():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    packet=json.load(gzip.open(ROOT/"construction_388.json.gz","rt",encoding="utf8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="388 | 馬應彪招待所"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.world=bpy.data.worlds.new("Neutral white model")
    mats=materials("388")
    for key,color in {"wood_frame":(.441,.437,.422),"wood_panel":(.638,.626,.602),"ceramic_light":(.513,.527,.51)}.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(*color,1)
        mats[key]=mat
    b=Builder(scene,campus,{"transformation":TRANSFORM},mats)
    for n,z in FLOORS.items():
        q=MeshBuffer()
        plates(q,packet["slabs"]["base" if n==1 else "upper"],z,z-.213,"floor")
        if n==2:
            plates(q,packet["slabs"]["terrace"],z+.016,z-.224,"roof")
        emit(b,f"floor-{n}",f"388 solid floor set L{n}",q,"floor","388-map",n,walk="both")
        b.control(f"388-floor-{n}",n-1)
        b.records["levels"].append({"id":label(n),"floor_z_m":z,"state":"photo_estimated","source_id":"388-west"})
        if n>1:
            q=MeshBuffer()
            a,c,l,r=STAIR
            for start,end in [((a+.035,l+.043),(c-.048,l+.043)),((c-.048,l+.043),(c-.048,r-.04)),
                              ((c-.048,r-.04),(a+.035,r-.04)),((a+.033,5.72),(a+.033,6.48))]:
                basic_rails(q,start,end,z,.92,.145)
            if n==3: basic_rails(q,(a+.033,l+.043),(a+.033,5.74),z,.92,.145)
            emit(b,f"opening-rails-{n}",f"388 floorwell guard L{n}",q,"railing","388-program",n,walk="obstacle")
    q=MeshBuffer()
    plates(q,packet["slabs"]["roof"],EAVES-.008,EAVES-.227,"plaster")
    emit(b,"ceiling-deck","388 external roof plate and interior ceiling",q,"ceiling","388-roof",3,walk="both")
    for n in FLOORS:
        rooms(b,n)
        if n<3:
            stair(b,n)
    elevations(b,packet)
    shell_roof(b)
    plaque(b)
    contacts,grade=site(b,packet)
    from render_388 import configure
    configure(scene)
    b.control("388-west-middle-wall",2)
    b.control("388-portal-treads",4)
    model={k:campus[k] for k in ("part_id","entity_id","geometry_revision","coordinates","true_height_m","true_base_H_m")}
    model.update(b.records,display_name="388 栋马应彪招待所",aliases=["岭南学院","马应彪招待室","马应彪堂"],
        scene=scene.name,collection="Campus_Model",display_revision="MA388-R01",campus_building_number="388",
        frozen_outline=campus["frozen_plan"],display_ground_outline=[b.xyz((*v,0))[:2] for v in packet["ground_outline"]],
        site_contacts=contacts,grade=grade,levels_visible=3,fourth_level_plan_label_pending="2021 plan F4; floor extent unknown",
        transform=TRANSFORM)
    (ROOT/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    main()
