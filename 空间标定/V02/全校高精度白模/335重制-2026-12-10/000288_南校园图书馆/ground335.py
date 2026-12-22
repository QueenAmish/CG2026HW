"""A clipped TIN skirt, elevated approach slabs, paired flights and grade transitions."""
from fabric import *
import gzip
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
terrain=json.loads(gzip.decompress((P/'terrain_input.json.gz').read_bytes()))
vt=np.array(terrain['vertices']);uvz=np.column_stack((to_uv(vt),vt[:,2]));idx=np.array(terrain['faces'])
tri=uvz[idx];middle=tri[:,:,:2].mean(1);kd=cKDTree(middle);fallback=LinearNDInterpolator(uvz[:,:2],uvz[:,2])
def tin(u,v):
    ids=kd.query((u,v),k=32)[1]
    q=tri[ids];p=q[:,0,:];a=q[:,1,:]-p;b=q[:,2,:]-p
    D=a[:,0]*b[:,1]-a[:,1]*b[:,0];D[abs(D)<1e-10]=1e-10
    h=((u-p[:,0])*b[:,1]-(v-p[:,1])*b[:,0])/D;t=((v-p[:,1])*a[:,0]-(u-p[:,0])*a[:,1])/D
    ok=np.flatnonzero((h>=-1e-6)&(t>=-1e-6)&(h+t<=1.000001))
    if len(ok):
        k=ok[0];return float(p[k,2]+a[k,2]*h[k]+b[k,2]*t[k])
    y=float(fallback(u,v));return y if isfinite(y) else np.nan
def step_profile(u):
    if u< -12.49:return F-4.34
    if u< -7.75:return F-4.34+(u+12.49)*2.10/4.74
    if u< -6.31:return F-2.24
    if u< -1.25:return F-2.24+(u+6.31)*2.24/5.06
    return F
_edge=np.array([[v,tin(99,v)] for v in np.linspace(A-6.0,A+6.0,25)])
def approach(u,v=A):
    if u<=85.70:return F-.62
    return F-.62+min(1,(u-85.7)/13.30)*(float(np.interp(v,_edge[:,0],_edge[:,1]))-F+.62)
def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)
def shaped(u,v,z):
    if -23<u<.17 and abs(v-W)<17.2:
        # Planting shoulders spread as the stone cheek wall climbs. Soil is lower than every tread.
        da=abs(v-W)
        tap=smooth((u+23)/3.3)
        a=smooth((15.1-da)/8.47)
        h=step_profile(u)-(.10 if u< -12.49 else .15)
        if u< -12.49:h=min(z,h)
        if u>-.12 and da>6.7: a*=.986
        return z+tap*a*(h-z)
    if 79.38<u<99 and abs(v-A)<13.9:
        # The east apron bears on an independent podium. Only a shallow shoulder is graded.
        a=smooth((13.9-abs(v-A))/7.7)*smooth((u-79.38)/4.7)*smooth((99-u)/4.9)
        return z+a*min(.49,approach(u,v)-.22-z)
    return z
def signed_surface(vs,dz,sgn):
    pp=[(p[0],p[1],d*sgn) for p,d in zip(vs,dz)];out=[]
    for a,b in zip(pp[-1:]+pp[:-1],pp):
        if (a[2]<0)!=(b[2]<0):
            t=a[2]/(a[2]-b[2]);out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),0.))
        if b[2]>=0:out.append(b)
    val=0.
    for j in range(1,len(out)-1):
        a,b,c=out[0],out[j],out[j+1]
        area=abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))*.5
        val+=area*(a[2]+b[2]+c[2])/3
    return val
