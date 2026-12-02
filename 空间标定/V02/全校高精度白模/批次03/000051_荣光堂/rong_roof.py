"""Single eave hip-and-gable roof with glazed tile geometry and two joined dormers."""

import math

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from rong_common import EAVE, RIDGE, ROOF, cuboid, eased_box, loft, polygons, prism, sphere, tube, turned

HALF_X=ROOF[2]
MID_Y=(ROOF[1]+ROOF[3])*.50
HALF_Y=(ROOF[3]-ROOF[1])*.50
HIP=.565
HIP_INSET=4.19
DORMERS=((-6.82,-14.01,-5.38,-12.01),(5.22,-14.01,6.66,-12.01))
ROOF_REFS=("RG-WGB","RG-AIR","RG-FOUND","RG-NW26")


def span(t):
    return HALF_X-HIP_INSET*min(t/HIP,1.)


def slope_t(y):
    return 1.-abs(y-MID_Y)/HALF_Y


def shell_height(x,t):
    t=max(0.,min(1.,float(t)))
    lift=.248*(abs(x)/HALF_X)**7*(1.-t)**3
    return EAVE+(RIDGE-EAVE)*(.498*t+.502*t**1.61)+lift


def profile_z(x,y):
    return shell_height(x,slope_t(y))


def y_at(sign,t):
    return MID_Y+sign*HALF_Y*(1.-t)


def face_skin(plan,z,slab=.190):
    points=[]
    faces=[]
    for f in constrained_delaunay_triangles(polygons(plan)).geoms:
        a,b,c=list(f.exterior.coords)[:-1]
        if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0.:
            b,c=c,b
        i=len(points)
        corners=[(x,y,z(x,y)) for x,y in (a,b,c)]
        points.extend(corners)
        points.extend((x,y,h-slab) for x,y,h in corners)
        faces.extend(((i,i+1,i+2),(i+5,i+4,i+3)))
    return {"vertices":points,"faces":faces}


def long_slope(model,sign):
    label="north" if sign>0 else "south"
    hole=unary_union([box(*b) for b in DORMERS]) if sign<0 else Polygon()
    intervals=sorted(set([*np.linspace(0.,1.,37),HIP]))
    deck=model.group("roof.skin."+label,"roof",ROOF_REFS,state="photo_estimated")
    for a,b in zip(intervals[:-1],intervals[1:],strict=True):
        p=Polygon(((-span(a),y_at(sign,a)),(span(a),y_at(sign,a)),
                   (span(b),y_at(sign,b)),(-span(b),y_at(sign,b))))
        deck("roof_tile",face_skin(p.difference(hole),profile_z))
    covered=model.group("roof.course."+label,"roof",ROOF_REFS,state="photo_estimated")
    sequence=np.linspace(0.,1.,31)
    for i,(a,b) in enumerate(zip(sequence[:-1],sequence[1:],strict=True)):
        edge=min(span(a),span(b))-.105
        start=-math.floor(edge/.281)*.281
        at=np.arange(start,edge+.01,.281)
        for x in at:
            coords=sorted((y_at(sign,a),y_at(sign,b)))
            if sign<0 and hole.intersects(box(x-.131,coords[0],x+.131,coords[1])):
                continue
            curves=[]
            for t,r in ((a,.091),(a+(b-a)*.085,.101),(b-(b-a)*.06,.091),(b,.085)):
                y=y_at(sign,t)
                row=[]
                for g in np.linspace(0,math.pi,9):
                    xx=x-r*math.cos(g)
                    row.append((xx,y,profile_z(xx,y)+.005+(.091 if i==0 else .074)*math.sin(g)))
                curves.append(row)
            mesh=loft(curves)
            if sign>0:
                mesh["faces"]=[q[::-1] for q in mesh["faces"]]
            covered("roof_tile",mesh,True)
        # Flattened pan runs under the barrel edges close the eave intervals.
        if i==0:
            for x in at:
                y=y_at(sign,0.)-.008*sign
                covered("ridge",sphere(x,y,profile_z(x,y)+.032,.088,.036,.100,19,9),True)
    underside=model.group("roof.soffit."+label,"detail",ROOF_REFS,state="photo_estimated")
    board=[(-HALF_X+.018,y_at(sign,0.),shell_height(-HALF_X+.018,0)-.225),
           (0.,y_at(sign,0.),EAVE-.218),(HALF_X-.02,y_at(sign,0.),shell_height(HALF_X-.02,0)-.225)]
    for r,h in ((.091,.014),(.039,.177)):
        underside("trim",tube([(a,b,c+h) for a,b,c in board],r,16),True)
    soffit=box(-HALF_X+.11,min(y_at(sign,0.),y_at(sign,.127)),HALF_X-.11,max(y_at(sign,0.),y_at(sign,.127)))
    underside("stone_light",face_skin(soffit,lambda x,y:profile_z(x,y)-.223,.104))
    for a in np.linspace(-17.95,17.88,53):
        ye=y_at(sign,.103)
        y0=y_at(sign,.012)
        z=profile_z(a,y0)-.237
        underside("timber",tube([(a,ye,z-.042),(a,y0,z+.014)],.047,9))


