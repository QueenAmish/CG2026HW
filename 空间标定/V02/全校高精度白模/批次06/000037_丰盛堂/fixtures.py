"""Editable furniture and inert teaching-equipment shells for the 583 white model."""

import math

import numpy as np

from design import A101, SPACES, Z, stage_depth
from furniture_common import bookcase, cabinet, monitor, table
from kit import Plane, cube, eased, ellipse, loft, revolve, rod, shift


def chair(add,x,y,z,angle=0.,kind="seat"):
    def put(mat,body,smooth=False):
        add(mat,shift(body,x,y,z,angle),smooth)
    f=(.44 if kind=="auditorium" else .41)
    y0=.223 if kind=="auditorium" else .198
    dz=.473 if kind=="auditorium" else .451
    if kind=="auditorium":
        for s in [-1,1]:
            # A metal side frame, formed arm, folded tablet and separately shaped pad.
            u=s*.227
            put("metal",eased(u-.037,-.174,u+.037,.143,.0,.036,.014))
            put("wood",eased(u-.031,-.128,u+.031,.108,.022,.584,.016))
            put("wood_light",eased(u-.039,-.182,u+.039,.185,.563,.629,.025))
            put("metal",eased(u-.018,-.146,u+.02,-.012,.401,.513,.012))
        put("wood_light",eased(.192,-.233,.294,-.081,.609,.645,.015))
        put("fabric",eased(-f*.5,-y0,f*.5,y0-.018,dz-.052,dz+.033,.034))
        profile=[(-f*.47,.16,.428),(f*.47,.16,.428),(f*.50,.19,.511),
                 (f*.48,.245,.973),(f*.38,.259,1.003),(-f*.38,.259,1.003),
                 (-f*.48,.245,.973),(-f*.50,.19,.511)]
        put("fabric",loft([[(a,b-.064,c) for a,b,c in profile],profile]))
        put("wood_light",eased(-f*.47,.226,f*.47,.273,.573,.961,.017))
        return
    for s in (-1,1):
        u=s*.157
        for sign in (-1,1):
            p=sign*.156
            put("metal",rod([(u,p,0.015),(u*.95,p*.90,dz-.027)],.014,9),True)
            put("joinery",revolve(u,p,[(0.003,.021),(.023,.021)],10),True)
        put("metal",rod([(u,.135,dz-.07),(u,.178,.758)],.018,10),True)
    put("wood_light",eased(-f*.5,-y0,f*.5,y0,dz-.029,dz+.024,.021))
    put("wood_light",eased(-f*.49,.139,f*.49,.192,.618,.812,.026))


def stool(add,x,y,z):
    add("wood_light",revolve(x,y,[(z+.46,.135),(z+.477,.177),(z+.506,.177),(z+.52,.144)],28),True)
    for i in range(4):
        a=.5*math.pi*(i+.5)
        dx,dy=math.cos(a),math.sin(a)
        add("metal",rod([(x+.162*dx,y+.162*dy,z+.009),
                         (x+.119*dx,y+.119*dy,z+.462)],.014,9),True)
        add("joinery",revolve(x+.162*dx,y+.162*dy,[(z,.022),(z+.023,.022)],10),True)
    hoop=ellipse(x,y,z+.235,.123,.123,n=20)
    add("metal",rod([*hoop,hoop[0]],.0085,7),True)


def podium(add,x,y,z,width=1.07):
    w=width
    add("wood",loft([
        [(x-w*.37,y-.29,z),(x+w*.37,y-.29,z),(x+w*.37,y+.25,z),(x-w*.37,y+.25,z)],
        [(x-w*.37,y-.22,z+.89),(x+w*.37,y-.22,z+.89),(x+w*.37,y+.22,z+.89),(x-w*.37,y+.22,z+.89)],
        [(x-w*.49,y-.304,z+1.107),(x+w*.49,y-.304,z+1.107),(x+w*.49,y+.31,z+1.073),(x-w*.49,y+.31,z+1.073)]
    ]))
    add("wood_light",eased(x-w*.51,y-.30,x+w*.51,y+.313,z+1.081,z+1.143,.026))
    add("stone_light",eased(x-.093,y+.31,x+.093,y+.323,z+.905,z+1.045,.017))
    add("metal",rod([(x-w*.17,y+.08,z+1.137),(x-w*.17,y+.029,z+1.221),
                     (x-w*.165,y-.015,z+1.330),(x-w*.145,y-.066,z+1.351)],.011,10),True)
    add("joinery",rod([(x-w*.145,y-.066,z+1.351),(x-w*.124,y-.103,z+1.35)],.018,10),True)


