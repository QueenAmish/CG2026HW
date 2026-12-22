"""Native-grade apron, separately retained B1 outdoor court and campus edge."""

import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from circulation_496 import ramp_guard, stair_flight
from geometry_496 import Parts, inside
from interior_496 import dining_table, register, register_room_path


PLOT = (-18.0,-12.35,34.65,49.60)
UPPER_ENTRY_V = 45.21
ENTRY_APRON_Z = 13.865
PATIO = (4.0,-5.75,22.9,.20)
PATIO_STAIR = (17.2,-10.10,20.26,-5.75)
SOURCES = ["496-GRADE","496-CAD24","496-SAT","V01/校园显示地形"]


def segment_additions(a,b,step):
    n=math.ceil((b-a)/step)
    return [a+(b-a)*i/n for i in range(n+1)]


def box_area(box,u,v):
    return box[0] < u < box[2] and box[1] < v < box[3]


class Site:
    def __init__(self,builder,data):
        self.builder=builder
        self.building=builder.design["projections"]["L1"]
        self.z=builder.floors
        self.native=BVHTree.FromPolygons([Vector(p) for p in data["vertices"]],data["faces"],all_triangles=True)
        a,b=builder.design["entry"]["main_candidate"]["canopy_u"]
        self.apron=(a+.02,43.50,b-.02,UPPER_ENTRY_V)
        self.step_upper=self.ground(18.73,PATIO_STAIR[1])

    def ground(self,u,v):
        x,y,_=self.builder.world((u,v,0))
        ray=self.native.ray_cast(Vector((x,y,55)),Vector((0,0,-1)),54.)[0]
        if ray is None:
            raise ValueError(f"No frozen ground at local {(u,v)}")
        return float(ray.z)

    def adjusted(self,u,v):
        height=self.ground(u,v)
        a,_,b,_=self.apron
        along=max(0,min(1.,(u-a+.85)/.85,(b+.85-u)/.85))
        apron=max(0,min(1.,(47.15-v)/(47.15-UPPER_ENTRY_V),(v-43.45)/.40))
        weight=along*apron
        return (1-weight)*height+weight*ENTRY_APRON_Z

    def mesh(self):
        u0,v0,u1,v1=PLOT
        bounds=[self.apron,PATIO,PATIO_STAIR]
        xs=sorted({*segment_additions(u0,u1,.67),*(p[0] for p in self.building),
                   *(b[j] for b in bounds for j in (0,2)),27.82,33.6})
        ys=sorted({*segment_additions(v0,v1,.67),*(p[1] for p in self.building),
                   *(b[j] for b in bounds for j in (1,3)),46.02,48.76})
        index={}
        vertices,faces,materials=[],[],[]
        cut=fill=0.

        def locate(i,j):
            key=(i,j)
            if key not in index:
                index[key]=len(vertices)
                vertices.append((xs[i],ys[j],self.adjusted(xs[i],ys[j])))
            return index[key]

        for i in range(len(xs)-1):
            for j in range(len(ys)-1):
                u,v=(xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2
                area=(xs[i+1]-xs[i])*(ys[j+1]-ys[j])
                if box_area(PATIO,u,v) or box_area(PATIO_STAIR,u,v):
                    change=(self.z["B1"] if v>PATIO[1] else
                            self.z["B1"]+(self.step_upper-self.z["B1"])*(PATIO[1]-v)/(PATIO[1]-PATIO_STAIR[1]))-self.ground(u,v)
                    cut+=max(-change,0.)*area
                    continue
                if box_area(self.apron,u,v):
                    change=ENTRY_APRON_Z-self.ground(u,v)
                    cut+=max(-change,0.)*area
                    fill+=max(change,0.)*area
                    continue
                if inside(u,v,self.building):
                    continue
                delta=self.adjusted(u,v)-self.ground(u,v)
                cut+=max(-delta,0.)*area
                fill+=max(delta,0.)*area
                a,b,c,d=locate(i,j),locate(i+1,j),locate(i+1,j+1),locate(i,j+1)
                faces += [(a,b,c),(a,c,d)]
                finish="ground"
                if v>43.5 or u>24.3 or v<.2:
                    finish="road" if 46.02<v<48.76 or 27.82<u<33.6 else "paving"
                materials.extend((finish,finish))
        parts=Parts()
        parts.mesh(vertices,faces,"paving")
        parts.materials=materials
        self.builder.add("496.Site.LocalFrozenGradeDisplay",parts,"site","site","inferred",SOURCES,walk="support")
        return {"cut_m3_midpoint_approx":round(cut,3),"fill_m3_midpoint_approx":round(fill,3),
                "scope":"室外显示补片中点积分含 B1 露台和外部梯。室内开挖排除。冻结高程保留。",
                "surface_extent_metric_uv_m":list(PLOT),"grid_spacing_max_m":.67}


def build_footings(builder,site):
    z=builder.floors
    profile=Parts()
    plan=builder.design["projections"]["L1"]
    for a,b in zip(plan,plan[1:]+plan[:1]):
        if a[1]==b[1]:
            v=a[1]
            low,high=sorted((a[0],b[0]))
            if v==.20:
                for p,q in ((low,4.0),(22.9,high)):
                    profile.box(p,v,12.70,q,v+.23,z["L1"],"plinth")
                continue
            r0,r1=sorted((v,v+(.245 if a[0]<b[0] else -.245)))
            profile.box(low,r0,12.87,high,r1,z["L1"],"plinth")
        else:
            u=a[0]
            low,high=sorted((a[1],b[1]))
            r0,r1=sorted((u,u+(.245 if a[1]>b[1] else -.245)))
            profile.box(r0,low,12.87,r1,high,z["L1"],"plinth")
    for u,v in ((-10.95,19.1),(-10.95,41.6),(2.54,1.0),(23.67,1.05),(23.65,42.98)):
        profile.box(u-.22,v-.21,12.85,u+.22,v+.21,z["L1"],"plinth")
    builder.add("496.Site.FootingsAndWallBase",profile,"site","foundation","inferred",SOURCES,walk="obstacle")


def north_entry(builder,site):
    a,_,b,_=site.apron
    z=builder.floors["L1"]
    platform=Parts()
    platform.box(a,43.22,z-.27,b,44.57,z,"paving")
    steps=stair_flight(platform,a,b,UPPER_ENTRY_V,44.57,ENTRY_APRON_Z,z,2,"paving")
    builder.add("496.Site.NorthThresholdApronTwoRisers",platform,"site","entry_stair","photo_estimated",
                ["496-ENTRY19","496-DAY23","496-WALK21","496-GRADE"],level="L1",walk="both")
    strips=Parts()
    for _,v,h in steps:
        fore=v+.136
        strips.box(a+.016,fore-.019,h-.005,b-.016,fore+.019,h+.002,"band")
    builder.add("496.Site.NorthNosingBands",strips,"site","entry_trim","photo_estimated",
                ["496-ENTRY19","496-DAY23"],level="L1",walk="support")
    u=builder.design["entry"]["main_candidate"]["local_u_center"]
    coords=[(u,47.26,site.adjusted(u,47.26)),(u,46.02,site.adjusted(u,46.02)),(u,45.31,site.adjusted(u,45.31)),
            *((u,v,h) for _,v,h in steps),(u,44.32,z),(u,43.33,z),(u,42.83,z),(u,40.50,z)]
    builder.path("kangle_road_to_lobby","L1",coords,.22)
    builder.contact("north_entrance_landing",(u,44.24,z))
    builder.control("496.Site.NorthThresholdApronTwoRisers",(a,43.22,z))


def lowered_patio(builder,site):
    h=builder.floors["B1"]
    a,b,c,d=PATIO
    sa,sb,sc,_=PATIO_STAIR
    p=Parts()
    p.box(a,b,h-.21,c,d+.001,h,"paving")
    builder.add("496.Site.B1OpenCourtyardFloor",p,"site","site_finish","inferred",SOURCES+["496-PAPER15"],level="B1",walk="support")
    p=Parts()
    for u0,v0,u1,v1 in ((a-.22,b-.14,a,d),(c,b-.14,c+.22,d),(a,b-.23,sa,b),(sc,b-.23,c,b),
                        (sa-.164,sb,sa,b-.23),(sc,sb,sc+.164,b-.23)):
        high=max(site.ground(u0,v0),site.ground(u1,v1))+.049
        p.box(u0,v0,h-.32,u1,v1,high,"band")
        p.box(u0-.015,v0-.015,high,u1+.015,v1+.015,high+.085,"plaster")
    builder.add("496.Site.B1RetainingWallsStairCheeks",p,"site","retaining_wall","inferred",SOURCES,level="B1",walk="obstacle")
    p=Parts()
    stair_path=stair_flight(p,sa,sc,b,sb,h,site.step_upper,14,"paving")
    builder.add("496.Site.B1OutdoorStair",p,"site","entry_stair","inferred",SOURCES,level="B1",walk="both")
    p=Parts()
    ramp_guard(p,sa+.157,b,sb,h,site.step_upper)
    ramp_guard(p,sc-.157,b,sb,h,site.step_upper)
    builder.add("496.Site.B1StairBalustrades",p,"site","guardrail","inferred",SOURCES,level="B1",walk="obstacle")
    p=Parts()
    for i in range(48):
        x=4.55+i*.245
        p.box(x,b+.25,h-.017,x+.157,b+.341,h+.006,"steel")
    builder.add("496.Site.B1SlotDrainGrates",p,"site","drain","inferred",SOURCES,level="B1")

    room=builder.room("B1-COURT","B1","负一层室外就餐","outdoor_dining","documented",["496-PAPER15","496-DRONE24","496-GRADE"])
    p=Parts()
    for u in (6.2,9.2):
        for v in (-3.62,-1.25):
            dining_table(p,u,v,h)
    register(builder,"B1.ExteriorSeatingRows",p,"B1",room,"furniture",["496-PAPER15","496-LAYOUT"])
    builder.rooms[room]["modeled_seats"]=16
    p=Parts()
    for u in (4.63,10.93):
        for v in (-4.66,-.33):
            p.box(u-.145,v-.136,h,u+.145,v+.136,h+.156,"plinth")
            p.box(u-.058,v-.057,h+.156,u+.058,v+.057,h+2.91,"steel")
        p.tube((u,-4.82,h+2.79),(u,-.14,h+2.99),.085,"steel",10)
    for i in range(15):
        u=4.50+i*.472
        p.mesh([(u,-4.84,h+2.83),(u+.464,-4.84,h+2.83),(u+.464,-.09,h+3.035),(u,-.09,h+3.035),
                (u,-4.84,h+2.898),(u+.464,-4.84,h+2.898),(u+.464,-.09,h+3.103),(u,-.09,h+3.103)],
                ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),"deck")
        p.tube((u,-4.84,h+2.904),(u,-.09,h+3.109),.018,"band",8)
    p.tube((4.42,-4.86,h+2.83),(11.55,-4.86,h+2.83),.053,"steel",12)
    builder.add("496.Site.B1OutdoorLightCanopy",p,"site","canopy","photo_estimated",
                ["496-DRONE24","496-SAT","496-PAPER15"],level="B1",walk="obstacle")
    x=stair_path[0][0]
    builder.path("south_walk_down_to_B1","B1",
        [(x,sb-.55,site.ground(x,sb-.55)),(x,sb-.09,site.ground(x,sb-.09)),*reversed(stair_path),
         (x,-5.30,h),(x,-4.88,h),(13.5,-4.88,h),(13.5,-2.21,h),(13.5,.56,h),(13.5,3.24,h)],.20)
    register_room_path(builder,room,"B1",[(13.5,.58),(13.5,-1.26),(11.7,-2.29)])
    builder.contact("south_B1_court",(13.5,-1.26,h))
    builder.contact("south_stair_bottom",(x,-5.28,h))
    builder.control("496.Site.B1OpenCourtyardFloor",(a,b,h))


def build_site(builder,source):
    site=Site(builder,source)
    report=site.mesh()
    build_footings(builder,site)
    north_entry(builder,site)
    lowered_patio(builder,site)
    for label,u,v in (("west_wall_foot",-11.47,22.7),("north_wall_foot",-5.4,43.69),
                      ("east_wall_foot",24.62,32.80),("south_wall_foot",22.25,-.20),
                      ("interbuilding_lane",29.65,22.6),("south_at_original_grade",24.95,-7.3)):
        z=builder.floors["B1"] if label=="south_wall_foot" else site.adjusted(u,v)
        builder.contact(label,(u,v,z))
    report["cut_depth_m_at_court_center"]=round(site.ground(13.4,-3.0)-builder.floors["B1"],4)
    report["approach_foot_native_m"]=round(site.ground(12.65,UPPER_ENTRY_V),5)
    report["approach_foot_display_m"]=ENTRY_APRON_Z
    report["B1_low_finished_grade_m"]=builder.floors["B1"]
    return report
