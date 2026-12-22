"""Small private-bath fittings for the 161 dormitory.

The fixtures fit the existing suite's wet-room envelope. Every ceramic profile,
tube, grille and fastener is editable mesh geometry.
"""
from __future__ import annotations

import math

from mathutils import Vector

from geom161 import Form


SOURCES=("S161-fees","S161-fit","S161-wetfit-r02")


class Fixture(Form):
    def __init__(self):
        super().__init__()
        self.smooth_runs=[]

    def loft(self,cx,cy,rows,material,count=36,shape=1.,cap_first=True,cap_last=False):
        """Sweep a round or rounded-rectangular section following the supplied Z profile."""
        rim=[]
        for i in range(count):
            t=i*math.tau/count
            c,s=math.cos(t),math.sin(t)
            rim.append((math.copysign(abs(c)**shape,c),math.copysign(abs(s)**shape,s)))
        vertices=[(cx+dx+a*c,cy+dy+b*s,z) for dx,dy,a,b,z in rows for c,s in rim]
        faces=[]
        if cap_first:
            faces.append(tuple(reversed(range(count))))
        smooth_from=len(faces)
        for first in range(0,(len(rows)-1)*count,count):
            for i in range(count):
                j=(i+1)%count
                faces.append((first+i,first+j,first+count+j,first+count+i))
        self.smooth_runs.append((len(self.faces)+smooth_from,len(self.faces)+len(faces)))
        if cap_last:
            faces.append(tuple(range((len(rows)-1)*count,len(rows)*count)))
        self.geometry(vertices,faces,material)

    def tube(self,stations,radius,material,count=10):
        path=[Vector(p) for p in stations]
        verts=[]
        prior_tangent=None
        axis=None
        for i,loc in enumerate(path):
            first=path[max(0,i-1)]
            last=path[min(i+1,len(path)-1)]
            tangent=(last-first).normalized()
            if prior_tangent is None:
                axis=tangent.orthogonal().normalized()
            else:
                axis=prior_tangent.rotation_difference(tangent)@axis
                axis=(axis-tangent*axis.dot(tangent)).normalized()
            prior_tangent=tangent
            p=axis*radius
            q=tangent.cross(axis)*radius
            verts.extend(tuple(loc+math.cos(t)*p+math.sin(t)*q)
                         for t in (j*math.tau/count for j in range(count)))
        faces=[tuple(range(count-1,-1,-1))]
        for first in range(0,(len(path)-1)*count,count):
            for i in range(count):
                j=(i+1)%count
                faces.append((first+i,first+j,first+count+j,first+count+i))
        self.smooth_runs.append((len(self.faces)+1,len(self.faces)+len(faces)))
        faces.append(tuple(range((len(path)-1)*count,len(path)*count)))
        self.geometry(verts,faces,material)

    def put(self,m,cid,rid,lid,feature,obstruction=False):
        obj=m.add(cid,"fixture",self,level=lid,group="Plumbing",room=rid,sources=SOURCES,
                  feature=feature,walk="obstacle" if obstruction else None)
        for start,end in self.smooth_runs:
            for face in range(start,end):
                obj.data.polygons[face].use_smooth=True
        obj.data.update()
        return obj


