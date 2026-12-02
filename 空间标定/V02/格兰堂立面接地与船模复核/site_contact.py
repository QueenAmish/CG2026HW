"""A local, reversible grade transition and a geometrically closed masonry base."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box, shape
from shapely.ops import transform, unary_union

from assemble_white import PLAN, read
from model_mesh import loft, prism
from terrain_surface import mesh_on_ground


BLEND_WIDTH = 3.25
MAX_CHANGE = .24


def smooth01(t):
    q=max(0.,min(1.,t))
    return q*q*(3.-2.*q)


class GradeTransition:
    def __init__(self, field, contact, protect):
        self.x0,self.y0,self.x1,self.y1=contact.bounds
        self.field=field
        self.protect=protect
        self.ring=contact.exterior
        self.perimeter=self.ring.length
        n=math.ceil(self.perimeter/.22)
        self.offsets=np.arange(n)*self.perimeter/n
        self.edge_z=np.array([field.z_mapping(self.ring.interpolate(float(s)).coords[0])[0] for s in self.offsets])
        weights=np.exp(-.5*(np.arange(-10,11)/3.8)**2)
        weights/=weights.sum()
        self.smoothed=sum(np.roll(self.edge_z,i)*w for i,w in zip(range(-10,11),weights,strict=True))

    def factors(self,x,y,h):
        near=(max(self.x0,min(self.x1,x)),max(self.y0,min(self.y1,y)))
        dist=math.hypot(x-near[0],y-near[1])
        if dist>=BLEND_WIDTH:
            return 0.,0.
        q=Point(x,y)
        road_factor=smooth01(self.protect.distance(q)/.83)
        weight=(1.-smooth01(dist/BLEND_WIDTH))*road_factor
        if weight<=1e-12:
            return 0.,0.
        s=self.ring.project(Point(near))
        z0=float(np.interp(s,self.offsets,self.edge_z,period=self.perimeter))
        low=float(np.interp(s,self.offsets,self.smoothed,period=self.perimeter))
        correction=.90*(low-z0)-.52*(h-z0)
        return weight,correction

    def elevation(self,x,y,bias):
        h=self.field.z_mapping((x,y))[0]
        w,adj=self.factors(x,y,h)
        return h+w*max(-MAX_CHANGE,min(MAX_CHANGE,adj-bias))


def refine(surface, region):
    vertices=[tuple(p) for p in surface["vertices"]]
    faces=[]
    by_pos={tuple(round(v,9) for v in p):i for i,p in enumerate(vertices)}

    def point(a,b):
        xyz=tuple((x+y)*.5 for x,y in zip(vertices[a],vertices[b],strict=True))
        key=tuple(round(v,9) for v in xyz)
        index=by_pos.get(key)
        if index is None:
            index=len(vertices)
            vertices.append(xyz)
            by_pos[key]=index
        return index

    def subdivide(a,b,c,n):
        if not n:
            faces.append((a,b,c))
            return
        d,e,f=point(a,b),point(b,c),point(c,a)
        for x,y,z in ((a,d,f),(d,b,e),(f,e,c),(d,e,f)):
            subdivide(x,y,z,n-1)

    for a,b,c in surface["faces"]:
        tri=Polygon([vertices[x][:2] for x in (a,b,c)])
        subdivide(a,b,c,3 if region.intersects(tri) else 0)
    return np.asarray(vertices),np.asarray(faces)


def positive_integral(xy,dz):
    cut=[]
    points=list(zip(xy,dz,strict=True))
    for (p,a),(q,b) in zip(points,points[1:]+points[:1],strict=True):
        if a>=0:
            cut.append((p,a))
        if (a>0>b) or (b>0>a):
            cut.append((p+(q-p)*(a/(a-b)),0.))
    if len(cut)<3:
        return 0.
    p,a=cut[0]
    return sum(abs((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))*(a+b+c)/6.
               for (q,b),(r,c) in zip(cut[1:],cut[2:]))


def mesh_volume(vertices,faces,delta,areas):
    n=delta[faces]
    lo=n.min(axis=1)
    hi=n.max(axis=1)
    av=n.mean(axis=1)
    fill=float(np.dot(areas[lo>=0],av[lo>=0]))
    cut=-float(np.dot(areas[hi<=0],av[hi<=0]))
    for k in np.flatnonzero((lo<0)&(hi>0)):
        a=positive_integral(vertices[faces[k],:2],n[k])
        fill+=a
        cut+=a-areas[k]*av[k]
    return fill,cut


def measures(vertices,faces):
    a,b,c=np.moveaxis(vertices[faces,:2],1,0)
    return np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))*.5


def wall_footing(builder,contact,building,low,top,transition,bias,ground):
    add=builder.sub("Site","连续石质台基 · 四角咬合","derived_display_surface")
    edge=contact.exterior
    bounds=contact.bounds
    tolerance=1e-5
    samples={}
    for x,y,z in ground:
        on_edge=(abs(x-bounds[0])<tolerance or abs(x-bounds[2])<tolerance) and bounds[1]-tolerance<=y<=bounds[3]+tolerance
        on_edge|=(abs(y-bounds[1])<tolerance or abs(y-bounds[3])<tolerance) and bounds[0]-tolerance<=x<=bounds[2]+tolerance
        if on_edge:
            pt=edge.interpolate(edge.project(Point(x,y)))
            samples[round(edge.project(pt),7)]=(*pt.coords[0],z)
    for x,y in list(edge.coords)[:-1]:
        samples[round(edge.project(Point(x,y)),7)]=(x,y,transition.elevation(x,y,bias))
    xcenter,ycenter=contact.centroid.coords[0]
    outer=[(x,y,max(top,z+.034)) for _,(x,y,z) in sorted(samples.items())]
    a=(bounds[2]-bounds[0])*.5
    b=(bounds[3]-bounds[1])*.5
    shoulder=[(x,y,z-.019) for x,y,z in outer]
    bevel=[(xcenter+(x-xcenter)*(1-.019/a),ycenter+(y-ycenter)*(1-.019/b),z) for x,y,z in outer]
    inner=[(xcenter+(x-xcenter)*.976,ycenter+(y-ycenter)*.949,z) for x,y,z in outer]
    base=[(x,y,low) for x,y,z in outer]
    add("stone",loft([base,shoulder,bevel,inner,[(x,y,low) for x,y,z in inner],base],closed=False))
    add("concrete",prism(building.buffer(-.36,join_style=2),low,top-.17))
    return {"toe_vertices":len(outer),"min_toe_top_m":min(z for x,y,z in outer),
            "max_toe_top_m":max(z for x,y,z in outer),"toe_top_above_the_surface_m":.034}


def site_contact(builder,site,frame,field,south_steps,north_steps):
    a,d=site["width"]/2,site["depth"]
    building=box(-a,0,a,d)
    # Align the first visible row of masonry with a single closed toe in XY.
    contact=box(-a-.072,-.070,a+.072,d+.070)
    viewport=box(-29.5,-19,29.5,d+10.5)
    masks=unary_union([contact,south_steps,north_steps])
    accessible=viewport.difference(masks)
    road_row=next(r for r in read(PLAN)["roads"] if r["osm_id"]=="way/301016481")
    axis=transform(lambda x,y:frame.reverse(x,y),shape(road_row["geometry_local"]))
    road=accessible.intersection(axis.buffer(1.60))
    fore=accessible.intersection(box(-16.8,site["foot_y"]-6.75,16.8,-.05)).difference(road)
    protect=unary_union([road.buffer(.05), south_steps.buffer(.32), north_steps.buffer(.23),
                         box(-.42,site["foot_y"]-8.0,.42,site["foot_y"]+.03)])
    peripheral=accessible.difference(unary_union([road,fore]))
    region=contact.buffer(BLEND_WIDTH,quad_segs=3)
    blend=GradeTransition(field,contact,protect)
    batches=[]
    for material,geometry in (("site",peripheral),("road",road),("paving",fore)):
        v,f=refine(mesh_on_ground(field,[geometry]),region)
        weights,raw=np.array([blend.factors(x,y,z) for x,y,z in v]).T
        areas=measures(v,f)
        batches.append((material,v,f,weights,raw,areas))

    def signed(bias):
        return sum(float(np.dot(areas,(w*np.clip(raw-bias,-MAX_CHANGE,MAX_CHANGE))[f].mean(axis=1)))
                   for _,v,f,w,raw,areas in batches)

    edge_lo,edge_hi=-MAX_CHANGE*2,MAX_CHANGE*2
    for _ in range(48):
        mid=(edge_lo+edge_hi)/2
        if signed(mid)>0:
            edge_lo=mid
        else:
            edge_hi=mid
    bias=(edge_lo+edge_hi)/2
    if abs(signed(bias))>.003:
        raise ValueError("挖填显示层的净量超界")

    add=builder.sub("Site","局部挖填与接地过渡","derived_display_surface")
    final_vertices=[]
    cut=fill=area_sum=0.
    pos=neg=0.
    for material,vertices,faces,w,raw,areas in batches:
        dz=w*np.clip(raw-bias,-MAX_CHANGE,MAX_CHANGE)
        up,down=mesh_volume(vertices,faces,dz,areas)
        cut+=down
        fill+=up
        pos=max(pos,float(dz.max()))
        neg=min(neg,float(dz.min()))
        area_sum+=sum(areas)
        view=vertices.copy()
        view[:,2]+=dz
        final_vertices.extend(view.tolist())
        add(material,{"vertices":view.tolist(),"faces":faces.tolist()})
    if abs(area_sum-accessible.area)>.015:
        raise ValueError("建筑外场地有缺口或重叠")
    low=min(p[2] for p in final_vertices)-.48
    footing=wall_footing(builder,contact,building,low,site["floors"][0]-.082,blend,bias,final_vertices)
    border=builder.sub("Site","场地裁片外框","derived_display_surface")
    x0,y0,x1,y1=viewport.bounds
    for j,location in ((0,x0),(1,y1),(0,x1),(1,y0)):
        other=1-j
        row=sorted({round(v[other],8):v for v in final_vertices if abs(v[j]-location)<1e-5}.values(),key=lambda p:p[other])
        if (j==0 and location==x1) or (j==1 and location==y0):
            row.reverse()
        n=len(row)
        border("site",{"vertices":[*row,*[(x,y,low) for x,y,z in row]],"faces":[(i,i+1,i+1+n,i+n) for i in range(n-1)]})
    probes=[]
    xmin,ymin,xmax,ymax=contact.bounds
    for label,anchor,direction in (("西南墙脚",(xmin,.13),(-1.,0.)),("西立面中点",(xmin,d*.5),(-1.,0.)),
                                    ("东立面中点",(xmax,d*.5),(1.,0.)),("北台阶西侧",(-5.15,ymax),(0.,1.)),
                                    ("北立面东端",(a-1.45,ymax),(0.,1.))):
        stations=[]
        for dist in np.linspace(0,3.8,39):
            x,y=tuple(p+dist*q for p,q in zip(anchor,direction,strict=True))
            h=field.z_mapping((x,y))[0]
            stations.append([float(dist),x,y,h,blend.elevation(x,y,bias)])
        probes.append({"label":label,"stations_m":stations})
    contacts=[]
    for dist in np.arange(.20,blend.perimeter,.48):
        xy=blend.ring.interpolate(float(dist)).coords[0]
        if any(poly.distance(Point(xy))<.035 for poly in (south_steps,north_steps)):
            continue
        contacts.append([*xy,blend.elevation(*xy,bias)])
    return {"region_m2":float(area_sum),"site_base_z":low,"blend_width_m":BLEND_WIDTH,"positive_fill_m3":fill,
            "negative_cut_m3":cut,"net_m3":fill-cut,"max_fill_m":pos,"max_cut_m":-neg,"cut_fill_bias_m":bias,
            "boundary":list(contact.exterior.coords),"wall_top_min_m":site["floors"][0]-.082,"footing":footing,
            "reference":"现有校园显示地形，EGM2008 显示口径","kind":"local_display_geometry_not_measured_earthworks",
            "profiles":probes,"contact_samples":contacts}
