"""Swept hip-and-gable roof, actual lap tiles, and independent ridge-figure mounts."""
import math

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient

from design import EAVE, EVID_ARCH, PEAK, RIDGE, ROOF_A, ROOF_B, read
from kit import Plane, cube, eased, ellipse, loft, oval, revolve, rod, shift

HALF_RIDGE=16.84
GABLE=3.75
# Both top surfaces share these exact stations on the hip.
EDGE_STATIONS=np.linspace(GABLE,ROOF_B,26)
CROWN_STATIONS=np.linspace(0,GABLE,18)


def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)


def main_span(v):
    return HALF_RIDGE + (ROOF_A-HALF_RIDGE)*max(0.,(abs(v)-GABLE)/(ROOF_B-GABLE))


def main_z(u,v):
    t=abs(v)/ROOF_B
    return EAVE+(RIDGE-EAVE)*max(0.,1-t)**1.38 + .61*smooth((abs(u)-19.1)/(ROOF_A-19.1))*t**2


def end_span(u):
    return GABLE+(ROOF_B-GABLE)*(abs(u)-HALF_RIDGE)/(ROOF_A-HALF_RIDGE)


def end_z(u,v):
    edge=end_span(u)
    rim=main_z(u,edge)
    off=math.sqrt(max(0.,1-(v/edge)**2))
    down=.51*smooth((abs(u)-HALF_RIDGE)/(ROOF_A-HALF_RIDGE))
    return rim-down*off


def center_underside(v):
    return min(30.63, main_z(0,v)-.53)


def comp(g,key,title,role,state="photo_estimated",refs=EVID_ARCH,walk="obstacle"):
    return g.component(key,title,role,"L4","Roof",state,refs,walk)


def skin(g):
    vertices=[]
    lookup={}
    faces=[]
    def add(a,b,z):
        key=(round(float(a),7),round(float(b),7),round(float(z),7))
        if key not in lookup:
            lookup[key]=len(vertices)
            vertices.append(key)
        return lookup[key]
    def make(rows,reverse=False):
        for row1,row2 in zip(rows[:-1],rows[1:]):
            for j in range(len(row1)-1):
                a,b,c,d=row1[j],row1[j+1],row2[j+1],row2[j]
                faces.append((d,c,b,a) if reverse else (a,b,c,d))
    ys=np.r_[-EDGE_STATIONS[:0:-1],-CROWN_STATIONS[:0:-1],CROWN_STATIONS,EDGE_STATIONS[1:]]
    strips=[]
    for v in ys:
        steps=np.linspace(-main_span(v),main_span(v),89)
        strips.append([add(u,v,main_z(u,v)) for u in steps])
    make(strips)
    for side in (-1,1):
        rows=[]
        for v in EDGE_STATIONS:
            u=side*main_span(v)
            row=[add(u,p,end_z(u,p)) for p in np.linspace(-v,v,33)]
            rows.append(row)
        make(rows,reverse=side>0)

    n=len(vertices)
    lower=[(u,v,z-.223) for u,v,z in vertices]
    edges={}
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)))
            if key in edges:
                del edges[key]
            else:
                edges[key]=(a,b)
    closed=faces+[tuple(k+n for k in f[::-1]) for f in faces]+[(b,a,a+n,b+n) for a,b in edges.values()]
    add=comp(g,"roof-closed-shell","实际单檐歇山过渡坡板，闭合厚 223 mm","roof")
    add("roof_shell",(vertices+lower,closed),True)
    return {
        "shell_xy_local_m":[[-ROOF_A,-ROOF_B],[ROOF_A,-ROOF_B],[ROOF_A,ROOF_B],[-ROOF_A,ROOF_B]],
        "shared_skin_nodes":n,"wall_thickness_m":.223,
        "peak_expected_z_m":PEAK,
    }


def formed_tile(stations, across, plane):
    rings=[]
    cross=np.linspace(-1,1,9)
    for row,sign in enumerate(stations):
        a,b=across[0],across[1]
        center=(a+b)/2
        half=(b-a)/2*(1-.032*row)
        v_top=.072+.035*(row==0)
        profile=[]
        for reverse in (False,True):
            for s in cross[::-1] if reverse else cross:
                h=.022+v_top*math.sqrt(max(0.,1-.94*s*s))
                if reverse:
                    h-=.032
                x=center+half*s
                profile.append(plane(x,sign,h))
        rings.append(profile)
    return loft(rings)


def courses(limit,close):
    cursor=limit-.006
    while cursor>close+.06:
        next_cursor=max(close,cursor-.365)
        yield (cursor,(cursor+next_cursor)*.5,next_cursor)
        cursor=next_cursor+.021
        if next_cursor==close:
            break