def sanitary_toilet(x,z,v):
    f=Fixture()
    cy=v(.706)
    centre=x+.651
    profile=[
        (-.048,0,.126,.116,z),(-.045,0,.134,.124,z+.020),(-.045,0,.133,.123,z+.061),
        (-.049,0,.124,.122,z+.108),(-.038,0,.140,.129,z+.165),(-.019,0,.169,.151,z+.222),
        (.002,0,.205,.176,z+.288),(.019,0,.232,.194,z+.356),(.021,0,.240,.198,z+.405),
        (.023,0,.236,.195,z+.426),(.024,0,.220,.184,z+.438),(.026,0,.175,.151,z+.439),
        (.027,0,.165,.142,z+.427),(.044,0,.143,.117,z+.386),(.033,0,.113,.087,z+.336),
        (.019,0,.073,.061,z+.294),(.011,0,.042,.038,z+.267),(.011,0,.034,.031,z+.259),
    ]
    f.loft(centre,cy,profile,"porcelain")
    seat=[
        (.024,0,.220,.178,z+.437),(.026,0,.226,.182,z+.443),(.028,0,.225,.181,z+.459),
        (.031,0,.212,.172,z+.471),(.032,0,.186,.149,z+.473),(.030,0,.170,.138,z+.464),
        (.027,0,.170,.137,z+.448),(.024,0,.220,.178,z+.437),
    ]
    f.loft(centre,cy,seat,"equipment",cap_first=False)
    f.ring((centre+.011,cy,z+.261),(0,0,1),.035,.024,.008,"metal",count=24)
    f.cylinder((centre+.011,cy,z+.225),(centre+.011,cy,z+.239),.033,"frame",14)
    tank=x+.410
    reservoir=[
        (0,0,.049,.158,z+.309),(0,0,.091,.169,z+.346),(0,0,.104,.171,z+.435),
        (-.013,0,.105,.176,z+.578),(-.014,0,.112,.179,z+.665),
        (-.016,0,.114,.182,z+.711),(-.016,0,.102,.173,z+.737),
        (-.017,0,.093,.160,z+.743),
    ]
    f.loft(tank,cy,reservoir,"porcelain",count=28,shape=.50,cap_last=True)
    f.loft(tank-.008,cy,[(0,0,.104,.174,z+.737),(0,0,.107,.177,z+.740),
                         (-.001,0,.108,.177,z+.754),(-.002,0,.099,.168,z+.765)],
           "porcelain",count=28,shape=.50,cap_last=True)
    f.cylinder((tank-.018,cy,z+.763),(tank-.018,cy,z+.778),.026,"metal",18)
    for yy in (cy-.097,cy+.097):
        f.cylinder((x+.489,yy,z+.440),(x+.535,yy,z+.440),.014,"metal",12)
    hose_y=v(.933)
    f.cylinder((x+.145,hose_y,z+.254),(x+.206,hose_y,z+.254),.024,"metal",14)
    f.tube([(x+.204,hose_y,z+.255),(x+.241,hose_y,z+.244),(x+.290,hose_y,z+.258),
            (x+.320,v(.87),z+.300),(x+.320,v(.84),z+.353)],.011,"metal")
    return f


