"""Recreate the two dorms from a shared campus frame and separate building designs."""

from collections import Counter
import gzip
import json
from math import atan2
from pathlib import Path

import bpy
from mathutils import Vector

from dorm_mesh import BuildingMeshes, Geometry, collection, frame_opening, readable_sign
from fixtures import RoomFrame, dorm_fittings, material, private_fittings, sample_details, support_room
from frame116 import Dorm116Plan
from structure import Stair, actual_site, cladding, make_front_117, slab_mesh, strips, wall
from yard_layout import YardPlan


class Dorm:
    def __init__(self, folder, scene):
        self.folder=folder
        self.scene=scene
        def read(name):
            return json.loads((folder/name).read_text(encoding="utf-8"))
        self.options=read("design.json")
        self.inputs=read("campus_input.json")
        self.tag=self.options["tag"]
        with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as source:
            self.surface=json.load(source)
        base=YardPlan if self.tag=="D117" else Dorm116Plan
        self.frame=base(self.inputs["frozen_plan"])
        self.gate=self.frame.door(self.options)
        self.l,self.d=self.frame.length,self.frame.depth
        self.cy,self.cs=self.frame.corridor_y,self.frame.corridor_south
        self.base=self.surface["floor_z_m"]
        self.floors=[]
        self.top=self.base
        for step in self.options["floor_to_floor_m"]:
            self.floors.append(round(self.top,8))
            self.top+=step
        self.roof_top=self.top
        self.scene.name=self.tag+"-SYSU-V01"
        self.scene["display_design_id"]=self.options["revision"]
        self.scene["EPSG"]="32649"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1
        self.rig=BuildingMeshes(scene,self.frame,self.inputs,self.tag)
        for name,rgb in (("facing",(.665,.639,.607)),("brick",(.703,.678,.646)),
                         ("pane",(.435,.485,.503)),("window",(.29,.33,.35)),
                         ("roof",(.56,.56,.55)),("structure",(.59,.601,.607)),
                         ("tile",(.59,.555,.52)),("paving",(.67,.67,.65))):
            if name in self.rig.materials:
                self.rig.materials[name].diffuse_color=(*rgb,1)
            else:
                material(self.rig,name,rgb)
        self.paths,self.rooms,self.details,self.site_ids=[],[],{},[]
        self.elevator=[]
        self.windows=[]
        self.render_rooms={}

    def path(self,key,level,points,clear=.19):
        self.paths.append({"id":key,"level":level,"points":[self.frame.xyz(p) for p in points],"clearance_m":clear})

    def room(self,key,level,use,title,parts,source=None,**data):
        row={"id":key,"level":level,"use":use,"name":title,"fixture_ids":parts,
             "state":"documented" if source else "inferred","placement_state":"inferred",
             "evidence_ids":source or [self.tag+"-DESIGN"]}
        row.update(data)
        self.rooms.append(row)

    def collection(self, level):
        self.rig.active_floor=collection(self.rig.model,level)

    def cap(self,n):
        return (self.top if n+1==len(self.floors) else self.floors[n+1])-.233

    def store_slab(self,level,n,z,stairs,extra=()):
        holes=[st.hole for st in stairs]+list(extra) if n else []
        geom=slab_mesh(self.rectangles,holes,z-.233,z)
        obj,pts=self.rig.add(f"{self.tag}-{level}-floor",geom,"floor","floor",walk="both")
        self.rig.add_checks(obj,pts,(0,4,6))
        if self.tag=="D117" and n:
            facing,mortar=Geometry(),Geometry()
            for _,axis,a,b,c,inward in strips(self.frame.uv_outline):
                first,second=sorted((c-inward*.012,c-inward*.001))
                mortar.between(a,b,first,second,z-.233,z,axis)
                if axis=="x" or abs(c-self.e)<.001 or abs(c-self.w)<.001:
                    cladding(facing,axis,a,b,c-inward*.012,inward,z-.233,z,())
            self.rig.add(f"{self.tag}-{level}-mortar-bands",mortar,"masonry_facing","facing")
            self.rig.add(f"{self.tag}-{level}-facing-brick-bands",facing,"masonry_facing","brick")

    def corridor(self,level,z,cap):
        geo=Geometry()
        key=f"{self.tag}-{level}-corridor"
        for i in range(1,int(self.l/3.42)):
            x=i*3.42
            geo.chamfer_box(x-.57,x+.57,self.cy-.065,self.cy+.065,cap-.073,cap,.016)
        obj=self.rig.create(key+"-strip-luminaires",geo,"light_fixture","luminaire",room=key,fixture="lighting")
        self.room(key,level,"corridor","公共通廊",[obj["component_id"]])
        iy=self.cy-.17 if self.tag=="D117" else self.cy
        self.path(key+"-traverse",level,[(.68,iy,z),(self.l-.64,iy,z)],.25)

    def window_band(self,key,axis,lo,hi,line,inward,z,cap,windows,doors=(),brick=False,source=None,
                    controls=False,door_transom_panes=1,room_window=None):
        if key.endswith("court-wall"):
            source=["D117-EXTERIOR","D117-DESIGN"]
        source=source or [self.tag+"-PLAN",self.tag+"-DESIGN"]
        wall(self.rig,key,axis,lo,hi,line,inward,z,cap,windows=windows,doors=doors,depth=.318,
             exterior=True,brick_detail=brick,source=source,controls=controls,
             door_transom_panes=door_transom_panes,room_window=room_window)
        if windows:
            for a,b,c,d,n in windows:
                self.windows.append((key,axis,(a+b)/2,line,inward,(c+d)/2))

    def stair_room(self,level,n,stair,z,cap,limit):
        key=f"{self.tag}-{level}-{stair.name}"
        x1,x2=((a+b)/2 for a,b in stair.walk_ranges)
        mouth=stair.front-.56
        doors=tuple((x-.48,x+.48,z,z+2.32) for x in (x1,x2))
        wall(self.rig,key+"-vestibule","x",stair.left-.10,stair.right+.10,mouth,1,z,cap,doors=doors)
        for side,x in ((1,stair.left-.094),(-1,stair.right+.094)):
            wall(self.rig,key+f"-shaft-side-{side}","y",mouth,limit,x,side,z,cap,depth=.095)
        stair.install(self,n,z,cap)
        self.room(key,level,"stairwell","双跑楼梯",[])

    def preview_setup(self):
        scene=self.scene
        scene.render.engine="BLENDER_WORKBENCH"
        scene.render.threads_mode="FIXED"
        scene.render.threads=3
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        scene.render.image_settings.color_mode="RGB"
        scene.world=bpy.data.worlds.new("Neutral architectural preview")
        scene.world.color=(.83,.83,.82)
        shade=scene.display.shading
        shade.light="STUDIO"
        shade.studio_light="paint.sl"
        shade.color_type="MATERIAL"
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.cavity_ridge_factor=1.14
        shade.cavity_valley_factor=1.26
        shade.curvature_ridge_factor=1.11
        shade.curvature_valley_factor=1.10
        shade.show_shadows=False
        cam=bpy.data.cameras.new("Saved dorm review camera")
        cam.type="ORTHO"
        cam.ortho_scale=self.l*1.35
        cam.clip_end=400
        cam.clip_start=.05
        view=bpy.data.objects.new(cam.name,cam)
        self.rig.rig.objects.link(view)
        aim=Vector(self.frame.xyz((self.l/2,self.d/2,self.base+7)))
        view.location=self.frame.xyz((self.l+45,65,self.top+52))
        view.rotation_euler=(aim-view.location).to_track_quat("-Z","Y").to_euler()
        scene.camera=view
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    area.spaces.active.region_3d.view_distance=self.l*1.8
                    area.spaces.active.region_3d.view_location=aim
                    area.spaces.active.region_3d.view_rotation=view.rotation_euler.to_quaternion()

    def save(self):
        self.preview_setup()
        self.details["render_rooms"]=self.render_rooms
        result={k:self.inputs[k] for k in ("part_id","entity_id","geometry_revision")}
        heights={"first_floor":self.base,"main_roof":self.top,"highest_roof":self.roof_top}
        evidence="photo_estimated" if self.tag=="D117" else "inferred"
        result.update({"scene":self.scene.name,"collection":"Campus_Model",
                       "display_name":self.options["display_name"],"display_design_id":self.options["revision"],
                       "geometry_design_variant":self.options,
                       "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred"}
                                 for i,z in enumerate(self.floors)],
                       "floor_count_evidence":{"state":evidence,"display_floors":len(self.floors)},
                       "rooms":self.rooms,"paths":self.paths,"control_points":self.rig.verify_points,
                       "site_contacts":self.surface["contacts"],
                       "site_surface_component_ids":self.site_ids,
                       "site_patch_outline":self.surface["replacement_outline"],
                       "design_ground_outline":self.surface["design_ground_outline"],
                       "design_display_elevations_m":heights,
                       "entry_approach":{key:val for key,val in self.surface["entry"].items()
                                         if key not in ("section","approach_local")},
                       "window_shell_probes":self.windows,
                       "ground_design":{key:self.surface[key] for key in (
                           "estimated_cut_m3","estimated_fill_m3","largest_cut_m","largest_fill_m")},
                       **self.details})
        out=self.folder/"model.json"
        out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder/"model.blend"),compress=True)


