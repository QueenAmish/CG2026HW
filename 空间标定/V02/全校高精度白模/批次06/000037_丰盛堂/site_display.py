"""Localized campus display terrain, the curved forecourt and three entry elevations."""

from collections import Counter
import gzip
import json
import math

import numpy as np
from shapely import LineString, Point, Polygon, STRtree, box, constrained_delaunay_triangles, geometry
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union

from design import (A101_SHAPE,A_MAIN,B_MAIN,B_ROUND,C_MAIN,C_ROUND,ENTRY_LOW,ENTRY_STEPS,FROZEN,
                    INPUT,ROOT,SITE_REF,Z,entry_arc,local,plate_band,stair_boundary)
from kit import cube,loft,polygons,prism,rod


def smooth(x):
    t=max(0.,min(float(x),1.))
    return t*t*(3.-2.*t)


def volumes(area,d):
    positive=[a for a in d if a>0.]
    full=area*sum(d)/3.
    if len(positive) in (0,3):
        return max(full,0.)
    if len(positive)==1:
        first=positive[0]
        return area*first/3.*math.prod(first/(first-v) for v in d if v<=0.)
    return full+volumes(area,[-x for x in d])


def field_grid(pg,spacing):
    if pg.is_empty:
        return
    a,b,c,d=pg.bounds
    for i in range(math.floor(a/spacing),math.ceil(c/spacing)):
        for j in range(math.floor(b/spacing),math.ceil(d/spacing)):
            yield from polygons(pg.intersection(box(i*spacing,j*spacing,(i+1)*spacing,(j+1)*spacing)))


def quadrangle(u0,u1,v0,v1,origin,direction):
    x,y=origin
    dx,dy=direction
    off=np.array([-dy,dx])
    a=np.array([x,y])
    d=np.array(direction)
    return Polygon([a+u0*d+v0*off,a+u1*d+v0*off,a+u1*d+v1*off,a+u0*d+v1*off])


def stitch(vertices,faces,materials,raw):
    edge_use=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    open_edges=[edge for edge,n in edge_use.items() if n==1]
    border=sorted({n for edge in open_edges for n in edge})
    hints=STRtree([Point(vertices[k][:2]) for k in border])
    joins={}
    margin=2.e-7
    for a,b in open_edges:
        x,y=vertices[a][:2]
        p,q=vertices[b][:2]
        dx,dy=p-x,q-y
        dist=math.hypot(dx,dy)
        if dist<4*margin:
            continue
        search=box(min(x,p)-margin,min(y,q)-margin,max(x,p)+margin,max(y,q)+margin)
        candidates=[]
        for n in hints.query(search):
            k=border[n]
            u,v=vertices[k][:2]
            run=((u-x)*dx+(v-y)*dy)/dist
            offset=abs((u-x)*dy-(v-y)*dx)/dist
            if margin<run<dist-margin and offset<margin:
                candidates.append((run,k))
        if candidates:
            ints=[k for _,k in sorted(candidates)]
            joins[(a,b)],joins[(b,a)]=ints,ints[::-1]
    amended,finish=[],[]
    for f,mat in zip(faces,materials):
        full=[]
        for a,b in zip(f,f[1:]+f[:1]):
            full.extend((a,*joins.get((a,b),())))
        if len(full)==3:
            amended.append(f)
            finish.append(mat)
        else:
            k=len(vertices)
            vertices.append(tuple(sum(vertices[j][n] for j in f)/3 for n in range(3)))
            raw.append(sum(raw[j] for j in f)/3)
            amended.extend((a,b,k) for a,b in zip(full,full[1:]+full[:1]))
            finish.extend([mat]*len(full))
    return amended,finish