def washstand(x,z,v,vy):
    f=Fixture()
    cy=v(1.351)
    cx=x+.426
    # The bottom of the ceramic bowl is open at the waste outlet.
    ceramic=[
        (0,0,.238,.247,z+.733),(0,0,.262,.277,z+.746),(0,0,.268,.279,z+.773),
        (0,0,.263,.273,z+.796),(0,0,.234,.250,z+.809),(0,0,.207,.220,z+.806),
        (.023,0,.167,.177,z+.801),(.032,0,.151,.163,z+.774),(.045,0,.127,.139,z+.736),
        (.050,0,.092,.106,z+.699),(.068,0,.050,.054,z+.679),(.069,0,.030,.031,z+.670),
    ]
    f.loft(cx,cy,ceramic,"porcelain",count=36,shape=.66,cap_first=False)
    drain_x=cx+.069
    f.ring((drain_x,cy,z+.671),(0,0,1),.032,.019,.009,"metal",count=22)
    f.cylinder((drain_x,cy,z+.636),(drain_x,cy,z+.662),.020,"frame",16)
    # The support clears the floor and visibly connects the basin and trap to the wall.
    f.box(x+.144,x+.227,*vy(1.085,1.624),z+.547,z+.752,"wood")
    for d0,d1 in ((1.079,1.122),(1.582,1.623)):
        f.box(x+.214,x+.622,*vy(d0,d1),z+.590,z+.748,"wood")
    f.box(x+.598,x+.632,*vy(1.124,1.580),z+.638,z+.741,"wood")
    f.box(x+.632,x+.654,*vy(1.278,1.420),z+.701,z+.728,"metal")
    f.tube([(drain_x,cy,z+.669),(drain_x,cy,z+.557),(drain_x,cy,z+.452),
            (drain_x-.010,cy,z+.414),(drain_x-.060,cy,z+.395),
            (drain_x-.106,cy,z+.404),(drain_x-.128,cy,z+.439),
            (drain_x-.132,cy,z+.497),(drain_x-.155,cy,z+.519),(x+.146,cy,z+.518)],
           .019,"metal",12)
    f.cylinder((x+.150,cy,z+.519),(x+.177,cy,z+.519),.041,"metal",18)
    y=v(1.329)
    tap=[(x+.239,y,z+.793),(x+.239,y,z+.884),(x+.241,y,z+.924),(x+.252,y,z+.967),
         (x+.279,y,z+1.006),(x+.321,y,z+1.031),(x+.375,y,z+1.036),
         (x+.421,y,z+1.021),(x+.460,y,z+.995),(x+.482,y,z+.958),(x+.485,y,z+.941)]
    f.cylinder((x+.239,y,z+.789),(x+.239,y,z+.828),.029,"metal",20)
    f.tube(tap,.0155,"metal",14)
    f.cylinder((x+.485,y,z+.928),(x+.485,y,z+.944),.018,"frame",16)
    lever_y=v(1.469)
    f.cylinder((x+.234,lever_y,z+.791),(x+.234,lever_y,z+.837),.030,"metal",16)
    f.beam((x+.235,lever_y,z+.838),(x+.303,lever_y,z+.844),.019,.016,"metal")
    f.box(x+.143,x+.163,*vy(1.037,1.677),z+1.046,z+1.788,"frame")
    f.box(x+.164,x+.178,*vy(1.053,1.661),z+1.066,z+1.768,"glass")
    return f


