"""Construct each double-wing white model from its own plan and use schedule."""

import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from frame import BuildingFrame, front_rooms
from furnishings import living, retail
from stairs import StairCore
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing, readable_sign

WALL = .235
GUARD = .10
SHOPFRONTS = {
    "market":(.86,.34,2.20,2.78), "salon":(.81,.57,2.20,2.14),
    "barber":(.68,.53,2.19,1.6), "boutique_stationery":(.64,.92,2.19,1.7),
    "locks":(.65,.76,2.06,1.6), "tailor":(.65,.61,2.12,1.8),
    "stationery":(.73,.33,2.21,2.06), "store":(.59,1.16,2.11,1.6),
    "entry":(.66,1.08,2.04,1.50),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path,payload):
    path.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")


class MixedUse:
    def __init__(self,scene,inputs,opts,site):
        self.scene, self.inputs, self.opts, self.site = scene,inputs,opts,site
        self.frame = BuildingFrame(inputs["frozen_plan"])
        self.tag = "W"+opts["building_number"]
        self.mesh = BuildingMeshes(scene,self.frame,inputs,self.tag)
        self.n, self.w, self.hall, self.back = self.frame.depth,self.frame.length,self.frame.hall_y,self.frame.shop_back
        self.cores = [StairCore(p["x"],self.frame.stair_low,self.frame.stair_turn,self.frame.stair_high)
                      for p in self.frame.cores]
        self.levels, self.rooms, self.paths = [],[],[]
        self.f0 = site["floor_z_m"]
        self.floor_heights = [opts["ground_floor_height_m"]] + [opts["upper_floor_height_m"]]*(opts["floors"]-1)
        self.top = self.f0+sum(self.floor_heights)
        self.front = front_rooms(opts,self.w)

    def visit(self,lid,stem,points,radius=.14):
        self.paths.append({"id":lid+"-"+stem,"level":lid,
                           "points":[self.frame.xyz(p) for p in points],"clearance_m":radius})

    def room(self,lid,stem,name,use,state="inferred",**fields):
        r = {"id":lid+"-"+stem,"name":name,"level":lid,"use":use,"state":state,"fixture_ids":[]}
        self.rooms.append(r | fields)
        return self.rooms[-1]

    def grade_geometry(self):
        for k, target, role in (("site",self.mesh.site,"site"),("context",self.mesh.context,"reference")):
            raw=self.site[k]
            g=Geometry(); g.push(raw["vertices"],raw["faces"])
            obj=self.mesh.create("display-ground" if k=="site" else "source-ground",g,role,"ground",
                                 layer=target,world=True,walk="support" if k=="site" else None,
                                 src=["V01/校园显示地形",self.tag+"-DESIGN"])
            if k=="site":
                obj.data.materials.append(self.mesh.materials["paving"])
                for row,set_name in zip(obj.data.polygons,raw["groups"],strict=True):
                    row.material_index = int(set_name=="paving")
        skirt=Geometry()
        for edge in self.site["footing"]:
            du,dv=edge["inside_offset"]
            z=self.f0-.225
            for a,b in zip(edge["nodes"],edge["nodes"][1:]):
                x0,y0,z0=a; x1,y1,z1=b
                low_a,low_b=min(z-.035,z0-.045),min(z-.035,z1-.045)
                skirt.push([(x0,y0,low_a),(x1,y1,low_b),(x1+du,y1+dv,low_b),(x0+du,y0+dv,low_a),
                            (x0,y0,z),(x1,y1,z),(x1+du,y1+dv,z),(x0+du,y0+dv,z)],
                           [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        obj,pts=self.mesh.add("skirt-and-retaining-foot",skirt,"foundation","base",layer=self.mesh.found,
                              src=["V01/校园显示地形",self.tag+"-DESIGN"],walk="obstacle")
        self.mesh.add_checks(obj,pts,[0,len(pts)//2,len(pts)-1])

    def slab(self,key,z,layer,index):
        g=Geometry()
        for triangle in self.site["slabs"][index]:
            g.prism(triangle,z-.226,z)
        obj,pts=self.mesh.add(key,g,"floor","floor",layer=layer,walk="both",src=[self.tag+"-OSMLEVEL",self.tag+"-DESIGN"])
        if key=="L1-slab":
            self.mesh.add_checks(obj,pts,(0,3,5))

    def exterior_wall(self,wall,frames,glass,details,opening_store,lo,hi,axis,fixed,side,z,ceil):
        inside = fixed + side * WALL
        low, high = sorted((fixed,inside))
        self.mesh.wall_bands(wall,lo,hi,low,high,z,ceil,[o for o,_ in opening_store],axis)
        for o,kind in opening_store:
            left,right,bottom,top=o
            setback=fixed + side*.075
            frame_low=sorted((setback,setback+side*.075))[0]
            if kind=="door":
                frame_opening(frames,o,frame_low,.09,axis,open_floor=True,width=.05)
                normal0, normal1 = sorted((frame_low + .047, frame_low + .047 + side*.56))
                frames.between(left+.055,left+.088,normal0,normal1,z+.012,top-.065,axis)
                if axis=="x":
                    xh=left+.100
                    yh=normal1-.014 if side>0 else normal0+.014
                    details.tube((xh,yh,z+.96),(xh,yh,z+1.23),.015)
            else:
                glazing(frames,glass,o,frame_low,.07,axis=axis,panes=2 if right-left < 2.25 else 3)
                a,b=sorted((fixed-side*.09,fixed+side*.051))
                details.between(left-.032,right+.032,a,b,bottom-.066,bottom-.008,axis)

    def envelope(self,lid,z,ceil,north,wing_rooms,ground):
        mass,frame,glass,rain=Geometry(),Geometry(),Geometry(),Geometry()
        outer=self.site["outline_uv"]
        for a,b in zip(outer,outer[1:]+outer[:1],strict=True):
            horizontal=abs(b[1]-a[1]) < 1e-6
            along,fixed= (0,1) if horizontal else (1,0)
            lo,hi=sorted((a[along],b[along]))
            v=a[fixed]
            side=(1 if lo==a[along] else -1) * (1 if horizontal else -1)
            axis="x" if horizontal else "y"
            span=hi-lo
            if horizontal and abs(v-self.n) < 1e-6:
                openings=north
            elif horizontal and abs(v) < 1e-6:
                centers=[(p[0]+p[2])/2 for p in wing_rooms if lo<p[0]+.5<hi]
                openings=[((u-.89,u+.89,z+.86,z+2.18),"window") for u in centers]
            elif span > 2.50:
                cols=max(1,int(span/4.0))
                width=min(1.54 if not ground else 1.37,span*.40/cols)
                openings=[((u-width/2,u+width/2,z+(1.05 if axis=="y" else 1.24),z+2.18),"window")
                          for u in (lo+span*(i+.5)/cols for i in range(cols))]
            else:
                openings=[]
            self.exterior_wall(mass,frame,glass,rain,openings,lo,hi,axis,v,side,z,ceil)
        self.mesh.create(lid+"-perimeter",mass,"wall","plaster",walk="obstacle",src=[self.tag+"-DESIGN",self.inputs["geometry_revision"]])
        self.mesh.create(lid+"-exterior-frames",frame,"window","window",walk="obstacle")
        self.mesh.create(lid+"-glass-in-openings",glass,"window","pane",walk="obstacle")
        self.mesh.create(lid+"-sills-and-hardware",rain,"window","pilaster")

    def lights(self,ceil,rooms):
        for rid,u,v in rooms:
            fixture=Geometry()
            fixture.chamfer_box(u-.56,u+.56,v-.096,v+.096,ceil-.084,ceil+.006,.02)
            fixture.chamfer_box(u-.495,u+.495,v-.065,v+.065,ceil-.107,ceil-.080,.017)
            key=rid+"-ceiling-light"
            self.mesh.create(key,fixture,"equipment","pilaster",room=rid)
            next(r for r in self.rooms if r["id"]==rid)["fixture_ids"].append(key)

    def partition_front(self,lid,z,ceil,layout,ground):
        walls, doors = Geometry(),Geometry()
        north=[]
        light_layout=[]
        for i,r in enumerate(layout):
            l,rgt,c=r["left"],r["right"],r["center"]
            span=rgt-l
            if i:
                walls.box(l-.071,l+.071,self.back+.075,self.n-WALL,z,ceil)
            if ground:
                width,sill,window_head,partition=SHOPFRONTS[r["kind"]]
                half=min(width,span*.31)
                opening=(c-half,c+half,z,z+2.32)
                north.append((opening,"door"))
                for aa,bb in ((l+.32,c-half-.09),(c+half+.09,rgt-.32)):
                    span=bb-aa
                    if span <= .26:
                        continue
                    count=max(1,math.ceil(span/partition))
                    module=(bb-aa)/count
                    for col in range(count):
                        bl=aa+col*module
                        br=aa+(col+1)*module
                        left=bl+(.08 if col else 0)
                        right=br-(.08 if col+1<count else 0)
                        north.append(((left,right,z+sill,z+window_head),"window"))
                usage={k:r[k] for k in ("usage_status","usage_source_id","notice_issued_date") if k in r}
                room=self.room(lid,r["id"],r["name"],r["kind"],"documented" if "letting_area_m2" in r else "inferred",
                               letting_area_m2=r.get("letting_area_m2"),**usage)
                coords=(l+.095,self.back+.08,rgt-.095,self.n-WALL)
                if r["kind"] in {"entry","store"}:
                    living(self.mesh,room,coords,z,r["kind"])
                else:
                    retail(self.mesh,room,coords,z,r["kind"])
                path=self.site["front_routes"][r["id"]]
                self.visit(lid,"road-to-"+r["id"],[*path,(c,self.n-2.78,z)],.13)
                pass_door=[(c-.64,c+.64,z,z+2.13)] if r["kind"]=="entry" else []
                if pass_door:
                    self.visit(lid,"vestibule-to-hall",[(c,self.n-2.78,z),(c,self.back+.29,z),(c,self.hall,z)])
            else:
                opening=(c-.63,c+.63,z,z+2.16)
                pass_door=[opening]
                wind=min(1.52, (span-.47)*.51)
                if r.get("alternate",False):
                    north.extend([((c-.99,c+.27,z+.814,z+2.19),"window"),
                                  ((c+.48,c+1.19,z+.96,z+2.19),"window")])
                else:
                    north.append(((c-wind/2,c+wind/2,z+.83,z+2.16),"window"))
                room=self.room(lid,r["id"],"临街生活单元","apartment")
                living(self.mesh,room,(l+.10,self.back+.09,rgt-.10,self.n-WALL),z,"apartment")
                self.visit(lid,"hall-to-"+r["id"],[(c,self.hall,z),(c,self.back-.24,z),(c,self.back+2.05,z)])
            light_layout.append((room["id"],c,(self.back+self.n)*.50))
            self.mesh.wall_bands(walls,l,rgt,self.back-.075,self.back+.075,z,ceil,pass_door)
            for door in pass_door:
                frame_opening(doors,door,self.back-.070,.15,open_floor=True)
        self.mesh.create(lid+"-north-rooms",walls,"wall","interior",walk="obstacle")
        self.mesh.create(lid+"-north-door-frames",doors,"door","door",walk="obstacle")
        self.lights(ceil,light_layout)
        return north

    def wings(self,lid,z,ceil,ground):
        walls,doors, locations=Geometry(),Geometry(),[]
        light_layout=[]
        hall_y=7.25
        y=6.46
        for i,(x0,x1) in enumerate(self.frame.wings):
            x0 += WALL
            x1 -= WALL
            arrangement = (("store","辅助储物"),("apartment","生活起居"),("bath","公用盥洗")) if ground else (
                ("apartment","南向起居单元"),("apartment","南向休息单元"),("bath","楼层盥洗")
            )
            span=x1-x0
            endpoints=[x0,x0+(span-3.15)*.50,x1-3.15,x1]
            tag=("west","east")[i]
            for j,(kind,name) in enumerate(arrangement):
                l,r=endpoints[j:j+2]
                c=(l+r)/2
                coords=(l+.095,WALL,r-.095,y-.084)
                locations.append((l,WALL,r,y))
                key=f"wing-{tag}-{j+1}"
                room=self.room(lid,key,name,kind)
                living(self.mesh,room,coords,z,kind)
                light_layout.append((room["id"],c,y*.59))
                opening=(c-.568,c+.568,z,z+2.12)
                self.mesh.wall_bands(walls,l,r,y-.082,y+.083,z,ceil,[opening])
                frame_opening(doors,opening,y-.081,.164,open_floor=True)
                if j:
                    walls.box(l-.068,l+.068,WALL,y-.082,z,ceil)
                self.visit(lid,"to-"+key,[(c,hall_y,z),(c,y+.39,z),(c,y-1.02,z)])
            bypass=self.frame.cores[i]["bypass"]
            self.room(lid,"wing-"+tag+"-corridor","翼部走道","circulation")
            self.visit(lid,"bar-to-"+tag+"-wing",[(bypass,self.hall,z),(bypass,11.6,z),(bypass,hall_y,z),
                                                 (x0+.70,hall_y,z),(x1-.70,hall_y,z)],.13)
        self.mesh.create(lid+"-wing-partitions",walls,"wall","interior",walk="obstacle")
        self.mesh.create(lid+"-wing-frames",doors,"door","door",walk="obstacle")
        self.lights(ceil,light_layout)
        return locations

    def storeys(self):
        z=self.f0
        for i,height in enumerate(self.floor_heights):
            level=f"L{i+1}"
            self.levels.append({"id":level,"floor_z_m":z,"state":"inferred","level_count_source_id":self.tag+"-OSMLEVEL"})
            layer=collection(self.mesh.model,"Level_"+level)
            self.mesh.active_floor=layer
            self.slab(level+"-slab",z,layer,int(i>0))
            ceiling=z+height-.226
            if i==0:
                layout=self.front
            else:
                n=self.opts["upper_bays"]
                bounds=[j*self.w/n for j in range(n+1)]
                layout=[{"id":f"front-room-{j+1}","left":l,"right":r,"center":(l+r)/2,
                         "alternate":(self.opts["building_number"]=="533" and j in (2,5))}
                        for j,(l,r) in enumerate(zip(bounds,bounds[1:]))]
            northerly=self.partition_front(level,z,ceiling,layout,i==0)
            wing_rooms=self.wings(level,z,ceiling,i==0)
            self.envelope(level,z,ceiling,northerly,wing_rooms,i==0)
            self.room(level,"main-gallery","横条共廊","circulation")
            self.visit(level,"along-gallery",[(.55,self.hall,z),(self.w-.53,self.hall,z)],.20)
            if i>0:
                for j,core in enumerate(self.cores):
                    core.floor_guard(self.mesh,level,z,f"{level}-core-{j+1}",0,0)
            if i+1 < len(self.floor_heights):
                for j,core in enumerate(self.cores):
                    pts=core.span_stairs(self.mesh,f"{level}-core-{j+1}",z,height,self.hall)
                    self.visit(level,f"stairs-to-L{i+2}-{j+1}",pts,.16)
            z+=height

    def ground_details(self):
        entries=Geometry()
        for index,room in enumerate(self.front):
            l,r,c=room["left"],room["right"],room["center"]
            half=min((r-l-.24)*.5,1.74)
            y=self.n
            z=self.f0
            entries.chamfer_box(c-half,c+half,y-.018,y+.84,z+2.51,z+2.66,.045)
            for u in (c-half+.115,c+half-.115):
                entries.tube((u,y+.019,z+2.225),(u,y+.754,z+2.527),.023,10)
                entries.box(u-.048,u+.048,y-.012,y+.039,z+2.184,z+2.288)
            entries.tube((c-half+.02,y+.79,z+2.605),(c+half-.02,y+.79,z+2.605),.022)
            if index==0 or room["kind"]=="entry":
                sign=self.opts["building_number"] if room["kind"]=="entry" else room["id"]
                readable_sign(sign,(c,y+.856,z+2.59),self.mesh,self.mesh.site,side="north",size=.19)
        self.mesh.create("shop-and-lobby-canopies",entries,"eave","pilaster",layer=self.mesh.site,walk="obstacle")

    def roof(self):
        self.slab("roof-deck",self.top,self.mesh.roof,0)
        self.mesh.active_floor=self.mesh.roof
        par=Geometry(); service=Geometry(); pipes=Geometry()
        coords=self.site["outline_uv"]
        z=self.top
        for a,b in zip(coords,coords[1:]+coords[:1],strict=True):
            horiz=abs(a[1]-b[1])<1e-6
            i,j=(0,1) if horiz else (1,0)
            u0,u1=sorted((a[i],b[i]))
            side=(1 if u0==a[i] else -1)*(1 if horiz else -1)
            fixed=a[j]
            axis="x" if horiz else "y"
            e0,e1=sorted((fixed, fixed+side*.177))
            par.between(u0,u1,e0,e1,z,z+.785,axis)
            par.between(u0,u1,e0-.047,e1+.047,z+.785,z+.856,axis)
        self.mesh.create("parapet-with-coping",par,"roof","pilaster",walk="obstacle")
        for i,core in enumerate(self.cores):
            x=core.x; y=self.frame.stair_high-1.12
            width=2.78 if self.opts["roof_style"]=="west" else (2.66 if i==0 else 3.04)
            h=1.86 if self.opts["roof_style"]=="west" else 2.06
            l,r=x-width*.5,x+width*.5
            service.box(l,r,y-.83,y-.63,z,z+h)
            service.box(l,l+.181,y-.63,y+1.29,z,z+h)
            service.box(r-.181,r,y-.63,y+1.29,z,z+h)
            service.box(l,r,y+1.16,y+1.33,z,z+h)
            service.chamfer_box(l-.11,r+.11,y-.94,y+1.44,z+h,z+h+.16,.041)
            for dx in (-1.68,1.45):
                tx=x+dx;ty=y+.45
                pipes.tube((tx,ty,z),(tx,ty,z+.595),.048,12)
                pipes.tube((tx,ty,z+.558),(tx,ty,z+.635),.084,12)
        self.mesh.create("roof-core-enclosures",service,"roof","structure",src=[self.tag+"-ROOF",self.tag+"-DESIGN"])
        self.mesh.create("roof-vent-terminations",pipes,"roof","metal")
        equipment=Geometry()
        if self.opts["roof_style"]=="west":
            positions=((self.w*.225,self.n-3.63),(self.w*.48,self.n-4.29),(self.w*.69,3.91))
        else:
            positions=((self.w*.19,self.n-5.12),(self.w*.69,self.n-3.48),(self.w*.74,4.63),(self.w*.31,5.16))
        for u,v in positions:
            for x in (u-.61,u+.61):
                equipment.box(x-.11,x+.11,v-.47,v+.47,z,z+.195)
            equipment.chamfer_box(u-.73,u+.73,v-.43,v+.43,z+.182,z+.83,.031)
            for i in range(9):
                x=u-.625+i*.142
                equipment.box(x,x+.074,v-.441,v-.423,z+.32,z+.72)
            equipment.tube((u+.23,v,z+.828),(u+.23,v,z+.868),.308,23)
            equipment.tube((u+.23,v,z+.868),(u+.23,v,z+.892),.256,23)
            for j in range(6):
                x=u-.004+j*.079
                equipment.tube((x,v-.14,z+.894),(x,v+.14,z+.894),.011,8)
            equipment.tube((u-.62,v+.12,z+.26),(u-.91,v+.12,z+.06),.025,10)
        self.mesh.create("roof-mounted-services",equipment,"equipment","structure",layer=self.mesh.roof,
                         src=[self.tag+"-ROOF",self.tag+"-DESIGN"])
        drains=Geometry()
        for u in (.57,self.w-.57):
            v=self.n+.051
            drains.tube((u,v,z+.075),(u,v,self.f0+.397),.038,12)
            drains.tube((u,v,self.f0+.397),(u,v+.17,self.f0+.244),.038,12)
            for k in range(9):
                h=self.f0+.68+k*2.94
                drains.box(u-.073,u+.073,self.n-.012,v+.034,h,h+.045)
        self.mesh.create("rainwater-pipes",drains,"equipment","metal",layer=self.mesh.roof)

    def manifest(self):
        approach=self.site["entry_approach"]
        p0=self.site["front_routes"][approach["route"]][0]
        return {
            **{k:self.inputs[k] for k in ("part_id","entity_id","geometry_revision","coordinates")},
            "scene":self.scene.name, "collection":"Campus_Model", "display_name":self.opts["display_name"],
            "display_parameters":{"treatment":"inferred_white_model","floor_count":len(self.levels),
                                  "frozen_GBA_relative_height_m":self.inputs["nominal_relative_display_height_m"],
                                  "display_floor_z_m":self.f0,"display_main_roof_z_m":self.top},
            "levels":self.levels, "rooms":self.rooms, "paths":self.paths,
            "site_contacts":self.site["site_contacts"],"control_points":self.mesh.verify_points,
            "site_surface_component_ids":["display-ground"],"site_replacement_outline":self.site["replacement_outline"],
            "design_ground_outline":self.site["design_ground_outline"],
            "entry_approach":approach | {"road_id":approach["road_osm_id"],"outer_foot_xyz_m":self.frame.xyz(p0)},
        }


def build(folder: Path):
    inputs=read(folder/"campus_input.json")
    opts=read(folder/"design.json")
    with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as f:
        site=json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="SYSU_West_"+opts["building_number"]
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene["coordinates_json"]=json.dumps(inputs["coordinates"],ensure_ascii=False)
    project=MixedUse(scene,inputs,opts,site)
    project.grade_geometry()
    project.storeys()
    project.ground_details()
    project.roof()
    scene.render.engine="BLENDER_WORKBENCH"
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.studio_light="paint.sl"
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.background_type="WORLD"
    scene.world=bpy.data.worlds.new("西北区 灰白参考背景")
    scene.world.color=(.82,.82,.82)
    camera=bpy.data.objects.new("白模审阅",bpy.data.cameras.new("白模审阅"))
    project.mesh.rig.objects.link(camera)
    scene.camera=camera
    point=Vector(project.frame.xyz((project.w*.5,project.n*.5,(project.f0+project.top)*.5)))
    view=Vector((54,76,46))
    camera.location=point+view
    camera.rotation_euler=(-view).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=63.
    camera.data.clip_end=490.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view3d=area.spaces.active
                view3d.region_3d.view_location=point
                view3d.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                view3d.region_3d.view_distance=79.
    write(folder/"model.json",project.manifest())
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"model.blend"),compress=True)