class Neighbor:
    def __init__(self, row):
        self.number=row["campus_number"]
        self.region=geometry.shape(row["reduced_footprint"])
        self.edge=self.region.boundary
        self.geometry=[]
        self.planes=[]
        for points in row["neighbor_support_triangles_local_xyz"]:
            arr=np.asarray(points)
            if len(arr)!=3:
                continue
            pg=Polygon(arr[:,:2])
            if pg.area<1.e-9:
                continue
            self.geometry.append(pg)
            self.planes.append(np.linalg.solve(np.c_[arr[:,:2],np.ones(3)],arr[:,2]))
        self.index=STRtree(self.geometry)
        self.overlap_before=row["overlap_before_clip_m2"]

    def height(self, pt):
        for idx in self.index.query(pt.buffer(.00008)):
            if self.geometry[idx].distance(pt)<.00006:
                return float(self.planes[idx]@[pt.x,pt.y,1.])
        return None


class Terrain:
    def __init__(self):
        with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            entry=json.load(f)
        data=np.asarray(entry["vertices"])
        xs=np.c_[local(data[:,:2]),data[:,2]]
        self.faces=[]
        self.raw_planes=[]
        for indices in entry["faces"]:
            arr=xs[indices]
            tri=Polygon(arr[:,:2])
            if tri.area<1e-10:
                continue
            plane=np.linalg.solve(np.c_[arr[:,:2],np.ones(3)],arr[:,2])
            self.faces.append(tri)
            self.raw_planes.append(plane)
        self.reference_index=STRtree(self.faces)
        self.render_index=None
        self.render_planes=[]
        self.site_ranges={}
        self.stair_patches=[]
        self.road_parts=[]
        self.domain=box(-48.5,-51.7,46.4,45.0)
        snapshot=json.loads((ROOT/"邻栋场地接口.json").read_text(encoding="utf-8"))
        self.neighbors=[Neighbor(spec) for spec in snapshot["records"]]
        self.domain=self.domain.difference(unary_union([n.region.buffer(.000021) for n in self.neighbors]))
        self.platforms={"A":A_MAIN,"B":unary_union([B_MAIN,B_ROUND]),"C":unary_union([C_MAIN,C_ROUND])}
        self.roads={}
        for row in INPUT["nearby_roads"]:
            path=geometry.shape(row["geometry_local"])
            if path.geom_type=="LineString":
                self.roads[row["osm_id"]]=LineString(local(path.coords))
            else:
                self.roads[row["osm_id"]]=unary_union([LineString(local(g.coords)) for g in path.geoms])

    def reference(self,x,y,required=True):
        p=Point(x,y)
        for i in self.reference_index.query(p.buffer(.000001)):
            if self.faces[i].distance(p)<.0000007:
                return float(self.raw_planes[i]@[x,y,1.])
        if required:
            raise ValueError(f"Missing source terrain {x}, {y}")
        return None

    def attach_landing(self,creator,origin,direction,lower_or_upper,run,width,n,threshold):
        levels=np.linspace(threshold,lower_or_upper,n+1)
        cuts=np.linspace(0.,run,n+2)
        shapes=[]
        x,y=origin
        a,b=direction
        samples=[(x-a*.47,y-b*.47,threshold), (x-a*.09,y-b*.09,threshold)]
        for j,(p,q) in enumerate(zip(cuts[:-1],cuts[1:])):
            if j==0:
                p=-.055
            footprint=quadrangle(p,q,-width*.5,width*.5,origin,direction)
            z=levels[j]
            creator("stone_light" if j%3==0 else "stone",prism(footprint,min(levels)-.26,z))
            shapes.append(footprint)
            u=(p+q)*.5
            samples.append((x+u*a,y+u*b,float(z)))
        land=unary_union(shapes)
        foot=np.array(origin)+run*np.asarray(direction)
        self.stair_patches.append(land)
        self.site_ranges[str(tuple(origin))]=(land,foot,float(lower_or_upper))
        return samples, (foot[0],foot[1],float(lower_or_upper))

    def deviation(self,x,y,z):
        p=Point(x,y)
        weighted=0.
        for zone,poly in self.platforms.items():
            distance=poly.distance(p)
            if distance>3.94:
                continue
            low=Z[zone+"1"]-({"A":1.20,"B":1.91,"C":1.61}[zone])
            high=Z[zone+"1"]-.125
            desired=max(low,min(high,z))
            delta=max(-1.12,min(1.23,desired-z))
            taper=1.-smooth(distance/3.94)
            option=delta*taper
            if abs(option)>abs(weighted):
                weighted=option
        if x>28.0 and abs(y)<22.0:
            toe=stair_boundary(y,ENTRY_STEPS) if abs(y)<18.8 else stair_boundary(math.copysign(18.8,y),ENTRY_STEPS)
            distance=max(0.,x-toe)
            breadth=1.-smooth((abs(y)-13.80)/7.2)
            inset=1.-smooth((toe-x)/1.23)
            w=(1.-smooth(distance/6.15))*breadth*inset
            forced=max(-.97,min(1.25,ENTRY_LOW-z))
            weighted=(1.-w)*weighted+w*forced
        for _,(pg,foot,h) in self.site_ranges.items():
            d0=pg.distance(p)
            d1=math.dist(foot,(x,y))
            if d0<3.4 and d1<4.0:
                w=(1.-smooth(d0/3.57))*(1.-smooth(d1/4.08))
                if d1<.86:
                    w=max(w,1.-smooth(d1/.86))
                weighted=(1.-w)*weighted+w*max(-1.20,min(1.26,h-z))
        if x>43.1:
            # Return to the unchanged campus reference before the shared roadway.
            weighted*=1.-smooth((x-43.1)/2.8)
        if x>36.6:
            for n in self.neighbors:
                dist=n.edge.distance(p)
                if dist>=2.6:
                    continue
                match=nearest_points(p,n.edge)[1]
                match_z=n.height(match)
                if match_z is not None:
                    w=1.-smooth(dist/2.6)
                    weighted=(1.-w)*weighted+w*(match_z-z)
        return weighted

    def surfaces(self):
        roads=[]
        for way,p in self.roads.items():
            wid=1.30 if way in {"way/301016431","way/301016500"} else 1.06
            roads.append(p.buffer(wid,quad_segs=8,cap_style="flat"))
        roads=unary_union(roads).intersection(self.domain)
        courtyard=box(-38.,-11.15,14.7,9.38)
        edge=[stair_boundary(y,ENTRY_STEPS) for y in [0.]]
        apron=plate_band(lambda v:stair_boundary(v,ENTRY_STEPS),lambda v:stair_boundary(v,ENTRY_STEPS)+4.55)
        ground=self.domain.difference(unary_union(list(self.platforms.values())+self.stair_patches))
        if ground.is_empty:
            raise ValueError("Empty site clip")
        paths=unary_union([courtyard,apron,roads]).intersection(ground)
        walls=ground.difference(paths)
        self.site_base_shape=ground
        return [("grade",walls),("road",paths)]

    def derive_mesh(self):
        values=[]; encoded=[]; faces=[]; mats=[]; lut={}
        for finish,clip in self.surfaces():
            indexes=self.reference_index.query(clip,predicate="intersects")
            for i in indexes:
                p=self.faces[i].intersection(clip)
                for g in field_grid(p,1.22):
                    for triangle in constrained_delaunay_triangles(g).geoms:
                        if triangle.area<1.e-8:
                            continue
                        IDs=[]
                        path=orient(triangle,sign=1)
                        for a,b in list(path.exterior.coords)[:-1]:
                            key=(round(a,7),round(b,7))
                            idx=lut.get(key)
                            if idx is None:
                                idx=len(values)
                                lut[key]=idx
                                zh=float(self.raw_planes[i]@[*key,1.])
                                values.append((*key,zh+self.deviation(*key,zh)))
                                encoded.append(zh)
                            IDs.append(idx)
                        if len(set(IDs))!=3:
                            continue
                        faces.append(IDs)
                        mats.append(finish)
        count_raw=len(faces)
        faces,mats=stitch(values,faces,mats,encoded)
        stitched_faces=len(faces)-count_raw
        fill=cut=area=0.
        parcels=[]
        render_planes=[]
        for g in faces:
            arr=np.array([values[i] for i in g])
            pg=Polygon(arr[:,:2])
            if not pg.is_valid:
                raise ValueError("Degenerate rendered grade cell")
            dz=[v[2]-encoded[i] for i,v in zip(g,arr)]
            fill+=volumes(pg.area,dz)
            cut+=volumes(pg.area,[-x for x in dz])
            area+=pg.area
            parcels.append(pg)
            render_planes.append(np.linalg.solve(np.c_[arr[:,:2],np.ones(3)],arr[:,2]))
        self.render_faces=parcels
        self.render_planes=render_planes
        self.render_index=STRtree(parcels)
        seams=[]
        for n in self.neighbors:
            residuals=[]
            for x,y,z in values:
                if x<36.2:
                    continue
                p=Point(x,y)
                if n.edge.distance(p)>.00008:
                    continue
                reference=n.height(nearest_points(p,n.edge)[1])
                if reference is not None:
                    residuals.append(abs(z-reference))
            seams.append({"campus_number":n.number,"removed_overlap_m2":n.overlap_before,
                          "overlap_after_m2":self.site_base_shape.intersection(n.region).area,
                          "seam_samples":len(residuals),"max_seam_z_error_m":max(residuals,default=None)})
        fields={"local_surface_area_m2":area,"fill_m3_display":fill,"cut_m3_display":cut,
                "largest_surface_raise_m":max(v[2]-encoded[i] for i,v in enumerate(values)),
                "largest_surface_lower_m":max(encoded[i]-v[2] for i,v in enumerate(values)),
                "source_nodes":len({tuple(round(t,6) for t in x) for face in self.faces for x in list(face.exterior.coords)[:-1]}),
                "source_triangles":len(self.faces),"display_mesh_triangles":len(faces),
                "additional_triangles_from_stitched_T_junctions":stitched_faces,"neighbour_seams":seams}
        return (values,faces),mats,fields

    def height(self,x,y):
        assert self.render_index is not None
        p=Point(x,y)
        for i in self.render_index.query(p.buffer(.000003)):
            if self.render_faces[i].distance(p)<.0000018:
                return float(self.render_planes[i]@[x,y,1.])
        raise ValueError(f"No modeled ground {x:.3f} {y:.3f}")


