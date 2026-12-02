"""Bricked ground story, double-height giant orders, and operable portals on 571."""
import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from design import (A, B, BASE, COLS, EAVE, EVID_ARCH, GALLERY_A, GALLERY_B,
                    WALL, Z, read)
from kit import Plane, cube, eased, ellipse, ell_arch, loft, polygons, prism, revolve, rod, shift

FACES = {
    "north": Plane((0,B),(1,0),(0,-1)),
    "south": Plane((0,-B),(1,0),(0,1)),
    "east": Plane((A,0),(0,1),(-1,0)),
    "west": Plane((-A,0),(0,1),(1,0)),
}


def component(g,key,label,role,state="photo_estimated",refs=EVID_ARCH,walk="obstacle",level="",group="Exterior"):
    return g.component(key,label,role,level,group,state,refs,walk)


def outer_window_specs(face):
    if face in {"north","south"}:
        boundaries=(-A,*COLS,A)
        windows=[]
        for n,(a,b) in enumerate(zip(boundaries[:-1],boundaries[1:])):
            if n==4:
                continue
            edge=n in {0,8}
            w=1.45 if edge else (3.26 if face=="north" else 3.12)
            z0=BASE+1.06 if face=="north" else BASE+1.04
            if edge:
                z0+=.19
            windows.append(((a+b)/2,w,z0,BASE+3.63))
        return windows
    values= [(-5.13, 1.72), (-.27, 2.32), (5.17, 1.94)] if face=="east" else [
              (-5.45, 1.49), (-1.80, 1.67), (2.27, 1.75), (5.75, 1.44)]
    return [(u,w,BASE+1.18+(i%2)*.18,BASE+3.52) for i,(u,w) in enumerate(values)]


def glazed(add,plane,cx,w,z0,z1,nx,nz,depth=.23,guard=False):
    left,right=cx-w/2,cx+w/2
    q=.055 if w>2 else .042
    add("reveal",plane.block(left-.065,z0-.039,right+.065,z0+.053,-.095,depth+.078))
    add("stone_light",plane.block(left-.071,z1-.018,right+.071,z1+.072,-.031,depth+.141))
    for u in (left+.5*q,right-.5*q):
        add("joinery",plane.block(u-.5*q,z0+.024,u+.5*q,z1-.021,depth-.068,depth+.049))
    for z in (z0+.042,z1-.026):
        add("joinery",plane.block(left,z-.036,right,z+.036,depth-.061,depth+.045))
    glassz=np.linspace(z0+.064,z1-.019,nz+1)
    glassx=np.linspace(left+.042,right-.042,nx+1)
    for j,(j0,j1) in enumerate(zip(glassz[:-1],glassz[1:])):
        for i,(i0,i1) in enumerate(zip(glassx[:-1],glassx[1:])):
            inward=depth+.015 + (.022 if i==0 and j==nz-1 else 0)
            add("glazing" if (i+2*j)%6 else "glass_matte",
                plane.block(i0+.009,j0+.011,i1-.010,j1-.010,inward,inward+.018))
    for k,u in enumerate(glassx[1:-1],1):
        q0=.026 if k==nx//2 else .015
        add("joinery",plane.block(u-q0,z0+.036,u+q0,z1-.030,depth-.068,depth+.016))
    for k,z in enumerate(glassz[1:-1],1):
        q0=.028 if k==nz//2 else .015
        add("joinery",plane.block(left+.028,z-q0,right-.028,z+q0,depth-.069,depth+.015))
    if guard:
        for u in np.linspace(left+.143,right-.143,max(3,int(w/.25))):
            add("metal",rod([plane.xyz(u,z0+.073,.116),plane.xyz(u,z1-.078,.116)],.009,8))
        for u in np.linspace(left+.27,right-.23,max(2,int(w/.51))):
            width=.053
            center=(z0+z1)/2
            p=[plane.xyz(u+width*math.cos(a),center+.318*math.sin(a),.109)
               for a in np.linspace(0,math.tau,21)]
            add("metal",rod(p,.008,7),True)


