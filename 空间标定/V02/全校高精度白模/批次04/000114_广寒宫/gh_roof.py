"""Compound Chinese roof, actual weathering geometry and replaceable glazed ornaments."""

import math

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box

from gh_common import (HIGH_EAVE, LOW_EAVE, LEVELS, ROOF_REFS, TOP, XE, XW, YN, Z, cuboid, eased_box, ellipse,
                       loft, polygons, prism, ring_on_axis, sphere, transformed, tube, turned)

RIM_X=HIGH_EAVE[2]
RIM_Y=(HIGH_EAVE[3]-HIGH_EAVE[1])*.5
MIDDLE_Y=(HIGH_EAVE[1]+HIGH_EAVE[3])*.5
T_GABLE=.59
TUCK=4.28
CHIMNEY=box(9.22,2.06,10.15,2.865)
UPPER_RIDGE=Z["main_ridge"]
UPPER_EAVE=Z["upper_eave"]
LOWER_EAVE=Z["lower_eave"]


def t_of(y):
    return 1.-abs(y-MIDDLE_Y)/RIM_Y


def y_at(sign,t):
    return MIDDLE_Y+sign*RIM_Y*(1.-t)


def breadth(t):
    return RIM_X-TUCK*min(1.,t/T_GABLE)


def high_z(x,t):
    t=max(0.,min(1.,t))
    wing=.305*(abs(x)/RIM_X)**7*(1.-t)**2.5
    return UPPER_EAVE+(UPPER_RIDGE-UPPER_EAVE)*(.459*t+.541*t**1.61)+wing


def skin(plan,z_fn,thickness=.162):
    points,faces=[],[]
    plan=polygons(plan)
    if plan.is_empty:
        return {"vertices":[],"faces":[]}
    for t in constrained_delaunay_triangles(plan).geoms:
        a,b,c=list(t.exterior.coords)[:-1]
        if (b[0]-a[0])*(c[1]-a[1])<(b[1]-a[1])*(c[0]-a[0]):
            b,c=c,b
        i=len(points)
        coords=[(x,y,z_fn(x,y)) for x,y in (a,b,c)]
        points.extend([*coords,*[(u,v,h-thickness) for u,v,h in coords]])
        faces.extend(((i,i+1,i+2),(i+5,i+4,i+3)))
    return {"vertices":points,"faces":faces}


def clay(put,fun,t0,t1,width,rise,invert=False):
    rings=[]
    for t,w in ((t0,width*.85),(t0+(t1-t0)*.112,width),(t1-(t1-t0)*.08,width*.947),(t1,width*.888)):
        points=[]
        for a in np.linspace(0.,math.pi,9):
            u,v,z=fun(t,-w*math.cos(a))
            points.append((u,v,z+.011+rise*math.sin(a)))
        points.extend([(points[-1][0],points[-1][1],points[-1][2]-.026),
                       (points[0][0],points[0][1],points[0][2]-.026)])
        rings.append(points)
    obj=loft(rings)
    if invert:
        obj["faces"]=[f[::-1] for f in obj["faces"]]
    put("roof",obj,True)