def screen(add,x,y,z,w,h,sign=1.):
    y0,y1=sorted([y-.052*sign,y+.059*sign])
    add("joinery",eased(x-w*.5-.034,y0,x+w*.5+.034,y1,z-.058,z+h+.064,.024))
    y0,y1=sorted([y-.075*sign,y-.042*sign])
    add("paper",eased(x-w*.5+.028,y0,x+w*.5-.028,y1,z+.021,z+h-.022,.012))
    yy=y+.082*sign
    add("metal",rod([(x-w*.5-.08,yy,z+h+.083),(x+w*.5+.08,yy,z+h+.083)],.033,18),True)


def boards(add,x,y,z,w,sign=1.):
    for offset in [-.25,.25]:
        a=x+offset*w
        yy=y-.06*sign
        add("joinery",eased(a-w*.245,yy-.04,a+w*.245,yy+.047,z,z+1.34,.027))
        add("metal",cube(a-w*.239,yy+.044,a+w*.239,yy+.052,z+.025,z+1.31))
        add("stone_light",cube(a-w*.245,yy+.049,a+w*.245,yy+.122,z-.046,z+.006))
        add("paper",eased(a+.192,yy+.073,a+.232,yy+.109,z+.004,z+.017,.004))


def drape(add,x,y1,y2,zlow,ztop,direction=1.):
    ys=np.linspace(y1,y2,1+round((y2-y1)/.028))
    if len(ys)<2:
        return
    def edge(z,side):
        result=[(x+direction*(.045*math.sin(k/.18*math.tau)+side),k,z) for k in ys]
        return result
    ring0=edge(zlow,0)+edge(zlow,.018)[::-1]
    ring1=edge(ztop,0)+edge(ztop,.018)[::-1]
    add("fabric",loft([ring0,ring1]),True)
    add("metal",rod([(x,y1,ztop+.037),(x,y2,ztop+.037)],.016,11),True)


def class_fixtures(add,s,lecture=False):
    a,b,c,d=s.bounds
    dx,dy,ox,oy,w=s.portal()
    z=s.z
    if s.door[0] in {"E","W"}:
        # A shallow rectangular discussion room with storage clear of the inward leaf.
        meeting(add,s,front_screen=True)
        return
    sign=-1. if s.door[0]=="N" else 1.
    front=b+.28 if sign<0 else d-.28
    center=(a+c)*.5
    width=c-a
    rows=max(2,int(((d-b)-3.0)/(1.04 if lecture else 1.10)))
    boards(add,center,front,z+.96,min(width-.8,4.9),sign=-sign)
    projector=4.35 if width>10 else 3.18
    screen(add,center,front-sign*.19,z+.975,min(projector,width-.8),1.64,sign)
    place_x=a+.96
    podium(add,place_x,front-sign*.87,z,.95)
    for x in [center-.92,center+.76]:
        add("fixture_light",eased(x-.25,front-sign*1.12-.17,x+.25,front-sign*1.12+.17,z+2.65,z+2.70,.015))
    aislex=dx
    for j in range(rows):
        q=front-sign*(2.32+j*1.02)
        if q<b+.65 or q>d-.65:
            continue
        for sgn,amt in [(-1,aislex-a-.79),(1,c-aislex-.79)]:
            left,right=(a+.49,aislex-.62) if sgn==-1 else (aislex+.62,c-.48)
            count=int((right-left)/.64)
            if count<=0:
                continue
            length=right-left
            x=(left+right)*.5
            table(add,x,q,z,length,.389 if lecture else .423,.775,trim="wood_light")
            for u in np.linspace(left+.32,right-.32,count):
                chair(add,u,q-sign*.43,z,angle=0 if sign<0 else math.pi)
            if j%3==0:
                edge=left+.13
                add("paper",cube(edge,q-.079,edge+.18,q+.11,z+.773,z+.788))
    if lecture:
        drape(add,c-.25,b+.57,d-.38,z+.265,z+2.97,-1)


