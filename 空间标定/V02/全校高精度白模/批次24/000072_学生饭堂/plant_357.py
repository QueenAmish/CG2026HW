"""Inspectable metalwork for the inferred 357 third-floor extraction pair."""
import math

import numpy as np
from shapely.geometry import Point

from geometry_357 import Geometry, INF, VENTILATION, vec


def loft_tube(g,outer,inner,material):
    for ia in range(len(outer)-1):
        for i in range(len(outer[ia])):
            j=(i+1)%len(outer[ia])
            g.face([outer[ia][i],outer[ia][j],outer[ia+1][j],outer[ia+1][i]],material)
            g.face([inner[ia][j],inner[ia][i],inner[ia+1][i],inner[ia+1][j]],material)
    for i in range(len(outer[0])):
        j=(i+1)%len(outer[0])
        g.face([outer[0][j],outer[0][i],inner[0][i],inner[0][j]],material)
        g.face([outer[-1][i],outer[-1][j],inner[-1][j],inner[-1][i]],material)


def adapter(g,x,y,z,outer,wall):
    """Transform a square plenum outlet to a round, thin-wall collar."""
    angles=np.linspace(0.,2*math.pi,24,endpoint=False)
    radial=[vec((math.cos(a),math.sin(a),0.)) for a in angles]
    outer_rings=[]
    inner_rings=[]
    for half_span,radius,zz in ((.300,None,z),(.273,outer+.019,z+.187),(None,outer,z+.322)):
        center=vec((x,y,zz))
        for offset,rings in ((0.,outer_rings),(wall,inner_rings)):
            points=[]
            for ray in radial:
                square=(half_span-offset)/max(abs(ray[0]),abs(ray[1])) if half_span is not None else None
                if square is None:
                    shape_radius=radius-offset
                elif radius is None:
                    shape_radius=square
                else:
                    shape_radius=(square+radius-offset)*.5
                points.append(center+ray*shape_radius)
            rings.append(points)
    loft_tube(g,outer_rings,inner_rings,"stainless")


def circular_run(g,x,y,z,d,travel,radius):
    """Form two rolled bends and the end spigot, with actual wall thickness."""
    bend=.335
    z0=z+1.406
    profile=[(0.,z0,0.,1.),(0.,z+1.557,0.,1.)]
    for a in np.linspace(0.,math.pi/2,10)[1:]:
        profile.append((bend*(1-math.cos(a)),z+1.557+bend*math.sin(a),math.sin(a),math.cos(a)))
    profile.append((travel-bend,z+1.557+bend,1.,0.))
    for a in np.linspace(0.,math.pi/2,10)[1:]:
        profile.append((travel-bend+bend*math.sin(a),z+1.557+bend+bend*(1-math.cos(a)),math.cos(a),math.sin(a)))
    profile.append((travel,z+2.975,0.,1.))
    side=vec((-d[1],d[0],0.))
    along=vec((d[0],d[1],0.))
    outer=[]
    inner=[]
    for step,height,ds,dz in profile:
        center=vec((x,y,height))+along*step
        tangent=along*ds+vec((0.,0.,dz))
        flip=np.cross(tangent,side)
        args=np.linspace(0.0,2*math.pi,28,endpoint=False)
        outer.append([center+radius*(side*math.cos(a)+flip*math.sin(a)) for a in args])
        inner.append([center+(radius-.014)*(side*math.cos(a)+flip*math.sin(a)) for a in args])
    first_face=len(g.faces)
    loft_tube(g,outer,inner,"stainless")
    return range(first_face,len(g.faces)-2*len(outer[0]))


def flange(g,x,y,z,radius,mat="metal",bolts=True):
    ring=Point(x,y).buffer(radius+.054,quad_segs=7).difference(Point(x,y).buffer(radius-.014,quad_segs=7))
    g.prism(ring,z,z+.036,mat)
    if bolts:
        for a in np.linspace(0.,2*math.pi,8,endpoint=False):
            bx=x+(radius+.027)*math.cos(a)
            by=y+(radius+.027)*math.sin(a)
            g.cylinder(bx,by,z+.032,z+.048,.016,"stainless",6)