def building_plinth(reg,terrain):
    for area,plate in terrain.platforms.items():
        top=Z[area+"1"]
        if area=="A":
            plate=plate.difference(A101_SHAPE)
        support=reg.component(f"plinth-{area}",f"{area} 顺坡收口实体结构勒脚","site",area+"1","Contact plinths","inferred",SITE_REF)
        for part in polygons(plate):
            for L in [part.exterior]:
                points=list(L.coords)
                for a,b in zip(points[:-1],points[1:]):
                    length=math.dist(a,b)
                    if length<.18:
                        continue
                    nx=(b[0]-a[0])/length
                    ny=(b[1]-a[1])/length
                    if area=="B" and abs(a[1]+35.135)<.1 and abs(b[1]+35.135)<.1:
                        breaks=[t for t in [(-2.28-a[0])/nx,(.18-a[0])/nx] if 0.02<t<length] if abs(nx)>.01 else []
                    elif area=="C" and max(a[0],b[0])<-39.0:
                        breaks=[t for t in [(23.5-a[1])/ny,(25.5-a[1])/ny] if 0.02<t<length] if abs(ny)>.01 else []
                    else:
                        breaks=[]
                    stations=sorted(set(np.linspace(0.,length,math.ceil(length/2.15)+1).tolist()+breaks))
                    for start,end in zip(stations[:-1],stations[1:]):
                        x,y=np.array(a)+np.array([nx,ny])*start
                        u,v=np.array(a)+np.array([nx,ny])*end
                        off=np.array([-ny,nx])*.24
                        if not part.covers(Point(*(.5*np.array([x+u,y+v])+.90*off))):
                            off*=-1
                        lowest=[]
                        highest=[]
                        for xx,yy in [(x,y),(u,v),(u+off[0],v+off[1]),(x+off[0],y+off[1])]:
                            raw=terrain.reference(xx,yy,required=False)
                            z=top-.60 if raw is None else min(raw,top-.27)
                            lowest.append((xx,yy,z-.38))
                            highest.append((xx,yy,top-.138))
                        support("stone_soft",loft([lowest,highest]))


