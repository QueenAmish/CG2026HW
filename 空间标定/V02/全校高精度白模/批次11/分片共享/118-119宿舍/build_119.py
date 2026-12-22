"""Create the long, flat-roof 119 dormitory with one fitted suite per room."""

import gzip
import json

from build_118 import save
from build_gallery import Gallery
from build_yard import read
from gallery_stairs import StairCore
from single_fittings import SingleRoomFittings, open_door_leaf, outlet
from single_frame import SinglePlatePlan
from south_fittings import private_bath
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing
from yard_fittings import free_room, room_services


class OrientedMeshes:
    """Apply the north facade reflection to suite parts and walk points."""

    def __init__(self, builder, depth, north):
        self.owner = builder
        self.tag = builder.tag
        self.wall_bands = builder.wall_bands
        self.depth = depth
        self.north = north

    def xyz(self, point):
        x,y,z = point
        return x,self.depth-y if self.north else y,z

    def create(self,key,geometry,role,material,**props):
        if self.north:
            reflected = Geometry()
            reflected.add_mirrored(geometry,self.xyz,True)
            geometry = reflected
        return self.owner.create(key,geometry,role,material,**props)


def bays_between(left,right,count):
    width=(right-left)/count
    return [(left+i*width,left+(i+1)*width) for i in range(count)]