def tile_skin(g):
    for sign,name in ((1,"north"),(-1,"south")):
        add=comp(g,f"pan-and-cover-tiles-{name}",name+"坡真实筒瓦、收头与搭口","roof_tile")
        pitch=.256
        for j,run in enumerate(courses(ROOF_B,.115)):
            edge=min(main_span(a) for a in run)-.055
            for i in range(-math.floor(edge/pitch),math.floor(edge/pitch)+1):
                center=i*pitch
                left,right=max(-edge,center-.119),min(edge,center+.119)
                if right-left<.11:
                    continue
                def surface(x,v,h):
                    return (x,sign*v,main_z(x,v)+h)
                mat="roof_tile" if (i+2*j)%11 else "roof_tile_light"
                add(mat,formed_tile(run,(left,right),surface),True)
            if j==0:
                yy=sign*(ROOF_B-.073)
                for i in range(-math.floor(edge/pitch),math.floor(edge/pitch)+1):
                    x=i*pitch
                    z=main_z(x,yy)+.072
                    add("roof_edge",rod([(x,yy-sign*.042,z),(x,yy+sign*.090,z)],.077,17),True)
                    add("roof_edge",loft([[(x-.071,yy+sign*d,z+.026),(x+.071,yy+sign*d,z+.026),
                                           (x+.041,yy+sign*d,z-.078),(x,yy+sign*d,z-.152),
                                           (x-.041,yy+sign*d,z-.078)] for d in (-.012,.036)]))
    for sign,name in ((1,"east"),(-1,"west")):
        add=comp(g,f"pan-and-cover-tiles-{name}",name+"山面短坡真实筒瓦与瓦当","roof_tile")
        pitch=.256
        for j,run in enumerate(courses(ROOF_A,HALF_RIDGE+.015)):
            edge=min(end_span(x) for x in run)-.063
            for i in range(-math.floor(edge/pitch),math.floor(edge/pitch)+1):
                center=i*pitch
                left,right=max(-edge,center-.115),min(edge,center+.115)
                if right-left<.109:
                    continue
                def surface(v,x,h):
                    return (sign*x,v,end_z(x,v)+h)
                add("roof_tile" if (3*i+j)%13 else "roof_tile_light",formed_tile(run,(left,right),surface),True)
            if j==0:
                x=sign*(ROOF_A-.088)
                for i in range(-math.floor(edge/pitch),math.floor(edge/pitch)+1):
                    v=i*pitch
                    z=end_z(x,v)+.073
                    add("roof_edge",rod([(x-sign*.03,v,z),(x+sign*.082,v,z)],.075,17),True)


def gables(g):
    for sign,label in ((-1,"west"),(1,"east")):
        add=comp(g,f"gable-{label}","歇山"+label+"侧山花、桁架和深窗","wall",
                 "photo_estimated" if label=="east" else "inferred",("ZS-02","ZS-05","ZS-07","ZS-12"))
        plane=Plane((HALF_RIDGE*sign,0),(0,1),(-sign,0))
        taper=[(float(v),main_z(HALF_RIDGE,v)-.036) for v in np.linspace(-GABLE,GABLE,45)]
        height=end_z(HALF_RIDGE,0.)
        inside=Polygon(taper+[(GABLE,height-.09),(-GABLE,height-.088)])
        holes=[]
        for side in (-1,1):
            center=side*.88
            bot=height+.26
            high=main_z(HALF_RIDGE,center+side*.49)-.49
            if high>bot+.15:
                points=[(center-.42,bot),(center+.42,bot),(center+.42,high),(center-.42,high)]
                holes.append(Polygon(points))
        from shapely.ops import unary_union
        add("wall",plane.extrude(inside.difference(unary_union(holes)),-.006,.23))
        for hole in holes:
            a,y,b,t=hole.bounds
            add("glazing",plane.extrude(hole,.139,.171))
            for u in (a+.025,(a+b)*.5,b-.025):
                add("joinery",plane.block(u-.031,y,u+.031,t,.084,.167))
            for z in (y+.029,(y+t)*.5,t-.026):
                add("joinery",plane.block(a,z-.024,b,z+.024,.085,.166))
        add("wood",plane.block(-GABLE,height-.159,GABLE,height+.051,-.105,.081))
        for off,mat in ((-.058,"roof_edge"),(.023,"wood_light")):
            for side in (-1,1):
                x=sign*(HALF_RIDGE-off)
                path=[(x,side*v,main_z(HALF_RIDGE,v)-.098) for v in np.linspace(.016,GABLE,35)]
                add(mat,rod(path,.085 if off<0 else .053,13),True)


