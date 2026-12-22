"""Create the two individually evidenced long-block residence white models."""

import gzip
import json
import bpy

from build_yard import Yard, camera_preview, read
from gallery_fittings import (balcony_fixtures, ceiling_service, four_beds,
                              luggage, make_private_bath, recharge_terminal)
from gallery_stairs import StairCore
from plate_layout import PlatePlan
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing
from yard_fittings import furniture, open_bowl


class Gallery(Yard):
    def __init__(self,root,scene):
        self.root,self.scene=root,scene
        self.input=read(root/"campus_input.json")
        self.opt=read(root/"design.json")
        self.surface=json.loads(gzip.decompress((root/"site_display.json.gz").read_bytes()))
        self.f=PlatePlan(self.input["frozen_plan"])
        self.gate=self.f.door(self.opt)
        self.b=BuildingMeshes(scene,self.f,self.input,self.opt["tag"])
        self.l,self.d=self.f.length,self.f.depth
        self.w,self.e,self.s=0.,self.l,self.d
        self.c,self.cy=self.f.corridor_south,self.f.corridor_y
        self.cores=(StairCore(1.655,3.26,4.617,8.185),StairCore(self.l-1.652,3.26,4.617,8.185))
        self.lift_x=self.l*self.opt["lift_fraction"]
        self.lift_y0,self.lift_y1=6.590,8.995
        self.lift_half=1.110
        self.lift_open="L3"
        self.service_west,self.service_east=self.lift_x-2.164,self.lift_x+1.665
        self.suite_bounds=[]
        for lo,hi in ((3.235,self.service_west),(self.service_east,self.l-3.235)):
            cuts=[lo+i*(hi-lo)/5 for i in range(6)]
            self.suite_bounds.extend(zip(cuts,cuts[1:]))
        self.floors,self.paths,self.rooms,self.landings=[],[],[],[]
        self.loft=furniture("resident-fit")
        self.base=self.surface["floor_z_m"]
        z=self.base
        for h in self.opt["floor_to_floor_m"]:
            self.floors.append(z)
            z+=h
        self.top,self.max_top=z,z

    def active_rooms(self,n):
        if n:
            return list(enumerate(self.suite_bounds,1))
        if self.opt["first_floor_beds"]=="partial_east_side":
            return list(enumerate(self.suite_bounds[5:],6))
        return []

    def slab(self,level,z,up,holes,*,roof=False):
        # Split the rectangular deck at openings, keeping finished floor
        # planes flat and leaving actual stair and lift openings.
        xs=sorted({0.,self.l,*(x for lo,hi,_,_ in holes for x in (lo,hi))})
        panel=Geometry()
        for left,right in zip(xs,xs[1:]):
            center=(left+right)*.5
            gaps=sorted((back,front) for lo,hi,back,front in holes if lo<center<hi)
            south=0.
            for back,front in gaps:
                panel.box(left,right,south,back,z-.229,z)
                south=front
            panel.box(left,right,south,self.d,z-.229,z)
        obj,points=self.b.add(level,panel,"roof" if roof else "floor","roof" if roof else "floor",
                              walk="both",src=[self.b.tag+"-PLAN",self.b.tag+"-DESIGN"])
        if level in {"L1-continuous-slab","L6-continuous-slab"}:
            self.b.add_checks(obj,points,(0,2,6))

    def stairs(self,level,n,z,cap,part,frames):
        b=self.b
        for j,core in enumerate(self.cores,1):
            a,c=(0.,3.235) if j==1 else (self.l-3.235,self.l)
            key=level+"-stair-"+str(j)
            ops=core.openings(z)
            b.wall_bands(part,a,c,self.c-.124,self.c,z,cap,ops)
            for op in ops:
                frame_opening(frames,op,self.c-.123,.115,open_floor=True)
            rib=c-.11 if j==1 else a
            part.box(rib,rib+.11,.214,self.c-.118,z,cap)
            part.box(a+.23,c-.09,2.30,2.422,z,cap)
            if n:
                core.floor_guard(b,level,z,key,a,c)
            self.room(key,level,"stairwell","端部双跑楼梯",[])
            if n+1<len(self.floors):
                landing="L"+str(n+2)
                route=core.span_stairs(b,key,z,self.floors[n+1]-z,self.cy)
                self.path(f"{level}-to-{landing}-stair-{j}",landing,route,.185)

    def lift(self,level,z,cap):
        b=self.b
        x,y0,y1=self.lift_x,self.lift_y0,self.lift_y1
        width=self.lift_half
        shaft,frame,panels,call=Geometry(),Geometry(),Geometry(),Geometry()
        for a,c in ((x-width,x-width+.145),(x+width-.145,x+width)):
            shaft.box(a,c,y0,y1+.036,z,cap)
        shaft.box(x-width+.145,x+width-.145,y0,y0+.122,z,cap)
        door=(x-.592,x+.592,z,z+2.235)
        b.wall_bands(shaft,x-width+.14,x+width-.14,y1-.092,y1+.062,z,cap,[door])
        frame_opening(frame,door,y1-.090,.155,open_floor=True,width=.047)
        frame.chamfer_box(x-.558,x+.558,y1-.126,y1+.115,z-.032,z+.004,.009)
        open_door=level==self.lift_open
        if open_door:
            panels.box(x-.907,x-.559,y1-.075,y1-.034,z+.013,z+2.166)
            panels.box(x+.559,x+.907,y1-.075,y1-.034,z+.013,z+2.166)
        else:
            for a,c in ((x-.553,x-.006),(x+.006,x+.553)):
                panels.chamfer_box(a,c,y1-.073,y1-.022,z+.012,z+2.180,.012)
        call.chamfer_box(x+.694,x+.819,y1+.048,y1+.118,z+1.006,z+1.488,.029)
        call.tube((x+.756,y1+.114,z+1.220),(x+.756,y1+.137,z+1.220),.024,18)
        call.tube((x+.756,y1+.114,z+1.109),(x+.756,y1+.137,z+1.109),.024,18)
        call.chamfer_box(x-.258,x+.258,y1+.043,y1+.091,z+2.37,z+2.492,.026)
        # Rails have real shafts on both sides of the car outline.
        for side in (-1,1):
            call.box(x+side*.890-.026,x+side*.890+.026,y0+.536,y0+.619,z,cap)
        key=level+"-lift"
        b.create(key+"-shaft",shaft,"wall","structure",walk="obstacle")
        b.create(key+"-door-frame",frame,"door","metal",walk="obstacle")
        b.create(key+"-door-leaves",panels,"door","darker",walk="obstacle")
        b.create(key+"-call-and-indicator",call,"equipment","metal",room=key,fixture="lift_call_and_indicator")
        self.room(key,level,"lift_lobby","电梯厅与等候区",[key+"-call-and-indicator"],
                  door_state="display_open" if open_door else "display_closed",stop_state="inferred_display")
        self.path(key+"-corridor-to-landing",level,[(x,self.cy,z),(x,y1+.812,z),(x,y1+.401,z)],.215)
        self.landings.append({"level":level,"door_component_id":key+"-door-leaves",
                              "frame_component_id":key+"-door-frame","shaft_component_id":key+"-shaft",
                              "route_id":key+"-corridor-to-landing","display_car_docked":open_door,
                              "known_actual_stop":None})
        if open_door:
            platform,cab=Geometry(),Geometry()
            platform.chamfer_box(x-.864,x+.864,y0+.162,y1-.103,z-.106,z,.008)
            for a,c in ((x-.864,x-.817),(x+.817,x+.864)):
                cab.box(a,c,y0+.182,y1-.112,z,z+2.224)
            cab.box(x-.818,x+.818,y0+.178,y0+.235,z,z+2.224)
            cab.chamfer_box(x-.863,x+.863,y0+.174,y1-.105,z+2.219,z+2.292,.014)
            cab.tube((x-.746,y0+.262,z+1.037),(x+.745,y0+.262,z+1.037),.018,16)
            cab.tube((x+.777,y0+.374,z+1.035),(x+.777,y1-.245,z+1.035),.021,16)
            cab.chamfer_box(x-.636,x+.634,y0+.694,y0+.843,z+2.184,z+2.219,.023)
            b.create(key+"-car-platform",platform,"floor","floor",walk="both")
            b.create(key+"-car-body",cab,"equipment","interior",walk="obstacle")
            self.path(key+"-open-car",level,[(x,y1+.40,z),(x,y1+.09,z),(x,y1-.179,z),(x,y1-1.166,z)],.165)

    def service_room(self,level,n,z,cap,walls,frames):
        b=self.b
        x,l,r=self.lift_x,self.service_west,self.service_east
        back=self.lift_y0-.074
        door_x=x-1.621
        hole=(door_x-.426,door_x+.426,z,z+2.152)
        b.wall_bands(walls,l,r,back-.057,back+.066,z,cap,[hole])
        frame_opening(frames,hole,back-.045,.106,width=.031,open_floor=True)
        frames.box(hole[1]-.035,hole[1]+.001,back-.563,back-.047,z+.014,z+2.106)
        if not n:
            walls.box(l-.068,l+.068,.225,self.c+.02,z,cap)
            if self.opt["first_floor_beds"]=="none_listed":
                walls.box(r-.068,r+.068,.225,self.c+.02,z,cap)
        walls.box(x+self.lift_half,r,self.lift_y1-.061,self.lift_y1+.025,z,cap)
        cabinet,piping=Geometry(),Geometry()
        for near,far in ((1.03,1.646),(1.693,2.408),(4.955,5.748)):
            cabinet.chamfer_box(r-.621,r-.122,near,far,z,z+1.84,.019)
            cabinet.chamfer_box(r-.650,r-.613,near+.028,far-.026,z+.082,z+1.814,.008)
            for height in (.317,.367,.417):
                cabinet.box(r-.656,r-.636,near+.105,far-.11,z+height,z+height+.012)
            cabinet.tube((r-.657,(near+far)*.5,z+1.014),(r-.657,(near+far)*.5,z+1.167),.011,12)
        piping.chamfer_box(r-.599,r-.233,3.062,3.557,z,z+.780,.021)
        open_bowl(piping,(r-.418,3.305),(.278,.321),(.237,.277),(z+.865,z+.780),"rectangle")
        piping.tube((r-.418,3.305,z+.780),(r-.418,3.305,z+.785),.015,18)
        piping.tube((r-.198,3.491,z+.859),(r-.198,3.491,z+1.108),.016,14)
        piping.tube((r-.198,3.491,z+1.105),(r-.398,3.491,z+1.105),.016,14)
        for u in (r-.243,r-.355):
            piping.tube((u,4.535,z+.012),(u,4.535,cap),.034,14)
            for height in (.92,1.82):
                piping.box(u-.037,r-.081,4.495,4.575,z+height,z+height+.046)
        key=level+"-housekeeping-room"
        data=((cabinet,"storage-lockers","housekeeping_lockers"),(piping,"service-sink","service_sink_and_riser"))
        ids=[]
        for geo,suffix,fixture in data:
            item=key+"-"+suffix
            b.create(item,geo,"equipment","structure",room=key,fixture=fixture,walk="obstacle")
            ids.append(item)
        self.room(key,level,"housekeeping","家政清洁与竖管检修",ids,
                  local_bounds_m=[l,.23,r,back],layout_state="inferred")
        self.path(key+"-from-gallery",level,[(door_x,self.cy,z),(door_x,back+.27,z),
                  (door_x,back-.34,z),(x-.337,4.32,z),(x-.337,2.11,z)],.15)

    def rear_face(self,level,n,z,cap,ext,frames,glass,trim):
        b=self.b
        y=self.d
        if not n:
            for k in (0.107,.192,.274,.364,.453,.545,.633,.724,.821,.906):
                x=self.l*k
                if self.gate.side=="north" and abs(x-self.gate.lateral)<1.48:
                    continue
                ext.chamfer_box(x-.178,x+.178,y-.36,y-.013,z,cap,.021)
            if self.gate.side=="north":
                x=self.gate.lateral
                a=self.opt["entry_half_width_m"]-.128
                for pier in (x-a,x+a):
                    ext.chamfer_box(pier-.166,pier+.166,y-.334,y+.024,z,cap,.013)
                ext.chamfer_box(x-a-.166,x+a+.166,y-.334,y+.019,z+2.53,cap,.014)
            trim.box(0.,self.l,y-.218,y,cap-.182,cap)
            return
        openings=[]
        count=10 if self.opt["north_gallery"]=="open_band" else 9
        for i in range(count):
            x=self.l*(i+.5)/count
            half=1.558 if self.opt["north_gallery"]=="open_band" else (.946 if i%3 else 1.146)
            bottom=1.095 if self.opt["north_gallery"]=="open_band" else 1.246
            op=(x-half,x+half,z+bottom,z+2.298)
            openings.append(op)
            trim.chamfer_box(x-half-.064,x+half+.066,y-.226,y+.086,z+bottom-.075,z+bottom,.011)
            if self.opt["north_gallery"]=="punched":
                glazing(frames,glass,op,y-.163,.082,panes=2,transom=i%3==0)
            else:
                for j in range(3):
                    u=x-half+(j+1)*2*half/4
                    trim.box(u-.018,u+.018,y-.043,y-.009,z+bottom,z+2.298)
        b.wall_bands(ext,0.,self.l,y-.23,y,z,cap,openings)

    def ends(self,n,z,cap,ext,frames,glass,trim):
        b=self.b
        for j,(left,right) in enumerate(((0.,.229),(self.l-.229,self.l))):
            windows=[(v-.728,v+.729,z+1.156,z+2.192) for v in (4.483,6.881)]
            for opening in windows:
                glazing(frames,glass,opening,left+.061,.091,axis="y",panes=2)
            if not n and j==0 and self.gate.side=="west":
                o=(self.cy-.98,self.cy+.98,z,z+2.42)
                windows.append(o)
                frame_opening(frames,o,left+.053,.132,axis="y",open_floor=True)
            b.wall_bands(ext,0.,self.d,left,right,z,cap,windows,axis="y")
            outer=left-.052 if j==0 else right+.052
            trim.tube((outer,1.77,z+.017),(outer,1.77,cap+.225),.041,14)
            for h in (.458,1.873):
                trim.box(outer-.033,outer+.033,1.724,1.814,z+h,z+h+.046)
        for l,r in ((0.,3.235),(self.l-3.235,self.l),(self.service_west,self.service_east)):
            x=(l+r)/2
            op=(x-.825,x+.825,z+.961,z+2.192)
            b.wall_bands(ext,l,r,0.,.229,z,cap,[op])
            glazing(frames,glass,op,.077,.092,panes=2,transom=True)

    def balcony(self,level,base,n,l,r,z,cap,part,frames,glass,trim):
        b=self.b
        mid=(l+r)/2
        edge=1.456
        op=(mid-.66,mid+.66,z,z+2.238)
        win=(max(r-1.232,op[1]+.076),r-.278,z+.981,z+2.238)
        b.wall_bands(part,l,r,edge,edge+.230,z,cap,[op,win])
        frame_opening(frames,op,edge+.042,.129,open_floor=True)
        glazing(frames,glass,win,edge+.057,.095,panes=2)
        # A separate stored sliding leaf reveals the true opening.
        p=(op[0]-.434,op[0]-.021,z+.028,z+2.191)
        glazing(frames,glass,p,edge+.074,.069,panes=1)
        # Guides and sill are actual components under the approach.
        trim.chamfer_box(op[0]-.472,op[1]+.037,edge+.097,edge+.177,z-.015,z+.006,.009)
        trim.chamfer_box(op[0]-.472,op[1]+.037,edge+.047,edge+.076,z+2.208,z+2.252,.012)
        if self.opt["balcony_style"]=="solid_lower":
            trim.box(l+.065,r-.065,.035,.178,z,z+.584)
            start=z+.584
        else:
            trim.box(l+.065,r-.065,.032,.173,z,z+.27)
            start=z+.270
        trim.tube((l+.076,.105,z+1.093),(r-.077,.105,z+1.093),.032,14)
        trim.tube((l+.073,.104,start+.065),(r-.072,.104,start+.065),.018)
        for j in range(1,15):
            u=l+.093+j*(r-l-.174)/15.
            trim.tube((u,.105,start+.004),(u,.105,z+1.084),.012,10)
        key=base+"-balcony"
        assets=[balcony_fixtures(b,key,l,r,z,cap)]
        self.room(key,level,"balcony","独立南阳台",assets,linked_to_suite=base,
                  local_bounds_m=[l,.03,r,edge])
        self.path(key+"-entry-from-suite",level,[(mid,2.225,z),(mid,1.734,z),(mid,1.594,z),
                                                (mid,1.264,z),(mid,.655,z)],.151)

    def suite(self,level,n,i,l,r,z,cap,part,frames,glass,trim):
        b=self.b
        key=f"{level}-dormitory-{i:02}"
        c=self.c
        part.box(l-.067,l+.067,.052,c,z,cap)
        if i in (5,10):
            part.box(r-.062,r+.062,.052,c,z,cap)
        door_x=(l+r)/2+.396
        threshold=(door_x-.498,door_x+.498,z,z+2.220)
        b.wall_bands(part,l,r,c-.036,c+.129,z,cap,[threshold])
        frame_opening(frames,threshold,c+.021,.101,open_floor=True)
        frames.box(threshold[1]-.054,threshold[1]-.016,c-.76,c+.101,z+.014,z+2.183)
        frames.tube((threshold[1]-.072,c-.692,z+1.053),
                    (threshold[1]-.106,c-.690,z+1.053),.013)
        furnishings=four_beds(self.loft,b,key,l,r,z)
        furnishings.append(ceiling_service(b,key,l,r,z,cap))
        bathroom=key+"-ensuite"
        assets,mouth=make_private_bath(b,bathroom,l+.133,l+1.798,6.654,c-.043,z,cap,part,frames)
        self.room(key,level,"dormitory","四人寝室",furnishings,beds=4,private_bathroom_id=bathroom,
                  balcony_id=key+"-balcony",local_bounds_m=[l,1.689,r,c],entry_x_m=door_x)
        self.room(bathroom,level,"private_bath","寝室独立卫生间",assets,en_suite_for=key,
                   local_bounds_m=[l+.133,6.654,l+1.798,c-.043])
        self.path(bathroom+"-entry-from-suite",level,[(door_x,6.276,z),(mouth,6.276,z),
                  (mouth,6.882,z),(mouth,7.256,z),(mouth,c-.55,z)],.104)
        m=(l+r)/2
        self.path(key+"-entry-from-hall",level,[(door_x,self.cy,z),(door_x,c+.244,z),
                  (door_x,c-.31,z),(door_x,6.276,z),(m,5.869,z),(m,2.225,z)],.139)
        self.balcony(level,key,n,l,r,z,cap,part,frames,glass,trim)

    def pilotis(self,level,z,cap,ext,part,frames):
        b=self.b
        candidates=self.suite_bounds if self.opt["first_floor_beds"]=="none_listed" else self.suite_bounds[:5]
        stations=sorted({round(x,6) for limits in candidates for x in limits
                         if 3.28<x<self.l-3.27})
        for x in stations:
            for y in (.34,5.76):
                ext.chamfer_box(x-.157,x+.157,y-.166,y+.166,z,cap,.016)
        self.room(level+"-underfloor","L1","circulation","柱廊架空通行",[])
        if self.opt["first_floor_beds"]=="none_listed":
            x0,x1,y0,y1=6.579,13.338,2.714,self.c-.137
            for u in (x0,x1-.142):
                part.box(u,u+.142,y0,y1,z,cap)
            part.box(x0+.143,x1-.141,y0,y0+.18,z,cap)
            x=(x0+x1)/2
            hole=(x-.692,x+.692,z,z+2.252)
            b.wall_bands(part,x0,x1,y1,y1+.166,z,cap,[hole])
            frame_opening(frames,hole,y1+.033,.102,open_floor=True)
            key=level+"-luggage-service"
            assets=luggage(b,key,x0,x1,y0,y1,z)
            self.room(key,level,"luggage_storage","首层行李存放与接待",assets,
                      local_bounds_m=[x0,y0,x1,y1])
            self.path(key+"-storage-entry",level,[(x,self.cy,z),(x,y1+.29,z),(x,y1-.36,z),
                      (x,(y0+y1)/2,z)],.171)
        else:
            key=level+"-service-pos"
            x=8.196
            self.room(key,level,"campus_service","首层充值服务候选",recharge_terminal(b,key,x,self.d,z))
            self.path(key+"-from-gallery",level,[(x,self.cy,z),(x,self.d-1.455,z)],.14)

    def storey(self,n):
        b=self.b
        level=f"L{n+1}"
        z=self.floors[n]
        top=self.floors[n+1] if n+1<len(self.floors) else self.top
        cap=top-.229
        b.active_floor=collection(b.model,level)
        holes=[s.hole for s in self.cores]+[(self.lift_x-.962,self.lift_x+.962,self.lift_y0+.122,self.lift_y1-.09)]
        self.slab(level+"-continuous-slab",z,top,holes if n else [])
        ext,part,frames,glass,trim=[Geometry() for _ in range(5)]
        self.rear_face(level,n,z,cap,ext,frames,glass,trim)
        self.ends(n,z,cap,ext,frames,glass,trim)
        self.stairs(level,n,z,cap,part,frames)
        for i,(l,r) in self.active_rooms(n):
            self.suite(level,n,i,l,r,z,cap,part,frames,glass,trim)
        if not n:
            self.pilotis(level,z,cap,ext,part,frames)
        self.lift(level,z,cap)
        self.service_room(level,n,z,cap,part,frames)
        lights=Geometry()
        for x in (self.l*.105,self.l*.242,self.l*.381,self.l*.523,self.l*.653,self.l*.788,self.l*.916):
            lights.chamfer_box(x-.548,x+.548,self.cy-.071,self.cy+.071,cap-.054,cap,.018)
        b.create(level+"-gallery-lights",lights,"equipment","ceramic")
        b.create(level+"-exterior-and-columns",ext,"wall","plaster",walk="obstacle",src=[b.tag+"-PLAN",b.tag+"-DESIGN"])
        b.create(level+"-interior-partitions",part,"wall","interior",walk="obstacle")
        b.create(level+"-entry-and-balcony-door-frames",frames,"window","window",walk="obstacle")
        b.create(level+"-opening-glass",glass,"window","pane",walk="obstacle")
        b.create(level+"-rail-sills-and-drainage",trim,"trim","structure",walk="obstacle")
        self.room(level+"-continuous-gallery",level,"corridor","北侧连续走廊",[])
        self.path(level+"-continuous-gallery-walk",level,[(x,self.cy,z) for x in (.61,3.24,self.l*.50,self.l-3.24,self.l-.65)],.241)

    def roof(self):
        super().roof()
        x,z=self.lift_x,self.top
        g=Geometry()
        g.chamfer_box(x-1.232,x+1.232,self.lift_y0-.141,self.lift_y1+.209,z,z+1.259,.046)
        g.chamfer_box(x-1.292,x+1.292,self.lift_y0-.203,self.lift_y1+.271,z+1.252,z+1.346,.037)
        for i in range(5):
            h=z+.734+i*.063
            g.box(x-.39,x+.39,self.lift_y1+.218,self.lift_y1+.25,h,h+.025)
        self.b.create("lift-overrun-roof-volume",g,"equipment","structure",layer=self.b.roof,
                      src=[self.b.tag+"-FIT",self.b.tag+"-DESIGN"])
        self.max_top=max(self.max_top,z+1.346)

    def run(self):
        self.site_and_entrance()
        for i in range(len(self.floors)):
            self.storey(i)
        self.roof()
        e=self.surface["entry"]
        dormitories=sum(r["use"]=="dormitory" for r in self.rooms)
        return {
            **{k:self.input[k] for k in ("part_id","entity_id","geometry_revision","coordinates")},
            "display_name":self.opt["display_name"],"scene":self.scene.name,"collection":"Campus_Model",
            "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred"} for i,z in enumerate(self.floors)],
            "rooms":self.rooms,"paths":self.paths,"site_contacts":self.surface["contacts"],
            "control_points":self.b.verify_points,"site_surface_component_ids":["display-ground"],
            "site_replacement_outline":self.surface["replacement_outline"],
            "design_ground_outline":self.surface["design_ground_outline"],
            "entry_approach":{"facing":e["side"],"road_id":e["road"],
                    "outer_foot_xyz_m":self.f.xyz(e["approach_local"][0]),"road_center_xy_m":e["road_xy_m"],
                    "wall_to_road_center_m":e["road_distance_m"]},
            "design_display_elevations_m":{"first_floor":self.base,"main_roof":self.top,"highest_roof":self.max_top,
                "frozen_nominal_relative_height":self.input["nominal_relative_display_height_m"],"state":"inferred"},
            "floor_count_evidence":{"source_id":self.b.tag+("-L601" if self.b.tag=="D124" else "-OLDHEIGHT"),
                "state":self.opt["evidence_levels"],"known_lower_bound":6 if self.b.tag=="D124" else 8,
                "display_floors":len(self.floors)},
            "dorm_capacity_basis":{"beds_per_dorm_suite":4,"public_gross_area_per_student_m2":12.5,
                "source_ids":[self.b.tag+"-FIT"],"constructed_suite_count":dormitories,"constructed_beds":dormitories*4,
                "constructed_private_bathrooms":dormitories,"constructed_balconies":dormitories,
                "first_floor_use":self.opt["first_floor_beds"]},
            "elevator_display":{"source_id":self.b.tag+"-FIT","documentation_levels_start_at":3,
                "documented_stop_levels":None,"demonstration_open_at":self.lift_open,"landings":self.landings,
                "car_body_component_id":self.lift_open+"-lift-car-body",
                "car_platform_component_id":self.lift_open+"-lift-car-platform","car_open_route_id":self.lift_open+"-lift-open-car",
                "local_shaft_bounds_m":[self.lift_x-self.lift_half,self.lift_y0,self.lift_x+self.lift_half,self.lift_y1],
                "state":"inferred_equipment_layout"},
            "geometry_design_variant":self.opt,
        }


def build(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="Campus Gallery Dorm"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    project=Gallery(root,scene)
    result=project.run()
    camera_preview(project,scene)
    scene["part_id"]=result["part_id"]
    scene["display_name"]=result["display_name"]
    (root/"model.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                                  encoding="utf-8",newline="\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)
    print(result["display_name"],result["dorm_capacity_basis"])
