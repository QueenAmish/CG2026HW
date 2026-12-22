"""Campus surface and four physical approaches with explicit neighboring ownership."""
import gzip
import json
import math
from functools import lru_cache

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as rect, shape
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, transform, unary_union
from shapely.strtree import STRtree
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry_357 import ADJACENT, AIR, INF, LAND, PLAN, Geometry, compatible_poly, direction, vec

SITE = "357 · site and approaches"
NORTH_U = 7.72
NORTH_Z = 11.58
SOUTH_Z = 11.39
NORTH_PROFILE = [(-14.2,9.81),(-11.1,10.18),(-8.35,10.58),(-5.7,11.08),(-3.17,NORTH_Z)]
SOUTH_STATIONS = [(35.38452573874571,40.131607851468445),(34.18,39.71),(32.66,39.18),
                  (31.18,38.74),(29.50,38.09),(28.09,37.17),(27.52,36.72)]


def cubic(t):
    a=min(1.,max(0.,t))
    return a*a*(3.-2.*a)


class NeighborLevel:
    def __init__(self,data,project):
        self.bound=transform(project.uv,shape(data["site_outline_clipped_xy"]))
        rows=np.asarray([[(*project.uv(x,y),z) for x,y,z in pts]
                         for pts in data["saved_site_triangles_xyz"]],float)
        self.base=rows[:,0]
        self.inv=np.linalg.inv(np.transpose(rows[:,1:,:2]-rows[:,:1,:2],(0,2,1)))
        self.height_step=rows[:,1:,2]-self.base[:,2,None]
        self.tree=STRtree([Polygon(row[:,:2]) for row in rows])

    def covering_z(self,p):
        hits=self.tree.query(p,predicate="dwithin",distance=.00015)
        if not len(hits):
            return None
        near=vec((p.x,p.y))
        values=[]
        for idx in hits:
            weights=self.inv[idx]@(near-self.base[idx,:2])
            if min(weights)>=-.04 and sum(weights)<=1.04:
                values.append(float(self.base[idx,2]+weights@self.height_step[idx]))
        return max(values,default=None)

    def near_height(self,p):
        point=nearest_points(p,self.bound.boundary)[1]
        return self.covering_z(point)