def french_bricks(add,plane,visible,start,course=.081):
    u0,z0,u1,z1=visible.bounds
    jmin=math.floor((z0-start)/course)
    jmax=math.ceil((z1-start)/course)
    meter=.360
    for j in range(jmin,jmax):
        low=max(z0+.002,start+j*course+.0043)
        high=min(z1-.002,start+(j+1)*course-.0043)
        if high-low<.013:
            continue
        phase=(j%2)*.119
        for i in range(math.floor((u0-phase)/meter),math.ceil((u1-phase)/meter)):
            a=phase+i*meter
            segments=((a+.004,a+.237),(a+.245,a+.356)) if j%2 else ((a+.004,a+.115),(a+.123,a+.356))
            for k,(p,q) in enumerate(segments):
                left,right=max(p,u0+.003),min(q,u1-.003)
                if right-left<.014:
                    continue
                brick=box(left,low,right,high)
                mat="brick_light" if (j*23+i*11+k)%13==0 else "brick"
                if visible.covers(brick):
                    add(mat,plane.block(left,low,right,high,-.012,.006))
                elif visible.intersects(brick):
                    for p in polygons(visible.intersection(brick)):
                        if p.area>.00048:
                            add(mat,plane.extrude(p,-.011,.006))


def window_opening(u,w,z0,z1):
    return box(u-w*.5,z0,u+w*.5,z1)


def arch_for(which):
    if which=="north":
        return (1.06,BASE+2.24,.98,.191)
    if which=="south":
        return (.88,BASE+2.06,.72,.165)
    return None


def arch_opening(half,spring,rise):
    return ell_arch(0.,half,BASE-.035,spring,rise,64)


def lower(g,face,frame):
    span=A if face in {"north","south"} else B-WALL
    refs=EVID_ARCH if face in {"north","east"} else ("ZS-01","ZS-02","ZS-03","ZS-05","ZS-06","ZS-12","ZS-13")
    status="photo_estimated" if face in {"north","east"} else "inferred"
    full=box(-span,13.44,span,Z["L2"]-.075)
    ws=outer_window_specs(face)
    slots=[window_opening(*sp) for sp in ws]
    doorway=arch_for(face)
    if doorway:
        half,spring,rise,band=doorway
        slots.append(arch_opening(half,spring,rise))
    wall=full.difference(unary_union(slots))
    build=component(g,f"brick-{face}-wall",face+"首层真实砖墙与门窗预留口","wall",status,refs,level="L1")
    build("mortar",frame.extrude(wall,0,WALL))
    french_bricks(build,frame,wall,BASE+.033)
    fins=component(g,f"lower-{face}-window-frames",face+"首层深洞窗框与花铁件","window",status,refs,level="L1")
    for j,(u,w,lo,hi) in enumerate(ws):
        glazed(fins,frame,u,w,lo,hi,4 if w>2.2 else 3,3,.22,face in {"north","east"})
    if doorway:
        portal(g,face,frame,doorway,refs,status)


