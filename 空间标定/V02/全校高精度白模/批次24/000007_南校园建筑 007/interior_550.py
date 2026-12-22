"""Furnish the 550 public research rooms and the documented lecture room."""
from math import cos,pi,sin
from metric_geometry import MeshBuffer
from plan_550 import FLOORS,label
from facade_550 import SOUTH

def table(x,y,z,l,d):
    q=MeshBuffer()
    q.cushion(x,y,z+.72,z+.775,l,d,.048,"wood_panel")
    for a in (-1,1):
        b=x+a*(l*.5-.081)
        for c in (-1,1):
            v=y+c*(d*.5-.082)
            q.tube([(b,v,z+.022),(b+a*.013,v,z+.719)],.023,"metal",12)
            q.circle(b,v,z,z+.034,.027,"steel_frame",14)
    q.box(x-l*.5+.076,x+l*.5-.074,y-d*.5+.055,y-d*.5+.101,z+.61,z+.719,"wood_frame")
    return q

def chair(x,y,z,radial=False):
    q=MeshBuffer()
    q.cushion(x,y,z+.423,z+.495,.455,.485,.065,"fabric")
    if radial:
        sections=[(.507,.61,.031),(.530,.88,.045),(.594,.989,.051),(.829,1.,.054),(.916,.938,.037),(.943,.737,.023)]
        for backing in (False,True):
            v=[]
            for h,w,d in sections:
                for i in range(40):
                    angle=i*2*pi/40
                    tx=cos(angle)
                    ty=sin(angle)
                    v.append((x+.138+(h-.5)*.208+(.042 if backing else 0)+(d*.48 if backing else d)*tx,
                              y+.237*w*(1 if ty>=0 else -1)*abs(ty)**.63,z+h))
            faces=[tuple(range(39,-1,-1))]
            for j in range(len(sections)-1):
                for i in range(40):
                    k=(i+1)%40
                    faces.append((40*j+i,40*j+k,40*(j+1)+k,40*(j+1)+i))
            faces.append(tuple(40*(len(sections)-1)+i for i in range(40)))
            q.add(v,faces,"wood_panel" if backing else "fabric",True)
        for side in (-1,1):
            b=y+side*.244
            q.box(x-.147,x+.172,b-.028,b+.027,z,z+.046,"steel_frame")
            q.tube([(x+.09,b,z+.025),(x+.137,b,z+.488),(x+.075,b,z+.607)],.024,"metal",14)
            q.cushion(x+.011,b,z+.595,z+.638,.382,.067,.022,"wood_panel")
    else:
        q.cushion(x+.193,y,z+.615,z+.886,.063,.423,.028,"wood_panel")
        for s in (-1,1):
            q.tube([(x+.162,y+s*.162,z+.447),(x+.207,y+s*.171,z+.842)],.018,"metal",13)
            for t in (-1,1):
                q.tube([(x+t*.192,y+s*.192,z),(x+t*.156,y+s*.159,z+.442)],.021,"metal",13)
    return q

def cabinet(x,y,z,w,d,h,shelves=False):
    q=MeshBuffer()
    for s in (-1,1):
        q.box(x+s*w*.5-.029,x+s*w*.5+.029,y-d*.5,y+d*.5,z+.071,z+h,"wood_frame")
    q.box(x-w*.5,x+w*.5,y-d*.5,y-d*.5+.026,z+.057,z+h,"lining")
    for j in range(5):
        top=z+.092+j*(h-.124)/4
        q.cushion(x,y,top,top+.035,w,d,.018,"wood_panel")
        if not shelves:
            q.box(x-w*.468,x+w*.473,y+d*.5-.033,y+d*.5+.003,top+.044,min(z+h-.043,top+(h-.124)/4-.020),"equipment")
        elif j<4:
            for i in range(int(w/.086)):
                u=x-w*.49+.078*i
                q.box(u,u+.058,y-.071,y+.070,top+.039,top+.214+.047*sin(i+j),"fabric" if i%2 else "linen")
    return q

def workstation(q,x,y,z):
    q.box(x-.17,x+.17,y-.133,y+.127,z,z+.045,"metal")
    q.box(x-.046,x+.046,y+.018,y+.082,z+.045,z+.208,"metal")
    q.box(x-.269,x+.271,y+.062,y+.109,z+.155,z+.487,"steel_frame")
    q.box(x-.244,x+.248,y+.11,y+.128,z+.180,z+.469,"glass_light")
    for i in range(11):
        for j in range(4):
            a=x-.184+i*.031
            c=y+.24+j*.028
            q.box(a,a+.022,c,c+.022,z+.011,z+.023,"porcelain")
    q.box(x-.205,x+.177,y+.225,y+.347,z,z+.011,"wood_frame")