class Ground:
    def __init__(self,project):
        self.project=project
        with gzip.open(project.root/"terrain_input.json.gz","rt",encoding="utf8") as source:
            data=json.load(source)
        start=np.asarray(data["vertices"],float)
        self.old_verts=[(*project.uv(x,y),z) for x,y,z in start]
        self.old_faces=data["faces"]
        local=np.asarray(self.old_verts,float)
        tris=local[np.asarray(self.old_faces,int)]
        self.anchor=tris[:,0]
        self.inv=np.linalg.inv(np.transpose(tris[:,1:,:2]-tris[:,:1,:2],(0,2,1)))
        self.delta_z=tris[:,1:,2]-self.anchor[:,2,None]
        with gzip.open(project.root/"neighbor_interface_357.json.gz","rt",encoding="utf8") as stream:
            accepted=json.load(stream)
        self.grade_353=NeighborLevel(accepted["353"],project)
        self.grade_359=NeighborLevel(accepted["359"],project)
        self.south_centerline=LineString(SOUTH_STATIONS)
        self.neighbor353=self.grade_353.bound
        self.neighbor359=self.grade_359.bound
        self.south_seed=float(accepted["353"]["samples"][0]["z"])
        self.north_area=LineString([(NORTH_U,v) for v,z in NORTH_PROFILE]).buffer(2.75)
        self.south_tie_approach=self.south_centerline.buffer(1.19,cap_style="round")
        building=project.shell
        local_extent=building.buffer(5.2,join_style="round")
        local_extent=local_extent.union(self.north_area.buffer(3.55))
        local_extent=local_extent.union(self.south_tie_approach.buffer(1.33))
        # Keep the far terrain owned by the accepted neighbors. The 353 tie has
        # a short below-finish underlap held within controller tolerance.
        connect=self.south_tie_approach.intersection(self.neighbor353)
        local_extent=local_extent.difference(self.neighbor353).union(connect)
        local_extent=local_extent.difference(self.neighbor359)
        self.region=local_extent

    @lru_cache(maxsize=44000)
    def source(self,u,v):
        bary=np.einsum("nij,nj->ni",self.inv,vec((u,v))-self.anchor[:,:2])
        idx=np.flatnonzero((bary.min(axis=1)>=-2.e-7)&(bary.sum(axis=1)<=1.+2.e-7))
        if not len(idx):
            raise ValueError(f"357 outside frozen context {u:.5f}, {v:.5f}")
        i=int(idx[0])
        return float(self.anchor[i,2]+bary[i]@self.delta_z[i])

    def height(self,u,v):
        old=self.source(round(u,7),round(v,7))
        p=Point(u,v)
        target=old
        blend_edge=cubic(self.region.boundary.distance(p)/1.85)
        # The site grading changes from the adjacent upper east side to the
        # lower courtyard. The exposed spatial boundary remains frozen.
        nwidth=cubic(1-(abs(u-NORTH_U)-2.75)/3.25)
        nv=np.asarray(NORTH_PROFILE)
        nh=float(np.interp(v,nv[:,0],nv[:,1]))
        nlong=cubic((v+14.2)/3.0)*cubic((2.0-v)/5.0)
        target+=nwidth*nlong*(nh-target)
        if v<2.0 and abs(u-NORTH_U)<3.99:
            plateau=cubic((v+4.5)/1.35)*cubic((2-v)/2.0)
            target+=plateau*nwidth*(NORTH_Z-target)
        # Cross-graded apron to the southeast court and appliance delivery.
        for xx,yy,zz,r in [(44.59,-6.58,11.75,2.55),(49.12,2.27,11.81,3.48),
                           (27.52,36.72,SOUTH_Z,3.6)]:
            w=cubic(1-math.hypot((u-xx)*.72,v-yy)/r)
            target+=w*(zz-target)
        if self.south_tie_approach.distance(p)<.8:
            station=self.south_centerline.project(p)
            lane=float(np.interp(station,[0.,self.south_centerline.length*.66,self.south_centerline.length],
                                 [self.south_seed-.018,11.045,SOUTH_Z]))
            w=cubic(1-self.south_tie_approach.distance(p)/.8)
            target+=w*(lane-target)
        finish=old+(target-old)*blend_edge
        gap359=self.neighbor359.distance(p)
        if gap359<2.8:
            z359=self.grade_359.near_height(p)
            if z359 is not None:
                finish+=cubic(1-gap359/2.8)*(z359-finish)
        if self.south_tie_approach.distance(p)<.84:
            gap353=self.neighbor353.distance(p)
            if self.neighbor353.covers(p):
                z353=self.grade_353.covering_z(p)
            elif gap353<1.44:
                z353=self.grade_353.near_height(p)
            else:
                z353=None
            if z353 is not None:
                w=cubic(1-gap353/1.44)*cubic(1-self.south_tie_approach.distance(p)/.84)
                finish+=w*(z353-.018-finish)
        return finish

    def make_surface(self,project):
        geo=Geometry()
        grid=.76
        minx,miny,maxx,maxy=self.region.bounds
        paved=self.north_area.union(self.south_tie_approach)
        north_plaza=rect(2.65,-4.45,12.93,1.10)
        east_plaza=rect(46.72,-3.0,49.58,5.90).union(rect(42.15,-7.31,47.07,-5.31))
        paved=unary_union([paved,north_plaza,east_plaza])
        alteration={"cut_volume_m3":0.,"fill_volume_m3":0.,"maximum_cut_m":0.,"maximum_fill_m":0.,
                    "triangles":0,"touches_353_paving_area_m2":round(self.region.intersection(self.neighbor353).area,5),
                    "region_area_m2":round(self.region.area,6),"blend_outer_m":1.85}
        for i in range(math.floor(minx/grid),math.ceil(maxx/grid)):
            for j in range(math.floor(miny/grid),math.ceil(maxy/grid)):
                region=self.region.intersection(rect(i*grid,j*grid,(i+1)*grid,(j+1)*grid))
                if not region.area>1e-6:
                    continue
                for s,mat in [(region.intersection(paved),"paving"),(region.difference(paved),"site")]:
                    for area in compatible_poly(s):
                        for poly in shapely.constrained_delaunay_triangles(area).geoms:
                            if poly.area<1e-7:
                                continue
                            points=list(orient(poly,sign=1).exterior.coords)[:3]
                            heights=[self.height(x,y) for x,y in points]
                            geo.face([(*p,z) for p,z in zip(points,heights)],mat)
                            delta=[z-self.source(round(x,7),round(y,7)) for ((x,y),z) in zip(points,heights)]
                            alteration["maximum_cut_m"]=min(alteration["maximum_cut_m"],*delta)
                            alteration["maximum_fill_m"]=max(alteration["maximum_fill_m"],*delta)
                            alteration["cut_volume_m3"]+=poly.area*sum(min(0,p) for p in delta)/3
                            alteration["fill_volume_m3"]+=poly.area*sum(max(0,p) for p in delta)/3
                            alteration["triangles"]+=1
        alteration["seam_control_353_saved_z_m"]=self.south_seed
        alteration["method"]="Triangle integral of signed vertex deltas. Frozen terrain is held at the perimeter except where accepted neighbor meshes control the merge."
        project.site_record.update(alteration)
        terrain=project.add("grade.edited.triangulated",geo,"site",SITE,source=(LAND,PLAN,ADJACENT,INF),
                            walk="support",level="SITE")
        self.tree=BVHTree.FromPolygons([terrain.matrix_world@v.co for v in terrain.data.vertices],
                                      [list(p.vertices) for p in terrain.data.polygons],all_triangles=True)

    def mesh_z(self,u,v):
        x,y,_=self.project.xyz(u,v,0)
        p=self.tree.ray_cast(Vector((x,y,40)),Vector((0,0,-1)),55)[0]
        if p is None:
            raise RuntimeError(f"No display terrain beneath {u:.3f}, {v:.3f}")
        return float(p.z)

    def add_presentation_context(self,project):
        # Crop the inspection reference where actual display triangles already exist.
        altered=self.region
        context=Geometry()
        for n,tri in enumerate(self.old_faces):
            coords=[self.old_verts[i] for i in tri]
            pg=Polygon([p[:2] for p in coords]).difference(altered)
            for poly in compatible_poly(pg):
                for a in shapely.constrained_delaunay_triangles(poly).geoms:
                    pts=list(orient(a,sign=1).exterior.coords)[:3]
                    context.face([(u,v,float(self.anchor[n,2]+(self.inv[n]@(vec((u,v))-self.anchor[n,:2]))@self.delta_z[n])-.005)
                                  for u,v in pts],"site")
        project.add("display.context.unedited",context,"reference","357 · off-building survey context",outside=True)