def curved_entry(reg,terrain):
    add=reg.component("east-grand-stairs","东入口弧形广阶与正门连续平台","stair","A1","East forecourt","photo_estimated",SITE_REF,"both")
    z=Z["A1"]; step=(z-ENTRY_LOW)/ENTRY_STEPS
    platform=plate_band(lambda y:25.43,entry_arc)
    # Thin overlaps of inboard supports avoid floating at the old wall line.
    add("stone_light",prism(platform,ENTRY_LOW-.28,z))
    terrace=[platform]
    stations=[]
    for k in range(ENTRY_STEPS):
        part=plate_band(lambda v:stair_boundary(v,k),lambda v:stair_boundary(v,k+1))
        top=z-(k+1)*step
        add("stone",prism(part,ENTRY_LOW-.26,top))
        terrace.append(part)
        stations.append((stair_boundary(0.,k)+.142,0.,top))
    terrain.stair_patches.extend(terrace)
    under=reg.component("east-landing-understructure","东阶长台侧墙与接地座","site","A1","East forecourt","inferred",SITE_REF)
    frame=unary_union(terrace)
    for piece in field_grid(frame,1.85):
        for t in constrained_delaunay_triangles(piece).geoms:
            if t.area<=1e-8:
                continue
            base=[]
            top=[]
            for x,y in list(orient(t,sign=1.).exterior.coords)[:-1]:
                raw=terrain.reference(x,y,required=False)
                nearest=min(raw if raw is not None else ENTRY_LOW-.22,ENTRY_LOW-.54)
                base.append((x,y,nearest-.24))
                top.append((x,y,ENTRY_LOW-.231))
            under("stone_soft",loft([base,top]))
    # Tread and coping remain distinct profile lines in the side detail.
    nosing=reg.component("east-stair-risers","弧阶踏鼻和踢面边槽","trim","A1","East forecourt","photo_estimated",SITE_REF)
    for k in range(ENTRY_STEPS):
        points=[(stair_boundary(v,k+1)-.018,v,z-(k+1)*step-.007) for v in np.linspace(-18.72,18.72,73)]
        nosing("stone_light",rod(points,.011,8),True)
    return stations