class Dorm117(Dorm):
    def __init__(self, folder, scene):
        super().__init__(folder,scene)
        self.w,self.e,self.court=self.frame.left_wing,self.frame.right_wing,self.frame.spine
        self.rectangles=[(0,0,self.l,self.court),(0,self.court,self.w,self.d),
                         (self.e,self.court,self.l,self.d)]
        delta=(self.l-.64)/46.6
        self.bays=[.32]
        for size in (4.55,4.55,4.50,4.49,4.42,4.52,4.56,4.50,5.38,5.13):
            self.bays.append(self.bays[-1]+size*delta)
        self.stairs=(Stair("northwest-stair",.45,3.85,self.court+.61),
                     Stair("northeast-stair",self.l-3.05,self.l-.35,self.court+.61))
        self.lift_bounds=(4.41,self.court+1.7,6.29,self.court+3.91)
        self.asset=sample_details(self.rig)
        self.rear_window = dict(self.options.get("representative_rear_window", {}))

    def exterior(self,level,n,z,cap):
        stem=self.tag+"-"+level
        height=min(z+2.535,cap-.177)
        south=[]
        for a,b in zip(self.bays,self.bays[1:]):
            center=(a+b)/2
            extent=min((b-a)*.34,1.66)
            south.append((center-extent,center+extent,z+.90,height,4))
        room_window = self.rear_window if level == self.rear_window.get("level") else None
        self.window_band(stem+"-south-wall","x",0,self.l,0,1,z,cap,south,brick=n in (0,2),
                         controls=n in (0,5),room_window=room_window)
        opening=(self.gate.lateral-1.29,self.gate.lateral+1.29,z,z+2.507)
        court_windows=[]
        pitches=((.075,.96),(.203,1.63),(.342,1.59),(.493,1.50),
                 (.632,1.53),(.775,1.62),(.922,1.16))
        for factor,span in pitches:
            center=self.e-(self.e-self.w)*factor
            if n or abs(center-self.gate.lateral)>span+1.47:
                court_windows.append((center-span,center+span,z+.92,height,3 if span<1.23 else 5))
        self.window_band(stem+"-court-wall","x",self.w,self.e,self.court,-1,z,cap,court_windows,
                         () if n else (opening,),brick=True,controls=n==0,
                         door_transom_panes=1 if n else 4)
        if n==0:
            self.entrance_transom={
                "nominal_door_aperture_local_x_and_world_z_m":list(opening),
                "local_facade_v_m":self.court,
                "frames_component_id":stem+"-court-wall-door-sets",
                "pane_component_id":stem+"-court-wall-glazing",
                "observed_panes":4,
                "source_ids":["D117-ENTRY-TRANSOM-2023","D117-EXTERIOR"],
                "dimensional_basis":"既有门洞未改；四格、竖梃为照片观察，料宽、拼接尺寸按原洞口估计"
            }
        # The east court return closest to the archive camera is uninterrupted brick.
        for key,line,inward,win in (
            ("east-court-return",self.e,1,()),
            ("west-court-return",self.w,-1,((self.court+2.02,self.court+3.65,z+1.06,height,2),))
        ):
            self.window_band(stem+"-"+key,"y",self.court,self.d-.31,line,inward,z,cap,win,
                             brick=True,source=["D117-EXTERIOR","D117-DESIGN"])
        for key,a,b,windows in (
            ("north-west-wing",0,self.w,((.92,3.04,z+1.14,height,3),(4.33,5.96,z+.88,height,3),
                                       (6.51,7.78,z+.93,height,2))),
            ("north-east-wing",self.e,self.l,((self.e+.63,self.e+2.96,z+.89,height,4),
                                            (self.l-2.47,self.l-.69,z+1.09,height,3)))
        ):
            self.window_band(stem+"-"+key,"x",a,b,self.d,-1,z,cap,windows,brick=n==0)
        for name,line,side,higher in (("west-end",0,1,2.57),("east-end",self.l,-1,2.49)):
            seg=[(2.17,4.51,z+.99,min(z+higher,cap-.18),3),
                 (7.56,8.76,z+1.00,height,2),
                 (self.court+2.51,self.court+4.69,z+1.14,height,3)]
            self.window_band(stem+"-"+name,"y",.318,self.d-.318,line,side,z,cap,seg,brick=n==0)
        if n==0:
            plaque=Geometry()
            x=self.gate.lateral+1.46
            plaque.box(x-.118,x+.118,self.court+.015,self.court+.047,z+1.59,z+1.78)
            self.rig.add(stem+"-door-number-plate",plaque,"signage","darker",
                         src=["D117-EXTERIOR","D117-DESIGN"],state="photo_estimated")
            mark=readable_sign("117",(x,self.court+.050,z+1.687),self.rig,self.rig.active_floor,
                               side="north",size=.107,material="pilaster")
            mark["source_ids_json"]='["D117-MAP"]'

    def suite(self,level,label,lo,hi,opening_y,depth,sign,z,cap,count):
        key=f"{self.tag}-{level}-{label}"
        bath=key+"-BATH"
        frame=RoomFrame(lo,hi,opening_y,sign,z)
        width=frame.width
        main=max(1.97,width*.55)
        doorx,_,_=frame.xyz((main,0,0))
        inlet=(doorx-.50,doorx+.50,z,z+2.279)
        wall(self.rig,key+"-corridor-wall","x",lo,hi,opening_y,sign,z,cap,doors=(inlet,),depth=.145)
        inner_y=frame.xyz((0,.145,0))[1]
        window_side=frame.xyz((0,depth,0))[1]
        d0,d1=sorted((inner_y,window_side))
        if lo>.315:
            wall(self.rig,key+"-party-wall","y",d0,d1,lo,1,z,cap,depth=.128)
        bath_edge=1.527
        bx,edge,zz=frame.xyz((bath_edge,1.94,0))
        bath_inside,_,_=frame.xyz((.11,0,0))
        y0,y1=sorted((inner_y,edge))
        local_doors=(.47,1.34)
        a,b=sorted(frame.xyz((0,u,0))[1] for u in local_doors)
        wall(self.rig,bath+"-wall-entry","y",y0,y1,bx,-sign,z,cap,
             doors=((a,b,z,z+2.141),),depth=.103)
        a,b=sorted((bath_inside,bx))
        wall(self.rig,bath+"-end-wall","x",a,b,edge,-sign,z,cap,depth=.103)
        fitted=dorm_fittings(self.rig,frame,key,count,depth,cap-z,self.asset)
        if key == self.rear_window.get("room_id"):
            fitted.extend(self.rear_window["profile_component_ids"])
        self.room(key,level,"dormitory",f"{count} 人独卫套间",fitted,["D117-FIT"],
                  design_beds=count,bathroom_id=bath,room_frame={"location":[lo,hi,opening_y,sign],
                  "canonical_depth_m":depth,"door_lateral_m":main})
        wet=private_fittings(self.rig,frame,bath)
        self.room(bath,level,"private_bath","独立卫浴",wet,["D117-FIT"],serves_room_id=key)
        middle=width/2 if width<3.60 else main
        self.path(key+"-enter",level,[(doorx,self.cy,z),frame.xyz((main,.26,0)),
                                      frame.xyz((main,2.19,0)),frame.xyz((middle,2.81,0)),
                                      frame.xyz((middle,depth-.74,0))],.17)
        self.path(bath+"-enter",level,[frame.xyz((main,1.075,0)),frame.xyz((1.24,1.075,0)),
                                       frame.xyz((.83,1.075,0))],.14)
        if (label=="south-04" or label=="south-01") and level=="L3":
            self.render_rooms["four" if count==4 else "two"]=key

    def lift(self,level,n,z,cap):
        key=f"{self.tag}-{level}-lift"
        rig=self.rig
        a,b,c,d=self.lift_bounds
        q=(a+c)/2
        opening=(q-.57,q+.57,z,z+2.226)
        walls, door, head, car = (Geometry() for _ in range(4))
        for l,r in ((a-.125,a),(c,c+.125)):
            walls.box(l,r,b,d,z,cap)
        walls.box(a-.125,c+.125,d,d+.125,z,cap)
        rig.wall_bands(walls,a-.125,c+.125,b,b+.108,z,cap,[opening])
        frame_opening(door,opening,b-.035,.207,open_floor=True,width=.059)
        head.box(q-.18,q+.18,b-.051,b-.034,z+2.286,z+2.408)
        for x in (q-.70,q+.70):
            head.chamfer_box(x-.049,x+.049,b-.058,b-.032,z+.962,z+1.221,.015)
            head.tube((x,b-.058,z+1.054),(x,b-.075,z+1.054),.016,8)
        if n!=2:
            for l,r in ((q-.507,q-.012),(q+.012,q+.507)):
                door.box(l,r,b+.041,b+.084,z+.035,z+2.166)
        if n==2:
            car.box(a+.077,c-.077,b+.118,d-.074,z-.194,z)
            rail=Geometry()
            rail.box(a+.083,a+.128,b+.17,d-.132,z,z+2.334)
            rail.box(c-.128,c-.083,b+.17,d-.132,z,z+2.334)
            rail.box(a+.083,c-.083,d-.126,d-.071,z,z+2.334)
            rail.box(a+.081,c-.081,b+.17,d-.079,z+2.293,z+2.342)
            rail.tube((a+.14,d-.174,z+.929),(c-.139,d-.174,z+.929),.025,11)
            rig.add(key+"-car-shell",rail,"equipment","metal")
            rig.add(key+"-car-floor",car,"floor","floor",walk="support")
            self.path(key+"-open-car",level,[(q,b-.30,z),(q,b+.25,z),(q,d-.56,z)],.23)
        sill=Geometry()
        sill.box(q-.573,q+.573,b-.18,b+.123,z-.126,z)
        rig.add(key+"-threshold",sill,"floor","metal",walk="support")
        rig.add(key+"-shaft",walls,"wall","structure",walk="obstacle")
        ob=rig.create(key+"-doors",door,"door","metal",walk="obstacle",room=key,fixture="door_set",
                      src=["D117-LIFT","D117-DESIGN"])
        controls=rig.create(key+"-controls",head,"equipment","window",room=key,fixture="lift_controls",
                            src=["D117-LIFT","D117-DESIGN"])
        self.room(key,level,"lift_lobby","电梯候梯层",[ob["component_id"],controls["component_id"]],["D117-LIFT"])
        route=key+"-approach"
        self.path(route,level,[(q,self.cy,z),(q,b-.24,z)],.20)
        self.elevator.append({"level":level,"door_component_id":ob["component_id"],"route_id":route})

    def west_service(self,level,n,z,cap):
        low=self.lift_bounds[2]+.17
        hi=self.w-.11
        threshold=self.court+1.55
        dep=self.d-.32-threshold
        key=f"{self.tag}-{level}-service"
        frame=RoomFrame(low,hi,threshold,1,z)
        center=(hi+low)/2-.04
        wall(self.rig,key+"-front","x",low,hi,threshold,1,z,cap,
             doors=((center-.43,center+.43,z,z+2.227),))
        wall(self.rig,key+"-side","y",threshold,self.d-.318,low,1,z,cap)
        parts=support_room(self.rig,frame,key,dep,n==0)
        self.room(key,level,"reception" if n==0 else "storage","宿管和值守" if n==0 else "保洁和值班储物",parts)
        self.path(key+"-enter",level,[(center,self.cy,z),(center,threshold+.52,z)],.16)

    def roof(self):
        z=self.top
        rig=self.rig
        slab=slab_mesh(self.rectangles,[],z-.233,z)
        rig.add(self.tag+"-roof-deck",slab,"roof","roof",layer=rig.roof,
                src=["D117-ROOF","D117-DESIGN"])
        walling,caps,drains,vents,service,edge= (Geometry() for _ in range(6))
        for _,axis,a,b,c,inward in strips(self.frame.uv_outline):
            side=c+.193*inward
            walling.between(a,b,min(c,side),max(c,side),z,z+.75,axis)
            lo,hi=sorted((c-.038*inward,side+.04*inward))
            caps.between(a,b,lo,hi,z+.749,z+.816,axis)
            edge.between(a+.008,b-.008,min(c-inward*.129,c+inward*.021),
                         max(c-inward*.129,c+inward*.021),z-.25,z-.074,axis)
        for x0,y0,width,dep,h in (
            (1.07,self.court+1.92,3.26,3.05,1.16),
            (self.l-3.64,self.court+.71,2.87,4.2,1.02),
            (self.l*.57,3.07,2.2,1.53,.59)
        ):
            service.box(x0,x0+width,y0,y0+dep,z,z+h)
            caps.box(x0-.09,x0+width+.09,y0-.09,y0+dep+.09,z+h,z+h+.142)
            for i in range(7):
                u=x0+.22+i*(width-.44)/7
                vents.box(u,u+.15,y0-.026,y0+.008,z+.24,z+.43)
        for y in (1.72,5.98):
            for x in (self.l*.27,self.l*.48,self.l*.72,self.l*.88):
                drains.tube((x,y,z-.013),(x,y,z+.072),.12,14)
                for i in range(6):
                    u=x-.076+i*.031
                    drains.box(u,u+.011,y-.077,y+.073,z+.067,z+.078)
        for name,geom,role,mat in [
            ("parapet",walling,"parapet","facing"),("capstones",caps,"coping","pilaster"),
            ("drain-cups",drains,"drain","metal"),("louvres",vents,"louver","metal"),
            ("stairheads-and-plant",service,"equipment_housing","structure"),("roof-edge-soffit",edge,"cornice","pilaster")]:
            rig.add(self.tag+"-roof-"+name,geom,role,mat,layer=rig.roof,src=["D117-ROOF","D117-DESIGN"])
        self.roof_top=z+1.302

    def run(self):
        actual_site(self)
        make_front_117(self)
        for n,z in enumerate(self.floors):
            level=f"L{n+1}"
            self.collection(level)
            cap=self.cap(n)
            self.store_slab(level,n,z,self.stairs,[self.lift_bounds])
            self.exterior(level,n,z,cap)
            for stair in self.stairs:
                self.stair_room(level,n,stair,z,cap,self.d-.321)
            self.lift(level,n,z,cap)
            self.west_service(level,n,z,cap)
            for i,(a,b) in enumerate(zip(self.bays,self.bays[1:]),1):
                self.suite(level,f"south-{i:02d}",a,b,self.cs,self.cs-.318,-1,z,cap,
                           2 if i in (1,8,10) else 4)
            self.suite(level,"east-wing",self.e+.32,self.stairs[1].left-.165,
                       self.court+.11,self.d-.318-(self.court+.11),1,z,cap,2)
            self.corridor(level,z,cap)
        counts=Counter(str(r["design_beds"]) for r in self.rooms if r["use"]=="dormitory")
        self.details={"dorm_capacity_basis":{"design_suite_counts":dict(counts),
                         "constructed_beds":sum(int(k)*n for k,n in counts.items()),"state":"inferred"},
                      "elevator_display":{"landings":self.elevator,"demonstration_open_at":"L3","state":"inferred"},
                      "north_entry_transom":self.entrance_transom,
                      "reused_room_asset_sha256":self.asset["source_blend_sha256"]}
        if self.rear_window:
            self.details["representative_rear_window"] = self.rear_window
        self.roof()
        self.save()


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    options=json.loads((folder/"design.json").read_text(encoding="utf-8"))
    if options["tag"]=="D117":
        Dorm117(folder,scene).run()
    else:
        from build_116 import Dorm116
        Dorm116(folder,scene).run()


