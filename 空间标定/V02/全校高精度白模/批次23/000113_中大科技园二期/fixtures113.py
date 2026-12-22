"""Editable furniture and classroom/display equipment installed by the 705 floor program."""
import math
from geometry113 import Geometry


def chair(g,x,y,z,back=1.,desk=False):
    g.box(x-.243,x+.243,y-.219,y+.219,z+.418,z+.486,"fabric")
    if desk:
        g.cylinder(x,y,z+.062,z+.419,.045,"metal")
        for i in range(5):
            u=x+.235*math.cos(i*math.tau/5)
            v=y+.235*math.sin(i*math.tau/5)
            g.beam((x,y,z+.069),(u,v,z+.061),.034,.044,"metal")
            g.cylinder(u,v,z+.008,z+.076,.040,"dark",8)
    else:
        for u in (x-.183,x+.183):
            for v in (y-.171,y+.171):
                g.box(u-.018,u+.018,v-.019,v+.019,z,z+.422,"metal")
    v=y+back*.18
    g.box(x-.221,x+.221,v-.034,v+.034,z+.486,z+(.95 if desk else .86),"fabric")


def table(g,x,y,z,u,v,computer=False,dir=1.):
    g.box(x-u/2,x+u/2,y-v/2,y+v/2,z+.705,z+.755,"wood")
    for a in (x-u/2+.09,x+u/2-.09):
        for b in (y-v/2+.08,y+v/2-.08):
            g.box(a-.023,a+.023,b-.022,b+.022,z,z+.709,"metal")
    if computer:
        d=y+dir*.14
        g.box(x-.119,x+.119,d-.09,d+.09,z+.755,z+.778,"frame")
        g.box(x-.025,x+.025,d-.02,d+.02,z+.776,z+.93,"frame")
        g.box(x-.25,x+.25,d-.031,d+.029,z+.915,z+1.216,"dark")
        g.box(x-.211,x+.211,d-.034,d-.030,z+.95,z+1.188,"glass")
        g.box(x-.18,x+.18,y-dir*.10-.074,y-dir*.10+.074,z+.756,z+.774,"metal")


def bench(g,x,y,z,length=1.65):
    g.box(x-length*.5,x+length*.5,y-.235,y+.235,z+.405,z+.495,"fabric")
    for u in (x-length*.5+.13,x+length*.5-.13):
        g.box(u-.065,u+.065,y-.19,y+.19,z,z+.41,"metal")


def racks(g,x,y,z,w,h=1.40):
    g.box(x-w*.5,x+w*.5,y-.195,y+.195,z,z+.085,"metal")
    g.box(x-w*.5,x+w*.5,y+.155,y+.211,z+.083,z+h,"wood")
    for u in (x-w*.5,x+w*.5-.027):
        g.box(u,u+.027,y-.21,y+.195,z+.086,z+h,"wood")
    for v in (0.,.33,.67,.98):
        up=z+.085+v*(h-.115)
        g.box(x-w*.5+.027,x+w*.5-.027,y-.188,y+.157,up,up+.028,"wood")
    for i in range(6):
        u=x-w*.5+.09+(i+.5)*(w-.18)/6
        g.box(u-.045,u+.045,y-.092,y+.112,z+.12,z+.375+(i%3)*.027,"tile")


def planter(g,u,v,z,w=.75,d=.44,h=.58):
    g.box(u-w/2,u+w/2,v-d/2,v+d/2,z,z+h-.07,"plinth")
    g.box(u-w/2+.025,u+w/2-.025,v-d/2+.026,v+d/2-.026,z+h-.07,z+h-.035,"garden")
    for k in range(4):
        x=u-w*.28+k*w*.19
        g.cylinder(x,v,z+h-.045,z+h+.24+.04*(k%2),.018,"garden",8)
        g.beam((x,v,z+h+.02),(x-.10,v+.13,z+h+.19),.10,.024,"garden")
        g.beam((x,v,z+h+.08),(x+.11,v-.13,z+h+.22),.09,.028,"garden")


def toilets(x,y,z):
    g=Geometry()
    for j in range(3):
        yy=y+j*.86
        g.box(x-.29,x+.29,yy-.26,yy+.255,z,z+.26,"tile")
        g.cylinder(x,yy-.01,z+.26,z+.414,.228,"white",14)
        g.cylinder(x,yy-.01,z+.413,z+.437,.171,"plinth",14)
        g.box(x-.22,x+.22,yy+.166,yy+.293,z+.373,z+.677,"tile")
        if j < 2:
            g.box(x-.66,x+.43,yy+.443,yy+.475,z+.071,z+1.92,"soffit")
    x+=1.27
    g.box(x-.22,x+.22,y-.42,y+1.39,z+.73,z+.79,"tile")
    for j in range(2):
        yy=y-.053+j*.93
        g.cylinder(x,yy,z+.79,z+.837,.181,"white",16)
        g.cylinder(x,yy+.138,z+.837,z+.964,.019,"metal",8)
    return g


def screen(g,x,y,z,w=2.8,h=1.29,stand=True):
    g.box(x-w/2,x+w/2,y-.052,y+.044,z+.95,z+.95+h,"dark")
    g.box(x-w/2+.06,x+w/2-.06,y-.059,y-.052,z+1.01,z+.89+h,"glass")
    if stand:
        g.box(x-.68,x+.68,y-.13,y+.16,z,z+.953,"wood")