def soft_bench(add,x,y,z,length=1.6,reverse=False):
    for corner in [-.41,.41]:
        add("metal",eased(x+corner*length-.05,y-.216,x+corner*length+.05,y+.214,z,z+.17,.016))
    add("wood",eased(x-length*.5,y-.31,x+length*.5,y+.314,z+.14,z+.372,.048))
    add("fabric",eased(x-length*.45,y-.273,x+length*.45,y+.254,z+.327,z+.50,.058))
    dy=-.219 if reverse else .219
    add("fabric",eased(x-length*.45,y+dy-.075,x+length*.45,y+dy+.079,z+.407,z+.87,.046))
    for cx in (x-length*.468,x+length*.465):
        add("wood_light",eased(cx-.031,y-.288,cx+.031,y+.283,z+.37,z+.62,.018))


def meeting(add,s,front_screen=False):
    a,b,c,d=s.bounds
    dx,dy,ox,oy,width=s.portal()
    z=s.z
    x=(a+c)*.5
    y=(b+d)*.5
    # Keep a clear walk to mid-room from each modeled portal.
    if oy:
        y-=oy*.53
    else:
        x-=ox*.49
    l=min(c-a-1.23,(c-a)*.55)
    w=min(1.34,(d-b)*.27)
    l=max(.70,l)
    w=max(.49,w)
    table(add,x,y,z,l,w,.76,trim="wood")
    for t in [-1,1]:
        for value in np.linspace(x-l*.42,x+l*.42,max(2,round(l/.69))):
            chair(add,value,y+t*(w*.5+.34),z,angle=0 if t>0 else math.pi)
        chair(add,x+t*(l*.5+.27),y,z,angle=-t*math.pi*.5)
    for value in np.linspace(x-.35*l,x+.35*l,3):
        add("paper",eased(value-.088,y-.057,value+.081,y+.11,z+.758,z+.78,.005))
    if front_screen:
        go=b+.225 if oy>=0 else d-.225
        screen(add,(a+c)*.5,go,z+.98,min(c-a-.60,3.48),1.41,-1. if oy>=0 else 1.)
        podium(add, min(c-.54,a+.77),go+.58 if oy>=0 else go-.58,z,.76)


def operational_shell(add,x,y,z,mode="meter",turn=0.):
    def p(mat,o,sm=False):
        add(mat,shift(o,x,y,z,turn),sm)

    if mode=="optics":
        # Geometric shapes for benches and ordinary teaching optics without operational details.
        p("metal",eased(-.30,-.083,.305,.083,0.,.039,.008))
        p("joinery",cube(-.29,-.032,.293,.033,.038,.049))
        for k in [-.207,.02,.209]:
            p("stone",eased(k-.045,-.071,k+.045,.072,.043,.082,.009))
            p("metal",rod([(k,0,.081),(k,0,.287)],.012,11),True)
            p("metal",rod([(k-.031,0,.23),(k+.031,0,.23)],.044,22),True)
            p("glazing",rod([(k-.05,0,.23),(k+.054,0,.23)],.032,20),True)
        return

    p("equipment",eased(-.196,-.115,.196,.126,.0,.187,.018))
    p("stone",eased(-.200,-.132,.200,-.109,.017,.164,.011))
    p("glass_matte",eased(-.165,-.142,.035,-.131,.049,.153,.005))
    for i in range(3):
        p("screen",cube(-.15,-.145,.016-i*.023,-.142,.074+i*.024,.080+i*.024))
    for u in [.09,.149]:
        p("metal",rod([(u,-.132,.121),(u,-.158,.121)],.025,12),True)
        for i in range(3):
            p("joinery",rod([(u-.02+i*.021,-.135,.056),(u-.02+i*.021,-.148,.056)],.007,8),True)
    for i in range(8):
        p("metal",cube(.159-i*.024,.011,.169-i*.024,.103,.186,.190))
    for a in (-1,1):
        for b in (-1,1):
            p("joinery",revolve(a*.144,b*.094,[(0.0,.031),(.014,.032)],12),True)