def end_hip(model,sign):
    name="east" if sign>0 else "west"
    lower=model.group("roof.hip."+name,"roof",ROOF_REFS,state="photo_estimated")
    sections=np.linspace(0.,HIP,24)
    verts=[]
    faces=[]
    for i,t in enumerate(sections):
        x=sign*span(t)
        for q in np.linspace(-1.,1.,37):
            y=MID_Y+q*HALF_Y*(1.-t)
            verts.append((x,y,shell_height(x,t)))
    for k in range(len(sections)-1):
        for j in range(36):
            a=k*37+j
            q=(a,a+1,a+38,a+37)
            faces.append(q if sign>0 else q[::-1])
    count=len(verts)
    both=verts+[(x,y,z-.188) for x,y,z in verts]
    lower("roof_tile",{"vertices":both,"faces":faces+[tuple(i+count for i in face[::-1]) for face in faces]})
    courses=model.group("roof.hip_courses."+name,"roof",ROOF_REFS,state="photo_estimated")
    for j in range(23):
        t=j*HIP/23.
        end=(j+1)*HIP/23.
        width=HALF_Y*(1.-end)-.106
        for pos in np.arange(-math.floor(width/.281)*.281,width+.001,.281):
            strips=[]
            for k in (t,t+(end-t)*.12,end-(end-t)*.07,end):
                ax=sign*span(k)
                strips.append([(ax,MID_Y+pos+.092*math.cos(g),shell_height(ax,k)+.003+.071*math.sin(g))
                               for g in np.linspace(0,math.pi,8)])
            item=loft(strips)
            if sign<0:
                item["faces"]=[q[::-1] for q in item["faces"]]
            courses("roof_tile",item,True)
    contour=[]
    for side,options in ((-1,np.linspace(HIP,1.,32)),(1,np.linspace(1.,HIP,32)[1:])):
        for t in options:
            x=sign*span(HIP)
            contour.append((y_at(side,t),shell_height(x,t)-.113))
    gable=Polygon(contour+[(contour[-1][0],contour[-1][1]-.079),(contour[0][0],contour[0][1]-.079)])
    gx=sign*span(HIP)
    low,high=sorted((gx-sign*.178,gx+sign*.022))
    trim=model.group("roof.gable."+name,"roof",ROOF_REFS,state="photo_estimated")
    trim("plaster",prism(gable,low,high,"yz"))
    for yy in np.linspace(MID_Y-2.72,MID_Y+2.72,9):
        t=slope_t(yy)
        if t<HIP:
            continue
        top=shell_height(gx,t)-.106
        gl=shell_height(gx,HIP)-.090
        if top-gl>.094:
            trim("timber",tube([(gx+sign*.04,yy,gl),(gx+sign*.04,yy,top)],.033,9))
    trim("trim",tube([(gx+sign*.073,yy,h) for yy,h in contour],.042,12),True)
    z=shell_height(gx,HIP)-.103
    trim("timber",tube([(gx+sign*.054,y_at(-1,HIP),z),(gx+sign*.054,y_at(1,HIP),z)],.054,13))