def louver_plate(g,x0,x1,y,z):
    # The sloped blade drains outward. The other blades remain separated by air gaps.
    cuts=[(y-.080,z+.020),(y+.033,z-.023),(y+.047,z-.009),(y-.070,z+.042)]
    a=[(x0,*point) for point in cuts]
    b=[(x1,*point) for point in cuts]
    g.face(reversed(a),"metal")
    g.face(b,"metal")
    for i in range(4):
        j=(i+1)%4
        g.face([a[i],a[j],b[j],b[i]],"metal")


def housing(g,x,y,z,width,depth):
    a,b=x-width/2,x+width/2
    rear,front=y-depth/2,y+depth/2
    min_z,head=z+.272,z+1.060
    g.box(a,rear,b,front,min_z,min_z+.052,"stainless")
    g.box(a,rear,b,rear+.058,min_z+.053,head-.045,"stainless")
    g.box(a,rear+.059,a+.055,front,min_z+.052,head-.044,"stainless")
    g.box(b-.055,rear+.059,b,front,min_z+.052,head-.044,"stainless")
    # Top is fabricated from four throat edges rather than a plate across the duct.
    square=x-.265,x+.265,y-.265,y+.265
    for x0,y0,x1,y1 in ((a,rear,square[0],front),(square[1],rear,b,front),
                       (square[0],rear,square[1],square[2]),(square[0],square[3],square[1],front)):
        g.box(x0,y0,x1,y1,head-.046,head,"stainless")
    for lo,hi in ((a,a+.086),(b-.086,b)):
        g.box(lo,front-.060,hi,front+.041,min_z+.012,head-.041,"frame")
    g.box(a+.086,front-.051,b-.086,front+.037,min_z+.021,min_z+.145,"frame")
    g.box(a+.086,front-.051,b-.086,front+.037,head-.146,head-.046,"frame")
    g.box(a+.086,front-.197,b-.086,front-.174,min_z+.145,head-.149,"deep")
    for zz in np.linspace(min_z+.175,head-.187,8):
        louver_plate(g,a+.087,b-.087,front-.009,zz)
    g.box(b+.001,rear+.158,b+.030,front-.168,min_z+.139,head-.180,"reveal")
    for yy in (rear+.210,front-.211):
        for zz in (min_z+.197,head-.241):
            g.rod((b+.029,yy,zz),(b+.056,yy,zz),.018,"metal",8)
    g.rod((b+.033,y-.128,min_z+.407),(b+.071,y-.128,min_z+.407),.017,"metal")
    g.rod((b+.033,y+.126,min_z+.407),(b+.071,y+.126,min_z+.407),.017,"metal")
    g.rod((b+.070,y-.128,min_z+.407),(b+.070,y+.126,min_z+.407),.021,"stainless")

    # Drip-pan lip, side fitting, and clear-standing drain branch with a cleanout.
    g.box(a+.098,rear+.070,b-.098,front-.061,z+.219,z+.244,"stainless")
    for ya,yb in ((rear+.070,rear+.102),(front-.106,front-.061)):
        g.box(a+.099,ya,b-.099,yb,z+.243,z+.279,"metal")
    q=x+.30
    for one,two in [((q,front-.083,z+.232),(q,front+.181,z+.232)),
                    ((q,front+.181,z+.232),(q,front+.181,z+.120)),
                    ((q,front+.181,z+.120),(q+.177,front+.181,z+.120)),
                    ((q+.177,front+.181,z+.120),(q+.177,front+.181,z+.255)),
                    ((q+.177,front+.181,z+.255),(q+.177,front+.323,z+.255)),
                    ((q+.177,front+.323,z+.255),(q+.177,front+.323,z+.042))]:
        g.rod(one,two,.023,"metal")
    g.cylinder(q+.177,front+.323,z+.010,z+.036,.075,"metal",18)
    g.cylinder(q+.177,front+.181,z+.249,z+.276,.036,"stainless",10)


