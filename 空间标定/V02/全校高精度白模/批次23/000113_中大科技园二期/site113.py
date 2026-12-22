"""Local site surface and physically joined approaches."""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry113 import (FrozenTerrain, Geometry, GROUND, LENGTH, LEVELS, TERRAIN, polygon_triangles,
                         rectangle, rounded, uv, within, xyz)
from envelope113 import rail
from fixtures113 import planter


PAD_U=(-7.0,LENGTH+4.0)
PAD_V=(-17.1,30.15)
GARAGE=rectangle(4.34,8.72,-16.30,.10)
WEST_THRESHOLD_H=LEVELS["L01"]
MAIN_U=77.83
NORTH_U=LENGTH-6.995


def patch(model,terrain):
    """Blend a constrained terrain patch to untouched boundary elevations."""
    u0,u1=PAD_U
    v0,v1=PAD_V
    border=rectangle(u0,u1,v0,v1)
    # Match every frozen triangle edge crossing the proposed patch perimeter.
    UV=[(*uv(x,y),z) for x,y,z in TERRAIN["vertices"]]
    poles={(0,u0):{v0,v1},(0,u1):{v0,v1},(1,v0):{u0,u1},(1,v1):{u0,u1}}
    for face in TERRAIN["faces"]:
        for i,j in zip(face,face[1:]+face[:1]):
            p,q=UV[i],UV[j]
            for axis,limit in poles:
                denom=q[axis]-p[axis]
                if abs(denom)<1e-8:
                    continue
                t=(limit-p[axis])/denom
                if 0<t<1:
                    cross=p[1-axis]+t*(q[1-axis]-p[1-axis])
                    if (v0<cross<v1 if axis==0 else u0<cross<u1):
                        poles[(axis,limit)].add(round(cross,8))
    loop=([(u,v0) for u in sorted(poles[(1,v0)])]+
          [(u1,v) for v in sorted(poles[(0,u1)])[1:]]+
          [(u,v1) for u in sorted(poles[(1,v1)],reverse=True)[1:]]+
          [(u0,v) for v in sorted(poles[(0,u0)],reverse=True)[1:-1]])
    points=[]
    disp=[]
    extension=0
    def smooth(a):
        a=max(0.,min(1.,a))
        return a*a*(3-2*a)
    def grade(u,v):
        original=terrain.height(u,v)
        blend=smooth(min(u-u0,u1-u,v-v0,v1-v)/3.1)
        desired=13.785-.00061*u+.0025*v
        if v<.52 and 11.9<u<36:
            mix=smooth(min(u-11.9,36.-u, .64-v+1.2)/2.4)
            desired=desired*(1-mix)+mix*13.741
        if v>20.00 and 69<u<79.2:
            mix=smooth(min(u-69,79.2-u,v-19.99)/2.9)
            desired=desired*(1-mix)+mix*13.775
        return original+blend*(desired-original)
    for i in range(math.ceil(u0)+1,math.floor(u1)):
        for j in range(math.ceil(v0)+1,math.floor(v1)):
            if not within((i,j),list(GROUND)) and not within((i,j),GARAGE):
                points.append((i,j))
                src=terrain.direct(i,j)
                if src is None:
                    extension+=1
                else:
                    disp.append(grade(i,j)-src)
    verts,faces=polygon_triangles([loop],[list(GROUND),GARAGE],points)
    mats=[]
    for tri in faces:
        u=sum(verts[i][0] for i in tri)/3.
        v=sum(verts[i][1] for i in tri)/3.
        mats.append("plaza" if -14.55<v<.84 and 9.2<u<70. else "road" if v<-14.55 or v>26.53 else "earth")
    vz=[(u,v,grade(u,v)) for u,v in verts]
    g=Geometry()
    g.vertices=vz;g.faces=faces;g.slots=mats
    model.mesh("SITE-FROZEN-EDGE-BLEND",g,"site","inferred",["terrain","earth","works"],model.site,walk="support",
               feature="site_grade")
    bvh=BVHTree.FromPolygons([Vector(p) for p in vz],faces,all_triangles=True)
    def height(u,v):
        p=bvh.ray_cast(Vector((u,v,20.)),Vector((0,0,-1)),9.)[0]
        if p is None:
            raise ValueError((u,v,"no site support"))
        return p.z
    model.checks["site_grade"].append({"reference":"V01 frozen terrain at identical XY",
        "sample_pitch_m":1.,"sample_count":len(disp),"cut_sample_integral_m3":round(sum(max(-z,0) for z in disp),3),
        "fill_sample_integral_m3":round(sum(max(z,0) for z in disp),3),
        "maximum_cut_m":round(min(disp),4),"maximum_fill_m":round(max(disp),4),
        "perimeter_frozen_at_all_covered_intersections":True,"southwest_extrapolated_samples":extension})
    return height,grade,loop