def top_slopes(hall):
    for sign,label in ((1,"north"),(-1,"south")):
        surface=hall.group("roof.upper_surface."+label,"roof",ROOF_REFS,state="photo_estimated")
        layout=hall.group("roof.upper_barrels."+label,"roof",ROOF_REFS,state="photo_estimated")
        ys=sorted(set([*np.linspace(0.,1.,39),T_GABLE]))
        limit=CHIMNEY if sign==1 else Polygon()
        for a,b in zip(ys[:-1],ys[1:],strict=True):
            support=Polygon(((-breadth(a),y_at(sign,a)),(breadth(a),y_at(sign,a)),
                             (breadth(b),y_at(sign,b)),(-breadth(b),y_at(sign,b))))
            surface("roof",skin(support.difference(limit),lambda x,y:high_z(x,t_of(y))))
        sequence=np.linspace(0.,1.,31)
        for k,(a,b) in enumerate(zip(sequence[:-1],sequence[1:],strict=True)):
            end=min(breadth(a),breadth(b))-.072
            r=math.floor(end/.273)
            init,stop=sorted((y_at(sign,a),y_at(sign,b)))
            for i in range(-r,r+1):
                x=i*.273
                if sign==1 and limit.intersects(box(x-.121,init,x+.121,stop)):
                    continue
                def param(t,du,tile_x=x):
                    xx=tile_x+du
                    return xx,y_at(sign,t),high_z(xx,t)
                clay(layout,param,a,b,.106,.081 if k==0 else .068,invert=sign>0)
        fascia=hall.group("roof.upper_fascia."+label,"trim",ROOF_REFS,state="photo_estimated")
        for thick,offset in ((.091,-.149),(.027,-.235)):
            fascia("beam",tube([(float(x),y_at(sign,0)-sign*.057,high_z(x,0)+offset)
                              for x in np.linspace(-RIM_X+.033,RIM_X-.033,49)],thick,14),True)
        ywall=TOP.bounds[3] if sign>0 else TOP.bounds[1]
        soffit=box(-RIM_X+.11,min(y_at(sign,0),ywall),RIM_X-.11,max(y_at(sign,0),ywall))
        fascia("panel",skin(soffit,lambda x,y:high_z(x,t_of(y))-.238,.094))
        for x in np.linspace(-RIM_X+.270,RIM_X-.275,130):
            y=y_at(sign,0.)
            fascia("beam",tube(((float(x),ywall,high_z(x,t_of(ywall))-.283),
                                (float(x),y+sign*.019,high_z(x,0)-.204)),.039,9))

    for sign,label in ((1,"east"),(-1,"west")):
        forms=hall.group("roof.upper_hip."+label,"roof",ROOF_REFS,state="photo_estimated")
        series=np.linspace(0.,T_GABLE,25)
        for a,b in zip(series[:-1],series[1:],strict=True):
            xa,xb=sign*breadth(a),sign*breadth(b)
            outline=Polygon(((xa,y_at(-1,a)),(xb,y_at(-1,b)),(xb,y_at(1,b)),(xa,y_at(1,a))))
            forms("roof",skin(outline,lambda x,y:high_z(x,(RIM_X-abs(x))/TUCK*T_GABLE)))
        for a,b in zip(series[:-1],series[1:],strict=True):
            count=math.floor(RIM_Y*(1.-b)/.274)
            for i in range(-count,count+1):
                def param(t,du,line=i*.274):
                    x=sign*breadth(t)
                    return x,MIDDLE_Y+line+du,high_z(x,t)
                clay(forms,param,a,b,.104,.068,invert=sign<0)
        gable=hall.group("roof.upper_gable."+label,"gable",ROOF_REFS,state="photo_estimated")
        ypts=np.linspace(y_at(-1,T_GABLE),y_at(1,T_GABLE),93)
        foot=high_z(breadth(T_GABLE),T_GABLE)-.145
        shape=Polygon([(float(y),high_z(sign*breadth(T_GABLE),t_of(y))-.089) for y in ypts]+
                      [(float(ypts[-1]),foot),(float(ypts[0]),foot)])
        gable("panel",prism(shape,-.177,.015,"yz",sign*breadth(T_GABLE),sign))
        for y in np.linspace(ypts[0]+.082,ypts[-1]-.082,15):
            cap=high_z(sign*breadth(T_GABLE),t_of(y))-.128
            if cap>foot+.07:
                gable("beam",prism(box(y-.044,foot,y+.044,cap),.013,.065,"yz",sign*breadth(T_GABLE),sign))
        for ds in (-1,1):
            shoulder=[(sign*breadth(t),y_at(ds,t),high_z(sign*breadth(t),t)+.032)
                      for t in np.linspace(0.,1.,41)]
            gable("crest",tube(shoulder,.085,14),True)
            gable("roof",tube([(x,y,h+.059) for x,y,h in shoulder],.050,14),True)
        boxrail=[(sign*RIM_X,float(y),high_z(sign*RIM_X,0)-.163) for y in np.linspace(HIGH_EAVE[1],HIGH_EAVE[3],44)]
        forms("beam",tube(boxrail,.072,12),True)

    ridge=hall.group("roof.upper_ridge","crest",ROOF_REFS,state="photo_estimated")
    end=breadth(1.)
    for depth,thick,mat in ((-.126,.079,"beam"),(-.032,.092,"crest"),(.107,.074,"crest"),(.184,.036,"roof")):
        ridge(mat,tube(((-end+.057,MIDDLE_Y,UPPER_RIDGE+depth),(end-.057,MIDDLE_Y,UPPER_RIDGE+depth)),thick,18),True)
    for x in np.linspace(-end+.272,end-.261,69):
        ridge("crest",cuboid(x-.198,MIDDLE_Y-.107,x+.198,MIDDLE_Y+.108,UPPER_RIDGE-.138,UPPER_RIDGE+.105))
    for side in (-1,1):
        x=side*(end-.162)
        twist=[]
        for t in np.linspace(.28,math.pi*1.60,30):
            u=x+side*(.027+.26*math.cos(t))
            z=UPPER_RIDGE+.382+.254*math.sin(t)
            twist.append((u,MIDDLE_Y,z))
        ridge("crest",tube(twist,.071,15),True)
        ridge("crest",sphere(x+side*.118,MIDDLE_Y,UPPER_RIDGE+.141,.196,.10,.139,25,15),True)
        ridge("roof",tube(((x-side*.392,MIDDLE_Y,UPPER_RIDGE+.069),(x-side*.222,MIDDLE_Y,UPPER_RIDGE+.155),
                           (x+side*.031,MIDDLE_Y,UPPER_RIDGE+.197)),.047,11),True)
    chimney=hall.group("roof.north_slope_brick_chimney","chimney",("GH-N23","GH-FILM26","GH-1930S"),state="photo_estimated")
    x0,y0,x1,y1=CHIMNEY.bounds
    lowest=min(high_z(x,t_of(y)) for x in (x0,x1) for y in (y0,y1))
    body=CHIMNEY.difference(box(x0+.107,y0+.112,x1-.105,y1-.104))
    chimney("brick",prism(body,lowest-.342,34.912))
    for z in np.arange(lowest+.16,34.58,.109):
        chimney("mortar",prism(CHIMNEY.buffer(.019,join_style=2).difference(CHIMNEY),z,z+.017))
    for lo,hi,reach in ((34.346,34.477,.046),(34.486,34.548,.093),(34.70,34.824,.112),(34.847,34.902,.153)):
        ring=CHIMNEY.buffer(reach,join_style=2).difference(CHIMNEY.buffer(-.081,join_style=2))
        chimney("stone_light",prism(ring,lo,hi))
    z=34.95
    cap=box(x0-.08,y0-.107,x1+.081,y1+.10)
    chimney("roof",skin(cap,lambda x,y:z+.127*(1.-abs((y-(y0+y1)*.5)/(.51*(y1-y0)+.12))),.068))
    hall.control("roof.upper_surface.north.roof",10)


