"""Local entrance landings, restrained grade patches, actual edge and profile quantities."""

import gzip
import json
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

from martin_common import (HERE, Hall, HeightField, L1_FLOOR_DEPTH, SOUTH_DOOR_WIDTH, SOUTH_SILL_ID,
                           SOUTH_SILL_Y, WALL, XW, XE, YS, YN, Z,
                           cuboid, eased_box, loft, mesh_on_ground, polygonal, prism, read, tube, write)


DOMAIN=box(-35.1,-13.52,31.4,30.2)
WALL_PLAN=box(XW-.002,YS-.002,XE+.002,YN+.002)
FROZEN_ID="V01/校园显示地形"


class Porch:
    def __init__(self, hall, key, x, wall, sign, landing, width, count, rise, depth, sources):
        self.hall,self.key,self.x,self.y,self.sign=hall,key,x,wall,sign
        self.landing,self.width,self.count,self.rise,self.depth=landing,width,count,rise,depth
        self.sources=sources
        self.floor=Z["L1"]
        self.run=landing+count*depth
        self.toe=wall+sign*self.run
        self.ground=self.floor-count*rise

    def world_y(self,t):
        return self.y+self.sign*t

    def box_at(self, a,b,side=0):
        s,t=sorted((self.world_y(a),self.world_y(b)))
        return box(self.x-self.width/2-side,s,self.x+self.width/2+side,t)

    def mesh(self):
        hall=self.hall
        down=min(self.ground-.72,18.70)
        series=hall.group(f"site.{self.key}.treads","stair",self.sources,state="photo_estimated",level="site",walk="support")
        land=self.box_at(-(WALL-.008),self.landing)
        surface=land
        if self.key=="south_main":
            sill=box(-SOUTH_DOOR_WIDTH/2,SOUTH_SILL_Y[0],SOUTH_DOOR_WIDTH/2,SOUTH_SILL_Y[1])
            surface=land.difference(sill)
            hall.add(SOUTH_SILL_ID,"stone",prism(sill,self.floor-L1_FLOOR_DEPTH,self.floor),"floor",
                     ("MT-S1","MT-PRESS"),state="inferred",level="L1",walk="support",
                     notes="石门槛和外踏台、室内楼板齐平对接。展示接缝位置与厚度为推定。")
        series("stone",prism(surface,down,self.floor))
        for n in range(1,self.count+1):
            a=self.landing+(n-1)*self.depth
            b=self.landing+n*self.depth
            z=self.floor-n*self.rise
            outline=self.box_at(a,b)
            series("stone",prism(outline,down,z))
            if n<self.count:
                y=self.world_y(b-.014)
                series("trim",tube([(self.x-self.width/2+.03,y,z-.019),(self.x+self.width/2-.03,y,z-.019)],.013,11),True)
        return unary_union([land,self.box_at(self.landing,self.run)])

    def stairs_to_entry(self):
        p=[(self.x,self.world_y(self.run+.28),self.ground)]
        for k in range(self.count,0,-1):
            p.append((self.x,self.world_y(self.landing+(k-.52)*self.depth),self.floor-self.rise*k))
        p.append((self.x,self.world_y(self.landing*.57),self.floor))
        p.append((self.x,self.world_y(.053),self.floor))
        return p

    def wings(self):
        if self.key=="north_main":
            return self.north_step_edges()
        rail_width=.466
        collection=self.hall.group(f"site.{self.key}.returns","foundation",self.sources,
                                   state="photo_estimated",level="site",walk="obstacle")
        terminal=self.hall.group("site.south_main.square_terminal_piers","foundation",("MT-S1","MT-S2"),
                                 state="photo_estimated",level="site",walk="obstacle",
                                 notes="2026 年南阶近照中的带圆钝石压顶方墩，尺寸为照片估计。")
        lower_footprints=[]
        for side in (-1,1):
            inner=self.x+side*self.width/2
            outer=inner+side*rail_width
            low,high=sorted((inner,outer))
            a,b=sorted((self.world_y(-.025),self.world_y(self.run+.24)))
            z0=self.floor+.886
            z1=self.ground+.68
            profile=Polygon((((self.world_y(-.025)),min(self.ground-.45,18.95)),
                             (self.world_y(self.run+.24),min(self.ground-.45,18.95)),
                             (self.world_y(self.run+.24),z1),
                             (self.world_y(self.landing),z0),(self.world_y(-.025),z0)))
            collection("brick",prism(profile,low,high,"yz"))
            lower_footprints.append(box(low,a,high,b))
            ramp=Polygon(((self.world_y(-.05),z0-.045),(self.world_y(self.landing),z0-.045),
                          (self.world_y(self.run+.28),z1-.061),(self.world_y(self.run+.28),z1+.042),
                          (self.world_y(self.landing),z0+.065),(self.world_y(-.05),z0+.065)))
            collection("stone",prism(ramp,low-.038,high+.038,"yz"))
            cx=(low+high)*.5
            cy=self.world_y(self.run+.13)
            bottom=self.ground-.186
            terminal("stone",eased_box(cx-.298,cy-.273,cx+.298,cy+.273,bottom,z1+.071,.025))
            terminal("stone",eased_box(cx-.323,cy-.303,cx+.323,cy+.303,bottom,bottom+.13,.021))
            terminal("trim",eased_box(cx-.337,cy-.309,cx+.337,cy+.309,z1+.061,z1+.136,.023))
            terminal("stone",eased_box(cx-.309,cy-.287,cx+.309,cy+.287,z1+.126,z1+.177,.027))
            panel=box(cx-.228,bottom+.206,cx+.228,z1+.002)
            inset=panel.buffer(-.025,join_style=2)
            terminal("trim",prism(panel.difference(inset),cy-.277,cy-.270,"xz"))
            rolls=[]
            for rz,w in ((.170,.289),(.192,.285),(.218,.271),(.245,.222),(.261,.142),(.265,.059)):
                loop=[]
                for a in np.linspace(0,math.tau,40,endpoint=False):
                    co,si=math.cos(a),math.sin(a)
                    loop.append((cx+math.copysign(w*abs(co)**.44,co),
                                 cy+math.copysign(w*.92*abs(si)**.44,si),z1+rz))
                rolls.append(loop)
            terminal("stone",loft(rolls),True)
            lower_footprints.append(box(cx-.323,cy-.303,cx+.323,cy+.303))
        return unary_union(lower_footprints)

    def north_step_edges(self):
        width=.133
        stone=self.hall.group("site.north_main.plain_low_edges","foundation",self.sources,
                              state="photo_estimated",level="site",walk="obstacle",
                              notes="北面实拍的素石踏面边缘。每段贴临踏面顺阶下落。")
        feet=[]
        down=min(self.ground-.426,19.12)
        stations=[(-.018,self.landing,self.floor)]+[
            (self.landing+(n-1)*self.depth,self.landing+n*self.depth,self.floor-n*self.rise)
            for n in range(1,self.count+1)]
        for direction in (-1,1):
            x=self.x+direction*self.width/2
            x0,x1=sorted((x,x+direction*width))
            for a,b,z in stations:
                y0,y1=sorted((self.world_y(a),self.world_y(b)))
                shape=box(x0,y0,x1,y1)
                stone("stone",prism(shape,down,z+.031))
                feet.append(shape)
        return unary_union(feet)