def machine(x,y,z):
    q=MeshBuffer()
    q.box(x-1.31,x+1.12,y-.604,y+.543,z+.06,z+.96,"equipment")
    q.cushion(x-.104,y,z+.956,z+1.027,2.43,1.21,.036,"work_surface")
    for u in (x-1.17,x+.967):
        for v in (y-.49,y+.442):
            q.circle(u,v,z,z+.078,.052,"steel_frame",19)
    for j in range(14):
        u=x-1.24+j*.125
        for i in range(6):
            q.box(u,u+.076,y-.617,y-.603,z+.18+i*.077,z+.203+i*.077,"joint")
    cx=x-.29
    q.lathe(cx,y,[(z+1.023,.37),(z+1.131,.361),(z+1.186,.276),(z+1.706,.268),
                  (z+1.724,.347),(z+1.79,.343),(z+1.812,.199),(z+2.048,.103)],"metal",50)
    for k in range(4):
        dx,dy=cos(k*pi/2),sin(k*pi/2)
        q.tube([(cx+dx*.22,y+dy*.22,z+1.463),(cx+dx*.705,y+dy*.705,z+1.463)],.087,"metal",20)
        q.tube([(cx+dx*.623,y+dy*.623,z+1.463),(cx+dx*.684,y+dy*.684,z+1.463)],.144,"metal",24)
        for j in range(8):
            a=j*pi/4
            u=cx+dx*.696+dy*.122*sin(a)
            v=y+dy*.696-dx*.122*sin(a)
            h=z+1.463+.123*cos(a)
            q.tube([(u,v,h),(u+dx*.016,v+dy*.016,h)],.013,"steel_frame",9)
    q.tube([(cx+.68,y,z+1.463),(cx+1.30,y,z+1.463)],.053,"metal",22)
    q.tube([(cx,y,z+2.025),(cx+.03,y-.14,z+2.221),(cx-.23,y-.28,z+2.245),
            (cx-.40,y-.05,z+2.111),(cx-.39,y+.015,z+1.872)],.029,"rubber",16)
    workstation(q,x+.73,y-.195,z+1.027)
    return q