def portal(g,face,frame,entry,refs,status):
    width,spring,rise,band=entry
    trims=component(g,f"{face}-stone-arch",face+"门券、双扇门框与拱腹","door",status,refs,level="L1")
    inside=ell_arch(0,width,BASE-.001,spring,rise,64)
    ring=ell_arch(0,width+band,BASE-.001,spring,rise+band,64).difference(inside)
    trims("stone_light" if face=="north" else "stone",frame.extrude(ring,-.09,.118))
    fan=inside.difference(box(-width-.01,BASE-.005,width+.01,spring+.025))
    trims("reveal",frame.extrude(fan,.106,.165))
    for i,u in enumerate(np.linspace(-width+.11,width-.11,8)):
        mid=max(0.,1-(u/width)**2)
        high=spring+rise*math.sqrt(mid)-.02
        if high>spring+.10:
            trims("stone_soft",frame.block(u-.019,spring+.038,u+.019,high,.103,.113))
    for u in (-width+.036,width-.036):
        trims("wood",frame.block(u-.035,BASE-.006,u+.035,spring+.02,.055,.219))
    trims("wood_light",frame.block(-width,spring-.058,width,spring+.024,.051,.204))
    sill=g.component(f"{face}-physical-threshold",face+"实体门槛及地板坐齐","site","L1","Exterior",status,refs,"support")
    if face=="north":
        sill("stone",prism(box(-1.08,8.235,1.08,8.295),BASE-.185,BASE))
    else:
        sill("stone",prism(box(-.90,-8.295,.9,-8.235),BASE-.18,BASE))

    leaves=component(g,f"{face}-carved-open-pair",face+"打开的实门扇、菱形木格和摆臂","door",status,refs,level="L1")
    # Hinge axis is in the old wall. Preserve both real handles and an unobstructed centerline.
    for s in (-1.,1.):
        hx,hy,_=frame.xyz(s*(width-.073),BASE,.185)
        length=width-.10
        sign=1 if face=="south" else -1
        leaf_angle=sign*math.pi/2+s*.095
        def block(mat,a,b,c,d,e,f,r=.012):
            leaves(mat,shift(eased(a,b,c,d,e,f,r),hx,hy,BASE,leaf_angle))
        block("wood_light",.010,-.052,.104,.052,.030,spring-BASE-.032)
        block("wood_light",length-.110,-.052,length-.012,.052,.030,spring-BASE-.032)
        for z in (.074,.743,spring-BASE-.12):
            block("wood_light",.089,-.052,length-.090,.052,z-.04,z+.045)
        block("wood",.086,-.035,length-.089,.036,.13,.70)
        block("wood",.096,-.034,length-.099,.034,spring-BASE-.195,spring-BASE-.11)
        scroll=[]
        for shape_sign in (-1,1):
            pts=[]
            for k,a in enumerate(np.linspace(.12,math.tau*1.53,29)):
                t=k/28
                r=.112*(1-t)**.83+.005
                u=length*.5+shape_sign*(.092+r*math.cos(a))
                z=.468+r*math.sin(a)
                pts.append((u,.041,z))
            leaves("wood_light",shift(rod(pts,.014,9),hx,hy,BASE,leaf_angle),True)
        ww=length-.212
        for j in range(5):
            z=.79+j*(spring-BASE-.91)/5
            z1=.79+(j+1)*(spring-BASE-.91)/5
            for k in range(3):
                a=.106+k*ww/3
                c=.106+(k+1)*ww/3
                for first,last in (((a,0,z),(c,0,z1)),((c,0,z),(a,0,z1))):
                    leaves("wood_light",shift(rod([first,last],.014,8),hx,hy,BASE,leaf_angle),True)
        for y in (-.071,.071):
            leaves("metal",shift(rod([(length-.119,y,.94),(length-.119,y,1.16)],.011,10),hx,hy,BASE,leaf_angle),True)


def decor_tile():
    square=box(-.148,-.128,.148,.128)
    holes=[Point(0,0).buffer(.032,quad_segs=6)]
    for heading in (0,math.pi/2,math.pi,math.pi*1.5):
        p,q=math.cos(heading),math.sin(heading)
        ring=[]
        for t in np.linspace(0,math.tau,20,endpoint=False):
            d=.077+.034*math.cos(t)
            a=.024*math.sin(t)
            ring.append((p*d-q*a,q*d+p*a))
        holes.append(Polygon(ring))
    for i in (-1.,1.):
        for j in (-1.,1.):
            holes.append(Polygon([(i*.106,j*.062),(i*.126,j*.091),(i*.106,j*.110),(i*.084,j*.088)]))
    return square.difference(unary_union(holes))


LATTICE=decor_tile()