def hood(add,x,y,z,w=1.74):
    # Cabinet geometry records the appearance of the contemporary teaching space only.
    d=.68
    cabinet(add,x,y,z,w,d,.81,scope="doors")
    add("stone",eased(x-w*.51,y-d*.53,x+w*.51,y+d*.53,z+.787,z+.846,.025))
    for q in (-1,1):
        u=x+q*(w*.485-.023)
        add("wall",eased(u-.033,y-d*.49,u+.033,y+d*.49,z+.846,z+2.22,.013))
        add("joinery",cube(u-.02,y-d*.52,u+.024,y-d*.48,z+1.23,z+2.17))
    add("wall",cube(x-w*.47,y+d*.384,x+w*.47,y+d*.49,z+.844,z+2.207))
    add("wall",eased(x-w*.47,y-d*.487,x+w*.47,y+d*.484,z+1.922,z+2.24,.026))
    add("glazing",eased(x-w*.43,y-d*.493,x+w*.43,y-d*.473,z+1.335,z+1.931,.008))
    add("metal",rod([(x-w*.41,y-d*.526,z+1.326),(x+w*.41,y-d*.526,z+1.326)],.019,11),True)
    add("metal",eased(x-.23,y-.233,x+.235,y+.23,z+2.21,z+2.65,.037))
    for a in np.linspace(x-w*.34,x+w*.34,13):
        add("metal",cube(a-.007,y-d*.5-.007,a+.007,y-d*.5+.006,z+2.061,z+2.167))
    add("fixture_light",cube(x-w*.39,y-d*.227,x+w*.39,y-d*.072,z+1.885,z+1.913))


def lab(add,s):
    a,b,c,d=s.bounds
    z=s.z
    u,v,oi,oj,w=s.portal()
    rows=max(1,round((d-b-1.56)/2.37))
    width=c-a
    wet=s.use=="wet"
    optics=s.use=="physics"
    eb=s.use=="electronics"
    for j in range(rows):
        y=b+1.03+j*min(2.36,(d-b-2.0)/max(1,rows-1))
        for lo,hi in [(a+.64,u-.83),(u+.83,c-.62)]:
            span=hi-lo
            if span<1.55:
                continue
            if wet and s.variant%2 and j==rows-1:
                span*=.88
            mid=(lo+hi)*.5
            table(add,mid,y,z,span,.95,.855,trim="stone_light" if wet else "wood_light",lab=True)
            n=max(1,round(span/1.27))
            for k,x in enumerate(np.linspace(mid-span*.5+.41,mid+span*.5-.41,n)):
                if eb and (k+j)%2==0:
                    monitor(add,x,y+.12,z+.853)
                    operational_shell(add,x+.19,y-.17,z+.853,"meter")
                elif optics:
                    operational_shell(add,x,y,z+.853,"optics" if (j+k+s.variant)%4 else "meter")
                elif not wet or (k+j)%3==0:
                    operational_shell(add,x,y,z+.853,"meter",turn=.06*(k%3-1))
                else:
                    add("metal",revolve(x,y,zprofile(z+.858),19),True)
                if not (abs(x-u)<.85 and abs(y-v)<1.6):
                    offset=.62 if (j%2 or s.variant%2) else -.62
                    if b+.28<y+offset<d-.28:
                        stool(add,x,y+offset,z)
    for x in np.linspace(a+1.24,c-1.25,max(2,round(width/3.55))):
        y=d-.47 if oj<0 else b+.48
        if abs(u-x)<.78:
            continue
        if wet and (s.variant%3)!=1:
            hood(add,x,y,z,min(1.59,width*.23))
        else:
            cabinet(add,x,y,z,min(1.44,width*.20),.54,1.14,scope="drawers" if eb else "doors")
    yy=d-1.10 if oj<0 else b+1.12
    screen(add,min(c-.55,a+1.28),yy,z+1.31,1.46,.91,1. if oj<0 else -1.)


def zprofile(z):
    return [(z,.114),(z+.022,.124),(z+.054,.124),(z+.062,.109),(z+.075,.087)]


def equipment_rack(add,x,y,z):
    for sx in (-1.,1.):
        for sy in (-1.,1.):
            u=x+sx*.69
            v=y+sy*.23
            add("metal",eased(u-.026,v-.026,u+.026,v+.026,z+.015,z+1.81,.008))
            add("joinery",eased(u-.041,v-.041,u+.041,v+.041,z,z+.024,.006))
    for floor in (.22,.70,1.15,1.61):
        add("stone",eased(x-.72,y-.262,x+.72,y+.262,z+floor-.025,z+floor,.009))
        for n in (-1,0,1):
            xa=x+n*.42
            length=.27+.078*((n+int(floor*10))%3)
            add("equipment",eased(xa-length*.5,y-.178,xa+length*.5,y+.163,z+floor,z+floor+.236,.016))
            add("stone_light",eased(xa-.092,y-.185,xa+.092,y-.176,z+floor+.112,z+floor+.171,.007))


