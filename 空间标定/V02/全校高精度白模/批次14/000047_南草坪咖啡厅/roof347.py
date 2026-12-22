"""Intersecting hipped roof faces, formed eaves and individual tile rolls."""

from collections import defaultdict
from itertools import pairwise
from math import ceil, floor


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))


def value(p,x,y):
    return p[0]*x+p[1]*y+p[2]


def clip(poly, test):
    if not poly:
        return []
    out = []
    for previous,current in zip([poly[-1]]+poly[:-1],poly):
        a,c=value(test,*previous),value(test,*current)
        if (a<0.) != (c<0.):
            weight=a/(a-c)
            out.append(tuple(p+(q-p)*weight for p,q in zip(previous,current)))
        if c>=0.:
            out.append(current)
    fresh = []
    for item in out:
        point=tuple(round(v,8) for v in item)
        if not fresh or point!=fresh[-1]:
            fresh.append(point)
    if len(fresh)>1 and fresh[0]==fresh[-1]:
        fresh.pop()
    return fresh


def area(poly):
    return abs(sum(x*yy-xx*y for (x,y),(xx,yy) in zip(poly,poly[1:]+poly[:1])))*.5


def planes(bounds):
    x0,x1,y0,y1=bounds
    return [(1,0,-x0),(-1,0,x1),(0,1,-y0),(0,-1,y1)]


def roof_faces(box_a,box_b,notch):
    a=planes(box_a)
    b=planes(box_b)
    x0,x1,ny=notch
    xs=sorted(set(box_a[:2]+box_b[:2]+(x0,x1)))
    ys=sorted(set(box_a[2:]+box_b[2:]+(ny,)))
    strips=[]
    for u,v in pairwise(xs):
        for s,t in pairwise(ys):
            x,y=(u+v)*.5,(s+t)*.5
            if x0<x<x1 and y>ny:
                continue
            options=[region for region in (a,b) if min(value(p,x,y) for p in region)>-1e-9]
            if not options:
                continue
            cell=[(u,s),(v,s),(v,t),(u,t)]
            if len(options)==1:
                for p in options[0]:
                    patch=cell
                    for q in options[0]:
                        patch=clip(patch,diff(q,p))
                    if area(patch)>1e-7:
                        strips.append((p,patch))
                continue
            for p in a:
                for q in b:
                    patch=cell
                    for k in a:
                        patch=clip(patch,diff(k,p))
                    for k in b:
                        patch=clip(patch,diff(k,q))
                    if area(patch)<1e-7:
                        continue
                    if p==q:
                        strips.append((p,patch))
                    else:
                        for upper,lower in ((p,q),(q,p)):
                            face=clip(patch,diff(upper,lower))
                            if area(face)>1e-7:
                                strips.append((upper,face))
    return strips