def crestwork(model):
    a=model.group("roof.continuous_ridges","detail",ROOF_REFS,state="photo_estimated")
    x=span(HIP)
    ridge=[(-x+.004,MID_Y,RIDGE+.062),(0.,MID_Y,RIDGE+.108),(x-.004,MID_Y,RIDGE+.062)]
    for h,r in ((0.,.164),(.177,.117),(.259,.084)):
        a("ridge",tube([(u,y,z+h) for u,y,z in ridge],r,19),True)
    for side in (-1,1):
        cx=side*(x-.156)
        a("ridge",sphere(cx,MID_Y,RIDGE+.235,.138,.171,.148,24,11),True)
        hd=[(cx-side*.224,MID_Y,RIDGE+.255),(cx,MID_Y,RIDGE+.386),
            (cx+side*.157,MID_Y,RIDGE+.317),(cx+side*.239,MID_Y,RIDGE+.188)]
        a("ridge",tube(hd,.066,16),True)
        for s in (-1,1):
            hip=[(side*span(t),y_at(s,t),shell_height(side*span(t),t)+.067) for t in np.linspace(0,HIP,36)]
            a("ridge",tube(hip,.112,15),True)
            pl=[(side*span(HIP),y_at(s,t),shell_height(side*span(HIP),t)+.065) for t in np.linspace(HIP,1.,28)]
            a("ridge",tube(pl,.089,15),True)
    # Long ridge joint bands hold their places as native relief.
    for u in np.linspace(-x+.346,x-.335,53):
        loop=[(u,MID_Y+.102*math.cos(t),RIDGE+.246+.081*math.sin(t)) for t in np.linspace(0,math.tau,20)]
        a("trim",tube(loop,.010,8),True)


def dormer(model,i,bounds):
    x0,y0,x1,y1=bounds
    x=(x0+x1)*.5
    deck_z=profile_z(x,y0)
    gable_top=deck_z+1.451
    shoulder=deck_z+1.062
    top_back=profile_z(x,y1)+.714
    front=Polygon(((x0,deck_z-.062),(x1,deck_z-.062),(x1,shoulder),(x,gable_top),(x0,shoulder)))
    window=box(x0+.244,deck_z+.245,x1-.244,deck_z+.952)
    forms=model.group(f"roof.dormer.{i}.assembly","roof",("RG-FOUND","RG-WGB","RG-AIR"),state="inferred")
    forms("brick",prism(front.difference(window),y0+.009,y0+.177,"xz"))
    forms("timber",prism(window.difference(window.buffer(-.050,join_style=2)),y0+.069,y0+.146,"xz"))
    forms("frost",prism(window.buffer(-.048,join_style=2),y0+.121,y0+.162,"xz"))
    for a in (x,x0+.44,x1-.433):
        forms("metal",cuboid(a-.014,y0+.058,a+.014,y0+.119,deck_z+.287,deck_z+.915))
    forms("trim",cuboid(x0+.17,y0-.027,x1-.167,y0+.163,deck_z+.199,deck_z+.244))
    for lo,hi in ((x0-.006,x0+.141),(x1-.138,x1+.008)):
        profile=Polygon(((y0,profile_z(x,y0)-.115),(y1,profile_z(x,y1)-.124),
                         (y1,top_back-.352),(y0,shoulder)))
        forms("brick",prism(profile,lo,hi,"yz"))
    for side in (-1,1):
        vx=x0-.112 if side<0 else x1+.109
        yz=[(vx,y0-.138,shoulder-.021),(x,y0-.138,gable_top+.048),
            (x,y1+.119,top_back+.054),(vx,y1+.119,top_back-.365)]
        forms("roof_tile",{"vertices":yz+[(u,y,z-.104) for u,y,z in yz],
             "faces":[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]})
        for k in np.linspace(.095,.943,7):
            u=x+(vx-x)*k
            z0=gable_top+(shoulder-gable_top)*k+.049
            z1=top_back-.385*k+.052
            forms("ridge",tube([(u,y0-.153,z0),(u,y1+.125,z1)],.035,11),True)
    forms("ridge",tube([(x,y0-.142,gable_top+.101),(x,y1+.113,top_back+.117)],.071,15),True)
    collar=box(x0-.112,y0-.113,x1+.113,y1+.113).difference(box(x0-.018,y0-.015,x1+.018,y1+.017))
    forms("stone",face_skin(collar,lambda a,b:profile_z(a,b)+.031,.078))
    model.roof_ports.append({"id":f"roof.dormer.{i}","footprint_bounds_local":list(bounds),"hole_center_local":[x,(y0+y1)*.5],
                             "main_cut_surface":"roof.skin.south.roof_tile","contact_component_prefix":f"roof.dormer.{i}.assembly.",
                             "visible_feature_state":"documented_count_and_inferred_positions"})


def build_roof(model):
    for side in (-1,1):
        long_slope(model,side)
        end_hip(model,side)
    crestwork(model)
    for i,outline in enumerate(DORMERS,1):
        dormer(model,i,outline)
    model.anchor("roof.skin.north.roof_tile",19)
    model.anchor("roof.gable.east.plaster",12)