def connectors(reg):
    add=reg.component("A-B-south-connection","南翼至东前厅的错层阶与内院平台","stair","B1","Connections","inferred",("FS-02","FS-04","FS-08"),"both")
    B1=Z["B1"]; A1=Z["A1"]; C1=Z["C1"]
    rise=(A1-B1)/8
    b_points=[(3.59,-13.1,B1),(4.25,-13.1,B1)]
    for k in range(8):
        x=4.31+k*.337; xx=x+.337; zz=B1+rise*(k+1)
        add("stone",cube(x,-14.24,xx,-11.99,B1-.265,zz))
        b_points.append(((x+xx)*.5,-13.1,zz))
    add("floor",cube(7.006,-14.24,14.53,-11.92,A1-.38,A1))
    add("floor",cube(12.36,-14.21,15.01,1.72,A1-.31,A1))
    add("floor",cube(14.97,-14.75,18.08,-11.78,A1-.29,A1))
    add("wall",cube(12.46,-14.2,12.72,1.72,min(B1-1.85,A1-1.57),A1-.31))
    add("wall",cube(14.53,-11.88,14.79,1.72,B1-.97,A1-.32))
    # The court-side handrail is checked as an obstruction in the saved model.
    rail=reg.component("A-B-court-rail","西侧连接台踏步防护","rail","B1","Connections","inferred",("FS-04",),"obstacle")
    rail("metal",rod([(12.42,-11.8,A1+1.04),(12.42,1.70,A1+1.04)],.033,14),True)
    for q in np.arange(-11.7,1.6,1.08):
        rail("metal",rod([(12.42,q,A1),(12.42,q,A1+1.04)],.022,11),True)
    b_points.extend([(9.0,-13.1,A1),(13.65,-13.1,A1),(13.65,-.64,A1),(15.32,-.64,A1),(19.6,-.64,A1)])

    c=reg.component("A-C-north-connection","北座东厅连接的连续梯段","stair","C1","Connections","inferred",("FS-02","FS-13","FS-32"),"both")
    c("floor",cube(13.58,12.31,17.61,14.82,C1-.24,C1))
    c_points=[(13.69,13.5,C1),(14.66,13.5,C1),(15.52,13.5,C1),(16.39,13.5,C1),(16.39,12.62,C1)]
    beginning=12.30
    for k in range(15):
        a=beginning-k*.392
        z=C1+(A1-C1)*(k+1)/15
        c("stone_light",cube(15.31,a-.392,17.66,a,C1-.31,z))
        c_points.append((16.39,a-.196,z))
    c("floor",cube(15.16,4.53,17.76,6.422,A1-.25,A1))
    # Closed final riser meets the A foyer's continuous slab at y=5.3.
    c_points.extend([(16.39,5.83,A1),(16.39,5.08,A1),(19.53,4.88,A1),(19.53,1.81,A1)])
    return b_points,c_points