def brackets(add,plane,u,at_z,outer=1.04):
    prof=Polygon([(0.,at_z-.82),(-.14,at_z-.74),(-.32,at_z-.56),(-.49,at_z-.34),
                  (-outer,at_z-.20),(-outer-.033,at_z-.035),(-.23,at_z+.008),(.061,at_z+.005),(.061,at_z-.85)])
    vertices,faces=prism(prof,u-.133,u+.133)
    mapped=[plane.xyz(x,z,d) for d,z,x in vertices]
    add("stone_soft",(mapped,[f[::-1] for f in faces] if not plane.inv else faces))
    for d,z in ((-.11,at_z-.68),(-.44,at_z-.35),(-.79,at_z-.239)):
        add("stone_light",plane.block(u-.155,z-.034,u+.155,z+.034,d-.05,d+.04))


def galleries(g):
    a=component(g,"l2-surrounding-gallery","二层环廊闭合石板与墙面石托","floor",refs=("ZS-03","ZS-05","ZS-06","ZS-11"),
                walk="support",level="L2")
    inner=box(-A+.065,-B+.065,A-.065,B-.065)
    outline=box(-GALLERY_A,-GALLERY_B,GALLERY_A,GALLERY_B)
    a("stone",prism(outline.difference(inner),Z["L2"]-.274,Z["L2"]))
    for face,frame in FACES.items():
        long=face in {"north","south"}
        step_at=Z["L2"]-.21
        sites=COLS if long else (-6.6,-2.7,2.7,6.6)
        for x in sites:
            brackets(a,frame,x,step_at,(GALLERY_B-B if long else GALLERY_A-A)*.92)
        cap=component(g,f"gallery-{face}-openwork","二层"+face+"廊栏双行通花、柱与扶手","railing",
                      "photo_estimated" if face in {"north","east"} else "inferred",("ZS-03","ZS-05","ZS-11"))
        t=GALLERY_A if long else GALLERY_B-.081
        projection=(GALLERY_B-B if long else GALLERY_A-A)-.010
        d0=-projection
        z=Z["L2"]
        cap("stone_light",frame.block(-t,z+.806,t,z+.889,d0-.016,d0+.130))
        cap("stone_soft",frame.block(-t,z+.033,t,z+.167,d0-.010,d0+.170))
        ps=sorted({-t+.075,t-.075,*sites})
        if face=="north":
            # Two nearby supporting pilasters are part of the central broad plaque bay.
            ps=sorted({k for k in ps if abs(k)>3.52}|{-3.42,3.42})
        for x in ps:
            cap("stone_soft",frame.block(x-.048,z+.105,x+.048,z+.837,d0-.012,d0+.133))
        for x,y in zip(ps[:-1],ps[1:]):
            if face=="north" and x<0<y:
                cap("stone_soft",frame.block(x+.036,z+.144,y-.036,z+.812,d0+.001,d0+.13))
                continue
            n=max(2,round((y-x-.092)/.326))
            for u in np.linspace(x+(y-x)*.5/n,y-(y-x)*.5/n,n):
                for h in (z+.342,z+.649):
                    vert,face_ids=frame.extrude(LATTICE,d0+.012,d0+.070)
                    dx,dy,_=frame.xyz(u,h)
                    dx-=frame.origin[0]
                    dy-=frame.origin[1]
                    cap("tile_deep",([(px+dx,py+dy,pz+h) for px,py,pz in vert],face_ids))
            h=z+.494
            cap("stone",frame.block(x+.008,h-.018,y-.008,h+.018,d0+.015,d0+.098))