def case(g,x,y,z):
    g.box(x-.54,x+.54,y-.43,y+.43,z,z+.69,"equipment")
    g.box(x-.54,x+.54,y-.43,y+.43,z+.69,z+.735,"glass_clear")
    # Hollow framed case over a small project object. The case is readable at a low viewing angle.
    for u in (-.43,.40):
        for v in (-.35,.33):
            g.box(x+u,x+u+.026,y+v,y+v+.026,z+.735,z+1.395,"frame")
    for vv in (-.352,.354):
        g.box(x-.43,x+.427,y+vv,y+vv+.011,z+.735,z+1.388,"glass_clear")
    g.box(x-.429,x+.43,y-.35,y+.35,z+1.388,z+1.404,"glass_clear")
    g.cylinder(x,y,z+.737,z+.81,.20,"metal")
    g.box(x-.145,x+.145,y-.09,y+.09,z+.81,z+1.02,"tile")


def work(g,u0,u1,v0,v1,z):
    u,v=u1-u0,v1-v0
    n=max(1,min(13,int((u-1.5)/1.85)))
    m=2 if v>6.8 else 1
    y=(v0+v1)*.5
    for j in range(m):
        yy=y+(j-(m-1)/2)*2.32
        sign=1. if j==0 else -1.
        for i in range(n):
            x=u0+.75+(i+.5)*(u-1.5)/n
            table(g,x,yy,z,1.31,.67,True,sign)
            chair(g,x,yy-sign*.65,z,-sign,True)
    racks(g,(u0+u1)*.5,min(v1-.39,y+2.17),z,min(2.7,u-.4))


def fitout(style,u0,u1,v0,v1,z):
    g=Geometry()
    u,v=u1-u0,v1-v0
    x,y=(u0+u1)*.5,(v0+v1)*.5
    if style=="work":
        work(g,u0,u1,v0,v1,z)
    elif style in {"meeting","immersive","lounge","training"}:
        if style in {"meeting","immersive"}:
            w=min(6.4,u*.58)
            p=y-min(.2,v*.07)
            table(g,x,p,z,w,1.14)
            n=max(2,round(w/.86))
            for j in range(n):
                xx=x-w*.43+j*w*.86/(n-1)
                for s in (-1,1):
                    chair(g,xx,p+s*.88,z,s)
            screen(g,x,y+min(v*.42,2.13),z,min(2.8,u*.76))
            if style=="immersive":
                case(g,u0+.80,y-.35,z)
                planter(g,u1-.71,y+.42,z)
        elif style=="training":
            n=max(2,min(6,int((u-1.)/1.54)))
            m=max(1,min(4,int((v-2.0)/1.22)))
            for j in range(m):
                yy=v0+.85+j*1.14
                for i in range(n):
                    xx=u0+.57+(i+.5)*(u-1.15)/n
                    table(g,xx,yy,z,1.18,.42)
                    chair(g,xx,yy-.43,z,-1.)
            y1=min(v1-.28,v0+2.04+1.13*(m-1))
            screen(g,x,y1,z,min(u*.66,2.8),1.34)
        else:
            bench(g,x-1.,y,z,1.53)
            bench(g,x+1.,y,z,1.53)
            table(g,x,y+.66,z,1.32,.57)
            planter(g,x+.25,y-.94,z)
    elif style in {"office","service","reception","control"}:
        count=2 if u>5.2 else 1
        for j in range(count):
            xx=x+(j-(count-1)/2)*1.77
            table(g,xx,y+.25,z,1.48,.68,True,-1.)
            chair(g,xx,y+.91,z,1.,True)
            chair(g,xx,y-.47,z,-1.)
        racks(g,x,min(v1-.24,y+1.70),z,min(2.57,u-.33),1.35)
        if style in {"service","reception"}:
            g.box(x-1.12,x+1.12,y-1.04,y-.73,z,z+1.07,"white")
            g.box(x-1.14,x+1.14,y-1.06,y-.71,z+1.07,z+1.11,"stone")
    elif style in {"retail","storage","plant"}:
        count=max(1,min(6,int(u/1.65)))
        for j in range(count):
            xx=u0+.67+(j+.5)*(u-1.34)/count
            if style=="plant":
                g.box(xx-.50,xx+.50,y-.47,y+.45,z,z+.15,"concrete")
                g.box(xx-.46,xx+.46,y-.42,y+.40,z+.15,z+1.61,"equipment")
                for k in range(7):
                    g.box(xx-.375,xx+.375,y-.441,y-.407,z+.58+.109*k,z+.61+.109*k,"frame")
                g.beam((xx+.39,y+.22,z+.49),(xx+.73,y+.22,z+.49),.108,.114,"metal")
            else:
                racks(g,xx,y+.58,z,1.14,1.8)
        if style=="retail":
            g.box(x-.62,x+.62,y-1.31,y-.62,z,z+1.03,"wood")
            g.box(x-.65,x+.65,y-1.33,y-.61,z+1.03,z+1.07,"stone")
    elif style=="gallery":
        screen(g,x,v1-.25,z,min(u*.84,6.63),1.89)
        for j in range(4):
            xx=u0+.72+j*(u-1.44)/3
            case(g,xx,y-.29+(j%2)*.84,z)
        for j in range(4):
            xx=u0+.85+j*(u-1.80)/3
            y0=y-1.33
            g.box(xx-.34,xx+.34,y0-.27,y0+.28,z,z+.75,"equipment")
            g.box(xx-.35,xx+.35,y0-.29,y0+.29,z+.75,z+.786,"white")
    elif style=="flex":
        g.box(u0+1.0,u1-1.0,v1-1.81,v1-.3,z,z+.18,"soffit")
        screen(g,x,v1-.39,z+.18, min(u*.63,6.1),1.50,False)
        for k in range(max(4,min(12,int((u-1.6)/.76)))):
            xx=u0+1.2+k*.68
            for j in range(4):
                chair(g,xx,v0+.83+j*.70,z,-1.)
        table(g,x+.63,v1-1.05,z+.18,1.46,.65)
    else:
        raise ValueError(style)
    return g
