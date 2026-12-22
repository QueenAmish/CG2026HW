"""保留冻结地形，截接邻栋地形补片，并生成善思堂入口和临湖支承。"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import linemerge

from architecture import COURT, LAKE_ROOM, MASTER, arc_steps
from mesh_geometry import cuboid, merge, polygons, strip, tube, union


class Field:
    def __init__(self,design,terrain):
        basis=design["basis"]
        p=np.asarray(terrain["vertices"])
        base=p[:,:2]-basis["origin_xy"]
        self.p=np.column_stack((base@basis["u_axis"],base@basis["v_axis"],p[:,2]))
        self.f=np.asarray(terrain["faces"])
        tri=Triangulation(self.p[:,0],self.p[:,1],self.f)
        self.linear=LinearTriInterpolator(tri,self.p[:,2])

    def __call__(self,u,v):
        z=self.linear(u,v)
        if z.mask:
            return None
        return float(z)

    def mesh(self,geom,lift=0.):
        """Each patch is clipped to source triangles, so height is continuous at its perimeter."""
        pts=[]; fs=[]; packed={}
        minx,miny,maxx,maxy=geom.bounds
        for face in self.f:
            coords=self.p[face]
            if coords[:,0].max()<minx or coords[:,0].min()>maxx or coords[:,1].max()<miny or coords[:,1].min()>maxy:
                continue
            plane=np.linalg.solve(np.column_stack((coords[:,0:2],np.ones(3))),coords[:,2])
            clipped=Polygon(coords[:,:2]).intersection(geom)
            for g in polygons(clipped):
                for tri in constrained_delaunay_triangles(g).geoms:
                    face_ids=[]
                    for x,y in list(orient(tri,1.).exterior.coords)[:-1]:
                        h=float(x*plane[0]+y*plane[1]+plane[2]+lift)
                        key=(round(x,6),round(y,6),round(h,6))
                        if key not in packed:
                            packed[key]=len(pts)
                            pts.append(key)
                        face_ids.append(packed[key])
                    if len(set(face_ids))==3:
                        fs.append(face_ids)
        return pts,fs


def neighbor_limit(design,neighbor_model,neighbor_site):
    basis=neighbor_model["basis"]
    origin=np.asarray(basis["origin_xy"])
    east=np.asarray(basis["local_east"])
    north=np.asarray(basis["local_north"])
    ours=design["basis"]
    our_o=np.asarray(ours["origin_xy"])
    def local(uv):
        x,y=uv
        p=origin+east*x+north*y-our_o
        return [float(p@ours["u_axis"]),float(p@ours["v_axis"])]
    polygon=neighbor_site["source_replacement_local_geometry"]["coordinates"][0]
    return Polygon([local(p) for p in polygon])


def plinth_mesh(m,field):
    m.edit(["E-GIS","E-GROUND"],"inferred","L1")
    # West arcade floats on its own five piers. Keep its ground-level passage open.
    edges=list(MASTER.exterior.coords)
    for i,(a,b) in enumerate(zip(edges,edges[1:]),1):
        if ((max(a[0],b[0])<-2.60 and min(a[1],b[1])>=3.19) or
            (min(a[0],b[0])<-2.62 and max(a[1],b[1])<=3.21)):
            continue
        fx=b[0]-a[0];fy=b[1]-a[1]
        length=math.hypot(fx,fy)
        vx=-fy/length;vy=fx/length
        pts=[]; faces=[]
        number=max(2,math.ceil(length/1.40))
        for t in np.linspace(0,1,number+1):
            x=a[0]+t*fx; y=a[1]+t*fy
            base=min(10.01,(field(x,y) or 9.8)-.18)
            for zz in (base,10.306):
                for side in (-.13,.21):
                    pts.append((x+side*vx,y+side*vy,zz))
        for k in range(number):
            j=4*k;n=j+4
            faces.extend([(j+2,j+3,n+3,n+2),(j+1,j,n,n+1),(j,n,n+2,j+2),(j+3,n+3,n+1,j+1)])
        faces.extend([(0,2,3,1),(4*number,4*number+1,4*number+3,4*number+2)])
        m.add(f"site.wall_footing.{i:02}",(pts,faces),"foundation","stone","obstacle")


def palm(m,id,p,z,h,t):
    x,y=p
    chunks=[("case",tube((x,y,z),(x+.11,y-.08,z+h),.126,10,.078))]
    for i in range(10):
        a=i*math.tau/10+t
        radial=np.array((math.cos(a),math.sin(a)))
        right=np.array((-math.sin(a),math.cos(a)))
        trunk=np.array((x+.11,y-.08))
        l=1.55+.20*math.sin(i*1.45)
        vertices=[]
        for j,b in enumerate(np.linspace(0,1,8)):
            pt=trunk+radial*(l*b)
            ht=z+h+.21*math.sin(math.pi*b)-.67*b*b
            wid=.050+.17*math.sin(math.pi*b)
            for side in (-1,0,1):
                q=pt+right*wid*side
                vertices.append((q[0],q[1],ht-(.079 if side else 0.)))
        faces=[]
        for j in range(7):
            k=j*3
            faces.extend([(k,k+1,k+4,k+3),(k+1,k+2,k+5,k+4)])
        chunks.append(("plant",(vertices,faces)))
    m.many(id,chunks,"landscape",extra={"outside_Campus_Model":True,"reference_vegetation":True})


def draped_layer(field,shape,lower,upper):
    top,faces=field.mesh(shape,upper)
    n=len(top)
    bottom=[(x,y,z+lower-upper) for x,y,z in top]
    uses=Counter(tuple(sorted((a,b))) for face in faces for a,b in zip(face,face[1:]+face[:1]))
    skin=faces+[tuple(n+i for i in reversed(face)) for face in faces]
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            if uses[tuple(sorted((a,b)))]==1:
                skin.append((a,n+a,n+b,b))
    return top+bottom,skin


def shore_transition(land_mesh,wet,scope,z_water):
    """Share every corner of the crest with the retained dry surface."""
    land,faces=land_mesh
    incidence=Counter(tuple(sorted((a,b))) for face in faces for a,b in zip(face,face[1:]+face[:1]))
    water_edge=wet.boundary
    top={}
    pieces=[]
    for (a,b),count in incidence.items():
        if count!=1:
            continue
        p,q=land[a][:2],land[b][:2]
        segment=LineString([p,q])
        if segment.length<.000001:
            continue
        mid=segment.interpolate(.5,normalized=True)
        if scope.boundary.distance(mid)<.038 or water_edge.distance(mid)>.000014:
            continue
        pieces.append(segment)
        top[p]=land[a][2]
        top[q]=land[b][2]
    if not pieces:
        raise ValueError("No physical lakeshore edge over adjoining display land")
    network=linemerge(pieces)
    lines=[network] if network.geom_type=="LineString" else list(network.geoms)
    p=[]; f=[]
    points={}
    for line in lines:
        coords=list(line.coords)
        closed=coords[0]==coords[-1]
        normals=[]
        for a,b in zip(coords,coords[1:]):
            length=math.dist(a,b)
            nx=(a[1]-b[1])/length
            ny=(b[0]-a[0])/length
            middle=((a[0]+b[0])*.5,(a[1]+b[1])*.5)
            if not wet.covers(Point(middle[0]+nx*.018,middle[1]+ny*.018)):
                nx,ny=-nx,-ny
            normals.append((nx,ny))
        pairs=[]
        for i,(u,v) in enumerate(coords):
            mark=(u,v)
            if mark not in points:
                if i==0:
                    aa=normals[-1] if closed else normals[0]
                else:
                    aa=normals[i-1]
                bb=normals[i] if i<len(normals) else normals[0] if closed else normals[-1]
                nx,ny=aa[0]+bb[0],aa[1]+bb[1]
                hyp=math.hypot(nx,ny) or 1.
                dx,dy=nx/hyp,ny/hyp
                lower=(u,v)
                for shift in (.21,.14,.07,.0):
                    xy=(u+shift*dx,v+shift*dy)
                    if shift==0. or wet.covers(Point(xy)):
                        lower=xy
                        break
                points[mark]=(len(p),len(p)+1)
                p.extend([(u,v,top[mark]),(*lower,z_water-.017)])
            pairs.append(points[mark])
        for (a,aa),(b,bb) in zip(pairs,pairs[1:]):
            f.append((a,b,bb,aa))
    return p,f


def court(m,field):
    m.edit(["E-COURT","E-GROUND"],"photo_estimated","site")
    walk=strip([(7.0,15.55),(10.2,17.40),(15.7,19.02),(21.9,21.47),(27.85,25.14)],.87)
    walk=walk.union(strip([(15.7,19.02),(15.72,24.79),(15.55,26.07)],.69))
    m.add("court.inner_paths",field.mesh(walk,.021),"site","paving","support")
    for i,(x,y,h) in enumerate(((13.1,20.35,4.55),(16.91,23.35,4.71),(22.0,22.51,3.90),(24.20,28.22,3.81)),1):
        z=field(x,y)
        palm(m,f"court.reference_palm.{i}",(x,y),z+.004,h,i*.28)
    beds=[
        Polygon([(5.83,17.28),(7.22,16.30),(9.28,17.66),(10.94,18.69),(9.91,20.12),(7.01,19.65)]),
        Polygon([(11.33,19.60),(13.66,20.07),(15.11,21.68),(17.4,22.88),(17.06,24.72),(13.96,24.49),(11.26,22.57)]),
        Polygon([(20.31,22.70),(22.91,23.00),(24.52,25.08),(24.56,28.20),(22.73,28.78),(20.98,26.37)]),
        Polygon([(25.45,26.71),(27.10,25.83),(28.52,26.32),(28.53,28.68),(27.40,29.25),(25.73,28.57)])]
    for i,base in enumerate(beds,1):
        base=base.buffer(.16).difference(walk.buffer(.11)).intersection(COURT.buffer(-.26))
        for j,area in enumerate(polygons(base),1):
            if area.area<.16:
                continue
            edge=area.difference(area.buffer(-.113))
            floor=area.buffer(-.106)
            m.add(f"court.planting_kerb.{i}.{j}",draped_layer(field,edge,-.16,.135),"detail","stone")
            m.add(f"court.planting_bed.{i}.{j}",draped_layer(field,floor,-.11,.064),"site","ground")
    for i,(x,y) in enumerate(((25.81,17.55),(10.1,23.54)),1):
        z=field(x,y)
        m.many(f"court.table_and_umbrella.{i}",[
            ("steel",tube((x,y,z),(x,y,z+2.23),.032,10)),
            ("case",tube((x,y,z+.70),(x,y,z+.755),.49,20)),
            ("fabric",tube((x,y,z+1.94),(x,y,z+2.33),1.02,8,.034))
        ],"furniture")
        for j in range(4):
            a=j*math.pi*.5
            xx,yy=x+.68*math.cos(a),y+.68*math.sin(a)
            zz=field(xx,yy)
            if zz is not None:
                m.instance(f"court.patio_chair.{i}.{j}","class_chair",[xx,yy,zz],a-math.pi*.50,"furniture")


def site(m,field,arc,neighbor):
    d=m.data
    # Near the west boundary we use the physical outline of the retained 387 display patch.
    scope=box(-13.5,-37.2,69.5,49.0)
    surveyed=Polygon(d["frozen_reference"]["lake_shore_uv"])
    beneath=arc.intersection(box(47.95,-16,64.85,18.94)).buffer(.04)
    wet=union([surveyed,beneath]).intersection(scope).difference(MASTER).difference(LAKE_ROOM)
    dry=scope.difference(wet)
    hall_reserved=MASTER.difference(box(-7.25,3.20,-2.59,16.84)).union(LAKE_ROOM)
    passes=strip([(17.875,-36.60),(17.875,-15.05)],2.38)
    land=dry.difference(neighbor).difference(hall_reserved).difference(passes)
    m.edit(["E-GROUND","E-387"],"inferred","site")
    land_mesh=field.mesh(land)
    m.add("site.land_to_shared_edge",land_mesh,"site","ground","support",
          {"replacement_domain":"386 own approach and adjacent strips","neighbor_saved_source":d["frozen_reference"]["neighbor_saved_model_sha256"]})
    m.add("site.south_campus_path",field.mesh(passes,.004),"site","paving","support")
    # Reference-only copy of the unchanged frozen continuation is used for the standalone view.
    context=dry.intersection(neighbor).difference(hall_reserved).difference(passes)
    m.add("context.west_frozen_ground",field.mesh(context),"site","ground",extra={"outside_Campus_Model":True})
    lake_level=9.37
    m.edit(["E-LAKE","E-ORTHO"],"inferred","site")
    m.vol("site.lake_surface_near_386",wet,lake_level-.047,lake_level,"water","water",
          extra={"display_water_z_m":lake_level,"display_candidate":True})
    m.add("site.lakeshore_transition",shore_transition(land_mesh,wet,scope,lake_level),"site","ground",
          extra={"max_lateral_transition_m":.21,"shore_display_candidate":True,"shared_transition_vertices":True})
    plinth_mesh(m,field)
    court(m,field)
    stair=arc_steps(m)
    z=d["arrival"]["upper_stair_z"]
    ux=d["arrival"]["south_entry_uv"][0]
    points=[[ux,y,field(ux,y)+.004] for y in (-34.5,-31.,-28.,-24.,-20.,-17.6,-15.12)]
    m.approach=points+stair+[[ux,-6.80,z],[ux,-4.28,z],[ux,-2.62,z],[ux,-.70,z],[ux,.45,z]]
    for id,x,y,support in (("south_walk",ux,-17.6,"path"),("main_entry",ux,-2.62,"upper"),
                           ("southwest_ground",12.50,-2.03,"land"),("west_wall_foot",-.29,31.9,"land"),
                           ("north_step_foot",8.05,38.70,"land"),
                           ("northeast_outer_foot",33.52,45.11,"land"),
                           ("east_stair_inner_landing",36.64,35.89,"l1"),
                           ("lake_platform_floor",55.27,2.98,"l1")):
        zc=13.98 if support=="upper" else 10.30 if support=="l1" else field(x,y)+(.004 if support=="path" else 0.0)
        m.site_contacts.append({"id":id,"xyz":[x,y,zc],"expected_surface":support})
    return {"lake_level_z_m":lake_level,"water_area_in_patch_m2":wet.area,
            "frozen_lake_area_in_patch_m2":surveyed.intersection(scope).area,
            "standalone_land_patch_m2":land.area,"adjacent_387_overlap_omitted_m2":dry.intersection(neighbor).area,
            "display_terrain_vertex_delta_m":0.0,
            "entry_path_finish_offset_m":.004,
            "west_neighbor_shared_boundary_uv":list(neighbor.exterior.coords),
            "frozen_source_area_cut_to_water_m2":float(beneath.difference(surveyed).area)}

