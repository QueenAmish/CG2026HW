"""Source TIN and the separate near-building grade with the western signed stone."""
import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from data_258 import FROZEN, GROUND, HEIGHTS, INPUT, MAIN_Y, PLAN, ROOT, WEST, WEST_STEPS
from mesh_258 import Face, MeshBuffer
from profiles_258 import facebox


def bv(vertices,faces,triangles=False):
    return BVHTree.FromPolygons([Vector(v) for v in vertices],faces,all_triangles=triangles)


def ease(t):
    t=max(0.,min(1.,t))
    return 3*t*t-2*t*t*t


def terrain(builder):
    with gzip.open(ROOT/INPUT["context_terrain"],"rt",encoding="utf8") as handle:
        inp=json.load(handle)
    native=bv(inp["vertices"],inp["faces"],True)

    def native_z(x,y):
        pt=builder.xyz((x,y,62.))
        hit=native.ray_cast(Vector(pt),Vector((0,0,-1)),61.)[0]
        if hit is not None:
            return hit.z,True
        c=min(inp["vertices"],key=lambda v:(pt[0]-v[0])**2+(pt[1]-v[1])**2)
        return c[2],False

    def grade(x,y,old):
        d=math.hypot(max(-x,0.,x-32.47),max(-y,0.,y-51.92))
        w=1.-ease(d/5.850)
        datum=max(15.055,min(15.51,old))
        z=old+(datum-old)*w
        if x<0:
            # The west route falls gradually from Yixian Road to the lower radial forecourt.
            weight=(1.-ease((abs(y-MAIN_Y)-6.1)/5.6))*(1.-ease((x+23)/-7.8))
            target=15.133+1.06*ease(((-x)-6.7)/22.7)
            z+=(target-z)*weight
        return z

    region=(-32.90,39.40,-7.80,59.15)
    nx,ny=136,128
    sx=(region[1]-region[0])/nx
    sy=(region[3]-region[2])/ny
    points=[]
    adjustments=[]
    missing=0
    for j in range(ny+1):
        y=region[2]+j*sy
        for i in range(nx+1):
            x=region[0]+i*sx
            settled,ok=native_z(x,y)
            missing+=not ok
            factor=ease(min(i,j,nx-i,ny-j)/3.)
            delta=(grade(x,y,settled)-settled)*factor
            adjustments.append(delta)
            points.append((x,y,settled+delta))
    triangles=[]
    for j in range(ny):
        for i in range(nx):
            k=i+(nx+1)*j
            triangles.extend(((k,k+1,k+nx+2),(k,k+nx+2,k+nx+1)))
    mesh=MeshBuffer()
    mesh.add(points,triangles,"site",True)
    builder.emit("258-display-ground","Land patch with unchanged perimeter toward nearby buildings",
                 mesh,"site",(GROUND,WEST_STEPS),"inferred","", "support",group="258 | 场地")
    surface=bv([builder.xyz(p) for p in points],triangles,True)

    def hit(x,y):
        ret=surface.ray_cast(Vector(builder.xyz((x,y,47.))),Vector((0,0,-1)),45.)[0]
        if ret is None:
            raise RuntimeError((x,y,"site surface sample"))
        return ret.z

    base=MeshBuffer()
    z=HEIGHTS[0]
    toe=[]
    for i,(a,b) in enumerate(zip(PLAN,PLAN[1:]+PLAN[:1])):
        f=Face(a,b)
        n=math.ceil(f.length/.56)
        for j in range(n):
            a,b=f.length*j/n,f.length*(j+1)/n
            ring=[f.p(s,0,d) for s,d in ((a,-.067),(b,-.067),(b,.396),(a,.396))]
            verts=[(u,v,hit(u,v)-.086) for u,v,z0 in ring]
            verts.extend((u,v,z+.002) for u,v,z0 in ring)
            base.add(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"stone_dark")
            if j%9==0:
                x,y,_=f.p((a+b)/2,0.,-.063)
                toe.append({"id":f"foundation-{i+1}-{j+1}","xyz":builder.xyz((x,y,hit(x,y)))})
    builder.emit("258-wall-footings","Sloped wall footings support stone strips",base,"foundation",
                 (FROZEN,GROUND,WEST),"inferred","L1","obstacle",group="258 | 场地")

    paved=MeshBuffer()
    left=-29.4
    right=-4.42
    y0,y1=MAIN_Y-5.40,MAIN_Y+5.40
    # Actual row outlines show the shallow approach ribbon then the wider forecourt.
    cx=55
    rr=25
    fpts=[]
    for j in range(rr+1):
        for i in range(cx+1):
            x=left+(right-left)*i/cx
            width=2.23+(5.40-2.23)*ease((x+23.6)/9.3)
            y=MAIN_Y-width+2*width*j/rr
            h=hit(x,y)+.026
            fpts.append((x,y,h))
    tr=[]
    for j in range(rr):
        for i in range(cx):
            k=i+(cx+1)*j
            tr.extend(((k,k+1,k+cx+2),(k,k+cx+2,k+cx+1)))
    paved.add(fpts,tr,"walk")
    for a in (-4.2,-2.1,0.,2.1,4.2):
        pair=[]
        for i in range(30):
            x=-19.7+i*15.16/29
            width=2.23+(5.40-2.23)*ease((x+23.6)/9.3)
            center=MAIN_Y+a*width/5.4
            pair.extend((x,y,hit(x,y)+.0293) for y in (center-.069,center+.069))
        paved.add(pair,[(i,i+2,i+3,i+1) for i in range(0,len(pair)-2,2)],"panelling")
    for x in (-12.48,-10.11,-7.74,-5.38):
        tile=[]
        for y in (MAIN_Y-4.0,MAIN_Y-2.0,MAIN_Y,MAIN_Y+2.0,MAIN_Y+4.0):
            tile.extend((u,y,hit(u,y)+.0315) for u in (x-.052,x+.052))
        paved.add(tile,[(i,i+1,i+3,i+2) for i in range(0,len(tile)-2,2)],"stone_light")
    for y in (MAIN_Y-4.61,MAIN_Y+4.61):
        uplift=MeshBuffer()
        for i in range(23):
            x=-4.17-i*.316
            z0=hit(x,y)
            uplift.box(x-.155,x+.155,y-.155,y+.155,z0-.072,z0+.27,"stone")
            uplift.box(x-.155,x+.155,y-.155,y+.155,z0+.273,z0+.333,"lining")
        builder.emit("porch-planter-border-"+("south" if y<MAIN_Y else "north"),
                     "Low squared wall edging near the portal",uplift,"site_detail",
                     (WEST,WEST_STEPS),"photo_estimated","L1","obstacle",group="258 | 场地")
    builder.emit("258-west-forecourt","West patterned and lightly graded approach court",
                 paved,"site",(WEST,WEST_STEPS,GROUND),"photo_estimated","L1","support",group="258 | 场地")
    paved_tree=bv([builder.xyz(v) for v in fpts],tr,True)

    def walkway_z(x,y):
        p=builder.xyz((x,y,46.))
        h=paved_tree.ray_cast(Vector(p),Vector((0,0,-1)),44.)[0]
        return hit(x,y) if h is None else h.z

    steps=MeshBuffer()
    floor=z
    lower=walkway_z(-4.43,MAIN_Y)
    depth=(floor-lower)/3
    width=5.84
    divisions=(-4.421,-4.052,-3.691,-3.209,-2.683)
    treads=[]
    for i,(a,b) in enumerate(zip(divisions,divisions[1:])):
        top=lower+(i+1)*depth if i<3 else floor
        steps.box(a,b,MAIN_Y-width/2.,MAIN_Y+width/2.,lower-.17,top,"stone")
        steps.box(a-.026,a+.054,MAIN_Y-width/2.+.02,MAIN_Y+width/2.-.02,top-.045,top,"lining")
        treads.append(((a+b)/2,MAIN_Y,top))
    steps.box(-2.684,.188,MAIN_Y-width/2.,MAIN_Y+width/2.,floor-.224,floor,"walk")
    builder.emit("258-west-treads","Three west treads and continuous entrance landing",
                 steps,"stair",(WEST,WEST_STEPS,GROUND),"photo_estimated","L1","support",group="258 | 场地")
    stones=MeshBuffer()
    stone_x,stone_y=-9.68,MAIN_Y
    stone_z=hit(stone_x,stone_y)-.037
    vertices=[]
    n=46
    rings=((0.,.90),(.091,.99),(.36,1.),(.548,.935),(.741,.831))
    for k,(h,scale) in enumerate(rings):
        for i in range(n):
            a=math.tau*i/n
            bumps=1.+.064*math.sin(3.0*a+.4)+.041*math.cos(7.0*a+k*.8)
            x=stone_x+.738*math.cos(a)*scale*bumps
            y=stone_y+1.111*math.sin(a)*scale*bumps
            vertices.append((x,y,stone_z+h+.026*math.sin(a*6.)*(k>0)))
    pp=[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k)
        for j in range(len(rings)-1) for k in range(n)]
    pp+=[tuple(range(n-1,-1,-1)),tuple(range((len(rings)-1)*n,len(rings)*n))]
    stones.add(vertices,pp,"stone_dark")
    polished=MeshBuffer()
    coordinates=[(stone_x-.55,stone_y-.74,stone_z+.72),(stone_x-.55,stone_y+.74,stone_z+.72),
         (stone_x+.45,stone_y+.69,stone_z+.753),(stone_x+.45,stone_y-.69,stone_z+.753)]
    polished.add(coordinates,[(3,2,1,0)],"stone_light")
    for i in range(10):
        for j in range(7):
            a=stone_x-.45+i*.077
            c=stone_y-.58+j*.168
            h=stone_z+.726+(.033*(a-stone_x+.55))
            polished.box(a,a+.031,c,c+.084,h,h+.007,"stone")
    builder.emit("258-west-inscribed-stone","Boulder before the west portico",stones,
                 "furniture",(WEST_STEPS,WEST),"photo_estimated","L1","obstacle",group="258 | 场地")
    builder.emit("258-west-stone-face","Planar finished tablet on the boulder",polished,
                 "furniture",(WEST_STEPS,),"photo_estimated","L1",None,group="258 | 场地")
    waypoints=[(-29.37,MAIN_Y),(-23.5,MAIN_Y+.62),(-18.0,MAIN_Y+1.98),
               (-13.10,MAIN_Y+2.54),(-8.00,MAIN_Y+2.60),(-6.5,MAIN_Y+1.52),
               (-5.48,MAIN_Y+.64),(-4.73,MAIN_Y),(-4.424,MAIN_Y)]
    path=[(x,y,walkway_z(x,y)) for x,y in waypoints]+treads+[
        (-2.32,MAIN_Y,floor),(-.18,MAIN_Y,floor),(.36,MAIN_Y,floor),
        (4.30,MAIN_Y,floor),(8.07,MAIN_Y,floor)]
    builder.path("west-road-to-atrium","L1",path,.26)
    contacts=[{"id":key,"xyz":builder.xyz((a,b,hit(a,b)))} for key,a,b in (
        ("west-low",-.18,13.),("west-high",-.18,43.5),("north",17.01,52.12),
        ("east-low",32.56,14.20),("east-high",32.60,43.9),("south",17.2,-.18)
    )]
    contacts.append({"id":"west-upper-tread","xyz":builder.xyz((-2.95,MAIN_Y,floor))})
    contacts.append({"id":"road-start","xyz":builder.xyz(path[0])})
    cut=fill=0.
    for tri in triangles:
        delta=sum(adjustments[i] for i in tri)*sx*sy/6.
        if delta>0:
            fill+=delta
        else:
            cut-=delta
    report={"base_source":GROUND,"grid_intervals":[nx,ny],"missing_frozen_ray_stations":missing,
            "changed_elevation_range_m":[min(adjustments),max(adjustments)],
            "cut_approx_m3":round(cut,3),"fill_approx_m3":round(fill,3),
            "entry_rise_m":depth,"footing_stations":toe,
            "sections":[{"id":k,"rows":[{"local_xy_m":[x,y],"frozen_z_m":native_z(x,y)[0],"display_z_m":hit(x,y)}
                                        for x,y in samples]} for k,samples in [
                ("west-road-sill",[(x,MAIN_Y) for x in (-29.,-24.,-20.,-15.,-10.,-5.,-3.,0.,3.,8.)]),
                ("south-north-east-side",[(29.0,y) for y in (-2.,0.,6.,12.,21.,31.,41.,52.,57.)])]]}
    return contacts,report