def build_roof(b,Geometry,plan,eave,notch_w,notch_e,notch_y):
    g,fascia,tiles,collar = Geometry(),Geometry(),Geometry(),Geometry()
    west,east=min(x for x,y in plan),max(x for x,y in plan)
    south,north=min(y for x,y in plan),max(y for x,y in plan)
    court=plan[-1][1]
    pitch = .265
    thickness=.15
    box_a=(west-.55,east+.55,court-.56,north+.52)
    box_b=(-.52,east+.55,south-.55,north+.52)
    notch=(notch_w+.18,notch_e-.18,notch_y+.18)
    roof_outline=[(-.52,south-.55),(east+.55,south-.55),(east+.55,north+.52),
                  (notch[1],north+.52),(notch[1],notch[2]),(notch[0],notch[2]),
                  (notch[0],north+.52),(west-.55,north+.52),(west-.55,court-.56),(-.52,court-.56)]
    sections=roof_faces(box_a,box_b,notch)
    edge_faces=defaultdict(list)
    top_points=[]

    def elevation(p,x,y):
        return eave+pitch*value(p,x,y)

    def height(x,y):
        return max(eave,eave+pitch*max(min(value(p,x,y) for p in planes(bounds))
                                        for bounds in (box_a,box_b)))

    for p,poly in sections:
        xyz=[(x,y,elevation(p,x,y)) for x,y in poly]
        top_points.extend(xyz)
        # Single face shells share edge positions. The perimeter is closed by real edge fascia.
        g.add(xyz, [tuple(range(len(xyz)))],"tile")
        g.add([(x,y,z-thickness) for x,y,z in xyz],[tuple(reversed(range(len(xyz))))],"concrete")
        for a,c in zip(xyz,xyz[1:]+xyz[:1]):
            key=tuple(sorted(tuple(round(v,5) for v in row) for row in (a,c)))
            edge_faces[key].append(p)
        fixed = 1 if p[0] else 0
        spacing=.295
        limits=[point[fixed] for point in poly]
        for line in range(ceil(min(limits)/spacing),floor(max(limits)/spacing)+1):
            anchor=line*spacing
            hits=[]
            for a,c in zip(poly,poly[1:]+poly[:1]):
                if min(a[fixed],c[fixed])<=anchor<max(a[fixed],c[fixed]):
                    t=(anchor-a[fixed])/(c[fixed]-a[fixed])
                    hits.append(tuple(u+(v-u)*t for u,v in zip(a,c)))
            if len(hits)<2:
                continue
            x0,y0=hits[0]
            x1,y1=hits[1]
            if (x0-x1)**2+(y0-y1)**2>.018:
                tiles.tube((x0,y0,elevation(p,x0,y0)+.015),(x1,y1,elevation(p,x1,y1)+.015),
                           .026,"tile_rib",8)
    for (a,c),adjacent in edge_faces.items():
        if len(set(adjacent))>1 and sum((p-q)**2 for p,q in zip(a,c))>.035:
            fas_a=(a[0],a[1],a[2]+.047)
            fas_c=(c[0],c[1],c[2]+.047)
            fascia.tube(fas_a,fas_c,.071,"tile_rib",12)
    for a,c in zip(roof_outline,roof_outline[1:]+roof_outline[:1]):
        count=ceil(((a[0]-c[0])**2+(a[1]-c[1])**2)**.5/.22)
        coords=[tuple(x+(y-x)*i/count for x,y in zip(a,c)) for i in range(count+1)]
        for (x,y),(xx,yy) in pairwise(coords):
            za,zc=height(x,y),height(xx,yy)
            fascia.add([(x,y,za),(xx,yy,zc),(xx,yy,zc-thickness),(x,y,za-thickness)],
                       [(0,1,2,3)],"trim")
        if a[0]==c[0] and a[0] in (west-.55,east+.55) or a[1]==c[1] and a[1] in (
                south-.55,north+.52,court-.56):
            for (x,y),(xx,yy) in pairwise(coords):
                fascia.tube((x,y,height(x,y)-.11),(xx,yy,height(xx,yy)-.11),.063,"metal",8)
    # Closure below each eave follows the saved sloping shell. The south face of the
    # northern seam recess can reach higher into the roof slope.
    for a,c in zip(plan,plan[1:]+plan[:1]):
        length=((a[0]-c[0])**2+(a[1]-c[1])**2)**.5
        count=ceil(length/.16)
        inward=(-(c[1]-a[1])/length*.25,(c[0]-a[0])/length*.25)
        coords=[tuple(x+(y-x)*i/count for x,y in zip(a,c)) for i in range(count+1)]
        for (x,y),(xx,yy) in pairwise(coords):
            ix,iy=inward
            px,py=x+ix,y+iy
            qx,qy=xx+ix,yy+iy
            top=[max(eave+.002,height(*point)-thickness+.015)
                 for point in ((x,y),(xx,yy),(qx,qy),(px,py))]
            if max(top)<eave+.006:
                continue
            verts=[(x,y,eave-.003),(xx,yy,eave-.003),(qx,qy,eave-.003),(px,py,eave-.003),
                   (x,y,top[0]),(xx,yy,top[1]),(qx,qy,top[2]),(px,py,top[3])]
            collar.add(verts,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)],"masonry")
    top=min(top_points,key=lambda p:(-p[2],p[0],p[1]))
    source=("347-AERIAL-2021","347-ZWC-2019-PHOTO","347-DESIGN")
    obj=b.mesh("347-ROOF-HIPPED-SHELL",g,"roof","roof",walk="obstacle",
               sources=source,state="photo_estimated")
    b.control(obj,top)
    b.mesh("347-ROOF-ROLLS",tiles,"roof_tiles","roof",sources=source,state="photo_estimated")
    b.mesh("347-ROOF-EDGES",fascia,"roof_flashing","roof",sources=source,state="photo_estimated")
    b.mesh("347-ROOF-CLOSURE",collar,"roof_wall_junction","roof",walk="obstacle",
           sources=source,state="photo_estimated")
    drain=Geometry()
    for x,y,xx,yy in ((west+.06,court-.06,west+.06,court-.54),(east+.13,1.18,east+.54,1.18),
                       (east+.13,22.94,east+.54,22.94),(3.0,north+.13,3.0,north+.53)):
        drain.tube((x,y,18.16),(x,y,eave-.31),.041,"metal",12)
        drain.tube((x,y,eave-.31),(xx,yy,eave-.09),.041,"metal",12)
        for z in (19.0,22.4,25.4):
            drain.tube((x,y,z),(x,y,z+.092),.058,"metal",12)
    b.mesh("347-ROOF-RAIN-PIPES",drain,"downpipe","envelope",layer="facade_detail",
           sources=source)
    ridge_high=max(vertex[2] for geometry in (g,tiles,fascia) for vertex in geometry.vertices)
    return {"eave_reference_Z_m":eave,"highest_shell_vertex_Z_m":top[2],"highest_mesh_Z_m":ridge_high,
            "pitch_rise_over_run":pitch,"facets":len(sections),
            "projection_local_m":roof_outline+[roof_outline[0]],
            "state":"photo_estimated","dimensions_state":"inferred",
            "source_ids":list(source)}