def ground(quick=False):
    site=Mesh('GROUND-BLEND','site','EARTH V01/校园显示地形',level='SITE')
    cut=fill=ar=0.;positive=negative=0
    # Intersect each actual terrain triangle with the exterior skirt. This preserves the source at the outer edge.
    outside=Polygon(OUT); boundary=outside.buffer(6.7,join_style=2).union(rect(-26.,W-18,1.,W+18)).union(rect(-16.,4.5,6.,70.5)).union(rect(77.8,A-14.1,99.0,A+14.1)).union(rect(3.0,67.0,40,110.4)).union(rect(-2,31.,9.5,48)).union(rect(75,26,83,33))
    boundary=boundary.difference(outside).union(Polygon(COURT))
    sub=[rect(-26.,W-18,.01,W+18),rect(79.38,A-14.1,99,A+14.1)]
    flat=boundary.difference(unary_union(sub))
    ctx=Polygon(OUT).buffer(12.1,join_style=2).difference(boundary.union(outside))
    # Original triangle planes are used to evaluate all newly introduced vertices, incl. cuts.
    for t in tri:
        spoly=Polygon(t[:,:2])
        if spoly.area<1e-7 or not spoly.intersects(boundary):continue
        coef=np.linalg.solve(np.column_stack([t[:,:2],np.ones(3)]),t[:,2])
        def emit(polygon,refine):
            nonlocal cut,fill,ar,positive,negative
            for pp in polys(polygon):
                for face in sp.constrained_delaunay_triangles(pp).geoms:
                    if face.area<1e-8:continue
                    coords=list(sp.orient_polygons(face).exterior.coords)[:3]
                    vs=[];ds=[]
                    for u,v in coords:
                        z=coef[0]*u+coef[1]*v+coef[2];h=shaped(u,v,z) if refine else z
                        vs.append((u,v,h));ds.append(h-z)
                    if refine: 
                        ar+=face.area
                        positive=max(positive,max(ds));negative=min(negative,min(ds))
                        fill+=signed_surface(vs,ds,1);cut+=signed_surface(vs,ds,-1)
                    site.add(vs,[(0,1,2)],SOIL)
        emit(spoly.intersection(flat),False)
        for b in sub:
            if not spoly.intersects(b):continue
            bit=spoly.intersection(b).intersection(boundary)
            if bit.is_empty:continue
            xl,yl,xh,yh=bit.bounds
            step=1. if quick else .65
            for x in np.arange(floor(xl/step)*step,xh,step):
                for y in np.arange(floor(yl/step)*step,yh,step):
                    q=bit.intersection(rect(x,y,x+step,y+step));emit(q,True)
    write_json(P/'grade.json',dict(triangulation='frozen TIN, original face interpolation; zero-split signed integration, cubic shoulder blend, exterior slabs excluded from earthwork',footprint_display_m2=BASE.area,footprint_frozen_m2=C['frozen_plan_area_m2'],cut_m3=cut,fill_m3=fill,max_rise_m=positive,max_cut_m=-negative,changed_zone_sampled_m2=ar,west=[[u,tin(u,W),shaped(u,W,tin(u,W)),step_profile(u)] for u in np.arange(-22,.1,.25)],east=[[u,tin(u,A),shaped(u,A,tin(u,A)),approach(u)] for u in np.arange(79.5,99.01,.25)]))
    # Follow terrain with foundations, including inside the south court.
    sk=Mesh('GRADE-PLINTH','wall','EARTH',level='SITE')
    curb=Mesh('GRADE-DRIP','trim','EARTH',level='SITE')
    for k,loop in enumerate([OUT,COURT]):
        for a,b in zip(loop,loop[1:]+loop[:1]):
            x,y=a;X,Y=b;dx=X-x;dy=Y-y;d=hypot(dx,dy);n=max(1,ceil(d/2.7))
            for j in range(n):
                s=(x+dx*j/n,y+dy*j/n);e=(x+dx*(j+1)/n,y+dy*(j+1)/n)
                def depth(p):return min(F-.43,shaped(*p,tin(*p))-.34)
                z=min(depth(s),depth(e))
                # The external plinth is behind the tread and loading aprons.
                sk.wall(s,e,z,F-.27-z,.33,BRICK)
            curb.wall(a,b,F-.47,.19,.416,STONE)
            curb.wall(a,b,F-.73,.086,.377,TRIM)
    anchor(sk)
    for i,(u,v) in enumerate([(-.53,1.0),(46.,8.91),(70.96,16.7),(75.76,38.),(63.47,116.),(33.,138.74),(10.17,119.),(38.49,90.),(20.,68.84),(55,25.39),(50.0,53.05)]):
        contact('terrain-%02d'%i,u,v,tin(u,v))
    approaches()
    courts()


def grade_paving(mesh, domain):
    for t in tri:
        triangle = Polygon(t[:, :2])
        if triangle.area < 1e-7 or not triangle.intersects(domain):
            continue
        gradient = np.linalg.solve(np.column_stack([t[:, :2], np.ones(3)]), t[:, 2])
        for patch in polys(triangle.intersection(domain)):
            for facet in sp.constrained_delaunay_triangles(patch).geoms:
                if facet.area > 1e-8:
                    mesh.sheet([(x,y,float(gradient @ [x,y,1.]) + .065)
                                for x,y in list(facet.exterior.coords)[:3]], .096, PAVE)