def transformed(add,u,v,z,angle):
    def attach(mat,geometry,smooth=False):
        add(mat,shift(geometry,u,v,z,angle),smooth)
    return attach


def smaller_figures():
    return read("脊兽侧影.json")["parts"]


def shape_from_profile(part):
    outline=Polygon(part["source_outline"])
    holes=[]
    # Specular gaps in this dark glaze image sometimes meet at one pixel. Only
    # open a through-hole if it is spatially separate from the neighboring rims.
    for ring in sorted(part["holes"],key=lambda ring:Polygon(ring).area,reverse=True):
        hole=Polygon(ring)
        clear=hole.distance(outline.exterior)>.003 and all(hole.distance(old)>.003 for old in holes)
        if clear:
            holes.append(hole)
    silhouette=Polygon(outline.exterior,[h.exterior for h in holes])
    if not silhouette.is_valid:
        silhouette=silhouette.buffer(0)
    # Rounded bodies and a sealed thin perimeter use each different observed silhouette.
    surface,triangles=[],[]
    index={}
    n=part["number"]
    width=(.217,.173,.158,.198,.144)[n-1]

    def at(x,z):
        key=(round(x,7),round(z,7))
        if key not in index:
            dist=silhouette.boundary.distance(Point(*key))
            fold=math.sin(42*x+33*z+2.8*math.cos(31*z-7*x))
            depth=width*(1-math.exp(-7.0*dist))**.62
            depth*=.90+.11*math.cos(11*x+4*z)
            if dist>.012:
                depth+=.011*(.5+.5*fold)*(1-math.exp(-20*dist))
            index[key]=len(surface)
            surface.append((key[0],max(.0037,depth),key[1]))
        return index[key]

    def midpoint(a,b):
        return ((a[0]+b[0])*.5,(a[1]+b[1])*.5)

    def subdivide(a,b,c,level):
        if not level:
            triangles.append(tuple(at(*v) for v in (a,b,c)))
            return
        p,q,r=midpoint(a,b),midpoint(b,c),midpoint(c,a)
        for x,y,z in ((a,p,r),(p,b,q),(r,q,c),(p,q,r)):
            subdivide(x,y,z,level-1)

    # A shared subdivision of the constrained triangulation avoids partial edge overlap.
    for t in constrained_delaunay_triangles(silhouette).geoms:
        p,q,r=list(orient(t,sign=-1).exterior.coords)[:-1]
        subdivide(p,q,r,2)
    ends={}
    k=len(surface)
    for face in triangles:
        for u,v in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((u,v)))
            if key in ends:
                del ends[key]
            else:
                ends[key]=(u,v)
    back=[(u,-v,z) for u,v,z in surface]
    solid=triangles+[tuple(idx+k for idx in face[::-1]) for face in triangles]
    solid.extend((v,u,u+k,v+k) for u,v in ends.values())
    return surface+back,solid


def small_creature(add,part,h,slope,prepared):
    points,faces=prepared
    mapped=[]
    for x,y,z in points:
        u=x*h
        z2=z*h+.021+slope*u*max(0.,1-z*2)**2
        mapped.append((u,y*h,z2))
    add("roof_trim",(mapped,faces),True)
    u=[p[0] for p in mapped]
    sx0,sx1=min(u)+.021,max(u)-.012
    # The tile-shaped shoe follows the actual rising ridge.
    rings=[]
    for h in (-.014,.019):
        rings.append([(x,y,slope*x+h) for x,y in ((sx0,-.046),(sx1,-.045),(sx1,.045),(sx0,.046))])
    add("roof_edge",loft(rings),True)


