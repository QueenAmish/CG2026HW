"""Generate the independently evidenced, hipped-roof 118 single-room dormitory."""

import gzip
import json
import math

import bpy

from build_yard import Yard, camera_preview, read
from gallery_stairs import StairCore
from plate_layout import PlatePlan
from single_fittings import SingleRoomFittings, open_door_leaf, outlet, shared_bath
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing
from yard_fittings import free_room, room_services


class Single118(Yard):
    def __init__(self, root, scene):
        self.scene = scene
        self.input = read(root / "campus_input.json")
        self.opt = read(root / "design.json")
        with gzip.open(root / "site_display.json.gz", "rt", encoding="utf-8") as stream:
            self.surface = json.load(stream)
        self.f = PlatePlan(self.input["frozen_plan"])
        self.gate = self.f.door(self.opt)
        self.b = BuildingMeshes(scene, self.f, self.input, self.opt["tag"])
        self.l, self.d = self.f.length, self.f.depth
        self.c, self.cy = self.opt["corridor_south_m"], self.opt["corridor_center_m"]
        self.stair = StairCore(1.72, .29, 1.72, 4.58)
        self.bay_lo = self.opt["south_room_start_m"]
        self.wet_left = self.l - self.opt["east_bath_width_m"]
        self.management_bay = 5
        count = self.opt["south_room_count"]
        cuts = [self.bay_lo+(self.wet_left-self.bay_lo)*i/count for i in range(count+1)]
        self.bays = list(zip(cuts, cuts[1:]))
        self.fittings = SingleRoomFittings()
        self.paths, self.rooms, self.floors = [], [], []
        self.base = z = self.surface["floor_z_m"]
        for height in self.opt["floor_to_floor_m"]:
            self.floors.append(z)
            z += height
        self.top = z
        self.max_top = z + self.opt["roof_ridge_rise_m"] + .073

    def deck(self, level, z, stair_void):
        deck = Geometry()
        if stair_void:
            x0,x1,y0,y1 = self.stair.hole
            for bounds in ((0,x0,0,self.d),(x1,self.l,0,self.d),(x0,x1,0,y0),(x0,x1,y1,self.d)):
                deck.box(*bounds,z-.224,z)
        else:
            deck.box(0,self.l,0,self.d,z-.224,z)
        obj,points = self.b.add(level+"-structural-deck", deck, "floor", "floor", walk="both",
                                src=[self.b.tag+"-PLAN",self.b.tag+"-DESIGN"])
        if level in {"L1","L5"}:
            self.b.add_checks(obj,points,(0,2,6))

    def exterior(self, level, n, z, cap):
        b = self.b
        def wall(side, start, end, thickness, openings, axis="x"):
            structure, frame, pane, trim = Geometry(),Geometry(),Geometry(),Geometry()
            b.wall_bands(structure,start,end,*thickness,z,cap,[op for op,_,_ in openings],axis)
            plane = sum(thickness)/2-.046
            outward = thickness[0] if side in {"west","south"} else thickness[1]
            sign = -1 if side in {"west","south"} else 1
            for op,kind,columns in openings:
                if kind == "door":
                    frame_opening(frame,op,plane,.106,axis,open_floor=True)
                    left,right,bottom,top = op
                    for x in (left+.371,right-.371):
                        leaf=(x-.294,x+.294,bottom+.105,top-.079)
                        frame_opening(frame,leaf,self.d-.085,.048,axis,width=.033)
                        pane.between(leaf[0]+.033,leaf[1]-.033,self.d-.063,self.d-.053,
                                     leaf[2]+.033,leaf[3]-.033,axis)
                    continue
                glazing(frame,pane,op,plane,.083,axis,panes=columns,transom=kind=="room")
                left,right,bottom,top = op
                extra = .099 if kind == "room" else .064
                a,c = sorted((outward-sign*.014,outward+sign*extra))
                trim.between(left-.061,right+.061,a,c,bottom-.056,bottom+.015,axis)
                if kind == "vent":
                    a,c = sorted((outward-sign*.022,outward+sign*.031))
                    for i in range(5):
                        height = bottom+.126+(top-bottom-.195)*i/5
                        trim.between(left+.05,right-.05,a,c,height,height+.019,axis)
            for geom,k,role,mat in ((structure,"wall","wall","plaster"),(frame,"frames","window","window"),
                                    (pane,"panes","window","pane"),(trim,"sills-and-louvres","trim","pilaster")):
                if geom.faces:
                    b.create(f"{level}-{side}-{k}",geom,role,mat,walk="obstacle")

        south = [(((l+r)/2-.79,(l+r)/2+.79,z+.839,z+2.286),"room",2) for l,r in self.bays]
        south.append(((.92,2.41,z+1.18,z+2.316),"stair",2))
        south.extend((((self.wet_left+u,self.wet_left+u+.84,z+1.63,z+2.345),"vent",1) for u in (.73,3.92)))
        wall("south",0.,self.l,(0.,.23),south)
        x = self.gate.lateral
        north = []
        for left,right in self.bays:
            mid=(left+right)*.5
            if n or abs(mid-x)>2.05:
                north.append(((mid-.934,mid+.934,z+1.09,z+2.302),"hall",3))
        north.extend([((.72,2.52,z+1.124,z+2.326),"hall",2),
                     ((self.wet_left+1.,self.l-.84,z+1.136,z+2.326),"hall",4)])
        if n == 0:
            north.append(((x-.99,x+.99,z,z+2.44),"door",1))
        wall("north",0.,self.l,(self.d-.23,self.d),north)
        west_op=[((1.42,2.65,z+1.20,z+2.39),"stair",2),((5.96,7.36,z+1.086,z+2.278),"hall",2)]
        east_op=[((1.14,2.26,z+1.62,z+2.315),"vent",1),((3.48,4.32,z+1.58,z+2.315),"vent",1),
                 ((6.23,7.54,z+1.12,z+2.303),"hall",2)]
        wall("west",.23,self.d-.23,(0.,.23),west_op,"y")
        wall("east",.23,self.d-.23,(self.l-.23,self.l),east_op,"y")

    def room_row(self, level, ground, z, cap):
        b = self.b
        walls, doors = Geometry(),Geometry()
        for i,(left,right) in enumerate(self.bays,1):
            middle = (left+right)*.5
            op = (middle-.472,middle+.472,z,z+2.179)
            b.wall_bands(walls,left,right,self.c-.12,self.c,z,cap,[op])
            walls.box(left-.061,left+.061,.23,self.c-.12,z,cap)
            frame_opening(doors,op,self.c-.113,.107,open_floor=True,width=.038)
            open_door_leaf(doors,op,True,self.c-.103,z)
            left, right = left+.061, right-.061
            bounds = [left,.23,right,self.c-.12]
            if ground and i == self.management_bay:
                key = level+"-management"
                ids = free_room(b,key,left,right,z,self.c,"reception")
                self.room(key,level,"reception","首层宿管值守与等候",ids,local_bounds_m=bounds)
                descent = self.c-1.2
            else:
                key=f"{level}-dorm-{i:02d}"
                ids = self.fittings.place(b,key,left,right,z,.57,1.82)
                ids.extend(room_services(b,key,left,right,z,cap))
                ids.append(outlet(b,key,right,3.02,z+.578))
                self.room(key,level,"dormitory","南向单人宿舍",ids,local_bounds_m=bounds,entry_x_m=middle,
                          net_area_m2=round((right-left)*(self.c-.35),3),design_beds=1,bathroom_id=level+"-public-bath")
                descent = 3.88
            self.path(key+"-enter",level,[(middle,self.cy,z),(middle,self.c-.35,z),(middle,descent,z)],.18)
        walls.box(self.wet_left-.061,self.wet_left+.061,.23,self.c-.12,z,cap)
        b.create(level+"-dorm-partitions",walls,"wall","interior",walk="obstacle")
        b.create(level+"-dorm-fitted-doors",doors,"door","door",walk="obstacle")

    def stair_and_corridor(self,level,n,z,cap):
        b = self.b
        core = level+"-stair-west"
        walls, frame = Geometry(),Geometry()
        openings = self.stair.openings(z)
        b.wall_bands(walls,.23,self.bay_lo,self.c-.12,self.c,z,cap,openings)
        for op in openings:
            frame_opening(frame,op,self.c-.117,.110,open_floor=True)
        b.create(core+"-enclosure",walls,"wall","interior",walk="obstacle")
        b.create(core+"-frame",frame,"door","window",walk="obstacle")
        if n:
            self.stair.floor_guard(b,level,z,core,.23,self.bay_lo)
        self.room(core,level,"stairwell","西端双跑楼梯",[])
        if n+1<len(self.floors):
            next_level=f"L{n+2}"
            route=self.stair.span_stairs(b,core,z,self.floors[n+1]-z,self.cy)
            self.path(f"{level}-to-{next_level}-stair-west",next_level,route,.184)
        hall = level+"-corridor"
        lighting, safety = Geometry(),Geometry()
        for x in range(2,int(self.l)-1,3):
            lighting.chamfer_box(x-.54,x+.54,self.cy-.071,self.cy+.071,cap-.054,cap,.012)
        safety.chamfer_box(3.47,4.50,self.d-.259,self.d-.23,z+1.13,z+1.91,.021)
        for x in (self.bay_lo+.23,self.wet_left-.37):
            safety.tube((x,self.d-.349,z+.108),(x,self.d-.349,z+.55),.094,16)
            safety.tube((x,self.d-.349,z+.549),(x,self.d-.349,z+.598),.056,12)
        b.create(hall+"-ceiling-lights",lighting,"equipment","ceramic",room=hall,fixture="hall_lighting")
        b.create(hall+"-safety-board",safety,"equipment","metal",room=hall,fixture="wayfind_and_safety",walk="obstacle")
        self.room(hall,level,"corridor","北廊",[hall+"-ceiling-lights",hall+"-safety-board"])
        self.path(hall+"-traverse",level,[(self.stair.lane_left,self.cy,z),(self.l-.56,self.cy,z)],.245)

    def storey(self,n):
        b=self.b
        level,z=f"L{n+1}",self.floors[n]
        cap=(self.floors[n+1] if n+1<len(self.floors) else self.top)-.224
        b.active_floor=collection(b.model,level)
        self.deck(level,z,n>0)
        self.exterior(level,n,z,cap)
        self.room_row(level,n==0,z,cap)
        self.stair_and_corridor(level,n,z,cap)
        wet=level+"-public-bath"
        ids, routes=shared_bath(b,wet,self.wet_left+.061,self.l-.229,self.c,z,cap)
        self.room(wet,level,"public_bath","共用盥洗、卫生间和淋浴",ids,
                  local_bounds_m=[self.wet_left+.061,.23,self.l-.23,self.c-.12])
        for name,points in routes.items():
            self.path(wet+"-"+name,level,points,.135)

    def roof(self):
        b = self.b
        b.active_floor = b.roof
        self.deck("attic",self.top,False)
        over = self.opt["roof_eave_overhang_m"]
        rise = self.opt["roof_ridge_rise_m"]
        z,mid = self.top,self.d*.5
        slope = mid+over
        x0,x1,y0,y1 = -over,self.l+over,-over,self.d+over
        u0,u1 = x0+slope,x1-slope
        ring = [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),(u0,mid,z+rise),(u1,mid,z+rise)]
        roof = Geometry()
        slopes = [(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)]
        underside = [tuple(i+6 for i in reversed(face)) for face in slopes]
        sides = [(j,j+6,(j+1)%4+6,(j+1)%4) for j in range(4)]
        roof.push(ring+[(x,y,t-.141) for x,y,t in ring],slopes+underside+sides)
        source = [b.tag+"-ROOF",b.tag+"-DESIGN"]
        item,points=b.add("hip-roof-shell",roof,"roof","roof",state="photo_estimated",src=source)
        b.add_checks(item,points,(0,2,4,5))
        caps = Geometry()
        for a,c in ((0,4),(3,4),(1,5),(2,5),(4,5)):
            caps.tube((ring[a][0],ring[a][1],ring[a][2]+.024),
                      (ring[c][0],ring[c][1],ring[c][2]+.024),.049,12)
        b.create("roof-hip-caps-and-ridge",caps,"roof","structure",state="photo_estimated",src=source)
        tiles = Geometry()
        pitch = .232
        for i in range(1,math.floor((x1-x0)/pitch)):
            x=x0+i*pitch
            run=min(slope,x-x0,x1-x)
            for y,sign in ((y0,1),(y1,-1)):
                tiles.tube((x,y+sign*.043,z+.032),(x,y+sign*(run-.048),z+rise*(run-.048)/slope+.032),.039,8)
        for i in range(1,math.floor((y1-y0)/pitch)):
            y=y0+i*pitch
            run=min(slope,y-y0,y1-y)
            for x,sign in ((x0,1),(x1,-1)):
                tiles.tube((x+sign*.043,y,z+.031),(x+sign*(run-.048),y,z+rise*(run-.048)/slope+.031),.036,8)
        b.create("roof-tile-ribs",tiles,"roof","roof",src=source)
        fascia,leaders=Geometry(),Geometry()
        for y in (y0,y1):
            fascia.chamfer_box(x0+.02,x1-.02,y-.044,y+.044,z-.168,z-.01,.012)
        for x in (x0,x1):
            fascia.chamfer_box(x-.041,x+.041,y0+.031,y1-.031,z-.167,z-.012,.012)
        for x,y,sign in ((.35,-.073,-1),(self.l-.34,self.d+.071,1)):
            leaders.tube((x,y,self.base-.103),(x,y,z-.353),.046,14)
            leaders.tube((x,y,z-.353),(x,y+sign*.26,z-.153),.043,14)
            for floor in self.floors:
                leaders.tube((x,y-sign*.063,floor+.173),(x,y,floor+.173),.027)
        b.create("roof-eave-fascia",fascia,"trim","pilaster",src=source)
        b.create("roof-drain-leaders",leaders,"equipment","metal")

    def run(self):
        self.site_and_entrance()
        for n in range(len(self.floors)):
            self.storey(n)
        self.roof()
        entry=self.surface["entry"]
        counts=sum(room["use"]=="dormitory" for room in self.rooms)
        return {
            **{k:self.input[k] for k in ("part_id","entity_id","geometry_revision","coordinates")},
            "display_name":self.opt["display_name"],"scene":self.scene.name,"collection":"Campus_Model",
            "levels":[{"id":f"L{n+1}","floor_z_m":z,"state":"inferred"} for n,z in enumerate(self.floors)],
            "rooms":self.rooms,"paths":self.paths,"site_contacts":self.surface["contacts"],
            "control_points":self.b.verify_points,"site_surface_component_ids":["display-ground"],
            "design_ground_outline":self.surface["design_ground_outline"],"site_replacement_outline":self.surface["replacement_outline"],
            "entry_approach":{"facing":entry["side"],"road_id":entry["road"],
                    "outer_foot_xyz_m":self.f.xyz(entry["approach_local"][0]),"road_center_xy_m":entry["road_xy_m"],
                    "wall_to_road_center_m":entry["road_distance_m"]},
            "design_display_elevations_m":{"first_floor":self.base,"main_roof":self.top,"highest_roof":self.max_top,
                "frozen_nominal_relative_height":self.input["nominal_relative_display_height_m"],"state":"inferred"},
            "floor_count_evidence":{"state":"inferred","display_floors":len(self.floors),"source_ids":[self.b.tag+"-ROOF",self.b.tag+"-DESIGN"]},
            "dorm_capacity_basis":{"beds_per_dorm_suite":1,"public_gross_area_per_student_m2":16.8,
                "source_ids":[self.b.tag+"-FIT"],"constructed_suite_count":counts,"constructed_beds":counts,
                "constructed_public_bathrooms":len(self.floors),"room_count_state":"inferred"},
            "geometry_design_variant":self.opt,
        }


def save(root, factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="Campus Single Room Dormitory"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    project=factory(root,scene)
    data=project.run()
    camera_preview(project,scene)
    scene["part_id"]=data["part_id"]
    scene["display_name"]=data["display_name"]
    (root/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)
    print(data["display_name"],data["dorm_capacity_basis"])


def build(root):
    save(root,Single118)