def ring_points(side,t,k):
    west,south,east,north=LOW_EAVE
    sx,sy,ex,ny=TOP.bounds
    sx-=.022;sy-=.025;ex+=.022;ny+=.022
    if side in ("north","south"):
        a,b=(west,east) if t==0. else (west+t*(sx-west),east+t*(ex-east))
        y=north+t*(ny-north) if side=="north" else south+t*(sy-south)
        x=(a+b)*.5+(b-a)*.5*k
    else:
        a,b=(south,north) if t==0. else (south+t*(sy-south),north+t*(ny-north))
        x=east+t*(ex-east) if side=="east" else west+t*(sx-west)
        y=(a+b)*.5+(b-a)*.5*k
    z=LOWER_EAVE+.682*t**1.38+.292*abs(k)**8*(1.-t)**2.24
    return x,y,z


def lower_deck(hall):
    for side in ("north","south","east","west"):
        deck=hall.group("roof.lower_eaves."+side,"roof",ROOF_REFS,state="photo_estimated")
        roof=hall.group("roof.lower_tile_rows."+side,"roof",ROOF_REFS,state="photo_estimated")
        thickness=.171
        xs=np.linspace(-1.,1.,91 if side in {"north","south"} else 39)
        ts=np.linspace(0.,1.,19)
        base=[ring_points(side,float(t),float(k)) for t in ts for k in xs]
        n=len(xs)
        pts=[*base,*[(x,y,z-thickness) for x,y,z in base]]
        fs=[]
        o=len(base)
        flip=side in ("north","west")
        for a in range(len(ts)-1):
            for b in range(n-1):
                i=a*n+b
                quad=(i,i+1,i+1+n,i+n)
                if flip:
                    quad=quad[::-1]
                fs.extend((quad,tuple(k+o for k in quad[::-1])))
        deck("roof",{"vertices":pts,"faces":fs})
        span=LOW_EAVE[2]-LOW_EAVE[0] if side in {"north","south"} else LOW_EAVE[3]-LOW_EAVE[1]
        segments=math.floor(span/.271)-1
        for k in np.linspace(-.988,.988,segments):
            for a,b in zip(np.linspace(0,1,6)[:-1],np.linspace(0,1,6)[1:],strict=True):
                def param(t,offset):
                    return ring_points(side,t,float(k)+offset/(span*.5*(1.-.119*t)))
                clay(roof,param,float(a),float(b),.103,.062,invert=side in ("south","east"))
        framing=hall.group("roof.lower_cornice."+side,"trim",ROOF_REFS,state="photo_estimated")
        nrm={"north":(0,1),"south":(0,-1),"east":(1,0),"west":(-1,0)}[side]
        for j,(dx,z,r) in enumerate(((.031,-.103,.072),(-.233,-.252,.089),(-.482,-.379,.097))):
            framing("beam" if j%2 else "stone_light",tube([(x+dx*nrm[0],y+dx*nrm[1],h+z)
                        for x,y,h in [ring_points(side,0,float(k)) for k in np.linspace(-1.,1.,95)]],r,15),True)
        for k in np.linspace(-.94,.94,max(3,round(span/.666))):
            x,y,h=ring_points(side,0,float(k))
            u,v,w=ring_points(side,.579,float(k))
            framing("beam",tube(((u,v,w-.393),(x,y,h-.185)),.051,10))
        tiles=hall.group("roof.lower_actual_drip_tiles."+side,"tile_detail",ROOF_REFS,state="photo_estimated")
        for k in np.linspace(-.979,.979,segments-1):
            x,y,h=ring_points(side,0,float(k))
            medallion(tiles,x,y,h,nrm)