def facade_panel(add,frame,a,b,z0,z1):
    add("tile_deep",frame.block(a,z0,b,z1,-.036,.066))
    n=max(1,round((b-a)/.510))
    for j in range(n):
        x=a+(j+.5)*(b-a)/n
        width=(b-a)/n-.010
        for h in (z0+.016,z1-.012):
            add("roof_edge",frame.block(x-width*.49,h-.007,x+width*.49,h+.007,-.052,-.023))
        poly=[]
        for i,t in enumerate(np.linspace(0,math.tau,49)):
            r=.111+.061*(.5+.5*math.cos(4*t))
            poly.append(frame.xyz(x+r*math.cos(t),.5*(z0+z1)+1.16*r*math.sin(t),-.056))
        add("roof_edge",rod(poly,.010,7),True)
        h=.5*(z0+z1)
        for s in (-1,1):
            for t in (-1,1):
                q=[frame.xyz(x+s*.013,h+t*.048,-.056),frame.xyz(x+s*.063,h+t*.151,-.054),
                   frame.xyz(x+s*.070,h+t*.225,-.042)]
                add("roof_edge",rod(q,.009,7),True)


def upper(g,face,frame):
    long=face in {"north","south"}
    refs=("ZS-03","ZS-04","ZS-05","ZS-07") if face=="north" else ("ZS-02","ZS-03","ZS-05","ZS-06","ZS-12")
    state="photo_estimated" if face in {"north","east"} else "inferred"
    extent=A if long else B-WALL
    sts=COLS if long else (-6.60,-2.72,2.72,6.60)
    edges=(-extent,*sts,extent)
    apertures=[]
    l2lo=Z["L2"]+.21
    l2hi=Z["L3"]-.34
    l3lo=Z["L3"]+.34
    l3hi=EAVE-.323
    for i,(a,b) in enumerate(zip(edges[:-1],edges[1:])):
        if not long and i in {0,len(sts)}:
            continue
        w=(b-a)-(.89 if long and i not in {0,8} else 1.24)
        if w<1.:
            continue
        u=(a+b)/2
        apertures.extend(((u,w,l2lo,l2hi),(u,w,l3lo,l3hi)))
    base=box(-extent,Z["L2"]-.081,extent,EAVE+.058)
    wall=base.difference(unary_union([window_opening(*p) for p in apertures]))
    add=component(g,f"upper-{face}-wall",face+"二、三层整开间真实洞口外墙","wall",state,refs)
    add("plaster",frame.extrude(wall,0,WALL))
    panel=component(g,f"upper-{face}-glazing",face+"两段窗列、实底纹样带、细栏","window",state,refs)
    for i,(u,w,lo,hi) in enumerate(apertures):
        glazed(panel,frame,u,w,lo,hi,round(w/.62),4 if hi-lo>2.4 else 3,.195,face in {"north","east"} and i%2==0)
        if i%2==0:
            facade_panel(panel,frame,u-w*.5,u+w*.5,l2hi+.035,l3lo-.016)
    giants=component(g,f"{face}-giant-order-columns",face+"两层通贯圆柱、柱脚与托檐柱头","column",state,refs)
    base=Z["L2"]+.079
    for u in sts:
        x,y,_=frame.xyz(u,base,-.135)
        giants("stone_light",revolve(x,y,[(base,.275),(base+.059,.282),(base+.100,.268),(base+.132,.246)],32),True)
        profile=[(base+.120,.242),(base+.235,.252),(base+1.2,.247),(Z["L3"]+.05,.232),
                 (EAVE-.53,.213),(EAVE-.412,.224),(EAVE-.355,.232)]
        giants("painted",revolve(x,y,profile,40),True)
        prof=[(EAVE-.43,.222),(EAVE-.367,.229),(EAVE-.254,.280),(EAVE-.20,.348),(EAVE-.154,.331)]
        giants("stone_light",revolve(x,y,prof,32),True)
        giants("roof_edge",frame.block(u-.38,EAVE-.179,u+.382,EAVE-.091,-.418,.15))
    trim=component(g,f"{face}-eave-beam","梁枋、露椽、短斜托","trim",state,refs)
    beam_lo=EAVE-.223
    trim("wood",frame.block(-extent,beam_lo,extent,EAVE-.025,-.325,-.012))
    trim("stone_light",frame.block(-extent,EAVE-.276,extent,EAVE-.212,-.354,-.047))
    for u in np.linspace(-extent+.22,extent-.22,round(extent*3.1)):
        projection=1.20 if long else 1.57
        taper=.094 if long else .12
        trim("wood_light",frame.block(u-.058,EAVE-.092,u+.058,EAVE+.006,-projection,-.18))
        trim("roof_edge",frame.block(u-.054,EAVE-.105,u+.052,EAVE+.006,-projection-.047,-projection+.028))