def fitout(b,n,key,kind,rect,source):
    a,c,l,r=rect
    z=FLOORS[n]
    mid=(a+c)/2
    seq=0
    def put(name,q):
        nonlocal seq
        seq+=1
        b.emit(f"{key}-item-{seq:03d}",name,q,"fixture",(source,),"inferred",label(n),"obstacle",key)
    if kind=="hall":
        yb=(l+r)/2
        q=MeshBuffer()
        for i in range(101):
            y=l+.15+i*(r-l-.30)/100
            q.box(a+.103,a+.151,y-.013,y+.013,z+.043,z+2.904,"wood_panel")
        q.box(a+.152,a+.233,yb-2.22,yb+2.22,z+.942,z+2.89,"steel_frame")
        q.box(a+.233,a+.241,yb-2.181,yb+2.181,z+1.012,z+2.842,"glass_light")
        windows=[x for x in SOUTH if a+.95<x<c-.36]
        for i,x in enumerate(windows):
            for j in (-1,1):
                t=x+j*.510
                lo=z+1.778+(i+j)%3*.137
                q.box(t-.508,t+.502,l+.273,l+.293,lo,z+2.917,"linen")
                q.tube([(t-.517,l+.291,z+2.91),(t+.514,l+.291,z+2.91)],.024,"wood_frame",14)
                for h in range(17):
                    v=lo+h*.037
                    q.box(t-.493,t+.491,l+.293,l+.297,v,v+.008,"fabric")
        put("550 217 slatted front, framed screen and roller blinds",q)
        for row in range(10):
            xx=a+3.77+row*1.563
            pieces=MeshBuffer()
            units=chair(0,0,0,True)
            for j in range(10):
                y=l+.958+j*.701
                pieces.merge(units,lambda x,y0,h:(x+xx,y0+y,h+z))
            put(f"550 lecture row {row+1}, sculpted backs and fixed armrests",pieces)
            if row<4:
                for y in (l+2.10,l+5.58):
                    put("550 lecture writing table with actual support",table(xx-.53,y,z,.442,2.47))
        q=table(a+1.61,l+1.23,z,.59,.56)
        q.box(a+1.39,a+1.81,l+.992,l+1.47,z+.769,z+1.065,"wood_panel")
        q.cushion(a+1.60,l+1.25,z+1.064,z+1.109,.66,.68,.034,"wood_frame")
        q.tube([(a+1.62,l+1.13,z+1.11),(a+1.69,l+1.11,z+1.317),(a+1.78,l+1.13,z+1.354)],.012,"metal",12)
        put("550 lectern bevelled base and gooseneck",q)
        q=MeshBuffer()
        top=FLOORS[n+1]-.260
        for j in range(6):
            x=a+2.59+j*3.01
            for i in range(4):
                y=l+1.03+i*2.04
                q.circle(x,y,top-.009,top+.034,.062,"light",22)
            if j%2==0:
                q.box(x-.322,x+.322,yb-.33,yb+.329,top-.035,top+.070,"porcelain")
                for i in range(8):
                    q.box(x-.271,x+.269,yb-.267+i*.064,yb-.250+i*.064,top-.039,top-.025,"joint")
        x=a+7.39
        q.tube([(x,yb,top-.242),(x,yb,top+.013)],.023,"metal",12)
        q.box(x-.17,x+.14,yb-.165,yb+.159,top-.303,top-.221,"equipment")
        put("550 downlights, cassette HVAC covers and ceiling-mounted projector",q)
    elif kind in {"lab","vacuum","work"}:
        y=l+1.21
        put("550 mounted demonstration instrument enclosure and flanged external body",machine(mid,y,z) if kind=="vacuum" else table(mid,y,z,min(5.3,c-a-.855),1.08))
        if kind!="vacuum":
            q=MeshBuffer()
            for x in (mid-.86,mid+.82): workstation(q,x,y-.11,z+.775)
            put("550 laboratory screens, keys and terminal stands",q)
        q=cabinet(a+.86,l+.486,z,1.14,.652,1.85)
        q.box(a+.405,a+1.307,l+.812,l+.850,z+1.049,z+1.656,"glass_light")
        q.tube([(a+.89,l+.50,z+1.848),(a+.89,l+.50,z+2.427)],.108,"metal",20)
        put("550 separate sample enclosure with accessible service bench",q)
        put("550 laboratory operator seat",chair(mid+1.78,y+1.075,z))
        put("550 instrument drawers with fitted handles",cabinet(c-1.47,l+.355,z,1.78,.583,1.28))
    elif kind=="gallery":
        q=MeshBuffer()
        for j in range(4):
            x=a+.65+j*min(2.65,(c-a-1.28)/4)
            y=l+.64
            q.box(x-.352,x+.358,y-.224,y+.228,z,z+.042,"metal")
            for s in (-1,1):
                q.tube([(x+s*.27,y,z+.041),(x+s*.27,y,z+2.108)],.024,"metal",12)
            q.box(x-.365,x+.366,y-.039,y+.086,z+.831,z+2.162,"wood_frame")
            q.box(x-.328,x+.329,y-.052,y-.041,z+.874,z+2.118,"linen")
        put("550 separate exhibition and poster support panels",q)
    elif kind=="store":
        for j in (-1,1):
            put("550 instrument and archive storage with drawer fronts",cabinet(mid+j*min(1.83,(c-a)*.227),r-.785 if n==2 else r-.324,z,min(2.42,(c-a)*.362),.530,2.089,True))
        put("550 room work table",table(c-1.44,r-1.75,z,1.62,.606))
    elif kind=="foyer":
        for x in (a+.765,c-.725):
            put("550 entry exhibit shelf",cabinet(x,l+1.76,z,.869,.502,1.66,True))
            put("550 reception seating",chair(x,(l+r)*.5,z))
    else:
        for j in (-1,1):
            x=mid+j*min(1.98,(c-a)*.218)
            y=r-.65 if l>8.0 else l+.82
            put("550 room workplace with table apron",table(x,y,z,1.58,.649))
            q=MeshBuffer()
            workstation(q,x+.178,y-.144,z+.775)
            put("550 desk tech with screens and keyboard",q)
            put("550 room seating",chair(x,y+(.559 if l<8 else -.533),z))