def shower_set(x,z,v,vy,width,accessible):
    f=Fixture()
    xa,xb=x+.15,x+width-.090
    y0,y1=vy(1.694,2.408)
    gx0,gx1=x+.696,x+.893
    gy0,gy1=vy(2.008,2.233)
    # Two complete rings form the shallow, continuously falling shower pan.
    outside=[(xa,y0,z+.043),(xb,y0,z+.043),(xb,y1,z+.043),(xa,y1,z+.043)]
    drain=[(gx0,gy0,z+.022),(gx1,gy0,z+.022),(gx1,gy1,z+.022),(gx0,gy1,z+.022)]
    bottom=[(xx,yy,z) for xx,yy,_ in outside]
    drain_bottom=[(xx,yy,z+.004) for xx,yy,_ in drain]
    faces=[]
    for j in range(4):
        k=(j+1)%4
        faces.extend(((j,k,k+4,j+4),(j+8,k+8,k,j),(j+4,k+4,k+12,j+12)))
    f.geometry(outside+drain+bottom+drain_bottom,faces,"balcony")
    f.box(gx0,gx1,gy0,gy1,z+.001,z+.009,"frame")
    for xx,zz in ((gx0,gx0+.014),(gx1-.014,gx1)):
        f.box(xx,zz,gy0,gy1,z+.013,z+.025,"metal")
    for yy,yb in ((gy0,gy0+.015),(gy1-.015,gy1)):
        f.box(gx0+.014,gx1-.014,yy,yb,z+.014,z+.025,"metal")
    for i in range(1,9):
        yy=gy0+(gy1-gy0)*i/9
        f.box(gx0+.014,gx1-.014,yy-.005,yy+.005,z+.014,z+.024,"metal")
    f.box(xa,xb,*vy(1.667,1.708),z,z+(.050 if accessible else .083),"porcelain")
    centre=x+.823
    wall_face=v(2.400)
    f.tube([(centre,wall_face,z+.975),(centre,wall_face,z+1.864),(centre,wall_face,z+1.964),
            (centre,v(2.376),z+2.007),(centre,v(2.331),z+2.040),
            (centre,v(2.266),z+2.052),(centre,v(2.176),z+2.052),
            (centre,v(2.110),z+2.040),(centre,v(2.065),z+2.008)],
           .016,"metal",12)
    spray_y=v(2.067)
    f.loft(centre,spray_y,[(0,0,.105,.105,z+1.950),(0,0,.119,.119,z+1.959),
                           (0,0,.122,.122,z+1.972),(0,0,.108,.108,z+1.985),
                           (0,0,.052,.052,z+1.996),(0,0,.035,.035,z+2.012)],
           "metal",count=32,cap_last=True)
    f.cylinder((centre,spray_y,z+1.948),(centre,spray_y,z+1.953),.091,"frame",24)
    for count,radius in ((6,.039),(10,.067),(12,.084)):
        for i in range(count):
            theta=i*math.tau/count
            xx=centre+radius*math.cos(theta)
            yy=spray_y+radius*math.sin(theta)
            f.cylinder((xx,yy,z+1.943),(xx,yy,z+1.950),.0034,"rubber",6)
    for h in (1.045,1.757):
        f.cylinder((centre,v(2.397),z+h),(centre,v(2.445),z+h),.036,"metal",14)
    mix_left,mix_right=x+.676,x+1.079
    my=v(2.321)
    f.cylinder((mix_left,my,z+1.061),(mix_right,my,z+1.061),.030,"metal",18)
    for xx in (mix_left+.082,mix_right-.070):
        f.cylinder((xx,my,z+1.060),(xx,v(2.438),z+1.060),.027,"metal",14)
    f.cylinder((mix_right-.103,my,z+1.012),(mix_right-.103,my,z+1.069),.019,"metal",12)
    start=mix_right-.103
    end=x+min(width-.30,1.404)
    hose=[]
    for i in range(23):
        t=i/22
        h=(1-t)*1.017+t*1.455-.711*math.sin(math.pi*t)
        y=v(2.328+.062*math.sin(math.pi*t))
        hose.append((start+(end-start)*t,y,z+h))
    f.tube(hose,.010,"metal",9)
    f.tube([(end,v(2.328),z+1.455),(end,v(2.322),z+1.511),
            (end,v(2.314),z+1.576),(end,v(2.290),z+1.633)],.0165,"metal",12)
    f.cylinder((end,v(2.286),z+1.633),(end,v(2.251),z+1.659),.032,"equipment",16)
    f.beam((end,v(2.329),z+1.533),(end,v(2.439),z+1.538),.044,.048,"metal")
    if accessible:
        for xx in (x+.232,x+1.352):
            f.cylinder((xx,v(2.398),z+.848),(xx,v(2.453),z+.848),.036,"metal",14)
        f.tube([(x+.232,v(2.433),z+.848),(x+.232,v(2.350),z+.850),
                (x+.259,v(2.321),z+.850),(x+1.322,v(2.321),z+.850),
                (x+1.352,v(2.350),z+.850),(x+1.352,v(2.433),z+.848)],
               .017,"metal",10)
        f.tube([(x+.143,v(.43),z+.809),(x+.228,v(.43),z+.809),
                (x+.249,v(.456),z+.809),(x+.249,v(.927),z+.809),
                (x+.226,v(.952),z+.809),(x+.143,v(.952),z+.809)],.016,"metal",10)
        f.box(x+.306,x+.684,*vy(2.113,2.389),z+.476,z+.521,"equipment")
        for xx in (x+.340,x+.645):
            f.box(xx,xx+.030,*vy(2.169,2.204),z+.0,z+.476,"metal")
    return f


def make_bathroom(m,lid,bath,x,z,hall,sign,width,accessible):
    def v(distance):
        return hall+sign*distance
    def vy(a,b):
        return tuple(sorted((v(a),v(b))))
    sanitary_toilet(x,z,v).put(m,bath+"-WC",bath,lid,"private_toilet",obstruction=True)
    washstand(x,z,v,vy).put(m,bath+"-VANITY",bath,lid,"private_vanity",obstruction=True)
    shower_set(x,z,v,vy,width,accessible).put(m,bath+"-SHOWER",bath,lid,"private_shower")