def medallion(out,x,y,h,norm):
    a,b=norm
    tx,ty=b,-a
    coord=lambda u,v,d:(x+tx*u+a*d,y+ty*u+b*d,h+v)
    circles=[]
    rings=((-.035,.082),(-.018,.091),(.006,.094),(.020,.091),(.022,.079),(.013,.076))
    for d,r in rings:
        circles.append([coord(r*math.cos(s),r*math.sin(s)-.034,d) for s in np.linspace(0,math.tau,33,endpoint=False)])
    out("crest",loft(circles),True)
    rim=[coord(.073*math.cos(t),-.035+.073*math.sin(t),.016) for t in np.linspace(0,math.tau,32)]
    out("roof",tube(rim,.0048,7))
    emblem=[coord(.043*math.cos(t)*(1+.192*math.cos(4*t)),-.034+.041*math.sin(t)*(1+.192*math.cos(4*t)),.021)
            for t in np.linspace(0,math.tau,27)]
    out("roof",tube(emblem,.0061,7))
    trim=[coord(u,h,.022) for u,h in ((.095,-.035),(.121,-.105),(.154,-.126),(.203,-.142),
                    (.249,-.117),(.279,-.072),(.282,-.030))]
    out("crest",tube(trim,.0159,8),True)


def side_gate_roofs(hall):
    for name,side in (("east",1),("west",-1)):
        edge=XE if side>0 else XW
        xmin,xmax=sorted((edge-.164*side,edge+side*2.60))
        ymin,ymax=-2.13,2.15
        xline=(xmin+xmax)*.50
        base=LEVELS["L1"]+2.715
        roof=hall.group("portal."+name+"_hip_leafroof","roof",ROOF_REFS,state="inferred")
        nodes=[(xmin,ymin),(xmax,ymin),(xmax,ymax),(xmin,ymax)]
        r=[(xline,-1.24),(xline,-1.24),(xline,1.24),(xline,1.24)]
        for k,(a,b) in enumerate(zip(nodes,nodes[1:]+nodes[:1],strict=True)):
            if a[0]==b[0]:
                target=[r[k],r[(k+1)%4]]
                def z(p,q):
                    d=abs(p-a[0])/abs(a[0]-xline)
                    return base+.606*(max(0.,min(1.,d))**.86)
            else:
                target=[r[k]]*2
                y0=a[1]
                def z(p,q):
                    d=abs(q-y0)/abs(y0-target[0][1])
                    return base+.606*(max(0.,min(1.,d))**.86)
            plan=Polygon([a,b,*target[::-1]])
            if plan.area>1e-8:
                roof("roof",skin(plan,z,.089))
                for kk in np.linspace(.035,.965,13 if a[0]!=b[0] else 18):
                    x,y=[a[i]+kk*(b[i]-a[i]) for i in (0,1)]
                    x1,y1=[target[0][i]+kk*(target[1][i]-target[0][i]) for i in (0,1)]
                    coords=[(x+(x1-x)*t,y+(y1-y)*t,z(x+(x1-x)*t,y+(y1-y)*t)+.026)
                            for t in np.linspace(0,1,9)]
                    roof("crest",tube(coords,.034,9),True)
            roof("stone",tube(((a[0],a[1],base-.068),(b[0],b[1],base-.068)),.057,10),True)
        roof("crest",tube(((xline,-1.25,base+.628),(xline,1.25,base+.628)),.069,13))
        for y in (-1.252,1.253):
            roof("crest",sphere(xline,y,base+.683,.088,.103,.092,19,13),True)