def quad_slope(g,corners,h=.16,mat="stone"):
    g.add([(u,v,z-d) for d in (h,0.) for u,v,z in corners],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def ramp_y(g,a,b,y0,y1,z0,z1,mat="tile"):
    quad_slope(g,[(a,y0,z0),(b,y0,z0),(b,y1,z1),(a,y1,z1)],.26,mat)


def steps(g,u0,u1,y0,cut,z0,lf,depth=.39):
    vals=[]
    for i in range(3):
        t=z0+(lf-z0)*(i+1)/3
        ya=y0+i*depth
        yb=ya+depth if i<2 else cut
        g.box(u0,u1,ya,yb,min(z0-.16,t-.15),t,"stone")
        g.box(u0,u1,ya,ya+.038,t-.037,t,"soffit")
        vals.append(((u0+u1)/2.,(ya+yb)/2,t))
    return vals


def ref_context(model,loop):
    """Frozen context is a reference outside the linkable patch."""
    UV=[(*uv(x,y),z) for x,y,z in TERRAIN["vertices"]]
    cutters=((0,PAD_U[0],1),(0,PAD_U[1],-1),(1,PAD_V[0],1),(1,PAD_V[1],-1))
    def clip(poly,axis,limit,sgn):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            sa=(a[axis]-limit)*sgn
            sb=(b[axis]-limit)*sgn
            if sa>=-1e-8:
                out.append(a)
            if (sa>0 and sb<0) or (sa<0 and sb>0):
                t=sa/(sa-sb)
                out.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
        return out
    g=Geometry()
    for face in TERRAIN["faces"]:
        remainder=[UV[i] for i in face]
        for axis,val,sgn in cutters:
            piece=clip(remainder,axis,val,-sgn)
            if len(piece)>2:
                g.add(piece,[tuple(range(len(piece)))],"earth")
            remainder=clip(remainder,axis,val,sgn)
    obj=model.mesh("REFERENCE-FROZEN-OUTSIDE-PAD",g,"reference","documented",["terrain"],model.reference,feature="frozen_context")
    obj.hide_set(True)
    obj.hide_render=True


def build_site(model):
    terrain=FrozenTerrain()
    height,grade,loop=patch(model,terrain)
    ref_context(model,loop)
    z=LEVELS["L01"]
    meet=Geometry()
    main_y=-5.12
    main_z=height(MAIN_U,main_y)
    ramp_y(meet,76.42,79.20,main_y,-.19,main_z,z)
    meet.box(76.42,79.20,-.19,1.27,z-.245,z,"tile")
    step_pts=steps(meet,70.15,75.89,-1.53,1.23,13.743,z,.396)
    t0=height(18.18,-1.40)
    transfer=steps(meet,14.24,34.59,-1.28,.81,t0,z,.411)
    west=steps(meet,.14,3.56,-1.16,.15,height(1.375,-1.29),z,.29)
    ny=24.66
    nz=height(NORTH_U,ny)
    ramp_y(meet,NORTH_U-1.15,NORTH_U+1.18,20.48,ny,z,nz)
    meet.box(NORTH_U-1.15,NORTH_U+1.18,19.85,20.48,z-.24,z,"tile")
    model.mesh("SITE-ENTRANCES-RAMPS-AND-STAIRS",meet,"site","photo_estimated",
               ["works","showfront","fire","earth"],model.site,walk="support",feature="building_approaches")
    greens=Geometry()
    for x in [14.9,16.42,20.62,23.16,26.17,28.89,31.80,34.52]:
        planter(greens,x,-3.13,height(x,-3.13),1.04,.53,.56)
    rails=Geometry()
    for u in (76.48,79.15):
        rails.beam((u,main_y,main_z+.97),(u,-.19,z+.97),.045,.051)
        for i in range(5):
            t=i/4
            yy=main_y+(-.19-main_y)*t
            h=main_z+(z-main_z)*t
            rails.box(u-.023,u+.023,yy-.023,yy+.023,h,h+.97,"metal")
    for u in (NORTH_U-1.08,NORTH_U+1.12):
        rails.beam((u,20.47,z+.985),(u,ny,nz+.985),.049,.057)
        for k in range(6):
            t=k/5
            yy=20.47+(ny-20.47)*t
            h=z+(nz-z)*t
            rails.box(u-.023,u+.023,yy-.025,yy+.025,h,h+.985,"metal")
    for key,g,role in [("EXHIBIT-PLANTERS",greens,"fixture"),("LANDING-HANDRAILS",rails,"railing")]:
        model.mesh(f"SITE-{key}",g,role,"photo_estimated",["showfront","works","fire"],model.site,
                   walk="obstacle",feature="site_detail")
    plaza=Geometry()
    for x in (16.3,19.95,24.1,28.22,32.4,36.3,40.3):
        for y in (-13.28,-8.31,-4.2):
            p=height(x,y)
            plaza.box(x-.016,x+.016,y-.80,y+.8,p+.002,p+.015,"joint")
    for x in (10.15,37.7,56.0,68.0):
        y=-14.20
        p=height(x,y)
        plaza.box(x-.46,x+.46,y-.121,y+.12,p-.04,p+.105,"soffit")
    model.mesh("SITE-PLAZA-JOINTS-AND-CURB",plaza,"site","inferred",["showfront","earth"],model.site,feature="plaza_relief")

    garage=Geometry()
    ramp_y(garage,4.34,8.72,-16.3,.15,height(6.18,-16.41),LEVELS["B1"],"road")
    for x in (4.34,8.72):
        low=13.81
        g=Geometry()
        g.add([(x+dx,y,zz) for dx in (-.16,.16) for y,zz in
              ((-16.3,low-.32),(.15,LEVELS["B1"]-.25),(.15,low+.22),(-16.3,low+.22))],
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"concrete")
        garage.add(g.vertices,g.faces,"concrete")
    x0,x1,y0,y1=18.5,39.1,17.24,21.28
    b1,b2=LEVELS["B1"],LEVELS["B2"]
    quad_slope(garage,[(x0,y0,b2),(x1,y0,b1),(x1,y1,b1),(x0,y1,b2)],.28,"road")
    model.mesh("SITE-INFERRED-GARAGE-RAMPS",garage,"stair","inferred",["building","earth"],model.site,
               walk="support",feature="parking_ramps")

    for key,u,v,h in [
        ("west_wall",-.15,6.0,height(-.15,6.0)),("northwest_wall",2.87,26.74,height(2.87,26.74)),
        ("north_school_lane",40.,24.38,height(40.,24.38)),("east_wall",82.72,13.05,height(82.72,13.05)),
        ("south_wall",45.0,.57,height(45.,.57)),("main_sill",MAIN_U,.64,z),
        ("transfer_first_step",18.18,transfer[0][1],transfer[0][2]),("north_access",NORTH_U,20.24,z)]:
        model.contact(key,(u,v,h))
    spine=(MAIN_U,11.24,z)
    main_pts=[(MAIN_U,-9.4,height(MAIN_U,-9.4)),(MAIN_U,main_y,main_z)]
    for t in (.25,.50,.75,1.):
        main_pts.append((MAIN_U,main_y+(-.19-main_y)*t,main_z+(z-main_z)*t))
    main_pts.extend([(MAIN_U,.72,z),(MAIN_U,1.26,z),(MAIN_U,6.03,z),spine,(65.43,11.24,z)])
    model.route("L01-CAMPUS-TO-MAIN-LOBBY", "L01", main_pts,.23)
    transfer_pts=[(18.18,-5.4,height(18.18,-5.4)),(18.18,-1.40,t0)]
    transfer_pts.extend([(18.18,y,h) for _,y,h in transfer])
    transfer_pts.extend([(18.18,1.26,z),(18.18,8.70,z)])
    model.route("L01-SOUTH-COURT-TO-TRANSFER", "L01",transfer_pts,.23)
    western=[(1.375,-2.4,height(1.375,-2.4))]
    western.extend((1.375,y,h) for _,y,h in west)
    western.append((1.375,.80,z))
    model.route("L01-SIDE-ENTRY","L01",western,.19)
    northp=[(NORTH_U,26.05,height(NORTH_U,26.05)),(NORTH_U,ny,nz)]
    northp.extend((NORTH_U,ny+(20.48-ny)*t,nz+(z-nz)*t) for t in (.33,.67,1.))
    northp.extend([(NORTH_U,20.14,z),(NORTH_U,19.74,z)])
    model.route("L01-NORTH-SERVICE-ENTRY","L01",northp,.19)
    for y in (-15.0,-3.5,-.7,1.22,8.,19.55,21.82,28.4):
        u=MAIN_U
        model.checks["site_section"].append({"axis_u_m":u,"v_m":y,"frozen_z":round(terrain.height(u,y),4),
            "frozen_sample_present":terrain.direct(u,y) is not None,"candidate_z":round(grade(u,y),4),"building_or_platform":within((u,y),list(GROUND))})