def entry_steps(project,key,wall,axis,enter,halfspan,platform,dz,count,tread):
    """Build true slab, nosings and individual treads back to the threshold plane."""
    grade=project.z["L1"]
    g=Geometry()
    drip=Geometry()
    d=vec(axis)
    move=vec(enter)
    toward=vec((-d[1],d[0]))
    orientation=float(np.dot(move,toward))
    inside=lambda a,b: tuple(sorted((orientation*a,orientation*b)))
    base=grade-dz
    p=vec(wall)
    a,b=inside(-platform,.018)
    g.run(p,d,-halfspan,halfspan,a,b,grade-.244,grade,"stone")
    positions=[]
    for k in reversed(range(count)):
        z=grade-k*dz/count
        first=platform+k*tread
        span=inside(-first-tread,-first)
        g.run(p,d,-halfspan,halfspan,*span,base-.2,z,"stone")
        sa,sb=inside(-first-tread+.018,-first-tread+.041)
        drip.run(p,d,-halfspan+.075,halfspan-.075,sa,sb,z-.043,z-.038,"deep")
        center=p-move*(first+tread*.5)
        positions.append((*center,z))
    point=p-move*(platform+count*tread+.19)
    positions.extend([(*(p-move*(platform*.64)),grade),(*(p-move*.43),grade),(*(p+move*.63),grade)])
    project.add(f"{key}.treads.and.landings",g,"stair",SITE,source=(PLAN,AIR,INF),state="photo_estimated" if key=="north" else "inferred",
                walk="support",level="SITE",anchor=0 if key=="north" else None)
    project.add(f"{key}.tread.nosings",drip,"trim",SITE,source=(PLAN,INF),level="SITE")
    return point,positions


