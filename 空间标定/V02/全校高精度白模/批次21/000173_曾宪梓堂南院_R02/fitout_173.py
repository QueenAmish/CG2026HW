"""Editable single-object furniture and demonstration props."""
import math
from metric_geometry import MeshBuffer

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

