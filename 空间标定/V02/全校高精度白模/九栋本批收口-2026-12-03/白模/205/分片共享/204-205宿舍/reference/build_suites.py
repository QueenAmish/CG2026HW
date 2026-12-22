"""Build a six-storey dormitory with a separately registered elevator annex."""

import argparse
import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for name in ("批八构件基准", "118-119宿舍", "124-125宿舍", "131-132宿舍", "既验独卫参考"):
    sys.path.insert(0, str(HERE.parent / name))


from build_yard import Yard, read
from elevator import Lift
from gallery_stairs import StairCore
from registration import SiteFrame
from suite_rooms import Suites
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing


class SuiteDorm(Yard):
    def __init__(self, root, scene):
        self.scene = scene
        self.input = read(root / "campus_input.json")
        self.opt = read(root / "design.json")
        self.surface = json.loads(gzip.decompress((root / "site_display.json.gz").read_bytes()))
        self.f = SiteFrame(self.input["frozen_plan"], self.opt)
        self.gate = self.f.door(self.opt)
        self.b = BuildingMeshes(scene, self.f, self.input, self.opt["tag"])
        self.l, self.d = self.f.length, self.f.depth
        self.s = self.f.spine
        self.c, self.cy = self.f.corridor_south, self.f.corridor_y
        self.shell = self.opt["shell_outline_uv"]
        self.shoulders = ((0., self.l, self.s),)
        if self.b.tag == "D204":
            self.shoulders = ((0.,4.16,8.34),(4.16,self.l-4.24,self.s),(self.l-4.24,self.l,8.34))
        self.bays = Suites(self)
        self.stairs = StairCore(1.73, .247, 1.60 if self.b.tag=="D204" else 2.25, self.c-.105)
        self.paths, self.rooms = [], []
        self.base = self.surface["floor_z_m"]
        z = self.base
        self.floors = []
        for h in self.opt["floor_to_floor_m"]:
            self.floors.append(z)
            z += h
        self.top = z
        self.max_top = z
        self.lift = Lift(self, self.opt)

    def add_site_features(self):
        super().site_and_entrance()
        if self.b.tag != "D204":
            return
        # Sample the actual display mesh to support the ramp and bypass.
        site = next(o for o in self.b.site.objects if o.get("component_id")=="display-ground")
        context = next(o for o in self.b.context.objects if o.get("component_id")=="reference-context")
        bpy.context.view_layer.update()
        def site_height(x,y):
            origin = Vector(self.f.xyz((x,y,self.base+1)))
            for obj in (site,context):
                ok, pos, _, _ = obj.ray_cast(origin-obj.location, (0,0,-1), distance=4)
                if ok:
                    return pos.z+obj.location.z
            raise ValueError(f"Missing apron surface at {x}, {y}")
        r0,r1=self.lift.left-5.12,self.lift.left+.122
        y0,y1=self.s+2.0,self.s+3.42
        yc=(y0+y1)/2
        z0=site_height(r0,yc)+.012
        zs=self.base
        geom,rails=Geometry(),Geometry()
        geom.push([(r0,y0,z0-.21),(r1,y0,zs-.21),(r1,y1,zs-.21),(r0,y1,z0-.21),
                   (r0,y0,z0),(r1,y0,zs),(r1,y1,zs),(r0,y1,z0)],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        for y in (y0+.052,y1-.052):
            rails.tube((r0+.08,y,z0+.925),(r1-.094,y,zs+.925),.025,14)
            for i in range(6):
                t=.06+.88*i/5
                x,z=r0+(r1-r0)*t,z0+(zs-z0)*t
                rails.tube((x,y,z),(x,y,z+.923),.017,12)
        self.b.create("lift-access-ramp",geom,"ramp","paving",layer=self.b.site,walk="both",src=["D204-SEALED","D204-DESIGN"])
        self.b.create("lift-access-ramp-handrails",rails,"railing","metal",layer=self.b.site,walk="obstacle")
        self.path("accessible-west-ramp-to-gallery","L1",
                  [(r0,yc,z0),(r0+1.2,yc,z0+(zs-z0)*1.2/(r1-r0)),(r1,yc,zs),
                   (self.lift.mid,yc,zs),(self.lift.mid,self.lift.div-.43,zs)],.20)
        self.surface["contacts"].append({"id":"加梯坡道下缘", "xyz":self.f.xyz((r0-.08,yc,site_height(r0-.08,yc)))})
        self.surface["contacts"].append({"id":"井道北侧脚点", "xyz":self.f.xyz((self.lift.mid,self.lift.end+.15,site_height(self.lift.mid,self.lift.end+.15)))})
        # Keep the OSM centerline in the evidence. The visible local route
        # walks around the north well nose while preserving campus-road endpoints.
        planar = [(self.lift.left-3,self.lift.end+.65),(self.lift.left-1.1,self.lift.end+1.08),
                  (self.lift.right+1.1,self.lift.end+1.08),(self.lift.right+3,self.lift.end+.53)]
        stations=[]
        for a,b in zip(planar,planar[1:]):
            for i in range(12):
                x,y=(a[q]+(b[q]-a[q])*i/12 for q in (0,1))
                stations.append((x,y,site_height(x,y)+.012))
        x,y=planar[-1]
        stations.append((x,y,site_height(x,y)+.012))
        paving=Geometry()
        for a,b in zip(stations,stations[1:]):
            x0,y0,z0=a
            x1,y1,z1=b
            width=.545
            edges=[(x0,y0-width,site_height(x0,y0-width)),(x1,y1-width,site_height(x1,y1-width)),
                   (x1,y1+width,site_height(x1,y1+width)),(x0,y0+width,site_height(x0,y0+width))]
            paving.push([(x,y,z-.038) for x,y,z in edges]+[(x,y,z+.012) for x,y,z in edges],
                        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        self.b.create("local-walkway-bypass",paving,"site","paving",layer=self.b.site,walk="support")
        self.path("local-walkway-around-lift","L1",stations,.175)

    def deck(self,level,z,has_stair=True):
        g=Geometry()
        west,east,south,north=self.stairs.hole
        for a,b,d in self.shoulders:
            if has_stair and a < east:
                g.box(a,west,0,d,z-.22,z)
                g.box(east,b,0,d,z-.22,z)
                g.box(west,east,0,south,z-.22,z)
                g.box(west,east,north,d,z-.22,z)
            else:
                g.box(a,b,0,d,z-.22,z)
        item,points=self.b.add(level+"-deck",g,"floor","floor",walk="both")
        if level in {"L1","L5"}:
            self.b.add_checks(item,points,(0,2,6))

    def links_and_service(self,n,level,z,cap):
        b=self.b
        hall=level+"-corridor"
        walls,frames=Geometry(),Geometry()
        openings=self.stairs.openings(z)
        b.wall_bands(walls,.231,3.32,self.c-.105,self.c,z,cap,openings)
        for op in openings:
            frame_opening(frames,op,self.c-.071,.109,open_floor=True,width=.041)
        b.create(level+"-stair-partition",walls,"wall","interior",walk="obstacle")
        b.create(level+"-stair-door-frames",frames,"door","window",walk="obstacle")
        core=level+"-west-stairs"
        if n:
            self.stairs.floor_guard(b,level,z,core,.231,3.32)
        self.room(core,level,"stairwell","西端双跑楼梯",[])
        if n+1<len(self.floors):
            route=self.stairs.span_stairs(b,core,z,self.floors[n+1]-z,self.cy)
            self.path(f"{level}-to-L{n+2}-stair-west",f"L{n+2}",route,.18)
        light,box=Geometry(),Geometry()
        for x in range(2,39,3):
            light.chamfer_box(x-.53,x+.53,self.cy-.074,self.cy+.074,cap-.064,cap,.012)
        box.chamfer_box(2.64,3.21,self.c,self.c+.109,z+.99,z+1.67,.014)
        ids=[self.bays.component(hall,"ceiling-lights",light,material="ceramic",role="equipment",walk=None),
             self.bays.component(hall,"fire-hose-cabinet",box,material="metal",role="equipment")]
        self.room(hall,level,"corridor","北侧交通走廊",ids)
        self.path(hall+"-traverse",level,[(.49,self.cy,z),(self.l-.50,self.cy,z)],.235)
        l,r=self.bays.service_start,self.l-.231
        x=(l+r)/2
        walls,doors=Geometry(),Geometry()
        self.bays.portal(walls,doors,l,r,self.c,x,z,cap)
        b.create(level+"-service-enclosure",walls,"wall","interior",walk="obstacle")
        b.create(level+"-service-door",doors,"door","door",walk="obstacle")
        name=level+"-utility"
        g=Geometry()
        for y in (.63,1.485,2.34):
            g.chamfer_box(l+.12,l+.74,y,y+.70,z,z+.91,.027)
            g.tube((l+.405,y+.34,z+.91),(l+.405,y+.34,z+.932),.241,16)
        g.chamfer_box(r-.52,r-.10,.39,.94,z,z+1.65,.013)
        self.room(name,level,"laundry","楼层洗衣与维护用具间",
                  [self.bays.component(name,"washing-machines-and-utility-locker",g)],local_bounds_m=[l,.231,r,self.c])
        self.path(name+"-entry",level,[(x,self.cy,z),(x,self.c-.27,z),(x,3.22,z)],.159)

    def story(self,n):
        level,z=f"L{n+1}",self.floors[n]
        cap=(self.floors[n+1] if n+1<len(self.floors) else self.top)-.22
        self.b.active_floor=collection(self.b.model,level)
        self.deck(level,z,n>0)
        self.perimeter(level,n,z,cap)
        self.bays.build(level,z,cap)
        self.links_and_service(n,level,z,cap)
        self.lift.add_floor(n)

    def run(self):
        self.add_site_features()
        for n in range(len(self.floors)):
            self.story(n)
        self.roof()
        b=self.b
        e=self.surface["entry"]
        return {
            **{k:self.input[k] for k in ("part_id","entity_id","geometry_revision","coordinates")},
            "display_name":self.opt["display_name"],"scene":self.scene.name,"collection":"Campus_Model",
            "levels":[{"id":f"L{n+1}","floor_z_m":z,"state":"inferred",
                       "existence_state":"documented","existence_sources":[b.tag+"-LEVEL"]} for n,z in enumerate(self.floors)],
            "rooms":self.rooms,"paths":self.paths,"site_contacts":self.surface["contacts"],
            "control_points":b.verify_points,"site_surface_component_ids":["display-ground"],
            "design_ground_outline":self.surface["design_ground_outline"],"site_replacement_outline":self.surface["replacement_outline"],
            "entry_approach":{"facing":e["side"],"road_id":e["road"],
                    "outer_foot_xyz_m":self.f.xyz(e["approach_local"][0]),"road_center_xy_m":e["road_xy_m"],
                    "wall_to_road_center_m":e["road_distance_m"]},
            "design_display_elevations_m":{"first_floor":self.base,"main_roof":self.top,"highest_roof":self.max_top,
                "frozen_nominal_relative_height":self.input["nominal_relative_display_height_m"],"state":"inferred"},
            "floor_count_evidence":{"state":"documented","display_floors":len(self.floors),"source_ids":[b.tag+"-LEVEL",b.tag+"-FIT"]},
            "dorm_capacity_basis":{"design_beds":sum(r.get("design_beds",0) for r in self.rooms),
                                   "room_count_state":"inferred","source_ids":[b.tag+"-FIT",b.tag+"-LEVEL"]},
            "geometry_design_variant":self.opt,
            **self.lift.manifest(),
        }