def courts():
    # Air21 shows an enlarged forecourt with a pair of branch walks and a wall-side bed.
    outer = Mesh('NW-TOWER-FORECOURT','site','AIR21 EARTH DESIGN',level='SITE')
    paving = Polygon([(16.8,89.4),(31.3,85.18),(36.75,87.11),(36.91,101.68),
                      (34.9,105.95),(21.5,105.95),(14.12,102.0),(11.95,98.58)])
    paths = paving.union(rect(4.8,94.45,16.9,96.24)).union(rect(29.25,82.2,32.33,90.4))
    grass = rect(32.87,92.05,36.33,101.57)
    grade_paving(outer, paths.difference(grass).difference(Polygon(OUT).buffer(.06)))
    perimeter = Mesh('NW-TOWER-GARDEN-CURB','trim','AIR21 EARTH DESIGN',level='SITE')
    for a,b in zip(grass.exterior.coords,list(grass.exterior.coords)[1:]):
        first=np.array(a); last=np.array(b)
        for t,t1 in zip(np.linspace(0,1,8)[:-1],np.linspace(0,1,8)[1:]):
            x,y=first+t*(last-first); X,Y=first+t1*(last-first)
            perimeter.beam((x,y,tin(x,y)+.105),(X,Y,tin(X,Y)+.105),.133,.18,STONE)

    # The visible brick pergola is an inferred layout inside the courtyard.
    # Its paving and each pier use local terrain, so no courtyard-wide fill is introduced.
    s,e=36.2,49.2; a,b=56.94,59.81
    walk=Mesh('COURT-PERGOLA-PAVING','site','COURT21 EARTH DESIGN',level='SITE')
    grade_paving(walk,rect(a-.31,s-.9,b+.31,e+1.01))
    pillars=Mesh('COURT-PERGOLA-PIERS','column','COURT21 EARTH DESIGN',level='SITE')
    crown=Mesh('COURT-PERGOLA-OPEN-FRAME','canopy','COURT21 DESIGN',level='SITE')
    z=max(tin(x,v) for x in (a,b) for v in (s,e))+3.20
    for x in (a,b):
        for v in np.linspace(s,e,5):
            foot=tin(x,v)+.065
            pillars.block(x,v,foot-.05,.435,.435,.46,STONE)
            pillars.block(x,v,foot+.397,.385,.386,z-foot-.397,BRICK)
            for h in np.arange(foot+.47,z-.08,.082):
                for side in (-1,1):
                    pillars.block(x+side*.194,v,h,.004,.382,.009,EDGE)
                    pillars.block(x,v+side*.194,h,.382,.004,.009,EDGE)
            pillars.block(x,v,z-.072,.47,.47,.104,TRIM)
        crown.box(x-.141,s-.33,z,x+.141,e+.29,z+.316,STONE)
    for v in np.linspace(s-.22,e+.20,17):
        crown.box(a-.19,v-.069,z+.295,b+.19,v+.069,z+.472,BRICK)
    for v in np.linspace(s,e,5):
        crown.box(a-.17,v-.152,z+.14,b+.17,v+.152,z+.322,STONE)