def long_room_work(add,s):
    x0,y0,x1,y1=s.bounds
    if x1-x0<9.5 or y1-y0<2.95:
        return
    if s.use not in {"storage","technical","office","study"}:
        return
    entrance=s.door[0]
    if entrance not in {"S","N"}:
        return
    north=entrance=="S"
    side=1. if north else -1.
    z=s.z
    base=y1 if north else y0
    for idx,x in enumerate(np.arange(x0+3.67,x1-1.11,2.66)):
        if s.use=="storage":
            equipment_rack(add,x,base-side*.41,z)
        elif s.use=="technical":
            y=base-side*1.01
            table(add,x,y,z,1.83,.75,.862,trim="stone_light",lab=True)
            operational_shell(add,x-.24,y,z+.856,"meter" if idx%3 else "optics")
            cabinet(add,x+.31,y+side*.022,z,.42,.492,.783,scope="drawers")
            if idx%2==0:
                stool(add,x-.36,y-side*.64,z)
            else:
                add("metal",rod([(x-.19,y,z+.86),(x-.19,y,z+1.29),(x+.42,y,z+1.32)],.012,11),True)
        else:
            y=base-side*.98
            table(add,x,y,z,1.47,.68,.753)
            chair(add,x,y-side*.62,z,angle=0 if north else math.pi)
            if s.use=="office":
                monitor(add,x,y+side*.054,z+.753,fac=-1 if north else 1)
                cabinet(add,x+.48,y,z,.37,.45,.707,scope="drawers")
            else:
                add("paper",eased(x-.17,y-.12,x+.086,y+.081,z+.753,z+.78,.009))
                add("metal",rod([(x+.44,y-.154,z+.753),(x+.44,y-.154,z+1.19),
                                 (x+.20,y-.121,z+1.20)],.013,12),True)


def sanctuary(add,s):
    long_room_work(add,s)
    a,b,c,d=s.bounds
    dx,dy,oi,oj,w=s.portal()
    z=s.z
    # Edge banks remain out of the door swing and the walking aisle.
    x=c-.56 if oi<0 else a+.57
    for y in np.linspace(b+.52,d-.53,max(2,round((d-b)/1.21))):
        cabinet(add,x,y,z,.54,.79,1.72,scope="drawers" if s.use=="technical" else "doors")
    u=(a+c)*.5
    v=(b+d)*.5
    if s.use=="lounge":
        for y in [b+1.18,d-1.18]:
            l=max(1.,min(2.40,c-a-1.63))
            soft_bench(add,u,y,z,l,y>b+1.22)
        table(add,u,v+.21,z,1.33,.62,.47)
        return
    if s.use=="restroom":
        for y in np.linspace(b+.54,d-.54,max(1,round((d-b)/1.08))):
            a0=a+.48
            add("stone_light",eased(a0-.205,y-.197,a0+.249,y+.197,z+.782,z+.866,.031))
            add("stone_light",revolve(a0,y,[(z+.745,.096),(z+.785,.137),(z+.823,.166),(z+.849,.153)],21),True)
            add("metal",rod([(a0-.137,y,z+.865),(a0-.137,y,z+.973),(a0-.062,y,z+.973)],.012,10),True)
            add("glass_matte",cube(a+.152,y-.154,a+.176,y+.155,z+1.11,z+1.65))
        return
    if s.use=="study":
        x=min(c-.88,a+1.61)
        for y in np.arange(b+.68,d-.54,1.27):
            if abs(y-dy)<.6 and oi<0:
                continue
            table(add,x,y,z,1.07,.66,.75)
            chair(add,x,y+.64,z)
            add("paper",cube(x-.28,y-.25,x+.012,y+.04,z+.75,z+.768))
        bookcase(add,min(c-.67,a+.89),d-.42,z,min(1.23,c-a-.26),.38,1.86,seed=s.id)
        return
    if s.use=="storage":
        cabinet(add,u,min(d-1.3,b+1.03),z,min(1.38,max(.71,c-a-1.6)),.48,1.18)
        return

    x=min(c-.55,a+.85) if oi<0 else min(c-.71,a+1.12)
    y=d-.62 if oj<0 else b+.65 if oj>0 else min(d-.75,b+1.23)
    w=min(max(.70,c-a-1.65),1.56)
    t=min(.67,(d-b)*.26)
    table(add,x,y,z,w,t,.75,lab=s.use=="technical")
    monitor(add,x,y-.07,z+.751)
    if b+.24<y+.62<d-.29 and abs(y+.62-dy)>.61:
        chair(add,x,y+.62,z)
    if s.use=="technical":
        operational_shell(add,x+.26,y+.121,z+.751,"meter")