def load_field(hall):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        data=json.load(stream)
    return HeightField(np.asarray([hall.local(p) for p in data["vertices"]]),[],data["faces"],{})


def grade(value):
    p=max(0.,min(1.,value))
    return p*p*(3-2*p)


def smooth5(value):
    """Pinned value, first derivative and curvature at both transition boundaries."""
    p=max(0.,min(1.,value))
    return p*p*p*(10.0+p*(6.0*p-15.0))


class GradePatch:
    def __init__(self, porch, x_pad, front, fade_x, fade_y):
        self.porch=porch
        self.x_pad=x_pad
        self.y_core=max(front,.50)
        self.fade_x,self.fade_y=fade_x,fade_y

    def weight(self,x,y):
        p=self.porch
        h=max(0.,abs(x-p.x)-(p.width/2+self.x_pad))
        northdist=(y-p.toe)*p.sign
        vertical=max(0.,northdist-self.y_core,-northdist-(p.run+.11))
        return (1-grade(h/self.fade_x))*(1-grade(vertical/self.fade_y))


class NorthApron:
    """One surface for the lower rear landing and its westward approach."""

    def __init__(self, north, field):
        self.porch=north
        self.lane_x=-8.84
        self.lane_y=north.toe+.557
        self.west_z=field.z_mapping((self.lane_x,self.lane_y))[0]
        self.high_side_lock_y=north.toe+2.78

    def elevation(self,x,y,z):
        p=self.porch
        # Blend longitudinally from the north landing to the original terrain at the west station.
        grade_x=smooth5((-x-1.05)/(-self.lane_x-1.05))
        landing_z=p.ground+(self.west_z-p.ground)*grade_x
        # One shoulder, varying its southern reach smoothly, avoids competing terrain blends.
        shoulder_x=smooth5((-x-1.65)/4.05)
        back_limit=(p.y-.06)+(self.lane_y-.66-(p.y-.06))*shoulder_x
        inner_alpha=smooth5((y-back_limit+1.38)/1.38)
        outer_alpha=1-smooth5((y-(p.toe+.68))/2.10)
        east_alpha=1-smooth5((x-2.09)/2.76)
        west_alpha=smooth5((x-self.lane_x+.94)/.94)
        alpha=inner_alpha*outer_alpha*east_alpha*west_alpha
        return z+(landing_z-z)*alpha