class Single119(Gallery):
    def __init__(self,root,scene):
        self.scene=scene
        self.input=read(root/"campus_input.json")
        self.opt=read(root/"design.json")
        with gzip.open(root/"site_display.json.gz","rt",encoding="utf-8") as stream:
            self.surface=json.load(stream)
        self.f=SinglePlatePlan(self.input["frozen_plan"])
        self.gate=self.f.door(self.opt)
        self.b=BuildingMeshes(scene,self.f,self.input,self.opt["tag"])
        self.l,self.d=self.f.length,self.f.depth
        self.c,self.cy=self.f.corridor_south,self.f.corridor_y
        self.balcony_wall=self.opt["balcony_inner_edge_m"]
        self.cores=(StairCore(1.70,.31,1.69,4.59),StairCore(self.l-1.70,.31,1.69,4.59))
        self.lift_x=self.l*self.opt["lift_fraction"]
        self.lift_y0,self.lift_y1=2.762,self.c-.065
        self.lift_half=1.11
        self.lift_open=self.opt["lift_fixture_storey"]
        self.lift_block=(self.lift_x-1.237,self.lift_x+2.563)
        pitch=self.opt["south_suite_per_segment"]
        self.south_bays=bays_between(3.24,self.lift_block[0],pitch)+bays_between(self.lift_block[1],self.l-3.24,pitch)
        self.north_bays=bays_between(.23,self.l-.23,self.opt["north_suite_count"])
        self.fittings=SingleRoomFittings()
        self.floors,self.paths,self.rooms,self.landings=[],[],[],[]
        self.base=z=self.surface["floor_z_m"]
        for height in self.opt["floor_to_floor_m"]:
            self.floors.append(z)
            z+=height
        self.top=z
        self.max_top=z+.892

    @property
    def shaft_opening(self):
        return self.lift_x-.965,self.lift_x+.965,self.lift_y0+.122,self.lift_y1-.093

    def flat_roof(self):
        b=self.b
        b.active_floor=b.roof
        z=self.top
        self.slab("roof-structural-deck",z,z,[],roof=True)
        roof=Geometry()
        roof.box(.14,self.l-.14,.128,self.d-.128,z,z+.082)
        for y in (2.282,6.07,9.38):
            roof.box(.191,self.l-.186,y,y+.033,z+.082,z+.101)
        for x in (self.l*.21,self.l*.49,self.l*.74):
            roof.box(x,x+.032,.185,self.d-.178,z+.082,z+.091)
        src=[b.tag+"-ROOF",b.tag+"-DESIGN"]
        obj,pts=b.add("flat-roof-membrane",roof,"roof","roof",state="photo_estimated",src=src)
        b.add_checks(obj,pts,(0,2,6))
        parapet=Geometry()
        for a,c in ((-.036,.167),(self.d-.167,self.d+.035)):
            parapet.box(-.036,self.l+.035,a,c,z,z+.672)
            parapet.chamfer_box(-.063,self.l+.062,a-.028,c+.027,z+.672,z+.735,.011)
        for a,c in ((-.036,.169),(self.l-.169,self.l+.035)):
            parapet.box(a,c,.167,self.d-.167,z,z+.672)
            parapet.chamfer_box(a-.028,c+.028,.195,self.d-.192,z+.672,z+.735,.011)
        b.create("parapet-with-coping",parapet,"roof","pilaster",state="photo_estimated",src=src)
        roof_service=Geometry()
        for x in (6.32,7.35):
            y=8.04
            roof_service.chamfer_box(x-.44,x+.44,y-.44,y+.44,z+.081,z+.209,.036)
            roof_service.tube((x,y,z+.210),(x,y,z+.693),.321,24)
            roof_service.tube((x,y,z+.692),(x,y,z+.762),.319,24,rad_top=.206)
            roof_service.tube((x,y,z+.762),(x,y,z+.789),.084,16)
        for x0,x1,y0,y1 in ((self.lift_x-1.132,self.lift_x+1.193,2.629,5.258),(self.l-2.75,self.l-.76,4.88,9.76)):
            roof_service.box(x0,x1,y0,y1,z+.079,z+.781)
            roof_service.chamfer_box(x0-.061,x1+.061,y0-.052,y1+.052,z+.778,z+.891,.022)
        b.create("roof-service-plinths-and-upstands",roof_service,"equipment","structure",state="photo_estimated",src=src)
        gutters=Geometry()
        for x in (3.14,self.l-3.16):
            gutters.tube((x,-.254,self.base-.129),(x,-.254,z+.179),.048,14)
            gutters.tube((x,-.254,z+.179),(x,-.028,z+.179),.047,14)
            for sill in self.floors:
                gutters.tube((x,-.254,sill+.091),(x,.005,sill+.091),.022)
        b.create("downpipes",gutters,"equipment","metal")

    def endwalls(self,level,n,z,cap):
        b=self.b
        walls,frames,panes,sills=Geometry(),Geometry(),Geometry(),Geometry()
        for is_west,edge in ((True,0.),(False,self.l-.232)):
            west_entry=(self.cy-.946,self.cy+.946,z,z+2.41) if is_west and n==0 else None
            openings=[(1.18,2.56,z+1.124,z+2.416),(9.12,10.41,z+1.072,z+2.358)]
            if west_entry:
                openings.append(west_entry)
            else:
                openings.append((self.cy-.786,self.cy+.778,z+.914,z+2.355))
            b.wall_bands(walls,0,self.d,edge,edge+.232,z,cap,openings,axis="y")
            for op in openings:
                left,right,bottom,head=op
                if op == west_entry:
                    frame_opening(frames,op,edge+.085,.108,axis="y",open_floor=True)
                    for v in (left+.261,right-.261):
                        frames.chamfer_box(.064,.125,v-.181,v+.181,bottom+.020,head-.064,.008)
                    continue
                glazing(frames,panes,op,edge+.084,.091,axis="y",panes=2)
                drip=(-.124,.022) if is_west else (self.l-.012,self.l+.101)
                sills.chamfer_box(*drip,left-.062,right+.062,bottom-.068,bottom+.013,.014)
        for geo,suffix,role,material in ((walls,"endwalls","wall","plaster"),(frames,"ends-frames","window","window"),
                                          (panes,"ends-glass","window","pane"),(sills,"ends-sills","trim","pilaster")):
            b.create(level+"-"+suffix,geo,role,material,walk="obstacle")

    def outer_service_wall(self,level,z,cap):
        b=self.b
        walls,frames,panes,trim=Geometry(),Geometry(),Geometry(),Geometry()
        for left,right,mid in ((.231,3.24,1.69),(self.lift_block[0],self.lift_block[1],self.lift_x),
                               (self.l-3.24,self.l-.231,self.l-1.69)):
            op=(mid-.645,mid+.645,z+1.035,z+2.337)
            b.wall_bands(walls,left,right,0,.232,z,cap,[op])
            glazing(frames,panes,op,.073,.089,panes=2)
            trim.chamfer_box(op[0]-.058,op[1]+.058,-.149,.033,op[2]-.066,op[2]+.011,.016)
        for geom,name,role,mat in ((walls,"south-core-wall","wall","plaster"),(frames,"south-core-frames","window","window"),
                                   (panes,"south-core-panes","window","pane"),(trim,"south-core-sills","trim","pilaster")):
            b.create(level+"-"+name,geom,role,mat,walk="obstacle")

    def staircase(self,level,n,z,cap):
        b=self.b
        for i,core in enumerate(self.cores,1):
            left,right=(.231,3.24) if i==1 else (self.l-3.24,self.l-.231)
            apertures=core.openings(z)
            g,frames=Geometry(),Geometry()
            b.wall_bands(g,left,right,self.c-.123,self.c,z,cap,apertures)
            for ap in apertures:
                frame_opening(frames,ap,self.c-.114,.104,open_floor=True)
            key=f"{level}-stair-{i}"
            b.create(key+"-wall",g,"wall","interior",walk="obstacle")
            b.create(key+"-doorframes",frames,"door","window",walk="obstacle")
            self.room(key,level,"stairwell","西端双跑楼梯" if i==1 else "东端双跑楼梯",[])
            if n:
                core.floor_guard(b,level,z,key,left,right)
            if n+1<len(self.floors):
                route=core.span_stairs(b,key,z,self.floors[n+1]-z,self.cy)
                dest=f"L{n+2}"
                self.path(f"{level}-to-{dest}-stair-{i}",dest,route,.185)

    def corridor(self,level,z,cap):
        g=Geometry()
        for v in range(2,int(self.l)-1,3):
            g.chamfer_box(v-.54,v+.54,self.cy-.07,self.cy+.07,cap-.047,cap,.012)
        key=level+"-corridor"
        cid=key+"-strip-lights"
        self.b.create(cid,g,"equipment","ceramic",room=key,fixture="hall_lighting")
        self.room(key,level,"corridor","中廊",[cid])
        self.path(key+"-through",level,[(.43,self.cy,z),(self.l-.43,self.cy,z)],.247)

    def lift_side_room(self,level,z,cap):
        left,right=self.lift_block
        b=self.b
        g,frames,panel=Geometry(),Geometry(),Geometry()
        shaft_face=self.lift_x+self.lift_half
        door_x=(shaft_face+right)*.5
        ap=(door_x-.447,door_x+.447,z,z+2.183)
        b.wall_bands(g,shaft_face,right,self.c-.114,self.c,z,cap,[ap])
        g.box(left,self.lift_x-self.lift_half,self.c-.115,self.c,z,cap)
        frame_opening(frames,ap,self.c-.097,.09,open_floor=True)
        open_door_leaf(frames,ap,True,self.c-.087,z)
        panel.chamfer_box(left+.205,left+.617,.478,1.820,z,z+1.76,.017)
        panel.box(left+.244,left+.647,.763,1.185,z+1.54,z+1.605)
        panel.tube((left+.652,1.45,z+.74),(left+.652,1.45,z+1.058),.016)
        for x in (left+.293,left+.47):
            panel.tube((x,.567,z+1.76),(x,.567,cap),.025)
        key=level+"-lift-service"
        b.create(key+"-south-partition",g,"wall","interior",walk="obstacle")
        b.create(key+"-service-door",frames,"door","door",walk="obstacle")
        b.create(key+"-cabinet",panel,"equipment","structure",walk="obstacle",room=key,fixture="housekeeping_equipment")
        self.room(key,level,"service_room","电梯南侧设备与保洁间",[key+"-cabinet"],
                  local_bounds_m=[left,.23,right,self.lift_y0-.112])
        self.path(key+"-enter",level,[(door_x,self.cy,z),(door_x,self.c-.42,z),
                                     (door_x,2.24,z),(left+.923,2.24,z)],.179)

    def balcony(self,side,key,dorm,left,right,z,cap,north):
        outer=.036 if north else -.212
        guard,utility,floor=Geometry(),Geometry(),Geometry()
        thick=.128
        guard.box(left+.078,right-.078,outer,outer+thick,z,z+.533)
        guard.chamfer_box(left+.065,right-.065,outer-.017,outer+thick+.015,z+.533,z+.584,.008)
        top=z+1.082
        guard.tube((left+.079,outer+.072,top),(right-.079,outer+.072,top),.022,12)
        div=max(8,round((right-left)/.19))
        for i in range(1,div):
            u=left+(right-left)*i/div
            guard.tube((u,outer+.072,z+.574),(u,outer+.072,top),.014,10)
        for x in (left+.237,right-.237):
            utility.tube((x,outer+.527,cap-.038),(x,outer+.527,cap-.306),.014,12)
        utility.tube((left+.21,outer+.527,cap-.298),(right-.21,outer+.527,cap-.298),.019,12)
        utility.chamfer_box(right-.725,right-.121,outer+.469,outer+.821,z,z+.449,.022)
        vent_y=outer+.455
        utility.tube((right-.438,vent_y,z+.222),(right-.438,vent_y+.023,z+.222),.148,24)
        for i in range(8):
            x=right-.552+i*.032
            utility.box(x,x+.009,vent_y-.007,vent_y,z+.148,z+.292)
        if not north:
            floor.box(left,right,outer-.091,0,z-.224,z)
            side.create(key+"-projected-deck",floor,"floor","floor",walk="both")
        cid=key+"-guard"
        side.create(cid,guard,"railing","structure",walk="obstacle",room=key,fixture="balcony_guard",
                    src=[self.b.tag+"-FIT",self.b.tag+"-DESIGN"])
        equipment=key+"-laundry-and-ac"
        side.create(equipment,utility,"equipment","structure",walk="obstacle",room=key,fixture="balcony_laundry_and_ac",
                    src=[self.b.tag+"-FIT",self.b.tag+"-DESIGN"])
        return [cid,equipment],outer

    def suite(self,level,z,cap,north,left,right,index,ground):
        builder=self.b
        side=OrientedMeshes(builder,self.d,north)
        mark="N" if north else "S"
        key=f"{level}-dorm-{mark}{index:02d}"
        if ground and north and index==1:
            self.management(level,z,cap,side,left,right)
            return
        walls,frames,glazing_mesh,trim=Geometry(),Geometry(),Geometry(),Geometry()
        left_in,right_in=left+.071,right-.071
        door_x=left_in+.656
        passage=left_in+1.335
        bw=self.balcony_wall
        op=(door_x-.434,door_x+.434,z,z+2.212)
        builder.wall_bands(walls,left,right,self.c-.124,self.c,z,cap,[op])
        frame_opening(frames,op,self.c-.115,.107,open_floor=True,width=.038)
        open_door_leaf(frames,op,False,self.c-.101,z)
        outer=.036 if north else -.205
        walls.box(left,left+.071,outer,self.c-.124,z,cap)
        walls.box(right-.071,right,outer,self.c-.124,z,cap)
        by=3.426
        bx=max(left_in+1.652,right_in-1.486)
        bath=key+"-bath"
        balcony=key+"-balcony"
        bath_ids,entry_x=private_bath(side,bath,bx,right_in,by,self.c-.097,z,cap,walls,frames)
        balcony_door=(passage-.524,passage+.524,z,z+2.277)
        window_center=right_in-.495
        extra_windows=[]
        if window_center-.329>passage+.618:
            extra_windows.append((window_center-.329,window_center+.329,z+.992,z+2.245))
        builder.wall_bands(walls,left_in,right_in,bw-.107,bw+.082,z,cap,[balcony_door,*extra_windows])
        frame_opening(frames,balcony_door,bw-.097,.15,open_floor=True,width=.041)
        parked=(balcony_door[0]-.431,balcony_door[0]+.016,z+.012,z+2.234)
        glazing(frames,glazing_mesh,parked,bw+.021,.048,panes=1)
        for ap in extra_windows:
            glazing(frames,glazing_mesh,ap,bw-.052,.091,panes=2)
            trim.chamfer_box(ap[0]-.036,ap[1]+.036,bw-.154,bw-.057,ap[2]-.056,ap[2]+.009,.009)
        trim.chamfer_box(left_in+.01,right_in-.01,outer-.151,outer+.146,cap-.095,cap,.014)
        for g,suffix,role,material in ((walls,"walls","wall","plaster"),(frames,"frames","door","window"),
                                       (glazing_mesh,"windows","window","pane"),(trim,"shade-and-sills","trim","pilaster")):
            side.create(key+"-"+suffix,g,role,material,walk="obstacle")
        fixtures=self.fittings.place(side,key,left_in,right_in,z,1.239,1.025)
        fixtures.extend(room_services(side,key,left_in,right_in,z,cap))
        fixtures.append(outlet(side,key,right_in,2.36,z+.649))
        balcony_ids,outer=self.balcony(side,balcony,key,left,right,z,cap,north)

        def bounds(x0,y0,x1,y1):
            return [x0,self.d-y1,x1,self.d-y0] if north else [x0,y0,x1,y1]

        self.room(key,level,"dormitory","北向单人宿舍" if north else "南向单人宿舍",fixtures,
                  local_bounds_m=bounds(left_in,bw+.082,right_in,self.c-.124),
                  entry_x_m=door_x,bathroom_id=bath,balcony_id=balcony,design_beds=1,
                  northern_row=north,nominal_suite_area_m2=round((right-left)*(self.c-outer),3))
        self.room(bath,level,"private_bath","单人间独立卫生间",bath_ids,serves_room_id=key,
                  local_bounds_m=bounds(bx,by,right_in,self.c-.097),northern_row=north)
        self.room(balcony,level,"balcony","单人间可进入阳台",balcony_ids,serves_room_id=key,
                  local_bounds_m=bounds(left,outer,right,bw),northern_row=north)
        hall=self.d-self.cy if north else self.cy
        inside=[(door_x,hall,z),(door_x,4.094,z),(door_x,3.57,z),(passage,3.57,z)]
        self.path(key+"-enter",level,list(map(side.xyz,inside)),.17)
        wet_lane=by-self.opt["bath_door_buffer_m"]
        wet=[(passage,3.57,z),(passage,wet_lane,z),(entry_x,wet_lane,z),(entry_x,by+.691,z),(entry_x,by+1.32,z)]
        deck=[(passage,3.57,z),(passage,1.469,z),(passage,.652,z),(passage,outer+.399,z)]
        self.path(bath+"-enter",level,list(map(side.xyz,wet)),.116)
        self.path(balcony+"-enter",level,list(map(side.xyz,deck)),.15)

    def management(self,level,z,cap,side,left,right):
        key=level+"-management"
        x=(left+right)*.5
        walls,frame,pane=Geometry(),Geometry(),Geometry()
        cut=(x-.502,x+.502,z,z+2.191)
        self.b.wall_bands(walls,left,right,self.c-.129,self.c,z,cap,[cut])
        frame_opening(frame,cut,self.c-.116,.108,open_floor=True)
        open_door_leaf(frame,cut,True,self.c-.097,z)
        win=(x-.791,x+.791,z+.89,z+2.306)
        self.b.wall_bands(walls,left,right,0,.232,z,cap,[win])
        glazing(frame,pane,win,.063,.101,panes=3)
        for a,c in ((left,left+.071),(right-.071,right)):
            walls.box(a,c,.232,self.c-.127,z,cap)
        side.create(key+"-walls",walls,"wall","plaster",walk="obstacle")
        side.create(key+"-frames",frame,"door","window",walk="obstacle")
        side.create(key+"-window",pane,"window","pane",walk="obstacle")
        items=free_room(side,key,left+.073,right-.073,z,self.c,"reception")
        self.room(key,level,"reception","首层宿管值守与来访等候",items,
                  local_bounds_m=[left,self.d-self.c,right,self.d-.235])
        route=[(x,self.d-self.cy,z),(x,self.c-.39,z),(x,self.c-1.398,z)]
        self.path(key+"-enter",level,list(map(side.xyz,route)),.178)

    def storey(self,n):
        b=self.b
        level,z=f"L{n+1}",self.floors[n]
        cap=(self.floors[n+1] if n+1<len(self.floors) else self.top)-.229
        b.active_floor=collection(b.model,level)
        holes=[core.hole for core in self.cores]+[self.shaft_opening] if n else []
        self.slab(level+"-continuous-slab",z,cap,holes)
        self.endwalls(level,n,z,cap)
        self.outer_service_wall(level,z,cap)
        self.staircase(level,n,z,cap)
        self.corridor(level,z,cap)
        self.lift(level,z,cap)
        # Separate the closed service bay and lift surround from adjacent suites.
        self.lift_side_room(level,z,cap)
        for north,rows in ((False,self.south_bays),(True,self.north_bays)):
            for i,(left,right) in enumerate(rows,1):
                self.suite(level,z,cap,north,left,right,i,n==0)

    def run(self):
        self.site_and_entrance()
        for n in range(len(self.floors)):
            self.storey(n)
        self.flat_roof()
        e=self.surface["entry"]
        total=sum(room["use"]=="dormitory" for room in self.rooms)
        return {
            **{k:self.input[k] for k in ("part_id","entity_id","geometry_revision","coordinates")},
            "display_name":self.opt["display_name"],"scene":self.scene.name,"collection":"Campus_Model",
            "levels":[{"id":f"L{n+1}","floor_z_m":z,"state":"inferred"} for n,z in enumerate(self.floors)],
            "rooms":self.rooms,"paths":self.paths,"site_contacts":self.surface["contacts"],
            "control_points":self.b.verify_points,"site_surface_component_ids":["display-ground"],
            "design_ground_outline":self.surface["design_ground_outline"],"site_replacement_outline":self.surface["replacement_outline"],
            "entry_approach":{"facing":e["side"],"road_id":e["road"],
                    "outer_foot_xyz_m":self.f.xyz(e["approach_local"][0]),"road_center_xy_m":e["road_xy_m"],
                    "wall_to_road_center_m":e["road_distance_m"]},
            "design_display_elevations_m":{"first_floor":self.base,"main_roof":self.top+.082,"structural_deck":self.top,"highest_roof":self.max_top,
                "frozen_nominal_relative_height":self.input["nominal_relative_display_height_m"],"state":"inferred"},
            "floor_count_evidence":{"state":"inferred","known_lower_bound":2,"display_floors":len(self.floors),
                                    "source_ids":[self.b.tag+"-FIT",self.b.tag+"-DESIGN"]},
            "dorm_capacity_basis":{"beds_per_dorm_suite":1,"public_gross_area_per_student_m2":19.,
                "source_ids":[self.b.tag+"-FIT"],"constructed_suite_count":total,"constructed_beds":total,
                "constructed_private_bathrooms":total,"constructed_balconies":total,"room_count_state":"inferred"},
            "elevator_display":{"source_id":self.b.tag+"-FIT","documentation_levels_start_at":2,
                "documented_stop_levels":None,"demonstration_open_at":self.lift_open,"landings":self.landings,
                "car_body_component_id":self.lift_open+"-lift-car-body", "car_platform_component_id":self.lift_open+"-lift-car-platform",
                "car_open_route_id":self.lift_open+"-lift-open-car","local_shaft_bounds_m":self.shaft_opening,"state":"inferred"},
            "geometry_design_variant":self.opt,
        }


def build(root):
    save(root,Single119)
