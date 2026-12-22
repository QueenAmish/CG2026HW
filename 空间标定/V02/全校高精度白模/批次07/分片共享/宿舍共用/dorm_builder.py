"""Build individual editable East Zone dorms from their field-evidence variants."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from dorm_rooms import (balcony_furnish, bathroom_furnish, loft_set, room_record,
                        service_room, suites_furnish)
from dorm_structure import StairCore, roof_shell, service_lift, slab, suite_bays
from frame import BuildingFrame
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing, readable_sign


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


class Dorm:
    def __init__(self, folder, scene):
        self.folder = folder
        self.scene = scene
        self.inputs = read(folder/"campus_input.json")
        self.opts = read(folder/"design.json")
        with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as stream:
            self.site = json.load(stream)
        self.frame = BuildingFrame(self.inputs["frozen_plan"])
        self.model = BuildingMeshes(scene,self.frame,self.inputs,self.opts["tag"])
        self.tag = self.opts["tag"]
        self.levels, self.rooms, self.routes = [],[],[]
        self.l,self.d = self.frame.length,self.frame.depth
        self.b = self.opts["south_balcony_depth_m"]
        self.c = self.d - .248 - self.opts["corridor_width_m"] - .172
        self.cy = self.c + .140 + self.opts["corridor_width_m"]/2
        self.bays = suite_bays(self.l,self.opts["bays"],self.opts.get("bay_breaks"))
        self.mid = [(a+b)/2 for a,b in zip(self.bays,self.bays[1:])]
        self.stairs={i:StairCore(self.mid[i],self.c) for i in self.opts["stair_indices"]}
        self.lift_index=self.opts["lift_index"]
        lift_x=self.mid[self.lift_index]
        self.lift=(lift_x-.971,lift_x+.971,self.c-3.152,self.c-.162)
        self.final_roof=None
        self.loft=loft_set(self.opts["photo_bed_variant"])
        self.north_groups=self.opts.get("north_projections",[])
        self.entry_index = next(i for i,u in enumerate(self.bays[1:]) if self.site["entry"]["x_m"] < u)
        self.bases, z=[],self.site["floor_z_m"]
        for h in self.opts["floor_to_floor_m"]:
            self.bases.append(z)
            z += h
        self.top=z

    def path(self,key,level,coords,clearance=.19):
        self.routes.append({"id":key,"level":level,"clearance_m":clearance,
                            "points":[self.frame.xyz(c) for c in coords]})

    def surface(self):
        builder=self.model
        for k,layer,tag in [("site",builder.site,"display-ground"),("context",builder.context,"reference-context")]:
            raw=self.site[k]
            geometry=Geometry()
            geometry.push(raw["vertices"],raw["faces"])
            if k=="site":
                obj,_=builder.add(tag,geometry,"site","ground",layer=layer,walk="support",world=True,
                                  src=["V01/校园显示地形",self.tag+"-DESIGN"])
                obj.data.materials.append(builder.materials["paving"])
                for poly,category in zip(obj.data.polygons,raw["groups"]):
                    if category=="paving":
                        poly.material_index=1
            else:
                item = builder.create(tag,geometry,"reference","ground",layer=layer,world=True,
                                      src=["V01/校园显示地形"])
                item.hide_select=True
        foot=Geometry()
        z=self.bases[0]-.219
        for edge in self.site["footing_edges_local"]:
            nodes=edge["nodes"]
            du,dv=edge["inset_uv_m"]
            for a,b in zip(nodes,nodes[1:]):
                x0,y0,o0=a
                x1,y1,o1=b
                sa = min(z-.032,o0-.027)
                sb = min(z-.032,o1-.027)
                foot.push([(x0,y0,sa),(x1,y1,sb),(x1+du,y1+dv,sb),(x0+du,y0+dv,sa),
                           (x0,y0,z),(x1,y1,z),(x1+du,y1+dv,z),(x0+du,y0+dv,z)],
                          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        obj,points=builder.add("retained-grade-plinth",foot,"foundation","base",layer=builder.found,walk="obstacle",
                               src=["V01/校园显示地形",self.tag+"-DESIGN"])
        builder.add_checks(obj,points,[0,len(points)//2+3,len(points)-2])

    def entry(self):
        e=self.site["entry"]
        sign=1 if e["side"]=="north" else -1
        x,w,y0,z0=e["x_m"],self.opts["entry_half_width_m"],e["wall_v_m"],self.bases[0]
        def y(d):
            return y0+sign*d
        g=Geometry()
        g.box(x-w,x+w,*sorted((y(-.004),y(e["wall_to_top_platform_end_m"]))),z0-.16,z0)
        d0=e["wall_to_top_platform_end_m"]
        t=e["stair_tread_m"]
        bottom=e["approach_local"][-1][2]-.15
        for i in range(e["steps"]):
            # Keep the exposed outer edges at or below the true support surface.
            near,far=d0+t*i,d0+t*(i+1)
            z=z0-i*e["step_rise_m"]
            g.box(x-w,x+w,*sorted((y(near),y(far))),bottom,z)
        self.model.create("entry-platform-and-treads",g,"stair","floor",layer=self.model.site,walk="both")
        rails=Geometry()
        last=e["stair_end_m"]
        for xx in (x-w+.114,x+w-.114):
            rails.tube((xx,y(.21),z0+1.052),(xx,y(d0),z0+1.052),.026)
            rails.tube((xx,y(d0),z0+1.052),(xx,y(last-.09),z0-(e["steps"]-1)*e["step_rise_m"]+1.052),.024)
            for i,d in enumerate([.28,1.11,*[d0+t*(i+.38) for i in range(e["steps"])]]):
                z=z0-max(0,i-2)*e["step_rise_m"]
                rails.tube((xx,y(d),z+.010),(xx,y(d),z+1.018),.016)
        self.model.create("entry-handrails",rails,"railing","metal",layer=self.model.site,walk="obstacle")
        cap=Geometry()
        length=1.37 if self.tag=="D173" else 1.70
        cap.chamfer_box(x-w-.217,x+w+.217,*sorted((y(-.024),y(length))),z0+2.68,z0+2.855,.038)
        cap.box(x-w-.23,x+w+.23,*sorted((y(length-.071),y(length+.013))),z0+2.67,z0+2.871)
        for xx in (x-w+.18,x+w-.18):
            cap.tube((xx,y(.024),z0+2.173),(xx,y(length-.12),z0+2.68),.044,8)
        self.model.create("entry-canopy-and-wall-braces",cap,"canopy","pilaster",layer=self.model.site,walk="obstacle")
        readable_sign(self.tag[1:],(x,y(length+.020),z0+2.756),self.model,self.model.site,e["side"],.21)
        walk = [tuple(a) for a in e["approach_local"]]
        walk.extend((x,y(d0+t*(i+.47)),z0-i*e["step_rise_m"]) for i in reversed(range(e["steps"])))
        walk.extend([(x,y(d0-.40),z0),(x,y(.04),z0),(x,y(-.44),z0),(x,self.cy,z0)])
        self.path("approach-to-entrance-and-corridor","L1",walk,.26)

    def suite(self,i,l,r,z,ceiling,level,mesh):
        walls,doors,frames,glass,trim=mesh
        key=f"{level}-suite-{i+1:02}"
        bath=key+"-bath"
        balcony=key+"-balcony"
        c,b=self.c,self.b
        m=(l+r)/2.
        # Keep a central continuous lane and turn right into the separate wet room.
        wet=m+.66
        fixture_ids=suites_furnish(self.model,self.loft,key,l,r,b,c,z,ceiling,self.opts["beds_per_suite"])
        bath_ids=bathroom_furnish(self.model,bath,wet,r,c,z)
        balcony_ids=balcony_furnish(self.model,balcony,l,r,b,z,self.opts["rail_variant"])
        room_record(self.rooms,level,key,"学生寝室","dormitory",fixture_ids,beds=self.opts["beds_per_suite"],
                    bath_id=bath,balcony_id=balcony,local_bounds_m=[l,b,r,c])
        room_record(self.rooms,level,bath,"独立卫浴","bathroom",bath_ids,parent_room_id=key)
        room_record(self.rooms,level,balcony,"独立阳台","balcony",balcony_ids,parent_room_id=key)
        walls.box(wet,r-.015,c-1.868,c-1.757,z,ceiling)
        bath_door=(c-1.355,c-.416,z,z+2.085)
        self.model.wall_bands(walls,c-1.757,c,wet-.073,wet+.069,z,ceiling,[bath_door],"y")
        frame_opening(doors,bath_door,wet-.058,.112,"y",width=.031,open_floor=True)
        doors.box(wet+.054,wet+.654,c-.409,c-.379,z+.015,z+2.048)
        # A single leaf is held against the wall; the remaining reveal is unobstructed.
        front=(m-.568,m+.568,z,z+2.228)
        openings=[(l+.49,min(m-.748,l+1.813),z+.918,z+2.235),front,
                  (max(m+.743,r-1.784),r-.512,z+.916,z+2.234)]
        self.model.wall_bands(walls,l,r,b,b+.213,z,ceiling,openings)
        for o in (openings[0],openings[2]):
            glazing(frames,glass,o,b+.083,.082,panes=2)
        frame_opening(doors,front,b+.051,.122,open_floor=True,width=.041)
        doors.box(m+.496,m+.536,b+.075,b+.779,z+.014,z+2.181)
        doors.box(m+.508,m+.53,b+.127,b+.162,z+.916,z+1.128)
        trim.box(m-.531,m+.531,b-.039,b+.205,z+.003,z+.019)
        hall=(m-.552,m+.552,z,z+2.235)
        self.model.wall_bands(walls,l,r,c,c+.172,z,ceiling,[hall])
        frame_opening(doors,hall,c+.034,.105,open_floor=True)
        doors.box(m-.526,m-.491,c-.862,c+.031,z+.011,z+2.19)
        doors.tube((m-.487,c-.745,z+1.032),(m-.464,c-.745,z+1.032),.018)
        # Water and conduit risers case off beside each pair of bays.
        p=l+.148
        trim.tube((p,.16,z+.02),(p,.16,ceiling),.042,10)
        trim.box(l+.012,l+.137,.012,b-.013,z,ceiling)
        self.path(key+"-from-corridor",level,
                  [(m,self.cy,z),(m,c+.23,z),(m,c-.39,z),(m,c-1.05,z),(m,b+.42,z),(m,b-.092,z+.019),(m,.55,z)],.17)
        self.path(bath+"-from-suite",level,[(m,c-1.05,z),(m+.462,c-.856,z),
                  (wet+.093,c-.856,z),(wet+.405,c-.856,z)],.13)

    def common_rooms(self,i,l,r,z,ceiling,level,kind,walls,doors):
        m=(l+r)/2.
        code=f"{level}-{kind}-{i+1:02d}"
        items=service_room(self.model,code,l,r,self.b,self.c,z,kind)
        room_record(self.rooms,level,code,"门厅及值班" if kind=="reception" else "洗衣与储物",
                    kind,items)
        o=(m-.73,m+.73,z,z+2.26)
        self.model.wall_bands(walls,l,r,self.c,self.c+.172,z,ceiling,[o])
        frame_opening(doors,o,self.c+.034,.107,open_floor=True)
        self.path(code+"-from-corridor",level,[(m,self.cy,z),(m,self.c+.22,z),
                  (m,self.c-.23,z),(m,self.c-2.08,z)],.20)

    def north_extension(self,level,z,ceiling):
        items = []
        for i,proj in enumerate(self.north_groups,1):
            x=self.l*proj["x_fraction"]
            width=proj.get("width_m",self.l*proj.get("width_fraction",0.))
            l,r=x-width/2,x+width/2
            far=self.d+proj["depth_m"]
            slab_geo=Geometry()
            slab_geo.box(l,r,self.d,far,z-.226,z)
            self.model.create(f"{level}-north-alcove-slab-{i}",slab_geo,"floor","floor",walk="both",
                              src=[self.tag+"-PLAN",self.tag+"-DESIGN"])
            side=Geometry()
            side.box(l,l+.219,self.d,far,z,ceiling)
            side.box(r-.219,r,self.d,far,z,ceiling)
            main = level=="L1" and self.opts.get("entry_north_projection")==i-1
            windows = [(u-.77,u+.77,z+1.10,z+2.33) for u in (x-width*.31,x+width*.31)]
            if main:
                door=(x-.945,x+.945,z,z+2.419)
                windows.append(door)
            self.model.wall_bands(side,l+.219,r-.219,far-.225,far,z,ceiling,windows)
            self.model.create(f"{level}-north-alcove-walls-{i}",side,"wall","plaster",walk="obstacle",
                              src=[self.tag+"-PLAN",self.tag+"-DESIGN"])
            win,panes=Geometry(),Geometry()
            for opening in windows:
                if main and opening==door:
                    frame_opening(win,door,far-.170,.103,open_floor=True)
                    win.box(x-.878,x-.831,far-.874,far-.083,z+.011,z+2.354)
                else:
                    glazing(win,panes,opening,far-.071,.061,panes=2,transom=True)
            self.model.create(f"{level}-north-alcove-window-{i}",win,"window","window",walk="obstacle")
            self.model.create(f"{level}-north-alcove-panes-{i}",panes,"window","pane",walk="obstacle")
            free=(x-1.12,x+1.12,z,z+2.29)
            sect=f"{level}-extension-landing-{i}"
            fixtures=Geometry()
            for a in (l+.64,r-2.49):
                fixtures.chamfer_box(a,a+1.85,far-.76,far-.31,z+.44,z+.50,.037)
                fixtures.chamfer_box(a,a+1.85,far-.39,far-.30,z+.49,z+.87,.027)
                for u in (a+.14,a+1.69):
                    for v in (far-.69,far-.36):
                        fixtures.tube((u,v,z),(u,v,z+.439),.022)
            fixture=sect+"-bench"
            self.model.create(fixture,fixtures,"furniture","furniture",walk="obstacle",room=sect,
                              fixture="waiting_bench")
            room_record(self.rooms,level,sect,"北侧附属交通前室","circulation",[fixture])
            self.path(sect+"-approach",level,[(x,self.cy,z),(x,self.d-.42,z),
                      (x,self.d+.21,z),(x,(self.d+far)/2,z)],.21)
            items.append((l,r,free))
        return items

    def floor(self,n):
        z=self.bases[n]
        up=self.bases[n+1] if n+1<len(self.bases) else self.top
        ceil=up-.226
        level=f"L{n+1}"
        entry=self.site["entry"]
        self.model.active_floor=collection(self.model.model,level)
        self.levels.append({"id":level,"floor_z_m":z,"state":"inferred","count_source_ids":[self.tag+"-LEVEL"]})
        holes=[s.hole for s in self.stairs.values()] if n else []
        if n:
            holes.append(self.lift)
        slab(self.model,z,level+"-slab",self.l,self.d,holes)
        ext,ints,doors,fr,panes,trim=Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
        length,depth=self.l,self.d
        ext_part=self.north_extension(level,z,ceil)
        for i,(l,r) in enumerate(zip(self.bays,self.bays[1:])):
            m=(l+r)/2.
            core=self.stairs.get(i)
            reception=n==0 and (self.entry_index==i and entry["side"]=="south" or i==self.opts.get("reception_bay_index",1))
            is_lift=i==self.lift_index
            service=i==self.opts["service_bay_index"]
            if i>0:
                # Internal bay separator leaving full-width circulation north of y=c.
                ints.box(l-.065,l+.065,self.b,self.c,z,ceil)
            if core:
                self.model.wall_bands(ints,l,r,self.c,self.c+.172,z,ceil,core.openings(z))
                if n:
                    core.floor_guard(self.model,level,z,f"{level}-stair-{i}",l,r)
                room_record(self.rooms,level,f"{level}-stair-{i}","双跑梯与平台","stairwell",[])
                south_windows=[(m-.69,m+.69,z+1.04,z+2.155)]
            elif is_lift:
                k=service_lift(self.model,z,ceil,self.lift,level,self.tag)
                ids=service_room(self.model,f"{level}-lift-landing",l,r,self.b,self.c,z,"storage")
                room_record(self.rooms,level,f"{level}-lift-landing","电梯及层间设备","service",[k,*ids])
                south_windows=[(m-.74,m+.74,z+1.25,z+2.167)]
            elif service or reception:
                self.common_rooms(i,l,r,z,ceil,level,"reception" if reception else "service",ints,doors)
                south_windows=[(m-.93,m+.93,z+.999,z+2.251)]
            else:
                self.suite(i,l,r,z,ceil,level,(ints,doors,fr,panes,trim))
                # Balcony edge deliberately remains an open exterior passage beyond
                # the balustrade. The bedroom wall is recessed to the true opening.
                south_windows=None
            if south_windows is not None:
                if reception and i==self.entry_index and entry["side"]=="south":
                    x=entry["x_m"]
                    op=(x-.945,x+.945,z,z+2.404)
                    south_windows=[op]
                    frame_opening(doors,op,.12,.091,open_floor=True)
                    doors.box(x+.828,x+.873,.15,.93,z+.012,z+2.332)
                else:
                    for o in south_windows:
                        glazing(fr,panes,o,.105,.073,panes=2,transom=True)
                self.model.wall_bands(ext,l,r,0,.248,z,ceil,south_windows)
            elif i>0:
                pilaster=min(.103,(r-l)*.027)
                ext.box(l-pilaster,l+pilaster,.003,self.b+.019,z,ceil)
            # Keep longitudinal parapet/division and sill distinct without coplanar overlaps.
            if south_windows is None:
                trim.chamfer_box(l+.232,r-.232,.003,.074,ceil-.038,up-.058,.013)
        north=[]
        for i,m in enumerate(self.mid):
            if n==0 and entry["side"]=="north" and i==self.entry_index and "entry_north_projection" not in self.opts:
                x=entry["x_m"]
                op=(x-.945,x+.945,z,z+2.419)
                north.append(op)
                frame_opening(doors,op,depth-.178,.102,open_floor=True)
                doors.box(x-.879,x-.832,depth-.94,depth-.082,z+.013,z+2.356)
            elif not any(l-.27 < m < r+.27 for l,r,o in ext_part):
                w=.74 if i in self.stairs else .91
                op=(m-w,m+w,z+(1.29 if self.tag=="D173" else 1.14),z+2.241)
                north.append(op)
                glazing(fr,panes,op,depth-.106,.083,panes=2,transom=i%3==0)
        north.extend(o for l,r,o in ext_part)
        self.model.wall_bands(ext,0,length,depth-.248,depth,z,ceil,north)
        for u,y_side in [(0.,"west"),(length-.241,"east")]:
            end_win=(depth-3.08,depth-1.89,z+.978,z+2.24)
            if y_side=="east":
                end_win=(depth-2.71,depth-1.15,z+1.26,z+2.381)
            self.model.wall_bands(ext,0,depth-.248,u,u+.241,z,ceil,[end_win],"y")
            glazing(fr,panes,end_win,u+.069,.083,"y",panes=2,transom=(y_side=="east"))
            trim.box(u+.021,u+.220,.52,depth-.355,ceil-.055,ceil-.019)
        self.model.create(level+"-perimeter-structure",ext,"wall","plaster",walk="obstacle",
                          src=[self.tag+"-MAP",self.tag+"-ROOF",self.tag+"-DESIGN"])
        self.model.create(level+"-interior-partitions",ints,"wall","interior",walk="obstacle")
        self.model.create(level+"-doors-and-frames",doors,"door","door",walk="obstacle")
        self.model.create(level+"-window-frames",fr,"window","window",walk="obstacle")
        self.model.create(level+"-window-panes",panes,"window","pane",walk="obstacle")
        self.model.create(level+"-sills-and-service-risers",trim,"trim","structure",walk="obstacle")
        # A light channel and real ceiling edge articulation are visible in circulation.
        hall=Geometry()
        for m in self.mid:
            hall.chamfer_box(m-.644,m+.644,self.cy-.119,self.cy+.122,ceil-.063,ceil-.014,.02)
        self.model.create(level+"-corridor-lights",hall,"equipment","ceramic")
        room_record(self.rooms,level,level+"-corridor","楼层纵向走廊","corridor",[])
        self.path(level+"-whole-corridor",level,[(x,self.cy,z) for x in [.54,*self.mid,length-.54]],.235)
        if n+1<len(self.bases):
            for i,sy in self.stairs.items():
                path=sy.span_stairs(self.model,f"{level}-stair-flight-{i}",z,up-z,self.cy)
                self.path(f"{level}-to-L{n+2}-stair-{i}",f"L{n+2}",path,.21)

    def build(self):
        self.surface()
        for n in range(len(self.bases)):
            self.floor(n)
        self.entry()
        roof_shell(self.model,self.top,self.frame,self.opts)
        highest=self.top + (2.622 if len(self.opts["roof_heads"])>1 else 2.522)
        data = {
            "part_id":self.inputs["part_id"],"entity_id":self.inputs["entity_id"],
            "geometry_revision":self.inputs["geometry_revision"],
            "scene":self.scene.name,"collection":"Campus_Model",
            "coordinates":self.inputs["coordinates"],"levels":self.levels,"rooms":self.rooms,
            "paths":self.routes,"site_contacts":self.site["contacts"],
            "control_points":self.model.verify_points,
            "site_surface_component_ids":["display-ground"],
            "site_replacement_outline":self.site["replacement_outline"],
            "design_ground_outline":self.site["design_ground_outline"],
            "entry_approach":{
                "facing":self.site["entry"]["side"],"road_id":self.site["entry"]["road"],
                "outer_foot_xyz_m":self.frame.xyz(self.site["entry"]["approach_local"][0]),
                "road_center_xy_m":self.site["entry"]["road_xy_m"],
                "wall_to_road_center_m":self.site["entry"]["road_distance_m"],
            },
            "design_display_elevations_m":{
                "first_floor":self.bases[0],"main_roof":self.top,"highest_roof":highest,
                "frozen_nominal_relative_height":self.inputs["nominal_relative_display_height_m"],
                "state":"inferred"
            },
            "dorm_capacity_basis":{
                "beds_per_dorm_suite":self.opts["beds_per_suite"],
                "source_ids":[self.tag+"-FIT"],
                "constructed_suite_count":sum(row["use"]=="dormitory" for row in self.rooms),
                "site_dimensions_modelled_from":"Frozen outline plus independently logged candidate additions",
            },
            "geometry_design_variant":self.opts,
        }
        return data


def review_scene(scene, folder):
    scene.render.engine="BLENDER_WORKBENCH"
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.studiolight_rotate_z=.32
    shade.studio_light="paint.sl"
    shade.color_type="MATERIAL"
    shade.show_shadows=True
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.cavity_ridge_factor=1.06
    shade.cavity_valley_factor=1.19
    shade.curvature_ridge_factor=1.17
    shade.curvature_valley_factor=1.03
    shade.show_specular_highlight=True
    shade.background_type="WORLD"
    if scene.world is None:
        scene.world=bpy.data.worlds.new("Gray sky")
    scene.world.color=(.82,.82,.82)
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1440
    scene.render.resolution_y=900
    camera_data=bpy.data.cameras.new("Review camera")
    camera=bpy.data.objects.new("Review camera",camera_data)
    bpy.data.collections["Review"].objects.link(camera)
    scene.camera=camera
    camera_data.type="ORTHO"
    camera_data.clip_end=600
    camera_data.clip_start=.035
    camera_data.ortho_scale=104
    campus=read(folder/"campus_input.json")
    frame=BuildingFrame(campus["frozen_plan"])
    with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as src:
        z=json.load(src)["floor_z_m"]
    center=Vector((*frame.xy(frame.length/2,frame.depth/2),z+11.66))
    camera.location=center+Vector((55,-112,56))
    camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_distance=102
                area.spaces.active.region_3d.view_location=center
                area.spaces.active.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                area.spaces.active.clip_end=2000


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="Dorm White Model"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    dorm=Dorm(folder,scene)
    data=dorm.build()
    review_scene(scene,folder)
    scene["part_id"] = dorm.inputs["part_id"]
    scene["frozen_baseline"] = dorm.inputs["geometry_revision"]
    scene["display_surface_state"] = "inferred"
    dump(folder/"model.json",data)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"model.blend"),compress=True)
    print(f"{dorm.tag} {len(data['levels'])} floors, {len(data['rooms'])} functional and circulation spaces, "
          f"{len(data['paths'])} stored traversals")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    build(parser.parse_args(sys.argv[sys.argv.index("--")+1:]).building.resolve())