def subdivision(source, steps):
    points=source["vertices"]
    out=[]; tris=[]; lookup={}
    def add(v):
        key=tuple(round(float(x),8) for x in v)
        if key not in lookup:
            lookup[key]=len(out)
            out.append(key)
        return lookup[key]
    for i,j,k in source["faces"]:
        a,b,c=(np.array(points[p],dtype="float64") for p in (i,j,k))
        que=[(a,b,c)]
        for _ in range(steps):
            work=[]
            for p,q,r in que:
                pq,qr,rp=(p+q)*.5,(q+r)*.5,(r+p)*.5
                work.extend(((p,pq,rp),(pq,q,qr),(rp,qr,r),(pq,qr,rp)))
            que=work
        for p,q,r in que:
            face=tuple(add(v) for v in (p,q,r))
            if len(set(face))==3:
                tris.append(face)
    return out,tris


def integrated_signed(q):
    """Area times the mean below/above a linear delta field, split at its zero contour."""
    def sign_clip(sign):
        poly=[]
        for a,b in zip(q,[*q[1:],q[0]]):
            va=sign*a[2];vb=sign*b[2]
            if va>0:
                poly.append(a)
            if (va>0)!=(vb>0):
                frac=va/(va-vb)
                poly.append((a[0]+frac*(b[0]-a[0]),a[1]+frac*(b[1]-a[1]),0.0))
        if len(poly)<3:
            return 0.0
        a=poly[0]
        return sum(abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/6 *
                   (abs(a[2])+abs(b[2])+abs(c[2])) for b,c in zip(poly[1:],poly[2:]))
    return sign_clip(1),sign_clip(-1)