def approaches():
    gs=Mesh('W-STAIR','stair','W26a W26b WEST22 EARTH',level='SITE')
    gp=Mesh('W-LANDING','floor','W26a W26b EARTH',level='SITE')
    side=Mesh('W-COPING','trim','W26a W26b',level='SITE')
    joint=Mesh('W-CUTSTONE','trim','W26a W26b',level='SITE')
    paver=Mesh('W-APPROACH','site','W26a EARTH',level='SITE');z0=F-4.34
    paver.box(-20,W-3.89,z0-.24,-15.72,W+3.89,z0,PAVE)
    paver.box(-15.72,W-6.85,z0-.29,-12.49,W+6.85,z0,PAVE)
    # Longitudinal brick path blends into the actual cross path at its west end.
    xs=np.linspace(-25,-20,13);zs=np.linspace(tin(-25,W),z0,13)
    for x,X,z,Z0 in zip(xs,xs[1:],zs,zs[1:]):
        paver.sheet([(x,W-3.89,z),(X,W-3.89,Z0),(X,W+3.89,Z0),(x,W+3.89,z)],.19,PAVE)
    for v in np.arange(W-3.88,W+3.9,.405):joint.box(-19.998,v,z0,-12.5,v+.011,z0+.003,EDGE)
    for x in np.arange(-19.95,-12.50,.32):
        w=3.89 if x< -15.72 else 6.85
        joint.box(x,W-w,z0,x+.012,W+w,z0+.002,EDGE)
    for v in [W-3.97,W+3.97]:side.box(-20,v-.095,z0-.12,-15.72,v+.095,z0+.088,STONE)
    wroute=[(x,W,z) for x,z in zip(xs,zs)]+[(-15.8,W,z0),(-13.4,W,z0),(-12.61,W,z0)]
    for low,high,b0,n,half in [(-12.49,-7.75,z0,15,6.25),(-6.31,-1.25,F-2.24,16,5.64)]:
        run=(high-low)/n
        for j in range(n):
            a=low+j*run;b=a+run;h=b0+.14*(j+1)
            gs.box(a,W-half,h-.344,b,W+half,h-.035,STONE)
            gs.box(a-.012,W-half,h-.035,b,W+half,h,TRIM)
            for v in np.arange(W-half+.42+(j%2)*.60,W+half-.01,1.21):
                joint.box(a-.005,v,h-.13,a,v+.009,h-.036,EDGE)
                joint.box(a,v,h,b,v+.009,h+.001,EDGE)
            wroute.append(((a+b)*.5,W,h))
        for s in [-1,1]:
            y=W+s*(half+.168)
            side.sheet([(low,y-.169,b0+.174),(high,y-.169,b0+.14*n+.174),(high,y+.169,b0+.14*n+.174),(low,y+.169,b0+.174)],.341,STONE)
        if n==15:
            gp.box(-7.75,W-6.25,F-2.72,-6.31,W+6.25,F-2.24,STONE)
            for s in [-1,1]:
                side.box(-7.75,W+s*(6.25+.325),F-2.48,-6.31,W+s*6.25,F-2.066,STONE)
                side.box(-6.45,W+s*6.25,F-2.48,-6.31,W+s*5.64,F-2.066,STONE)
            wroute.append((-7.01,W,F-2.24))
    gp.box(-1.25,W-6.07,F-.4,0,W+6.07,F,STONE)
    for s in [-1,1]:gp.box(-1.25,W+s*6.07,F-1.12,0,W+s*5.80,F-.4,BRICK)
    wroute.extend([(-.52,W,F),(.60,W,F),(2.98,W,F),(3.85,W,F),(4.85,W,F),(8.0,W,F),(11.5,W,F)])
    bands['west']=wroute;anchor(gs)
    for n,(x,z) in enumerate([(-14.10,z0),(-7.01,F-2.24),(-.55,F),(3.85,F)]):contact('west-%d'%n,x,W,z)
    east=Mesh('E-STAIR','stair','E21 EARTH',level='SITE')
    slope=Mesh('E-RAMP','ramp','E21 EARTH',level='SITE')
    deck=Mesh('E-APRON','floor','E21 EARTH',level='SITE')
    street=Mesh('E-APPROACH','site','E21 EARTH',level='SITE')
    band=Mesh('E-PAVING-JOINTS','trim','E21',level='SITE')
    rail=Mesh('E-LOW-WINGS','wall','E21 EARTH',level='SITE')
    y0=A-3.615;y1=A-2.36;y2=A+3.52
    deck.box(79.4,y0,F-.39,80.93,y2,F,STONE)
    deck.box(79.4,y0,F-2.94,80.93,y2,F-.39,BRICK)
    bot=F-.62
    R0,R1=80.93,85.7
    slope.sheet([(R0,y0,F),(R1,y0,bot),(R1,y1,bot),(R0,y1,F)],.195,STONE)
    for i in range(4):
        x=80.93+(3-i)*.395;h=bot+.155*(i+1)
        east.box(x,y1,F-2.83,x+.395,y2,h-.045,STONE)
        east.box(x,y1,h-.045,x+.411,y2,h,TRIM)
    # The sloped outer strip and the steps join only on the common horizontal landing.
    street.box(82.51,y1,bot-.245,85.7,y2+.015,bot,PAVE)
    for l,r1 in [(A-11.0,y0),(y2,A+12.45)]:
        street.box(79.40,l,bot-.245,85.7,r1,bot,PAVE)
        rail.box(79.40,l,F-2.97,79.745,r1,bot,BRICK)
        rail.box(79.4,l,bot,79.72,r1,F+.08,STONE)
    endz=tin(99.,A)
    for u0,u1 in zip(np.linspace(85.7,99,12)[:-1],np.linspace(85.7,99,12)[1:]):
        for a,b in zip(np.linspace(A-5.84,A+5.84,17)[:-1],np.linspace(A-5.84,A+5.84,17)[1:]):
            v0=[(x,v,approach(x,v)) for x,v in [(u0,a),(u1,a),(u1,b),(u0,b)]]
            for j in [1,2]:
                tr=[v0[0],v0[j],v0[j+1]]
                street.sheet(tr,.24,PAVE)
                low=[(x,v,min(h-.32,shaped(x,v,tin(x,v))-.12)) for x,v,h in tr]
                rail.prism(low,[(x,v,h-.24) for x,v,h in tr],BRICK)
    for y in np.arange(A-5.6,A+5.8,.42):
        band.beam((85.715,y,bot+.001),(98.94,y,approach(98.94,y)+.001),.008,.003,EDGE)
    for x in np.arange(85.8,98.94,.45):
        for va,vb in zip(np.linspace(A-5.78,A+5.78,9)[:-1],np.linspace(A-5.78,A+5.78,9)[1:]):
            band.beam((x,va,approach(x,va)+.002),(x,vb,approach(x,vb)+.002),.011,.004,EDGE)
    eroute=[(u,A,approach(u)) for u in [98.91,96.,93.,90.,87.,85.78]]+[(84.,A,bot),(82.68,A,bot)]+[(80.93+(3.5-j)*.395,A,bot+.155*(j+1)) for j in range(4)]+[(80.58,A,F),(79.3,A,F),(76.,A,F),(74.,A,F),(72.3,A,F),(70.,A,F)]
    yr=(y0+y1)/2
    rroute=[(u,yr,approach(u,yr)) for u in [98.91,95.,91.,87.,85.77]]+[(u,yr,F-.62*(u-R0)/(R1-R0)) for u in np.linspace(R1-.08,R0+.08,13)]+[(80.47,yr,F),(79.93,yr,F),(79.93,A,F),(76.,A,F),(74.,A,F),(72.30,A,F),(70.,A,F)]
    bands['east']=eroute;bands['ramp']=rroute
    for n,(x,y,z) in enumerate([(80.55,A,F),(74,A,F),(83.315,yr,F-.31),(84,A,bot),(98.70,A,approach(98.70))]):contact('east-%d'%n,x,y,z)
    anchor(east)
    # Closed base below paving, perimeter returns, and non-slip stone margins.
    for u,v,U,V in [(79.4,A-11,85.7,y0),(79.4,y2,85.7,A+12.45),(82.51,y1,85.7,y2)]:
        rail.box(u,v,21.07,U,V,bot-.245,BRICK)
    for v in [y0,y1]:
        rail.sheet([(R0,v-.038,F+.021),(R1,v-.038,bot+.021),(R1,v+.038,bot+.021),(R0,v+.038,F+.021)],.245,TRIM)
    slope.prism([(R0,y0,21.02),(R1,y0,21.02),(R1,y1,21.02),(R0,y1,21.02)],[(R0,y0,F-.195),(R1,y0,bot-.195),(R1,y1,bot-.195),(R0,y1,F-.195)],BRICK)
    s0=Mesh('W-COLONNADE-BASE','wall','EARTH',level='SITE')
    s0.box(0,33.33,20.5,8.23,47.56,F-.27,BRICK)
    s0.box(-.17,33.33,F-.68,.1,47.56,F-.27,STONE)
    s0.box(-1.25,W-5.79,F-3.33,0,W+5.79,F-.4,BRICK)
    for x0,x1,hw in [(-12.49,-7.75,6.23),(-6.31,-1.25,5.62)]:
        s0.sheet([(x0,W-hw,step_profile(x0)-.20),(x1,W-hw,step_profile(x1)-.20),(x1,W+hw,step_profile(x1)-.20),(x0,W+hw,step_profile(x0)-.20)],.346,STONE)
    # A cross path is visible between the lawn axis and the first riser.
    for v in [W-6.86,W+6.86]:
        joint.box(-15.72,v-.035,z0-.035,-12.49,v+.035,z0+.015,TRIM)
    for j in range(5):
        x=-12.45+j*.319
        for sign in [-1,1]:
            v=W+sign*(6.67+.24*j)
            side.block(x,v,step_profile(x)-.16,.23,.27,.193,STONE)
    