def mounts(g,x,y,z,d,travel,radius):
    g.poly([(x-.688,y-.540),(x+.688,y-.540),(x+.735,y-.491),(x+.735,y+.491),
            (x+.688,y+.540),(x-.688,y+.540),(x-.735,y+.491),(x-.735,y-.491)],z,z+.116,"stone")
    for dy in (-.356,.356):
        g.box(x-.629,y+dy-.059,x+.629,y+dy+.060,z+.188,z+.233,"metal")
        g.box(x-.628,y+dy-.031,x+.628,y+dy+.031,z+.232,z+.274,"metal")
        for dx in (-.524,.524):
            g.cylinder(x+dx,y+dy,z+.116,z+.135,.068,"metal",16)
            g.cylinder(x+dx,y+dy,z+.135,z+.184,.046,"rubber",14,.038)
            g.cylinder(x+dx,y+dy,z+.184,z+.204,.038,"metal",12)
        for dx in (-.655,.655):
            g.cylinder(x+dx,y+dy,z+.116,z+.126,.040,"stainless",14)
            g.cylinder(x+dx,y+dy,z+.126,z+.154,.024,"metal",6)

    center=vec((x,y))+vec(d)*(travel*.50)
    normal=vec((-d[1],d[0]))
    bottom=z+1.892-radius-.050
    ceiling=z+2.966
    g.run(center,normal,-.421,.421,-.036,.038,bottom,bottom+.052,"metal")
    g.run(center,normal,-.421,.421,-.015,.019,bottom-.045,bottom,"metal")
    for k in (-1.,1.):
        at=center+normal*(k*.382)
        g.cylinder(*at,bottom-.023,ceiling,.016,"metal",10)
        g.cylinder(*at,bottom+.047,bottom+.064,.035,"stainless",6)
        g.cylinder(*at,bottom-.015,bottom,.035,"stainless",6)
        g.cylinder(*at,ceiling-.032,ceiling+.005,.058,"metal",14)
        g.cylinder(*at,ceiling-.053,ceiling-.023,.025,"stainless",6)


def add_mechanical_room(proj, cabinet):
    z=proj.z["L3"]
    group="357 · L3 furniture and equipment"
    room="L3-PLANT"
    params=dict(source=(VENTILATION,INF),state="inferred",walk="obstacle",room=room,level="L3")
    power=Geometry()
    cabinet(power,28.85,6.40,29.93,7.05,z,1.87)
    for x in [29.03,29.38,29.72]:
        power.cylinder(x,6.38,z+1.46,z+1.49,.04,"light",12)
    proj.add(f"{room}.extract-fans-risers-and-control-cabinet",power,"equipment",group,**params)
    units=[("west",25.97,2.61,1.225,.905,(-1.,0.),.936,.232),
           ("east",28.52,3.57,1.225,.907,(0.,-1.),1.408,.254)]
    for name,x,y,w,h,d,travel,r in units:
        box_geo,duct,support=Geometry(),Geometry(),Geometry()
        housing(box_geo,x,y,z,w,h)
        adapter(duct,x,y,z+1.064,r,.015)
        rolled_curves=circular_run(duct,x,y,z,d,travel,r)
        flange(duct,x,y,z+1.385,r)
        flange(duct,x,y,z+1.425,r)
        nx,ny=x+d[0]*travel,y+d[1]*travel
        flange(duct,nx,ny,z+2.341,r)
        flange(duct,nx,ny,z+2.374,r,bolts=False)
        flange(duct,nx,ny,z+2.941,r)
        mounts(support,x,y,z,d,travel,r)
        for role,g in [("filter-housing-and-drain",box_geo),("transition-elbows-and-flanges",duct),("plinth-hangers-and-anchors",support)]:
            obj=proj.add(f"{room}.{name}.{role}",g,"equipment",group,**params)
            if g is duct:
                for index in rolled_curves:
                    obj.data.polygons[index].use_smooth=True