def find_lower_exits():
    b=(-1.05,-35.135041)
    c=(-40.0019,24.50)
    return b,c


def prepare_site(reg,round_positions):
    terrain=Terrain()
    central=curved_entry(reg,terrain)
    entries={}
    b,c=find_lower_exits()
    portals={
        "B-South": (b,(0.,-1.),Z["B1"],3.3,2.57,6,9.81),
        "C-West": (c,(-1.,0.),Z["C1"],3.83,2.35,8,6.45),
        "B-Round": (round_positions["B"]["point"][:2],tuple(-a for a in round_positions["B"]["inward"]),Z["B1"],2.61,2.44,4,9.35),
        "C-Round": (round_positions["C"]["point"][:2],tuple(-a for a in round_positions["C"]["inward"]),Z["C1"],3.42,2.45,7,6.65),
    }
    for label,(pt,direction,z,run,width,n,outer) in portals.items():
        add=reg.component("site-"+label,f"{label} 外门连路的实体踏步和平台","stair",label[0]+"1","Approach landings","inferred",SITE_REF,"both")
        samples,seat=terrain.attach_landing(add,pt,direction,outer,run,width,n,z)
        a,b=direction
        extreme=(seat[0]+a*.36,seat[1]+b*.36)
        entries[label]={"steps":samples,"toe":seat,"outer":extreme,"direction":direction,"opening":pt}
    building_plinth(reg,terrain)
    geom,mats,meta=terrain.derive_mesh()
    site=reg.component("site-locally-graded","连续独立地形显示层与道路过渡","site","","Site","inferred",SITE_REF,"support")
    site(mats,geom,True)
    height=terrain.height(37.8,0.)
    route=[(45.2,0.,terrain.height(45.2,0.)),(41.4,0.,terrain.height(41.4,0.)),
           (37.8,0.,height),(35.42,0.,terrain.height(35.42,0.)),*central[::-1],
           (31.99,0.,Z["A1"]),(27.5,0.,Z["A1"]),(25.45,0.,Z["A1"]),
           (24.93,0.,Z["A1"]),(22.8,0.,Z["A1"]),(20.15,0.,Z["A1"])]
    for label,t in entries.items():
        x,y=t["outer"]
        t["steps"].append((x,y,terrain.height(x,y)))
    return terrain,route,entries,meta