def west_forecourt(hall,field,side):
    """The short photographed stair reaches a defined ledge and a separate display slope."""
    ledge=box(side.x-1.06,side.toe-1.57,side.x+.99,side.toe)
    ramp=box(side.x+.99,side.toe-1.48,-14.76,side.toe-.16)
    p=side.ground
    lo=18.64
    x0,y0,x1,y1=ramp.bounds
    b1,b2=(field.z_mapping((x1,y0))[0],field.z_mapping((x1,y1))[0])
    vertices=[(x0,y0,lo),(x1,y0,lo),(x1,y1,lo),(x0,y1,lo),
              (x0,y0,p),(x1,y0,b1),(x1,y1,b2),(x0,y1,p)]
    faces=[(3,2,1,0),(4,5,6),(4,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    attrs=dict(state="inferred",level="site",walk="support",
               notes="西小门的现场短阶与显示场地高差通过有支承的前坪和窄坡道联系")
    hall.add("site.west_side.forecourt_ledge","paved",prism(ledge,lo,p),"site",("MT-W1",FROZEN_ID),**attrs)
    hall.add("site.west_side.forecourt_slope","stone",{"vertices":vertices,"faces":faces},"site",("MT-W1",FROZEN_ID),**attrs)
    rail=hall.group("site.west_side.ledge_stone_joint","detail",("MT-W1",FROZEN_ID),state="inferred",level="site")
    a=ledge.bounds
    rail("trim",tube([(a[0]+.031,a[3]-.03,p-.124),(a[0]+.031,a[1]-.014,p-.124),
                       (a[2]-.011,a[1]-.014,p-.124)],.031,11),True)
    for y in (y0,y1):
        n=b1 if y==y0 else b2
        rail("trim",tube([(x0+.025,y+(.005 if y==y1 else -.005),p-.134),
                           (x1-.025,y+(.005 if y==y1 else -.005),n-.134)],.018,9),True)
    native=field.z_mapping(((x0+x1)/2,(y0+y1)/2))[0]
    h=(p+(b1+b2)*.5)*.5
    return unary_union([ledge,ramp]),{"terrace_plan_area_m2":float(ledge.area),"ramp_plan_area_m2":float(ramp.area),
              "ramp_length_m":x1-x0,"ramp_fall_m":p-(b1+b2)*.5,
              "middle_display_support_height_difference_m":h-native,
              "geometry_role":"raised display masonry and footpath; reported terrain cuts/fills exclude this structural infill"}


def terrain_edge(hall,verts):
    x0,y0,x1,y1=DOMAIN.bounds
    for axis,cap,direction in ((1,y0,1),(0,x1,1),(1,y1,-1),(0,x0,-1)):
        v=sorted({tuple(a) for a in verts if abs(a[axis]-cap)<.000003},key=lambda p:direction*p[1-axis])
        if len(v)<2:
            continue
        pts=[p for x,y,z in v for p in ((x,y,18.075),(x,y,z))]
        fs=[(i,i+2,i+3,i+1) for i in range(0,len(pts)-2,2)]
        if axis==0:
            fs=[tuple(reversed(r)) for r in fs]
        hall.add(f"site.preview_section_edge.{axis}.{cap:.2f}","site",{"vertices":pts,"faces":fs},"site_edge",
                 (FROZEN_ID,),state="inferred",level="site",notes="展示场地截边，区域集成时使用顶面替换界线")


def terrain_and_entries(hall):
    field=load_field(hall)
    south=Porch(hall,"south_main",0.,YS,-1,.96,4.05,7,.164,.285,("MT-S1","MT-S2","MT-WALK",FROZEN_ID))
    north=Porch(hall,"north_main",0.,YN,1,.66,3.66,6,.132,.282,("MT-N1","MT-N2",FROZEN_ID))
    side=Porch(hall,"west_side",-23.75,YS,-1,.73,1.39,4,.156,.283,("MT-W1","MT-DOC1","MT-WALK",FROZEN_ID))
    portals=(south,north,side)
    obstacles=[]
    for porch in portals:
        obstacles.append(porch.mesh())
        if porch is not side:
            obstacles.append(porch.wings())
    constructed,structural_stats=west_forecourt(hall,field,side)
    obstacles.append(constructed)
    holes=unary_union([WALL_PLAN,*obstacles])
    visible=polygonal(DOMAIN.difference(holes))
    # Caps and collars are individual, with no across-facade blanket levelling.
    south_patch=GradePatch(south,1.80,1.03,3.05,4.03)
    north_patch=NorthApron(north,field)
    roads=[]
    for r in hall.campus["nearby_roads"]:
        geo=shape(r["geometry_local"])
        points=[hall.local([x,y,0.])[:2] for x,y in geo.coords]
        roads.append(LineString(points).intersection(DOMAIN.buffer(4.)))
    roads=unary_union([r for r in roads if not r.is_empty])

    west_lane_y=north_patch.lane_y
    west_lane_x=north_patch.lane_x
    west_lane_start=north_patch.west_z

    def placement(x,y, raw):
        front=raw+(south.ground-raw)*south_patch.weight(x,y)
        return north_patch.elevation(x,y,front)

    pieces=[visible]
    old_mesh=mesh_on_ground(field,pieces)
    nodes,faces=subdivision(old_mesh,4)
    changed=[(x,y,placement(x,y,z)) for x,y,z in nodes]
    delta=[h[2]-g[2] for g,h in zip(nodes,changed,strict=True)]
    volume_up=volume_down=0.0
    site_faces=[]; pave_faces=[]
    for face in faces:
        a,b,c=(changed[i] for i in face)
        if abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))<1e-10:
            continue
        f,d=integrated_signed([(nodes[i][0],nodes[i][1],delta[i]) for i in face])
        volume_up+=f
        volume_down+=d
        x=(a[0]+b[0]+c[0])/3
        y=(a[1]+b[1]+c[1])/3
        p=Polygon((a[:2],b[:2],c[:2])).centroid
        on_gate=any(abs(x-v.x)<(v.width/2+1.25) and -1.2<(y-v.toe)*v.sign<1.62 for v in portals)
        on_gate|=west_lane_x<x<.7 and abs(y-west_lane_y)<.58
        (pave_faces if on_gate or roads.distance(p)<1.42 else site_faces).append(face)
    hall.add("site.context.mesh","site",{"vertices":changed,"faces":site_faces+pave_faces},"site",
             (FROZEN_ID,"MT-N1","MT-W1","MT-S1"),state="inferred",level="site",walk="support",smooth=True)
    hall.rows["site.context.mesh"]["materials"]=["site","paved"]
    hall.rows["site.context.mesh"]["face_materials"]=[0]*len(site_faces)+[1]*len(pave_faces)
    terrain_edge(hall,changed)
    new_field=HeightField(np.asarray(changed),[],site_faces+pave_faces,{})

    def rd(x,y):
        return (x,y,new_field.z_mapping((x,y))[0])

    for code,x,y in (("southwest",XW-.18,YS-.174),("southeast",XE+.233,YS-.178),
                     ("northwest",XW-.191,YN+.178),("northeast",XE+.223,YN+.17),
                     ("front_approach",0.,south.toe-.42),("back_approach",0.,north.toe+.48)):
        hall.contact(code,rd(x,y))
    hall.contact("west_step_approach",(side.x,side.toe-.501,side.ground))
    for porch in portals:
        foot=porch.world_y(porch.run+.48)
        fx,fy,h=(porch.x,foot,side.ground) if porch is side else rd(porch.x,foot)
        porch.route=[(fx,fy,h),*porch.stairs_to_entry()[1:]]
    north.route=[rd(float(x),west_lane_y) for x in np.linspace(west_lane_x,0,13)]+north.route
    outer_route=[rd(0.,y) for y in (-6.6,-5.8,-4.9,-4.1,-3.35,-2.83)]
    south.route=outer_route+south.route
    plans=[]
    for p in portals:
        coordinates=[]
        for d in np.linspace(-.36,6.6,53):
            y=p.toe+p.sign*d
            old=field.z_mapping((p.x,y))[0]
            v=placement(p.x,y,old)
            coordinates.append({"distance_from_toe_m":float(d),"original_display_z_m":old,"proposed_display_z_m":v})
        plans.append({"entry":p.key,"thresh_z_m":p.floor,"toe_z_m":p.ground,"rises":p.count,
                      "toe_local_v_m":p.toe,"tread_run_m":p.depth,
                      "threshold_photo_approx_m":None,"section":coordinates})
    northern_road=next((r for r in hall.campus["nearby_roads"] if r["osm_id"]=="way/301016533"),None)
    road_checks=[]
    if northern_road:
        coordinates=shape(northern_road["geometry_local"]).coords
        local=LineString([hall.local([x,y,0.])[:2] for x,y in coordinates]).intersection(DOMAIN)
        if local.geom_type=="LineString" and not local.is_empty:
            for x,y in local.segmentize(.3).coords:
                base=field.z_mapping((x,y))[0]
                revised=placement(x,y,base)
                road_checks.append({"local_xy_m":[x,y],"frozen_z_m":base,"adjusted_z_m":revised,"difference_m":revised-base})
    lane_samples=[]
    for q in np.linspace(west_lane_x,0,99):
        x=float(q)
        z0=field.z_mapping((x,west_lane_y))[0]
        z1=rd(x,west_lane_y)[2]
        lane_samples.append({"local_x_m":x,"frozen_z_m":z0,"adjusted_z_m":z1})
    write(HERE/"入口接地与数量.json",{"state":"display_inference","method":"one bounded C2 rear apron on conformingly subdivided frozen digital terrain",
          "east_and_west_outer_edges_unchanged":True,
          "north_fade_ends_before_road_center":north_patch.high_side_lock_y,
          "north_road_preserved_max_height_delta_m":max((abs(q) for v,q in zip(nodes,delta,strict=True)
                                                          if v[1]>=north_patch.high_side_lock_y),default=0.),
          "frozen_north_road_axis":{ "osm_id":"way/301016533","sample_count":len(road_checks),
               "max_delta_m":max((abs(q["difference_m"]) for q in road_checks),default=None),"stations":road_checks},
          "terrain_refinement": "all clipped triangles subdivided four times with shared edge vertices",
          "cross_section_positions":plans,"volume_cut_m3":volume_down,"volume_fill_m3":volume_up,
          "west_raised_masonry_approach":structural_stats,
          "north_recess_lateral_walk": {"side":"west", "length_m":abs(west_lane_x),
              "old_ground_start_z_m":west_lane_start,"north_door_landing_z_m":north.ground,
              "route_local_y_m":west_lane_y,"nominal_width_m":1.06,
              "station_pts_xyz_m":[list(p) for p in north.route[:13]],"section":lane_samples,"evidence_state":"inferred"},
          "max_cut_m":-min(delta),"max_fill_m":max(delta),
          "max_edge_roundtrip_m":max(abs(placement(x,y,z)-z) for x,y,z in nodes
                                      if DOMAIN.boundary.distance(Point(x,y)) < .000001),
          "campus_replacement_mask_local":mapping(DOMAIN),"unmodified_plan_role":"frozen footprint preserved in campus_input.json"})
    return {o.key:o for o in portals}