def carved_model(put,scale):
    def p(mat,mesh,smooth=False):
        put(mat,transformed(mesh,scale=(scale,scale,scale)),smooth)
    for j,x in enumerate((-.073,.061)):
        for y in (-.032,.032):
            rise=.074 if x>0 else .061
            p("crest",tube(((x,y,.010),(x+.002,y,.027),(x-.014 if x>0 else x+.017,y,.058),
                              (x-.012 if x>0 else x+.022,y,rise+.024)),.011,12),True)
            p("crest",sphere(x+.002,y,.010,.018,.013,.011,17,12),True)
    p("crest",sphere(-.015,0,.100,.081,.047,.041,28,20),True)
    p("crest",sphere(.041,0,.145,.032,.034,.066,24,17),True)
    p("crest",sphere(.059,0,.193,.044,.035,.030,28,20),True)
    p("crest",sphere(.087,0,.195,.028,.025,.016,24,16),True)
    p("roof",tube(((.099,-.019,.188),(.112,0,.181),(.099,.019,.188)),.0062,10),True)
    p("crest",sphere(.083,0,.179,.029,.021,.012,20,15),True)
    for sign in (-1,1):
        p("crest",sphere(.032,sign*.025,.212,.015,.013,.020,18,12),True)
        p("roof",sphere(.077,sign*.027,.199,.009,.0048,.006,16,11),True)
        points=[(.001+.031*math.cos(t),sign*.043,.109+.028*math.sin(t)) for t in np.linspace(0,math.tau,26)]
        p("roof",tube(points,.0058,8),True)
    for shift in (-.012,0.,.011):
        tail=[(-.067-.036*math.sin(math.pi*t/1.19)+shift,.006+shift*.36,.121+.074*t)
              for t in np.linspace(0.,1.,17)]
        p("crest",tube(tail,.0100,11),True)