def rider_shape(add,h):
    add("roof_edge",eased(-.60*h,-.24*h,.49*h,.24*h,0,.111*h,.035*h))
    add("roof_trim",oval(-.070*h,0,.36*h,.43*h,.193*h,.215*h,25,16),True)
    add("roof_edge",rod([(.230*h,0,.390*h),(.330*h,0,.538*h),(.395*h,0,.612*h)],.102*h,16),True)
    add("roof_trim",oval(.42*h,0,.65*h,.118*h,.089*h,.095*h,20,12),True)
    add("roof_edge",rod([(.481*h,0,.65*h),(.555*h,0,.625*h)],.043*h,14),True)
    for i in range(8):
        s=(i-3.5)/3.5
        path=[(-.21*h,s*.109*h,.35*h),(-.397*h,s*.155*h,.39*h),
              ((-.58+.07*abs(s))*h,s*.19*h,(.575+.07*(1-abs(s)))*h)]
        add("roof_trim",rod(path,.032*h,10),True)
    add("roof_trim",oval(-.092*h,0,.667*h,.133*h,.095*h,.208*h,24,16),True)
    add("roof_trim",oval(-.055*h,0,.884*h,.083*h,.078*h,.089*h,20,14),True)
    add("roof_edge",revolve(-.068*h,0,[(.925*h,.079*h),(.938*h,.142*h),(.974*h,.125*h),(h,.078*h)],25),True)
    for s in (-1,1):
        add("roof_edge",rod([(-.106*h,.067*s*h,.684*h),(-.010*h,.102*s*h,.586*h),
                            (.148*h,.105*s*h,.565*h)],.037*h,12),True)
        add("roof_trim",rod([(-.129*h,.067*s*h,.518*h),(.024*h,.163*s*h,.472*h),
                            (.092*h,.140*s*h,.327*h)],.041*h,12),True)
    for s in (-1,1):
        for i in range(5):
            direction=[((.27-i*.09)*h,s*.141*h,(.46-i*.011)*h),
                       ((.16-i*.09)*h,s*.182*h,(.398-i*.014)*h)]
            add("roof_edge",rod(direction,.014*h,8),True)


def large_creature(add,h):
    add("roof_edge",eased(-.54*h,-.27*h,.434*h,.27*h,0,.122*h,.042*h))
    add("stone_soft",eased(-.40*h,-.22*h,.27*h,.22*h,.084*h,.266*h,.035*h))
    add("roof_trim",oval(-.10*h,0,.466*h,.354*h,.197*h,.288*h,25,16),True)
    add("roof_edge",oval(.21*h,0,.671*h,.288*h,.182*h,.209*h,23,15),True)
    add("roof_trim",oval(.36*h,0,.703*h,.226*h,.149*h,.132*h,22,13),True)
    add("roof_trim",oval(.346*h,0,.530*h,.169*h,.143*h,.056*h,19,12),True)
    for s in (-1,1):
        add("tile_deep",oval(.292*h,s*.146*h,.760*h,.046*h,.035*h,.044*h,16,10),True)
        add("roof_edge",rod([(.19*h,s*.12*h,.799*h),(.087*h,s*.18*h,.842*h),(-.025*h,s*.21*h,.895*h)],.038*h,12),True)
        for i in range(3):
            a=(.476-i*.055)*h
            add("stone_light",rod([(a,s*.09*h,.630*h),(a-.023*h,s*.113*h,.575*h)],.018*h,9),True)
    for nu in range(8):
        spread=(nu-3.5)/3.5
        add("roof_trim",rod([(-.22*h,spread*.16*h,.46*h),(-.40*h,spread*.135*h,.651*h),
                             ((-.48-.08*(1-abs(spread)))*h,spread*.09*h,(.91+.09*(1-abs(spread)))*h)],.053*h,13),True)
    for i in range(8):
        t=i*math.tau/8
        add("roof_edge",oval((.03+.113*math.cos(t))*h,.186*h*math.sin(t),(.745+.11*math.sin(t)**2)*h,
                             .057*h,.045*h,.064*h,12,9),True)