def main_canopy(project,ground):
    poly=Polygon(project.plan["canopy_north_uv"])
    z=project.z["north_canopy_underside"]
    g=Geometry()
    g.prism(poly,z,z+.263,"beam")
    ridge=poly.buffer(.095,join_style="mitre").difference(poly.buffer(-.105,join_style="mitre"))
    g.prism(ridge,z+.185,z+.323,"stone")
    drip=poly.buffer(.048,join_style="mitre").difference(poly.buffer(-.046,join_style="mitre"))
    g.prism(drip,z-.076,z-.018,"deep")
    project.add("north.real.canopy.slab.drip.and.coping",g,"roof",SITE,source=(PLAN,AIR,INF),
                state="photo_estimated",walk="obstacle",level="SITE",anchor=3)
    for i,(u,v) in enumerate([(3.66,-2.67),(11.57,-2.78)]):
        h=ground.mesh_z(u,v)
        g=Geometry()
        g.box(u-.29,v-.28,u+.29,v+.28,h-.045,h+.18,"stone")
        g.box(u-.205,v-.217,u+.205,v+.217,h+.18,z-.115,"plaster")
        g.box(u-.247,v-.247,u+.247,v+.247,z-.115,z+.004,"beam")
        project.add(f"north.entry.post.{i+1}",g,"column",SITE,source=(PLAN,AIR,INF),state="photo_estimated",
                    walk="obstacle",level="SITE")
        project.contact(f"north_canopy_post_{i+1}",u-.32,v,ground.mesh_z(u-.32,v))
    lights=Geometry()
    for u in [5.54,7.73,9.99]:
        lights.box(u-.41,-1.26,u+.41,-1.14,z-.046,z,"frame")
        lights.box(u-.38,-1.25,u+.38,-1.15,z-.052,z-.046,"light")
    project.add("north.canopy.soffit.lights",lights,"equipment",SITE,source=(PLAN,AIR,INF),level="SITE")


def build_site(project):
    ground=Ground(project)
    ground.make_surface(project)
    ground.add_presentation_context(project)
    z=project.z["L1"]
    main_canopy(project,ground)
    foot,steps=entry_steps(project,"north",(7.72,.802),(1.,0.),(0.,1.),3.63,2.59,z-NORTH_Z,4,.345)
    path=[(NORTH_U,v,ground.mesh_z(NORTH_U,v)) for v in [-12.4,-10.7,-8.9,-7.34,-5.75,-4.32,-3.35]]
    path.extend(steps)
    path.extend([(7.72,2.73,z),(7.72,4.43,z),(7.72,5.24,z),(6.055,5.25,z),(6.055,5.07,z)])
    project.route("campus_road_main_north_L1", "L1",path,.21)
    project.contact("north_first_tread",*steps[0])
    for name,u,v in [("west_foot",2.98,9.0),("north_foot",21.0,.649),("east_foot",46.805,15.0),
                     ("south_foot",39.35,36.82)]:
        project.contact(name,u,v,ground.mesh_z(u,v))

    a,b=project.plan["shell_uv"][12:14]
    d=direction(a,b)
    wall=vec(a)+(vec(b)-vec(a))*((27.20-a[0])/(b[0]-a[0]))
    enter=(-d[1],d[0])
    south_foot,south_steps=entry_steps(project,"south",wall,d,enter,1.71,1.23,z-SOUTH_Z,5,.322)
    lane=[(*xy,ground.mesh_z(*xy)) for xy in SOUTH_STATIONS]
    lane.append((*south_foot,ground.mesh_z(*south_foot)))
    lane.extend(south_steps)
    lane.extend([(27.20,30.21,z),(27.20,24.75,z),(27.2,18.93,z)])
    project.route("353_shared_court_south_to_L1","L1",lane,.19)
    project.contact("353_shared_pavement",*lane[0])
    project.contact("south_first_tread",*south_steps[0])

    f,nest=entry_steps(project,"northeast_service",(44.59,-5.35),(1.,0.),(0.,1.),1.47,.48,.51,3,.288)
    project.contact("northeast_first_tread",*nest[0])
    receiving=[(44.59,-7.62,ground.mesh_z(44.59,-7.62)),(*f,ground.mesh_z(*f)),
               *nest,(44.59,-3.78,z),(44.25,-2.76,z)]
    project.route("northeast_service_receiving_L1","L1",receiving,.17)
    f,east=entry_steps(project,"east_service",(46.72,2.28),(0.,1.),(-1.,0.),1.39,.47,.45,3,.287)
    project.contact("east_first_tread",*east[0])
    staff=[(49.16,2.28,ground.mesh_z(49.16,2.28)),(*f,ground.mesh_z(*f)),*east,
           (45.57,2.28,z),(44.57,2.28,z)]
    project.route("east_service_court_to_staff_L1","L1",staff,.17)
    return ground