def ridge_saddle():
    """A narrow ceramic saddle follows the curved cover below a level four-paw seat."""
    rows=[]
    for z,a,b in ((-.066,.108,.061),(-.037,.108,.061),(-.014,.106,.057),(-.004,.102,.052),(0.,.100,.050)):
        ring=[]
        for t in np.linspace(0.,math.tau,56,endpoint=False):
            c=math.cos(t)
            s=math.sin(t)
            ring.append((a*math.copysign(abs(c)**.43,c),b*math.copysign(abs(s)**.43,s),z))
        rows.append(ring)
    return loft(rows)


def low_ornaments(hall):
    for ux in (-1,1):
        for vy in (-1,1):
            label=("n" if vy>0 else "s")+("e" if ux>0 else "w")
            side="north" if vy>0 else "south"
            align=lambda t:ring_points(side,t,ux)
            points=[align(float(t)) for t in np.linspace(0.,1.,39)]
            ridge=hall.group("roof.lower_hip_cap."+label,"crest",ROOF_REFS,state="photo_estimated")
            ridge("crest",tube([(x,y,z+.046) for x,y,z in points],.085,15),True)
            ridge("roof",tube([(x,y,z+.101) for x,y,z in points],.040,13),True)
            x0,y0,z0=align(0.);x1,y1,z1=align(1.)
            direction=(x0-x1,y0-y1)
            angle=math.atan2(direction[1],direction[0])
            for i,t in enumerate((.075,.218,.375,.528,.676,.804),1):
                x,y,z=align(t)
                pad=z+.124
                token="roof.ornaments."+label+f".{i:02d}"
                exact=label=="ne" and i==3
                attach=hall.group(token+".seat","crest",ROOF_REFS,state="inferred")
                attach("crest",transformed(ridge_saddle(),(x,y,pad),angle),True)
                if exact:
                    hall.ornament_slots.append({
                        "id":"GH-RIDGE-ANIMAL-02","mount_corner":"north-east lower roof, display candidate",
                        "coordinate_local_m":[x,y,pad],"coordinate_world_m":hall.world((x,y,pad)),
                        "target_height_m":.245,"orientation_local_deg":math.degrees(angle),
                        "mount_component":token+".seat.crest", "fallback_component_prefix":token+".figure.",
                        "appearance_source":"GH-FILM-DETAIL","location_verified":False,
                        "interface":"detachable sculpture, base plane matches glazed ridge seat"})
                figure=hall.group(token+".figure","roof_ornament",ROOF_REFS,state="inferred",
                                   extra={"photograph_slot_id":"GH-RIDGE-ANIMAL-02" if exact else "distinct generic ridge detail",
                                          "provenance":"actual row evidenced; candidate corner and extent"})
                def emit(mat,obj,smooth=False):
                    figure(mat,transformed(obj,(x,y,pad-.005),angle),smooth)
                carved_model(emit,(1.057 if exact else .843+.072*((i+1)%3)))
                if i==1:
                    emit("crest",sphere(-.009,0,.149,.027,.021,.046,23,16),True)
                    emit("crest",sphere(.001,0,.185,.019,.018,.023,23,15),True)


def build_roof(hall):
    top_slopes(hall)
    lower_deck(hall)
    side_gate_roofs(hall)
    low_ornaments(hall)