def capwork(g):
    add=comp(g,"main-ridge-ceramic","主脊蓝瓦三道、末端上卷与独立脊吻","roof_trim")
    x=np.linspace(-HALF_RIDGE,HALF_RIDGE,119)
    ridge=lambda u: RIDGE+.119+.275*smooth((abs(u)-15.11)/(HALF_RIDGE-15.11))
    for w,z,r in ((-.139,.018,.132),(.139,.018,.132),(0,.173,.137)):
        add("roof_edge" if w else "roof_trim",rod([(u,w,ridge(u)+z) for u in x],r,14),True)
    for u in np.linspace(-HALF_RIDGE+.17,HALF_RIDGE-.17,116):
        add("roof_edge",eased(u-.134,-.19,u+.135,.19,ridge(u)-.133,ridge(u)+.117,.023))
    details=comp(g,"main-ridge-end-final-silhouettes","正脊两端高位翘吻与卷尾","roof_ornament",
                 "photo_estimated",("ZS-03","ZS-04","ZS-05"),"obstacle")
    for s in (-1,1):
        u=s*(HALF_RIDGE-.033)
        zz=RIDGE+.26
        details("roof_trim",oval(u-s*.061,0,zz+.217,.216,.147,.311,26,17),True)
        seq=[(u-s*.14,0,zz+.15),(u+s*.079,0,zz+.46),(u+s*.059,0,zz+.71),(u-s*.085,0,PEAK-.061)]
        details("roof_edge",rod(seq,.059,18),True)
        details("roof_trim",oval(u-s*.085,0,PEAK-.078,.084,.071,.078,20,14),True)
        details("roof_edge",oval(u+s*.118,0,zz+.427,.088,.096,.095,18,13),True)
    slots=[]
    forms=smaller_figures()
    fitted_forms=[shape_from_profile(record) for record in forms]
    for name,sx,sy in (("ne",1,1),("nw",-1,1),("se",1,-1),("sw",-1,-1)):
        def point(t):
            u=sx*(ROOF_A-(ROOF_A-HALF_RIDGE)*t)
            v=sy*(ROOF_B-(ROOF_B-GABLE)*t)
            return (u,v,main_z(u,v)+.088)
        hip=comp(g,f"ridge-{name}-hip","翘角、戗脊分层瓦座与动物底座","roof_trim")
        track=[point(a) for a in np.linspace(0,1,51)]
        for dz,r in ((.015,.132),(.124,.093)):
            hip("roof_edge" if dz<.10 else "roof_trim",rod([(u,v,z+dz) for u,v,z in track],r,15),True)
        for q in np.linspace(.024,.97,36):
            u,v,z=point(q)
            hip("roof_edge",eased(u-.091,v-.091,u+.091,v+.091,z+.028,z+.121,.028))
        angle=math.atan2(sy*(ROOF_B-GABLE),sx*(ROOF_A-HALF_RIDGE))
        eps=(.034,.094,.151,.210,.267,.326,.409)
        for i,t in enumerate(eps):
            u,v,z=point(t)
            level=z+.188
            key="rider" if i==0 else "terminal" if i==6 else f"beast-{i}"
            ob_id=f"ridge-{name}-{key}"
            ornament=comp(g,ob_id,("檐角骑兽" if i==0 else "戗脊翘尾兽" if i==6 else f"戗脊小兽{i}")+" "+name,
                          "roof_ornament","photo_estimated",("ZS-03","ZS-04"))
            part=transformed(ornament,u,v,level-.029,angle)
            if i in {0,6}:
                height=.425 if i==0 else .716
                (rider_shape if i==0 else large_creature)(part,height)
                slots.append({"slot_id":ob_id,"position_local_xyz_m":[u,v,level-.029],
                              "position_world_xyz_m":g.out(u,v,level-.029),
                              "yaw_local_deg":math.degrees(angle),"yaw_world_deg":math.degrees(angle)+math.degrees(math.atan2(g.u[1],g.u[0])),
                              "reference_height_m":height,"source_ids":["ZS-03","ZS-04"],
                              "asset_local_axes":"+X faces the eave/outer end, +Z up. Supporting bottom is z=0.",
                              "support_rule":"Retain base plate and contact within 0.025 m of these raw vertices."})
            else:
                length=math.hypot(ROOF_A-HALF_RIDGE,ROOF_B-GABLE)
                slope=(point(t-.009)[2]-point(t+.009)[2])/(.018*length)
                small_creature(part,forms[i-1],(.289,.334,.345,.318,.301)[i-1],slope,fitted_forms[i-1])
        u,v,z=point(0.)
        bell=comp(g,f"eave-{name}-bell","檐尾吊铃与实际悬链","roof_ornament","photo_estimated" if name=="ne" else "inferred",
                  ("ZS-03","ZS-04"))
        # The hanging assembly starts inside the eave, on the curved wood return.
        v-=sy*.248
        u-=sx*.267
        top=z-.26
        bell("wood",rod([(u-sx*.68,v-sy*.57,top+.115),(u,v,top+.057)],.083,16),True)
        bell("metal",rod([(u,v,top+.065),(u,v,top-.201)],.015,12),True)
        for i in range(5):
            yy=top-.048*i
            pts=[(u+.019*math.cos(t),v,yy+.032*math.sin(t)) for t in np.linspace(0,math.tau,17)]
            bell("metal",rod(pts,.007,8),True)
        p=[(-.437,.109),(-.42,.102),(-.33,.076),(-.286,.073),(-.24,.066),
           (-.221,.040),(-.233,.032),(-.262,.054),(-.316,.058),(-.399,.085),(-.425,.090),(-.437,.092)]
        bell("bronze",revolve(u,v,[(top+a,r) for a,r in p],29),True)
        bell("bronze",oval(u,v,top-.459,.018,.025,.065,16,10),True)
    return slots


def roof(g):
    metrics=skin(g)
    tile_skin(g)
    gables(g)
    slots=capwork(g)
    return metrics,slots
