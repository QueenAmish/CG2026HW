"""Use the checked courtyard kernel with separately evidenced south residence layouts."""

import json

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from build_yard import Yard, camera_preview
from south_fittings import bike_shelters, electrical_fixtures, place_beds, private_bath, support_wing
from white_mesh import Geometry, collection, frame_opening
from yard_fittings import room_services


class SouthDorm(Yard):
    def __init__(self,root,scene):
        super().__init__(root,scene)
        self.private = self.opt["bath_layout"]=="private"

    def wing(self,level,z,cap,n,part,frames):
        if not self.private:
            return super().wing(level,z,cap,n,part,frames)
        b=self.b
        groups=[(0.,self.w,3.510,self.w-.228,self.stairs[0],True),
                (self.e,self.l,self.e+.218,self.l-3.343,self.stairs[1],False)]
        for i,(l,r,x0,x1,stairs,laundry) in enumerate(groups,1):
            use="laundry" if laundry else "storage"
            key=f"{level}-{use}-wing"
            doors=stairs.openings(z)
            t=(x0+x1)/2
            door=(t-.52,t+.52,z,z+2.243)
            doors.append(door)
            b.wall_bands(part,l,r,self.s-.108,self.s,z,cap,doors)
            junction=x0 if laundry else x1
            part.box(junction-.060,junction+.060,self.s,self.d-.228,z,cap)
            for op in doors:
                frame_opening(frames,op,self.s-.104,.077,open_floor=True)
            assets=support_wing(b,key,x0,x1,self.s,self.d-.25,z,laundry)
            self.room(key,level,use,"洗衣辅助间" if laundry else "保洁储物间",assets)
            self.path(key+"-entry",level,[(t,self.cy,z),(t,self.s+.26,z),(t,self.s+2.16,z)],.145)
            if n:
                stairs.guard(b,f"{level}-stair-{i}",z)
            self.room(f"{level}-stair-{i}",level,"stairwell","双跑实体梯间",[])
            if n+1<len(self.floors):
                route=stairs.connect(b,f"{level}-stair-{i}",z,self.floors[n+1]-z,self.cy)
                self.path(f"{level}-to-L{n+2}-stair-{i}",f"L{n+2}",route,.205)

    def dormitory(self,level,key,l,r,z,cap,door_x,part,frames):
        assets=place_beds(self.loft,self.b,key,l,r,z)
        assets.extend(room_services(self.b,key,l,r,z,cap))
        self.room(key,level,"dormitory","学生六人寝室",assets,beds=6,local_bounds_m=[l,.233,r,self.c])
        mid=(l+r)/2
        if self.private:
            room=key+"-ensuite"
            left,right=l+1.505,l+3.045
            v=4.665
            items,inside=private_bath(self.b,room,left,right,v,self.c,z,cap,part,frames)
            self.room(room,level,"private_bath","寝室独立卫浴",items,
                      local_bounds_m=[left,v,right,self.c],en_suite_for=key)
            self.rooms[-2]["private_bathroom_id"]=room
            self.path(room+"-entry-from-suite",level,
                      [(door_x,v-.32,z),(inside,v-.32,z),(inside,v+.18,z),(inside,v+.59,z),
                       (inside,self.c-.61,z)],.109)
            self.path(key+"-entry-from-hall",level,
                      [(door_x,self.cy,z),(door_x,self.c+.25,z),(door_x,self.c-.28,z),
                       (door_x,v-.32,z),(mid,3.80,z),(mid,1.28,z)],.132)
        else:
            self.path(key+"-entry-from-hall",level,
                      [(mid,self.cy,z),(mid,self.c+.23,z),(mid,self.c-.414,z),
                       (mid,(1.267+self.c)/2.,z),(mid,1.267,z)],.176)

    def storey(self,n):
        b=self.b
        level=f"L{n+1}"
        z=self.floors[n]
        top=self.floors[n+1] if n+1<len(self.floors) else self.top
        cap=top-.228
        b.active_floor=collection(b.model,level)
        self.slab(level+"-continuous-slab",z,top,[s.hole for s in self.stairs] if n else [])
        ext,part,frames,glass,finish=[Geometry() for _ in range(5)]
        self.perimeter(n,z,cap,ext,frames,glass,finish)
        self.wing(level,z,cap,n,part,frames)
        override=self.opt["room_overrides"].get(str(n+1),{})
        for i,(l,r) in enumerate(zip(self.bays,self.bays[1:])):
            if i:
                part.box(l-.062,l+.062,.233,self.c,z,cap)
            use=override.get(str(i),"dormitory")
            key=f"{level}-{use}-{i+1:02}"
            u=(l+r)/2 if not self.private else r-1.805
            width=.521 if not self.private else .495
            door=(u-width,u+width,z,z+2.213)
            b.wall_bands(part,l,r,self.c,self.c+.165,z,cap,[door])
            frame_opening(frames,door,self.c+.024,.102,open_floor=True)
            frames.box(u+width-.063,u+width-.017,self.c-.734,self.c+.034,z+.013,z+2.181)
            frames.tube((u+width-.072,self.c-.665,z+1.034),(u+width-.096,self.c-.665,z+1.034),.016)
            if use=="electrical":
                fixtures=electrical_fixtures(b,key,l,r,z,self.c)
                self.room(key,level,use,"电房",fixtures,local_bounds_m=[l,.233,r,self.c])
                self.path(key+"-maintenance-entry",level,
                          [(u,self.cy,z),(u,self.c+.22,z),(u,self.c-.39,z),(u,self.c-2.89,z)],.17)
            else:
                self.dormitory(level,key,l,r,z,cap,u,part,frames)
        lights=Geometry()
        for l,r in zip(self.bays,self.bays[1:]):
            x=(l+r)/2
            lights.chamfer_box(x-.65,x+.65,self.cy-.071,self.cy+.071,cap-.057,cap,.018)
        b.create(level+"-corridor-lights",lights,"equipment","ceramic")
        for x in self.bays[1:-1]:
            finish.box(x-.075,x+.075,.232,self.c-.006,cap-.141,cap)
        b.create(level+"-exterior-wall",ext,"wall","plaster",walk="obstacle",src=[b.tag+"-PLAN",b.tag+"-DESIGN"])
        b.create(level+"-interior-partitions",part,"wall","interior",walk="obstacle")
        b.create(level+"-doors-and-window-frames",frames,"window","window",walk="obstacle")
        b.create(level+"-set-in-panes",glass,"window","pane",walk="obstacle")
        b.create(level+"-trim-and-structural-beams",finish,"trim","structure",walk="obstacle")
        self.room(level+"-corridor",level,"corridor","贯通院侧走廊",[])
        self.path(level+"-corridor-run",level,[(t,self.cy,z) for t in [.56,*self.bays[1:-1],self.l-.61]],.247)

    def run(self):
        data=super().run()
        if self.gate.side=="west":
            ground=self.surface["site"]
            tree=BVHTree.FromPolygons([Vector(v) for v in ground["vertices"]],ground["faces"])
            x,y=self.f.xy(-.38,self.s*.34)
            hit=tree.ray_cast(Vector((x,y,self.base+3)),Vector((0,0,-1)),8.)[0]
            if hit is None:
                raise ValueError("西墙外缘地面没有覆盖")
            # This station is on the open toe beyond the entry podium. The
            # stairs and mouth have their own separate route stations.
            next(p for p in data["site_contacts"] if p["id"]=="西端坡脚")["xyz"]=[x,y,hit.z]
        if self.opt.get("candidate_bike_shelters"):
            data["north_bike_shelter_designs"]=bike_shelters(
                self.b,self.f,self.surface,self.opt["candidate_bike_shelters"])
        data["floor_count_evidence"]={
            "state":self.opt["floor_count_state"],
            "source_id":self.b.tag+("-402" if self.private else "-RENO"),
            "source_floor_count":None if self.private else 5,
            "known_lower_bound":4 if self.private else 5,
        }
        capacity=data["dorm_capacity_basis"]
        dorm=capacity["constructed_suite_count"]
        capacity.update({"constructed_beds":dorm*6,"bathroom_layout":"private" if self.private else "public",
                         "public_toilet_and_shower_rooms_per_floor":0 if self.private else 2,
                         "private_bathrooms":dorm if self.private else 0,
                         "room_count_status":"inferred_display" if self.private else "matches_renovation_count"})
        return data


def build(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="SYSU South Residence"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    project=SouthDorm(root,scene)
    data=project.run()
    camera_preview(project,scene)
    scene["part_id"]=data["part_id"]
    scene["display_name"]=data["display_name"]
    scene["design_footprint_basis"]="R001 reference outline and normalized court geometry"
    (root/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)
    print(data["display_name"],data["dorm_capacity_basis"])