def plaque_outline(a,b):
    upper=[]
    for j in range(33):
        t=j/32
        crest=.94+ .045*(.5+.5*math.cos(t*math.tau*12))
        upper.append(((t-.5)*a,crest*b))
    bottom=[(u,(.036+.024*(1-z/b))*b) for u,z in reversed(upper)]
    return Polygon(upper+bottom)


def nameboards(g):
    p0=FACES["north"]
    p1=Plane((0,GALLERY_B),(1,0),(0,-1))
    trace=read("匾额描摹.json")
    for key,frame,width,height,floor,depth,high in (
        ("upper-plaque",p0,4.09,.84,EAVE-1.106,-.285,True),
        ("portal-name",p1,4.47,.638,Z["L2"]+.168,-.042,False)
    ):
        status="documented" if high else "photo_estimated"
        add=component(g,key,"商承祚秦隶北檐仿木波框" if high else "低位同款题字与现时长牌","plaque",
                      status,("ZS-03","ZS-11"),None)
        outline=plaque_outline(width+.45,height+.085) if high else box(-width*.52,-.024,width*.52,height+.031)
        body=box(-width*.5,.022,width*.5,height-.018)
        def place(x,zh,d):
            return frame.xyz(x,floor+zh,d)
        vv,ff=frame.extrude(outline,depth,depth+.096)
        add("wood_light" if high else "painted",([(x,y,z+floor) for x,y,z in vv],ff))
        vv,ff=frame.extrude(body,depth-.013,depth+.025)
        add("stone_light" if high else "tile_deep",([(x,y,z+floor) for x,y,z in vv],ff))
        lettering=component(g,key+"-letter-relief","相片字形独立几何笔划","plaque","photo_estimated",("ZS-03","ZS-11"),None)
        def transform(ring):
            return [((a-.5)*width,floor+b*height) for a,b in ring]
        for loop in trace["loops"]:
            shape=Polygon(transform(loop["outer"]),[transform(q) for q in loop["holes"]])
            lettering("joinery" if high else "stone_light",frame.extrude(shape,depth-.022,depth-.012))
        if high:
            for s in (-1,1):
                add("wood",frame.block(s*1.29-.07,floor+.126,s*1.29+.068,floor+height-.083,depth+.068,.045))


def gate_furnish(g):
    f=FACES["north"]
    add=component(g,"official-571-signs","571及物理学院科研平台门牌基座","sign","documented",("ZS-11",),None,level="L1")
    for at,width,z,h in ((-2.39,.71,BASE+1.48,.47),(2.37,.71,BASE+1.48,.47),
                         (1.43,.294,BASE+1.65,.171)):
        add("plaque_id" if width<.3 else "pale_bronze",f.block(at-width/2,z,at+width/2,z+h,-.039,.008))
    covers=component(g,"vented-service-screens","首层设备罩现场木格栅","fixture","photo_estimated",("ZS-11",),
                     "obstacle",level="L1")
    for u in (-3.97,3.97):
        grade=BASE-.26
        covers("wood",eased(u-.92,8.33,u+.92,8.91,grade+.029,grade+.961,.028))
        for i in range(13):
            z=grade+.092+i*.064
            covers("wood_light",eased(u-.96,8.898,u+.96,8.961,z,z+.030,.004))
        for i in (-1,1):
            covers("stone_light",cube(u+i*.91-.03,8.90,u+i*.91+.029,8.977,grade,grade+.96))


def shell(g):
    for name,frame in FACES.items():
        lower(g,name,frame)
        upper(g,name,frame)
    galleries(g)
    nameboards(g)
    gate_furnish(g)