def structural_hall(add,glass,s):
    a,b,c,d=A101
    z=stage_depth(-31.)
    center=(a+c)*.5
    screen(add,center,b+.50,z+1.15,7.20,3.02,-1.)
    podium(add,center-4.44,b+2.61,z+.32)
    for x in (center-5.52,center+5.35):
        add("joinery",eased(x-.31,b+1.31,x+.31,b+1.78,z+.32,z+1.21,.037))
        for h in np.linspace(z+.45,z+1.02,15):
            add("metal",cube(x-.21,b+1.768,x+.21,b+1.788,h-.008,h+.008))
    for i in range(12):
        y=-29.96+1.095*i
        zm=stage_depth(y)
        for x in np.r_[np.linspace(6.73,15.54,14),np.linspace(17.55,23.54,10)]:
            chair(add,float(x),y,zm,kind="auditorium")
    for x in (a+.243,c-.243):
        for y in np.arange(b+1.13,d-.36,.36):
            add("wood",eased(x-.058,y-.143,x+.058,y+.142,stage_depth(y)+.10,13.74,.017))
        for y in np.arange(b+2.69,d-1.1,2.84):
            add("fixture_light",eased(x-.10,y-.14,x+.10,y+.13,12.60,12.94,.012))
    for y in [b+3.89,b+10.24]:
        drape(glass,c-.27,y,y+2.76,stage_depth(y)+.09,13.63,-1)
    for x in [6.04,23.95]:
        for y in np.arange(-29.4,-17.,1.17):
            z1=stage_depth(float(y))
            add("metal",cube(x-.23,y-.026,x+.23,y+.024,z1+.002,z1+.013))
    for x in [11.2,16.3,21.4]:
        add("equipment",eased(x-.167,b+1.41,x+.153,b+1.717,13.38,13.61,.021))
        add("metal",rod([(x,b+1.53,13.52),(x,b+1.53,13.80)],.026,10),True)


def build_furniture(reg):
    confirmed={"A1-101","A1-106","A4-402","C4-401","C5-501","C5-502","C5-503"}
    for level,rooms in SPACES.items():
        for s in rooms:
            cid=s.id+"-fixtures"
            state="photo_estimated" if s.id in confirmed or (s.level[0]=="B" and s.use=="wet") else "inferred"
            basis=s.reference
            add=reg.component(cid,s.label+" · 可编辑家具与设备","furniture",level,level,state,basis,"obstacle",s.id)
            if s.use=="lecture_hall":
                soft=reg.component(s.id+"-soft-panels","A101 侧帘与声光细部","furniture",level,level,state,basis,None,s.id)
                structural_hall(add,soft,s)
                assoc=[cid,s.id+"-soft-panels"]
            elif s.use in {"classroom","medium_hall"}:
                class_fixtures(add,s,s.number=="106" or s.use=="medium_hall")
                assoc=[cid]
            elif s.use=="meeting":
                meeting(add,s,True)
                assoc=[cid]
            elif s.use in {"wet","dry","electronics","physics"}:
                lab(add,s)
                assoc=[cid]
            else:
                sanctuary(add,s)
                assoc=[cid]
            reg.room(s.id,level,s.label,s.use,s.state,assoc)
    w=reg.component("A1-entry-foyer-fixtures","东大厅固定柜台、导览牌和寄存椅","furniture","A1","A1","inferred",("FS-06","FS-12"),"obstacle","A1-FOYER")
    z=Z["A1"]
    soft_bench(w,23.31,4.48,z,2.09,False)
    cabinet(w,23.33,-3.87,z,1.76,.62,.85)
    cabinet(w,17.47,3.87,z,1.34,.69,.86,scope="drawers")
    add_display=w
    add_display("metal",eased(18.1,3.98,18.56,4.30,z,z+.044,.021))
    add_display("metal",rod([(18.32,4.15,z+.035),(18.32,4.15,z+1.54)],.023,11),True)
    add_display("paper",eased(18.1,4.12,18.53,4.18,z+1.03,z+1.65,.021))
    reg.room("A1-FOYER","A1","东主门厅","lobby","inferred",["A1-entry-foyer-fixtures"])
