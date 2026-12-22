"""Create the two individually sourced U-plan six-person residence white models."""

import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing, readable_sign
from yard_fittings import free_room, furniture, placement, public_wet, room_services
from yard_layout import YardPlan
from yard_stairs import WingStair


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Yard:
    def __init__(self,root,scene):
        self.root,self.scene=root,scene
        self.input=read(root/"campus_input.json")
        self.opt=read(root/"design.json")
        self.surface=json.loads(gzip.decompress((root/"site_display.json.gz").read_bytes()))
        self.f=YardPlan(self.input["frozen_plan"])
        self.gate=self.f.door(self.opt)
        self.b=BuildingMeshes(scene,self.f,self.input,self.opt["tag"])
        self.l,self.d = self.f.length,self.f.depth
        self.w,self.e,self.s=self.f.left_wing,self.f.right_wing,self.f.spine
        self.c,self.cy=self.f.corridor_south,self.f.corridor_y
        self.stairs=[WingStair(1.810,self.s),WingStair(self.l-1.706,self.s)]
        self.bays=[t*self.l for t in self.opt["bays"]]
        self.loft=furniture(self.opt["furniture_variant"])
        self.floors,self.paths,self.rooms=[],[],[]
        self.base=self.surface["floor_z_m"]
        z=self.base
        for h in self.opt["floor_to_floor_m"]:
            self.floors.append(z)
            z += h
        self.top=z
        self.max_top=z

    def path(self,key,level,points,r=.19):
        self.paths.append({"id":key,"level":level,"points":[self.f.xyz(p) for p in points],"clearance_m":r})

    def room(self,key,level,use,name,fixtures,**fields):
        self.rooms.append({"id":key,"level":level,"name":name,"use":use,"state":"inferred",
                           "fixture_ids":fixtures,**fields})

    def site_and_entrance(self):
        b=self.b
        for k,parent,n in [("site",b.site,"display-ground"),("context",b.context,"reference-context")]:
            data=self.surface[k]
            geom=Geometry()
            geom.push(data["vertices"],data["faces"])
            o=b.create(n,geom,"site" if k=="site" else "reference","ground",
                       layer=parent,world=True,walk="support" if k=="site" else None,
                       src=["V01/校园显示地形",b.tag+"-DESIGN"])
            if k=="site":
                o.data.materials.append(b.materials["paving"])
                for polygon,name in zip(o.data.polygons,data["groups"]):
                    polygon.material_index=1 if name=="paving" else 0
            else:
                o.hide_select=True
        plinth,toe=Geometry(),Geometry()
        top=self.base-.216
        for edge in self.surface["footing_edges_local"]:
            u,v=edge["inset_uv_m"]
            for a,c in zip(edge["nodes"],edge["nodes"][1:]):
                x0,y0,q0,*low0=a
                x1,y1,q1,*low1=c
                z0=min(top-.030,q0-.027)
                z1=min(top-.030,q1-.027)
                front=[(x0,y0,z0),(x1,y1,z1),(x1+u,y1+v,z1),(x0+u,y0+v,z0)]
                cap=[(x,y,top) for x,y,_ in front]
                plinth.push(front+cap,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
                if low0 and max(top-q0,top-q1)>.96:
                    w0,w1=1.375*max(.04,min(1.,(top-q0-.73)/.58)),1.375*max(.04,min(1.,(top-q1-.73)/.58))
                    p0,p1=min(low0[0],q0)-.045,min(low1[0],q1)-.045
                    t0,t1=min(top-.095,q0+.53),min(top-.095,q1+.53)
                    # Wide stepped footing only along the comparatively low outer faces.
                    toe.push([(x0-w0*u,y0-w0*v,p0),(x1-w1*u,y1-w1*v,p1),
                              (x1+.10*u,y1+.10*v,p1),(x0+.10*u,y0+.10*v,p0),
                              (x0-w0*u,y0-w0*v,t0),(x1-w1*u,y1-w1*v,t1),
                              (x1+.10*u,y1+.10*v,t1),(x0+.10*u,y0+.10*v,t0)],
                             [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        obj,points=b.add("site-support-plinth",plinth,"foundation","base",layer=b.found,walk="obstacle",
                         src=["V01/校园显示地形",b.tag+"-DESIGN"])
        b.add_checks(obj,points,[0,len(points)//2+4,len(points)-1])
        if toe.faces:
            b.create("low-slope-stepped-footing",toe,"foundation","structure",layer=b.found,walk="obstacle",
                     src=["V01/校园显示地形",b.tag+"-DESIGN"])
        e=self.surface["entry"]
        x=self.gate.lateral
        w=self.opt["entry_half_width_m"]
        platform=Geometry()
        rail=Geometry()
        canopy=Geometry()
        d0,t,n=e["wall_to_top_platform_end_m"],e["stair_tread_m"],e["steps"]
        rise=e["step_rise_m"]
        pad=self.base
        platform.box(x-w,x+w,-.002,d0,pad-.156,pad)
        for i in range(n):
            z=pad-i*rise
            platform.box(x-w,x+w,d0+t*i,d0+t*(i+1),e["approach_local"][-1][2]-.11,z)
        for u in (x-w+.105,x+w-.105):
            rail.tube((u,.157,pad+1.061),(u,d0,pad+1.061),.026,12)
            rail.tube((u,d0,pad+1.061),(u,d0+n*t-.073,pad-(n-1)*rise+1.061),.023)
            for d,z in [(.22,pad),(1.04,pad),*[(d0+t*(i+.34),pad-i*rise) for i in range(n)]]:
                rail.tube((u,d,z),(u,d,z+1.055),.016)
        depth=1.59 if b.tag=="D138" else 1.42
        canopy.chamfer_box(x-w-.185,x+w+.185,-.023,depth,pad+2.68,pad+2.843,.045)
        canopy.box(x-w-.205,x+w+.205,depth-.067,depth+.015,pad+2.663,pad+2.852)
        for q in (x-w+.128,x+w-.128):
            canopy.tube((q,.021,pad+2.248),(q,depth-.164,pad+2.682),.038)
        for g,k,role,color,walk in [(platform,"entry-podium-and-real-stairs","stair","floor","both"),
                                    (rail,"entry-handrail","railing","metal","obstacle"),
                                    (canopy,"entry-mounted-canopy","canopy","pilaster","obstacle")]:
            transformed=Geometry()
            transformed.add_mirrored(g,lambda p:(*self.gate.uv(p[0],p[1]),p[2]))
            b.create(k,transformed,role,color,layer=b.site,walk=walk)
        readable_sign(b.tag[1:],(*self.gate.station(depth+.020),pad+2.735),b,b.site,side=self.gate.side,size=.19)
        line=[tuple(v) for v in e["approach_local"]]
        line.extend((*self.gate.station(d0+t*(i+.47)),pad-i*rise) for i in reversed(range(n)))
        line.extend((*self.gate.station(d),pad) for d in (.93,.07,-.45))
        line.append((2.0,self.cy,pad) if self.gate.side=="west" else (x,self.cy,pad))
        self.path("public-road-to-entry", "L1", line,.247)

    def slab(self,level,z,up,holes,*,roof=False):
        b=self.b
        outer_edges=[0.,self.w,self.e,self.l]
        xs=sorted(set(outer_edges+[x for x0,x1,y0,y1 in holes for x in (x0,x1)]))
        panel=Geometry()
        for a,c in zip(xs,xs[1:]):
            u=(a+c)/2.
            far=self.s if self.w<u<self.e else self.d
            spans=sorted((y0,y1) for x0,x1,y0,y1 in holes if x0<u<x1)
            y=0.
            for y0,y1 in spans:
                panel.box(a,c,y,y0,z-.229,z)
                y=y1
            panel.box(a,c,y,far,z-.229,z)
        obj,points=b.add(level,panel,"roof" if roof else "floor","roof" if roof else "floor",walk="both",
                         src=[b.tag+"-PLAN",b.tag+"-DESIGN"])
        if level in {"L1-continuous-slab","L6-continuous-slab"}:
            b.add_checks(obj,points,(0,5,18))

    def wing(self,level,z,cap,n,panel,frames):
        b=self.b
        groups=[(0.,self.w,3.510,self.w-.228,self.stairs[0],False),
                (self.e,self.l,self.e+.218,self.l-3.343,self.stairs[1],True)]
        for i,(l,r,x0,x1,stairs,shower) in enumerate(groups,1):
            name=f"{level}-public-{'wash-and-shower' if shower else 'toilet'}"
            fixtures,door,paths=public_wet(b,name,x0,x1,self.s,self.d-.249,z,cap,shower)
            self.room(name,level,"public_shower" if shower else "public_toilet",
                      "共用盥洗淋浴" if shower else "公共卫生间",fixtures)
            for j,route in enumerate(paths,1):
                self.path(f"{name}-stall-{j}",level,[(route[0][0],self.cy,z),
                          (route[0][0],self.s-.209,z),*route],.126)
            # Route through the re-aligned opening into the stairwell and independently to each stall.
            all_doors=[*stairs.openings(z),door]
            b.wall_bands(panel,l,r,self.s-.108,self.s,z,cap,all_doors)
            for op in all_doors:
                frame_opening(frames,op,self.s-.104,.077,open_floor=True)
            if n:
                stairs.guard(b,f"{level}-stair-{i}",z)
            self.room(f"{level}-stair-{i}",level,"stairwell","双跑实体梯间",[])
            if n+1<len(self.floors):
                route=stairs.connect(b,f"{level}-stair-{i}",z,self.floors[n+1]-z,self.cy)
                self.path(f"{level}-to-L{n+2}-stair-{i}",f"L{n+2}",route,.205)

    def perimeter(self, n,z,cap,wall,frames,panes,decor):
        b=self.b
        # Sleep rooms have actual windows; the render views are not constructed from overlays.
        south=[]
        for i,(l,r) in enumerate(zip(self.bays,self.bays[1:])):
            m=(l+r)/2.
            w=.88 if self.opt["south_reveal"]=="wide-sill" else .80
            for x in (m-1.12,m+1.12):
                o=(x-w,x+w,z+.919,z+2.313)
                south.append(o)
                glazing(frames,panes,o,.079,.101,panes=2,transom=i%3==1)
                decor.chamfer_box(o[0]-.078,o[1]+.078,-.118,.025,z+.856,z+.921,.015)
                decor.chamfer_box(o[0]-.094,o[1]+.094,-.24,.024,z+2.312,z+2.421,.013)
        b.wall_bands(wall,0,self.l,0,.231,z,cap,south)
        if self.opt["south_reveal"]=="wide-sill":
            decor.chamfer_box(0,self.l,-.055,.022,z+.24,z+.294,.009)
        else:
            decor.chamfer_box(0,self.l,-.068,.031,cap-.143,cap-.084,.009)
        op_w=1.036
        x=self.gate.lateral
        north_door=(x-op_w,x+op_w,z,z+2.41)
        north_main=n==0 and self.gate.side=="north"
        openings=[]
        for i,m in enumerate((u+v)/2. for u,v in zip(self.bays,self.bays[1:])):
            width=1.42 if self.opt["north_windows"]=="strip" else .87
            if m-width-.18<=self.w or m+width+.18>=self.e:
                continue
            if north_main and abs(m-x)<width+op_w+.09:
                continue
            op=(m-width,m+width,z+1.13,z+2.226)
            openings.append(op)
            glazing(frames,panes,op,self.s-.169,.081,panes=3 if width>1. else 2,transom=i%3==0)
            decor.chamfer_box(op[0]-.056,op[1]+.056,self.s-.020,self.s+.124,z+1.018,z+1.105,.013)
        if north_main:
            openings.append(north_door)
            frame_opening(frames,north_door,self.s-.163,.111,open_floor=True)
            frames.box(x-.961,x-.919,self.s-.103,self.s+.814,z+.01,z+2.324)
        b.wall_bands(wall,self.w,self.e,self.s-.229,self.s,z,cap,openings)
        for l,r in ((0.,self.w),(self.e,self.l)):
            mid=(l+r)/2.
            op=[(mid+i-.73,mid+i+.73,z+1.21,z+2.32) for i in (-1.42,1.42)]
            b.wall_bands(wall,l,r,self.d-.243,self.d,z,cap,op)
            for cut in op:
                glazing(frames,panes,cut,self.d-.142,.082,panes=2)
                for j in range(4):
                    lower=z+1.76+j*.119
                    decor.box(cut[0]+.035,cut[1]-.037,self.d-.045,self.d+.037,lower,lower+.018)
        for u in (self.w-.211,self.e):
            # Walls of the distinct north court wings and their recessed louvres.
            windows=[(self.s+a,self.s+a+1.19,z+1.284,z+2.24) for a in (.79,3.72)]
            b.wall_bands(wall,self.s,self.d-.243,u,u+.210,z,cap,windows,axis="y")
            for op in windows:
                glazing(frames,panes,op,u+.061,.088,axis="y",panes=2)
        for u in (0.,self.l-.231):
            wopen=[(1.80,3.67,z+1.14,z+2.254),
                   (self.s+1.36,self.s+2.85,z+1.00,z+2.272),
                   (self.s+3.64,self.s+4.66,z+1.063,z+2.222)]
            if u==0 and n==0 and self.gate.side=="west":
                op=(self.cy-.982,self.cy+.982,z,z+2.42)
                wopen.append(op)
                frame_opening(frames,op,u+.048,.112,axis="y",open_floor=True)
                frames.box(u+.087,u+.939,self.cy+.881,self.cy+.924,z+.012,z+2.358)
            for op in wopen:
                if op[2]>z:
                    glazing(frames,panes,op,u+.073,.085,axis="y",panes=2,transom=True)
            b.wall_bands(wall,0,self.d-.243,u,u+.231,z,cap,wopen,axis="y")

    def storey(self,n):
        b=self.b
        level="L"+str(n+1)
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
            m=(l+r)/2.
            if i:
                part.box(l-.062,l+.062,.233,self.c,z,cap)
            use=override.get(str(i),"dormitory")
            key=f"{level}-{use}-{i+1:02}"
            doorway=(m-.521,m+.521,z,z+2.213)
            b.wall_bands(part,l,r,self.c,self.c+.165,z,cap,[doorway])
            frame_opening(frames,doorway,self.c+.024,.102,open_floor=True)
            frames.box(m+.460,m+.504,self.c-.799,self.c+.034,z+.013,z+2.185)
            frames.tube((m+.453,self.c-.719,z+1.034),(m+.428,self.c-.719,z+1.034),.016)
            if use=="dormitory":
                assets=placement(self.loft,b,key,l,r,z,self.opt["furniture_variant"])
                assets.extend(room_services(b,key,l,r,z,cap))
                self.room(key,level,use,"学生六人寝室",assets,beds=6,local_bounds_m=[l,.233,r,self.c])
                y=1.267
            else:
                assets=free_room(b,key,l,r,z,self.c,use)
                self.room(key,level,use,{"reception":"值班接待","storage":"保洁储物","laundry":"置物与洗衣"}[use],assets)
                y=self.c-2.013
            self.path(key+"-entry-from-hall",level,[(m,self.cy,z),(m,self.c+.23,z),
                      (m,self.c-.414,z),(m,(y+self.c)/2.,z),(m,y,z)],.176)
        # Repeated beams and luminaires follow floor structure and attach to the soffit.
        hall=Geometry()
        for left,right in zip(self.bays,self.bays[1:]):
            x=.5*(left+right)
            hall.chamfer_box(x-.65,x+.65,self.cy-.071,self.cy+.071,cap-.057,cap,.018)
        b.create(level+"-corridor-lights",hall,"equipment","ceramic")
        for i,x in enumerate(self.bays[1:-1]):
            finish.box(x-.075,x+.075,.232,self.c-.006,cap-.141,cap)
        b.create(level+"-exterior-wall",ext,"wall","plaster",walk="obstacle",src=[b.tag+"-PLAN",b.tag+"-DESIGN"])
        b.create(level+"-interior-partitions",part,"wall","interior",walk="obstacle")
        b.create(level+"-doors-and-window-frames",frames,"window","window",walk="obstacle")
        b.create(level+"-set-in-panes",glass,"window","pane",walk="obstacle")
        b.create(level+"-trim-and-structural-beams",finish,"trim","structure",walk="obstacle")
        self.room(level+"-corridor",level,"corridor","贯通院侧走廊",[])
        self.path(level+"-corridor-run",level,[(t,self.cy,z) for t in [.56,*self.bays[1:-1],self.l-.61]],.247)

    def roof(self):
        b=self.b
        b.active_floor=b.roof
        self.slab("true-u-roof-slab",self.top,self.top,[],roof=True)
        g=Geometry()
        for a,c in zip(self.f.uv_outline,self.f.uv_outline[1:]):
            u,v=c[0]-a[0],c[1]-a[1]
            n=math.hypot(u,v)
            dx,dy=-.165*v/n,.165*u/n
            ring=[a,c,(c[0]+dx,c[1]+dy),(a[0]+dx,a[1]+dy)]
            g.prism(ring,self.top,self.top+.687)
            dx,dy=-.203*v/n,.203*u/n
            g.prism([a,c,(c[0]+dx,c[1]+dy),(a[0]+dx,a[1]+dy)],self.top+.687,self.top+.749)
        b.create("roof-parapet-with-coping",g,"roof","pilaster",walk="obstacle",src=[b.tag+"-ROOF",b.tag+"-DESIGN"])
        for i,(uu,vv,rad) in enumerate(self.opt["roof_circles"],1):
            x=uu*self.l
            y=vv*(self.s if self.w<x<self.e else self.d)
            g=Geometry()
            h=.62 if rad>.60 else .487
            for k in range(3):
                a=(k+.15)*math.tau/3
                xx,yy=x+math.cos(a)*rad*.67,y+math.sin(a)*rad*.67
                g.chamfer_box(xx-.096,xx+.096,yy-.106,yy+.106,self.top,self.top+.134,.018)
            g.tube((x,y,self.top+.125),(x,y,self.top+.195),rad*.84,28,rad)
            g.tube((x,y,self.top+.193),(x,y,self.top+h-.07),rad,28,rad)
            g.tube((x,y,self.top+h-.072),(x,y,self.top+h),rad,28,rad*.83)
            g.tube((x,y,self.top+h),(x,y,self.top+h+.026),rad*.24,16)
            g.tube((x+rad,y,self.top+.251),(x+rad+.27,y,self.top+.251),.026)
            g.tube((x+rad+.27,y,self.top+.251),(x+rad+.27,y-.19,self.top+.058),.025)
            b.create(f"roof-round-service-{i}",g,"equipment","structure",fixture="roof_service_profile",
                     state="photo_estimated",src=[b.tag+"-ROOF",b.tag+"-DESIGN"])
        for i,(uu,vv,xw,yw) in enumerate(self.opt["roof_service_positions"],1):
            x=uu*self.l
            y=vv*(self.s if self.w<x<self.e else self.d)
            h1=(.84 if i==1 else .584)+(.19 if b.tag=="D138" and i==1 else 0.)
            z=self.top
            g=Geometry()
            g.chamfer_box(x-xw/2,x+xw/2,y-yw/2,y+yw/2,z,z+.181,.065)
            g.box(x-xw/2+.079,x+xw/2-.08,y-yw/2+.083,y+yw/2-.085,z+.180,z+h1)
            g.chamfer_box(x-xw/2+.038,x+xw/2-.037,y-yw/2+.04,y+yw/2-.039,z+h1,z+h1+.058,.027)
            for j in range(4):
                a=z+.288+j*.102
                g.box(x-xw*.3,x+xw*.3,y-yw*.5+.055,y-yw*.5+.075,a,a+.028)
            b.create(f"roof-service-upstand-{i}",g,"equipment","structure",state="photo_estimated",
                     src=[b.tag+"-ROOF",b.tag+"-DESIGN"])
            self.max_top=max(self.max_top,z+h1+.058)
        self.max_top=max(self.max_top,self.top+.749)

    def run(self):
        self.site_and_entrance()
        for n in range(len(self.floors)):
            self.storey(n)
        self.roof()
        e=self.surface["entry"]
        data={
            **{key:self.input[key] for key in ("part_id","entity_id","geometry_revision","coordinates")},
            "display_name":self.opt["display_name"],"scene":self.scene.name,"collection":"Campus_Model",
            "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred"} for i,z in enumerate(self.floors)],
            "rooms":self.rooms,"paths":self.paths,"site_contacts":self.surface["contacts"],
            "control_points":self.b.verify_points,"site_surface_component_ids":["display-ground"],
            "design_ground_outline":self.surface["design_ground_outline"],
            "site_replacement_outline":self.surface["replacement_outline"],
            "entry_approach":{"facing":e["side"],"road_id":e["road"],
                    "outer_foot_xyz_m":self.f.xyz(e["approach_local"][0]),"road_center_xy_m":e["road_xy_m"],
                    "wall_to_road_center_m":e["road_distance_m"]},
            "design_display_elevations_m":{"first_floor":self.base,"main_roof":self.top,
                    "highest_roof":self.max_top,"frozen_nominal_relative_height":self.input["nominal_relative_display_height_m"],
                    "state":"inferred"},
            "dorm_capacity_basis":{"beds_per_dorm_suite":6,"source_ids":[self.b.tag+"-FIT"],
                    "constructed_suite_count":sum(x["use"]=="dormitory" for x in self.rooms),
                    "public_toilet_and_shower_rooms_per_floor":2,"privacy_layout_state":"inferred"},
            "geometry_design_variant":self.opt,
        }
        return data


def camera_preview(yard,scene):
    scene.render.engine="BLENDER_WORKBENCH"
    sh=scene.display.shading
    sh.light="STUDIO"
    sh.studio_light="paint.sl"
    sh.color_type="MATERIAL"
    sh.show_shadows=True
    sh.show_cavity=True
    sh.cavity_type="BOTH"
    sh.cavity_ridge_factor=1.044
    sh.cavity_valley_factor=1.13
    sh.curvature_ridge_factor=1.10
    sh.curvature_valley_factor=1.08
    sh.background_type="WORLD"
    scene.world=scene.world or bpy.data.worlds.new("Studio gray")
    scene.world.color=(.82,.82,.82)
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1480
    scene.render.resolution_y=960
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    camera=bpy.data.cameras.new("Review")
    camera.type="ORTHO"
    camera.ortho_scale=61.
    camera.clip_end=440.
    camera.clip_start=.045
    view=bpy.data.objects.new("Review",camera)
    yard.b.rig.objects.link(view)
    scene.camera=view
    aim=Vector(yard.f.xyz((yard.l/2,yard.d/2,yard.base+8.6)))
    view.location=aim+Vector((55,-112,68))
    view.rotation_euler=(aim-view.location).to_track_quat("-Z","Y").to_euler()
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_distance=66
                area.spaces.active.region_3d.view_location=aim
                area.spaces.active.region_3d.view_rotation=view.rotation_euler.to_quaternion()


def build(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="Courtyard Dorm White Model"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    yard=Yard(root,scene)
    data=yard.run()
    camera_preview(yard,scene)
    scene["part_id"]=data["part_id"]
    scene["display_name"]=data["display_name"]
    scene["design_footprint_basis"]="R001 open north courtyard, axes within source ring precision"
    (root/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)
    print(data["display_name"],len(data["levels"]),data["dorm_capacity_basis"])
