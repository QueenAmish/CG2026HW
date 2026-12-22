"""Graded display terrain, continuous paved approaches and actual plinth contact."""
import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from data_551 import (ROOT, CAMPUS, PLAN, FLOORS, MAIN_ENTRY, NORTH_ENTRY,
                      local, world, FREEZE, GROUND, SITE, SCOPE, SURVEY, PHOTO)
from geometry_551 import MeshBuffer
from facade_551 import Face


def ground_tree(xyz,faces):
    return BVHTree.FromPolygons([Vector(p) for p in xyz],faces,all_triangles=True)


def ray_z(tree,x,y):
    hit=tree.ray_cast(Vector(world(x,y,66.)),Vector((0,0,-1)),65.)[0]
    return None if hit is None else float(hit.z)


def route_on_road(x,osm):
    p=next(r for r in CAMPUS["nearby_roads"] if r["osm_id"]==osm)
    stations=[local(*ref) for ref in p["geometry_local"]["coordinates"]]
    for a,b in zip(stations,stations[1:]):
        if min(a[0],b[0])<x<max(a[0],b[0]):
            return a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
    raise ValueError("campus path did not cross known approach X")


def footprint_distance(x,y):
    d=100.
    inside=False
    for a,b in zip(PLAN,PLAN[1:]+PLAN[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        t=min(1,max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
        d=min(d,math.hypot(x-a[0]-t*dx,y-a[1]-t*dy))
        if (a[1]>y)!=(b[1]>y) and x<a[0]+(y-a[1])*dx/dy:
            inside=not inside
    return 0. if inside else d


def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3.-2.*t)


def entrance_ribbons(x_s,y_s,x_n,y_n):
    return (("south",x_s,y_s,PLAN[2][1],15.93),
            ("north",x_n,y_n,PLAN[8][1],15.99))


def add_site(builder):
    with gzip.open(ROOT/CAMPUS["context_terrain"],"rt",encoding="utf8") as stream:
        ref=json.load(stream)
    native=ground_tree(ref["vertices"],ref["faces"])

    def native_z(x,y):
        z=ray_z(native,x,y)
        if z is not None:
            return z,True
        p=world(x,y,0.)
        sample=min(ref["vertices"],key=lambda q:(q[0]-p[0])**2+(q[1]-p[1])**2)
        return sample[2],False

    south_road=route_on_road(MAIN_ENTRY,"way/301016541")
    # North garden lane is shown in the construction diagram before the traced OSM road turns east.
    north_road=39.20
    entries=entrance_ribbons(MAIN_ENTRY,south_road,NORTH_ENTRY,north_road)

    def surface(x,y,z):
        d=footprint_distance(x,y)
        weight=(1.-smooth(d/4.55))
        target=max(15.34,min(16.20,z))
        display=z+(target-z)*weight
        for tag,ex,road,edge,top in entries:
            sign=-1 if tag=="south" else 1
            t=(y-edge)*sign
            length=(road-edge)*sign
            if 0<=t<length:
                station=1-smooth((t-1.82)/max(1.,length-1.82))
                strength=station*(1-smooth((abs(x-ex)-1.78)/2.0))
                display+=(top-display)*strength
        return display

    ground=MeshBuffer()
    nx,ny=141,114
    extent=(-7.,72.4,min(-13.4,south_road-4.00),max(42.,north_road+2.2))
    bounds=extent
    dx=(extent[1]-extent[0])/nx
    dy=(extent[3]-extent[2])/ny
    samples=[]
    coords=[]
    fails=0
    for j in range(ny+1):
        y=extent[2]+dy*j
        for i in range(nx+1):
            x=extent[0]+dx*i
            z,found=native_z(x,y)
            edge=min(i,j,nx-i,ny-j)
            change=(surface(x,y,z)-z)*smooth(edge/3)
            coords.append((x,y,z+change))
            samples.append(change)
            if not found:
                fails+=1
    faces=[]
    cut=fill=0.
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            for tri in ((k,k+1,k+nx+2),(k,k+nx+2,k+nx+1)):
                faces.append(tri)
                a=sum(samples[h] for h in tri)/3*dx*dy*.5
                if a<0:
                    cut-=a
                else:
                    fill+=a
    ground.add(coords,faces,"site",True)
    builder.emit("site-display-grade","551 display terrain and feather to frozen TIN",ground,
                 "site",(SITE,GROUND,SCOPE),"inferred","", "support",group="551 | Site")
    tree=ground_tree([builder.xyz(p) for p in coords],faces)

    def hit(x,y):
        z=ray_z(tree,x,y)
        if z is None:
            raise ValueError(("display surface missing",x,y))
        return z

    foundation=MeshBuffer()
    footing_samples=[]
    z0=FLOORS[0]
    for i,(p,q) in enumerate(zip(PLAN,PLAN[1:]+PLAN[:1])):
        face=Face(p,q)
        for sample in range(max(2,math.ceil(face.length/.66))):
            st=max(2,math.ceil(face.length/.66))
            a,b=face.length*sample/st,face.length*(sample+1)/st
            if b-a<.01:
                continue
            base=[face.p(s,0,d) for d in (-.072,.38) for s in (a,b)]
            verts=[(x,y,hit(x,y)-.078) for x,y,z in base]
            verts.extend([(x,y,z0-.002) for x,y,z in base])
            foundation.add(verts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],"stone")
            if sample%max(1,int(st/4))==0:
                x,y,_=face.p((a+b)/2,0,-.070)
                footing_samples.append({"id":f"plinth-face{i+1}-strip{sample+1}",
                  "xy":list(builder.xyz((x,y,0.))[:2]),"z_expected":hit(x,y)})
    builder.emit("site-foundation","Wall bases on the site with contoured masonry footing",foundation,
                 "foundation",(SITE,GROUND,SURVEY),"inferred","L1","obstacle",group="551 | Site")

    contacts=[]
    all_stairs=[]
    paths=[]
    for tag,x,road,edge,low in entries:
        sign=-1 if tag=="south" else 1
        land_dist=1.68
        w=3.76 if tag=="south" else 4.98
        height=(z0-low)/3
        ramp=MeshBuffer()
        steps=MeshBuffer()
        start=road
        stair_start=edge+land_dist*sign
        ways=[start+(stair_start-start)*i/15 for i in range(16)]
        for y0,y1 in zip(ways,ways[1:]):
            top=[]
            for px,py in ((x-w/2,y0),(x+w/2,y0),(x+w/2,y1),(x-w/2,y1)):
                end=min(1.0,abs(py-start)/max(.01,abs(stair_start-start)-1.2))
                z=(1-end)*(hit(px,py)+.012)+end*(low+.005)
                top.append((px,py,z))
            coords2=top+[(a,b,c-.16) for a,b,c in top]
            if y1<y0:
                coords2=[coords2[k] for k in (3,2,1,0,7,6,5,4)]
            ramp.add(coords2,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                     "walk")
        builder.emit(tag+"-paved-approach",tag+" campus paving to entry",ramp,"site",
                     (SITE,SCOPE),"inferred","L1","support",group="551 | Site")
        tree_paving=ground_tree([builder.xyz(p) for p in ramp.vertices],
                                [tri for idx in range(0,len(ramp.vertices),8)
                                 for tri in ((idx,idx+1,idx+2),(idx,idx+2,idx+3))])
        pts=[(x,start,hit(x,start))]
        pts.extend((x,y,ray_z(tree_paving,x,y)) for y in ways[1:-1])
        pts.append((x,stair_start+sign*.017,ray_z(tree_paving,x,stair_start+sign*.017)))
        for i in range(3):
            next_dist=(1.22,.76,.014)[i]
            far=(land_dist,1.22,.76)[i]
            a,b=sorted((edge+next_dist*sign,edge+far*sign))
            top=low+height*(i+1)
            # The full lower riser face rises from below the actual display surface.
            steps.box(x-w/2,x+w/2,a,b,low-.205,top,"stone_light")
            n=edge+far*sign
            steps.box(x-w/2-.018,x+w/2+.018,n-.023,n+.023,top-.029,top,"stone")
            y=(a+b)/2
            pts.append((x,y,top))
            all_stairs.append({"entry":tag,"xyz":list(builder.xyz((x,y,top))),"rise_m":height})
        builder.emit(tag+"-entry-treads",tag+" exterior treads and landing",steps,"stair",
                     (SITE,SURVEY,PHOTO),"photo_estimated","L1","support",group="551 | Site")
        pts.extend([(x,edge-sign*.11,z0),(x,edge-sign*.68,z0),(x,15.91,z0)])
        paths.append((tag,pts))
        loc=(x,edge+sign*.39,z0)
        contacts.append({"id":tag+"-landing","xyz":builder.xyz(loc)})
        contacts.append({"id":tag+"-walk-road","xyz":builder.xyz(pts[1])})
    for tag,pts in paths:
        builder.path(tag+"-road-to-L1","L1",pts,.21)
    for tag,x,y in (("southern-west",3.1,-.16),("main-southern",41.3,4.91),
                    ("west-mid",-.14,12.0),("east-mid",65.78,20.0),
                    ("north-east",55.2,34.04),("north-main",17.6,26.49)):
        contacts.append({"id":tag,"xyz":builder.xyz((x,y,hit(x,y)))})
    sections=[]
    for label,xy in (("south-to-north-entry",[(MAIN_ENTRY,y) for y in (south_road,0,2,3,4,5,7,15.91,24,26,north_road)]),
                     ("west-to-east",[(x,12.0) for x in (-5,0,4,11,21,31,46,59,65.7,69)])):
        sections.append({"id":label,"samples":[{"xy_local_m":[x,y],
            "frozen_z_m":round(native_z(x,y)[0],5),"display_z_m":round(hit(x,y),5)} for x,y in xy]})
    report={"status":"display_design","sampling_grid":{"x_intervals":nx,"y_intervals":ny,
               "extent_xy_m":bounds,"frozen_stations_without_hit":fails},
            "cut_approx_m3":round(cut,2),"fill_approx_m3":round(fill,2),
            "display_change_range_m": [round(min(samples),3),round(max(samples),3)],
            "foundation_stations":footing_samples,"approach_treads":all_stairs,"sections":sections}
    return contacts,report

