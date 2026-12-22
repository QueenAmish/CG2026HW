"""Produce the editable 628 A block from the included campus cutout and evidence plan.

Blender background: blender -b --python build_model.py -- --out <building folder>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

import access_628 as access
import envelope_628 as envelope
import interior_628 as interior
import mesh_parts
from mesh_parts import Batch, rect, open_wall

MATERIALS={
    "porcelain":(.81,.798,.768,1),"pavilion":(.665,.653,.622,1),
    "concrete":(.746,.740,.721,1),"tile":(.608,.592,.553,1),
    "trim":(.868,.858,.822,1),"iron":(.255,.263,.267,1),
    "glass":(.454,.521,.522,1),"timber":(.670,.639,.589,1),
    "mechanical":(.518,.516,.498,1),"paving":(.774,.773,.750,1),
    "upholstery":(.426,.421,.401,1),"ground":(.645,.665,.625,1),
    "soffit":(.194,.191,.187,1),"soffit_white":(.967,.954,.922,1),"monitor":(.093,.098,.104,1),
}


def create_collection(label, parent):
    coll=bpy.data.collections.new(label)
    parent.children.link(coll)
    return coll


class Project:
    def __init__(self, source, out):
        self.source,self.out=source,out
        self.campus=json.loads((source/"campus_input.json").read_text(encoding="utf-8"))
        self.design=json.loads((source/"预审骨架.json").read_text(encoding="utf-8"))
        self.levels=self.design["levels"]
        self.z0=self.design["level_one_finished_floor_world_z_m"]
        self.level_z={l["id"]:l["floor_z_m"] for l in self.levels}
        self.ex,self.ey=self.design["transform"]["east_along_long_axis"]
        self.nx,self.ny=self.design["transform"]["north_inward_axis"]
        self.sx,self.sy=self.design["transform"]["v01_origin_of_local_grid"]
        self.podium_outline=[tuple(p) for p in self.design["podium_wall_local"]]
        self.office_outline=[tuple(p) for p in self.design["office_wall_local"]]
        self.matrix=Matrix(((self.ex,self.nx,0,self.sx),(self.ey,self.ny,0,self.sy),(0,0,1,0),(0,0,0,1)))
        self.parts={}
        self.rooms=[]
        self.room_ids={}
        self.paths=[]
        self.site_contacts=[]
        self.cut_floor_errors=[]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name="SYSU 000102 · 628 A"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.
        self.scene["blender_unit_m"]=1.
        for field in ("part_id","entity_id","geometry_revision"):
            self.scene[field]=self.campus[field]
        self.scene["candidate_display_revision"]="628-A-PHOTO-WALL-20261204-R02"
        self.scene["horizontal_crs"]="EPSG:32649 shifted to V01"
        self.scene["vertical_datum"]="EGM2008 campus display"
        self.root=create_collection("Campus_Model",self.scene.collection)
        self.root["part_id"]=self.campus["part_id"]
        self.root["candidate_display_revision"]=self.scene["candidate_display_revision"]
        self.exterior=create_collection("628 A · site-level enclosure details",self.root)
        self.site=create_collection("628 A · local site display",self.root)
        self.roof=create_collection("628 A · roof envelope and crowns",self.root)
        self.context=create_collection("Review · frozen surroundings",self.scene.collection)
        self.cameras=create_collection("Review · saved camera positions",self.scene.collection)
        self.levels_group=create_collection("628 A · walkable levels",self.root)
        self.level_collections={l["id"]:create_collection("628 A · "+l["id"],self.levels_group) for l in self.levels}
        self.terraces=create_collection("628 A · fourth-floor plant terrace",self.level_collections["L4"])
        for name,color in MATERIALS.items():
            mat=bpy.data.materials.new(name)
            mat.diffuse_color=color
            mat.use_nodes=True
            main=mat.node_tree.nodes.get("Principled BSDF")
            main.inputs["Base Color"].default_value=color
            main.inputs["Roughness"].default_value=.33 if name in ("glass","iron") else .64
            mesh_parts.MATS[name]=mat
        mesh_parts.PROJECT=self
        self.terrain=access.Terrain(self,source/self.campus["context_terrain"])
        self.site_grade=self.terrain.site_grade

    def world(self,x,y,z):
        return [round(self.sx+self.ex*x+self.nx*y,7),round(self.sy+self.ey*x+self.ny*y,7),round(z,7)]

    def local(self,x,y,z):
        dx,dy=x-self.sx,y-self.sy
        return (self.ex*dx+self.ey*dy,self.nx*dx+self.ny*dy,z)

    def add_assembly(self,batch):
        if batch.name in self.parts:
            raise ValueError(f"duplicate component {batch.name}")
        mesh=bpy.data.meshes.new(batch.name)
        mesh.from_pydata(batch.vertices,[],batch.faces)
        mesh.update()
        mi={}
        for name in batch.materials:
            if name not in mi:
                mi[name]=len(mi)
                mesh.materials.append(mesh_parts.MATS[name])
        for poly,name in zip(mesh.polygons,batch.materials):
            poly.material_index=mi[name]
        ob=bpy.data.objects.new(batch.name,mesh)
        batch.destination.objects.link(ob)
        ob.matrix_world=self.matrix
        for field in ("part_id","entity_id","geometry_revision"):
            ob[field]=self.campus[field]
        ob["component_id"]=batch.name
        ob["role"]=batch.role
        ob["evidence_state"]=batch.state
        ob["source_ids_json"]=json.dumps(batch.source,ensure_ascii=False)
        ob["candidate_display_revision"]=self.scene["candidate_display_revision"]
        if batch.room:
            ob["room_id"]=batch.room
        if batch.walk:
            ob["walk_role"]=batch.walk
        self.parts[batch.name]=ob
        return ob

    def diagnostic_mesh(self,label,vertices,faces,collection,mat):
        mesh=bpy.data.meshes.new(label)
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        mesh.materials.append(mesh_parts.MATS[mat])
        ob=bpy.data.objects.new(label,mesh)
        collection.objects.link(ob)
        return ob

    def room(self,id,level,name,use,state,source_ids,footprint):
        if id in self.room_ids:
            raise ValueError(f"duplicate room {id}")
        row={"id":id,"level":level,"name":name,"use":use,"state":state,"source_ids":sorted(set(source_ids)),
             "layout_state":"inferred" if state=="documented" else state,"local_room_bounds_m":footprint,"fixture_ids":[]}
        self.rooms.append(row)
        self.room_ids[id]=row
        return row

    def add_path(self,id,level,points,clearance=.38):
        self.paths.append({"id":id,"level":level,"clearance_m":clearance,
                           "points":[self.world(*p) for p in points]})

    def boolean_floor_void(self,floor,bounds,bottom,top):
        x0,x1,y0,y1=bounds
        f=Batch("_temporary-floor-opening","floor",self.context)
        f.box((x0,y0,bottom-.28),(x1,y1,top+.29),"concrete")
        mesh=bpy.data.meshes.new("Temporary opening")
        mesh.from_pydata(f.vertices,[],f.faces)
        mesh.update()
        cutter=bpy.data.objects.new("Temporary floor opening",mesh)
        self.context.objects.link(cutter)
        cutter.matrix_world=self.matrix
        mod=floor.modifiers.new("Stair/lift clearance","BOOLEAN")
        mod.object=cutter
        mod.operation="DIFFERENCE"
        mod.solver="EXACT"
        bpy.context.view_layer.objects.active=floor
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
        bpy.data.meshes.remove(mesh)
        if len(floor.data.polygons)<8:
            raise ValueError(f"floor void removed slab: {floor.name} {bounds}")

    def floor(self,level,z):
        outline=envelope.shape_for(self,level)
        label=level+"-continuous-concrete-slab"
        batch=Batch(label,"floor",self.level_collections[level],None,"inferred",walk="support")
        depth=.27 if level not in ("B1","RF") else .34
        batch.prism(outline,z-depth,z,"paving")
        floor=batch.finish()
        bpy.context.view_layer.update()
        holes=[]
        if level!="B1":
            holes.extend(access.STAIR_CUTS)
            holes.extend(access.ELEVATORS)
        if level=="L1":
            holes.extend((access.RAMP_CUT,access.METRO_CUT))
        for bound in holes:
            self.boolean_floor_void(floor,bound,z-depth,z)
        return floor

    def camera(self,label,position,target,ortho,lens=45):
        data=bpy.data.cameras.new(label)
        obj=bpy.data.objects.new(label,data)
        self.cameras.objects.link(obj)
        p=Vector(self.world(*position))
        q=Vector(self.world(*target))
        obj.location=p
        obj.rotation_euler=(q-p).to_track_quat("-Z","Y").to_euler()
        if ortho:
            data.type="ORTHO"
            data.ortho_scale=ortho
        else:
            data.type="PERSP"
            data.lens=lens
        data.clip_start=.085
        data.clip_end=650.
        return obj

    def viewpoints(self):
        z=self.z0
        # Orthos are in the EPSG control axes, while close cameras align to the actual source faces.
        cX,cY,_=self.world(32.35,13.25,z)
        def ortho(name,dx,dy,scale):
            p=self.local(cX+dx,cY+dy,z+29.26)
            target=self.local(cX,cY,z+29.26)
            self.camera(name,p,target,scale)
        ortho("south",0,-144,91)
        ortho("east",144,0,83)
        ortho("north",0,144,91)
        ortho("west",-144,0,83)
        self.camera("exterior",(-62,-107,z+47),(31,12,z+27),104)
        self.camera("roof",(32.7,9.9,z+144),(32.7,13.15,z+54),86)
        self.camera("wall_site",(-25,-37,z+13.2),(13,10,z+4.2),54)
        self.camera("section",(32,-124,z+36.5),(32,13,z+26.1),87)
        room_z=self.level_z["L2"]
        self.camera("interior",(9.03,20.54,room_z+1.71),(24.71,20.54,room_z+1.62),None,15.6)
        self.camera("match_L2_stage",(9.03,20.54,room_z+1.71),(24.71,20.54,room_z+1.62),None,15.6)
        self.camera("L2_hall_ceiling",(11.42,20.52,room_z+1.84),(23.85,20.64,room_z+3.21),None,17.0)
        self.camera("L2_stage_monitor",(8.92,17.74,room_z+1.22),(12.46,20.6,room_z+.79),None,24.5)
        self.camera("match_south",(33.0,-88.0,z+7.01),(33,7.2,z+30),None,39)
        self.camera("match_southwest",(-35,-68,z+10.8),(26.5,10,z+29.4),None,39)
        self.camera("southwest_arc_detail",(-18,-24,z+20),(7.0,4.0,z+20.7),30.5)
        self.camera("southeast_crown_detail",(88,-34,z+62),(60.1,6.1,z+54.1),28.0)
        self.camera("match_east_upper",(54.9,-72,z+37.7),(52.65,3.79,z+53.41),None,61)
        self.camera("east_roof_recess_near",(54.7,-22,z+54.1),(53.0,5.84,z+55.0),23.0)
        self.camera("entry_west",(-11.15,9.36,z+1.81),(.05,13.05,z+2.24),None,31)
        self.camera("entry_east",(73.8,7.24,z+1.8),(65.7,13.10,z+2.12),None,31)
        self.camera("metro_portal",(12.74,-10.5,z+2.12),(13.2,-1.1,z+1.86),None,31)
        self.camera("site_section",(-10.25,6.65,z+3.20),(.8,13.00,z+1.02),34.0)
        self.camera("L2_reading",(11.86,4.37,self.level_z["L2"]+1.67),(7.45,8.80,self.level_z["L2"]+1.19),None,22)
        self.camera("L2_training",(30.25,17.23,self.level_z["L2"]+1.52),(38.11,21.58,self.level_z["L2"]+1.52),None,23)
        self.camera("L2_meeting",(57.2,16.24,self.level_z["L2"]+1.52),(61.4,21.1,self.level_z["L2"]+1.53),None,24)
        self.camera("L15_round_office",(10.97,9.62,self.level_z["L15"]+1.55),(5.1,5.04,self.level_z["L15"]+1.42),None,25)
        self.camera("stair_section",(-5.32,18.13,z+17.2),(3.3,23.7,z+15.76),20.0)
        self.camera("L16_roof_classroom",(22.03,17.33,self.level_z["RF"]+1.59),(13.19,23.45,self.level_z["RF"]+1.46),None,23)
        for level in self.levels:
            a=level["id"]
            b=level["floor_z_m"]
            self.camera("floor_"+a,(31.8,4.8,b+105),(31.8,13.1,b),72.6)
        self.scene.camera=bpy.data.objects["exterior"]

    def build(self):
        access.frozen_context(self)
        site_points,site_faces=access.site(self)
        keymap=list(self.level_z)
        for i,level in enumerate(keymap):
            z=self.level_z[level]
            self.floor(level,z)
            if i+1<len(keymap):
                up=self.level_z[keymap[i+1]]
                envelope.wall_outline(self,level,z,up-.27,self.level_collections[level])
                access.cores(self,level,z,up-.275)
                spec={"B1":interior.B1,"L1":interior.L1,"L2":interior.L2}.get(level,interior.OFFICE_LAYOUTS.get(level))
                interior.base_floor_rooms(self,level,spec,z,up-.285)
                self.columns(level,z,up-.282)
            else:
                access.cores(self,level,z,z+2.83)
                interior.roof_floor_rooms(self,z)
            corr_src=("A-2024-LEASE","A-LAYOUT-INFER")
            self.room(level+"-CORR",level,"纵向公共通行" if level!="RF" else "天台露台通行",
                      "circulation","inferred",corr_src,[.45,65.0,11.9,14.5])
        interior.lobby_fit(self,self.z0)
        self.metro()
        self.terrace()
        access.circuit(self)
        envelope.aprons(self)
        envelope.crowns(self)
        self.viewpoints()
        self.configure_render()
        self.record_controls()
        self.out.mkdir(parents=True,exist_ok=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.out/"model.blend"),compress=True)
        self.write_manifest()

    def metro(self):
        z=self.z0
        dest=self.level_collections["L1"]
        src=("A-METRO","A-LAYOUT-INFER")
        stairs=Batch("L1-metro-independent-down-flight","stair",dest,src,"photo_estimated",walk="support")
        lower=z-2.75
        for i in range(15):
            y=-1.17+i*.356
            h=z-(i+1)*((z-lower)/15)
            stairs.box((10.90,y,h-.31),(16.76,y+.356,h),"concrete")
            stairs.box((10.96,y+.046,h-.017),(16.71,y+.078,h+.001),"trim")
        stairs.box((10.90,4.15,lower-.24),(16.76,6.75,lower),"paving")
        stairs.finish()
        rail=Batch("L1-metro-rails-and-cheek-walls","wall",dest,src,"inferred",walk="obstacle")
        for x in (10.99,16.65):
            rail.tube((x,-1.08,z+.875),(x,4.40,lower+.95),.047,"iron",12)
            for ii in (0,4,8,12,14):
                yy=-1.17+ii*.356
                h=z-(ii+1)*((z-lower)/15)
                rail.tube((x,yy,h),(x,yy,h+.91),.034,"iron",10)
        rail.finish()

    def columns(self,level,z,top):
        src=("A-2024-LEASE","A-LAYOUT-INFER")
        batch=Batch(level+"-structural-axes-piers","wall",self.level_collections[level],src,"inferred",walk="obstacle")
        units=[(8.2,25.89),(16.3,25.89),(24.3,25.89),(32.3,25.89),(39.9,25.89),(55.55,25.89),
               (64.41,25.89),(8.15,3.29),(24.3,3.08),(32.3,3.08),(39.9,3.08),
               (47.60,3.08),(55.55,3.08),(64.19,3.08)]
        if level in ("L1","B1"):
            units.remove((8.15,3.29))
        if level=="L15":
            units=[(u,v) for u,v in units if u<=envelope.EAST_REAR_LIMIT]
        for u,v in units:
            d=.55 if level in ("B1","L1","L2") else .42
            batch.center(u,v,z,d,d,top-z,"concrete")
            batch.center(u,v,z,d+.062,d+.062,.098,"trim")
            batch.center(u,v,top-.095,d+.086,d+.076,.095,"porcelain")
        batch.finish()

    def terrace(self):
        dest=self.terraces
        z=self.level_z["L4"]
        sources=("A-2020-HVAC","A-ESRI","A-LAYOUT-INFER")
        deck=Batch("L4-north-plant-platform-landing","floor",dest,sources,"inferred",walk="support")
        deck.box((16.38,26.50,z-.28),(30.71,28.11,z),"concrete")
        deck.box((16.38,28.02,z),(30.71,28.14,z+.99),"pavilion")
        deck.box((16.31,28.04,z+.99),(30.79,28.17,z+1.055),"trim")
        for ux in (16.38,30.58):
            deck.box((ux,26.52,z),(ux+.122,28.02,z+.99),"pavilion")
        deck.finish()
        hvac=Batch("L4-platform-outdoor-condensing-equipment","equipment",dest,sources,"inferred","L4-PLANT")
        for x in (18.7,21.17,24.22,27.98):
            hvac.center(x,27.31,z,1.40,1.09,.16,"concrete")
            hvac.center(x,27.31,z+.16,1.28,.98,.91,"mechanical")
            for j in range(7):
                hvac.center(x,26.98+j*.11,z+1.075,1.14,.027,.027,"iron")
            hvac.tube((x-.30,26.81,z+.62),(x-.30,26.24,z+.62),.043,"iron",8)
        hvac.finish()
        self.room_ids["L4-PLANT"]["fixture_ids"].append(hvac.name)
        self.add_path("fourth-floor-HVAC-platform","L4",[(25.2,25.72,z),(25.2,26.15,z),(25.2,26.96,z)],.31)

    def configure_render(self):
        s=self.scene
        s.render.engine="BLENDER_WORKBENCH"
        shade=s.display.shading
        shade.light="STUDIO"
        shade.studiolight_rotate_z=.37
        shade.color_type="MATERIAL"
        shade.show_shadows=True
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.curvature_ridge_factor=1.2
        shade.curvature_valley_factor=1.18
        shade.cavity_ridge_factor=1.15
        shade.cavity_valley_factor=1.36
        shade.show_specular_highlight=True
        shade.show_object_outline=False
        shade.background_type="WORLD"
        s.world=bpy.data.worlds.new("Warm white review")
        s.world.color=(.258,.272,.283)
        s.render.image_settings.file_format="PNG"
        s.render.image_settings.color_mode="RGB"
        s.render.resolution_x=1480
        s.render.resolution_y=1060
        s.render.resolution_percentage=100
        s.view_settings.view_transform="Standard"
        s.view_settings.exposure=.66

    def record_controls(self):
        values=[
            ("B1-continuous-concrete-slab",(-3,0,10.4)),
            ("L1-east-wall",(65.6,11.31,14.05)),
            ("L2-south-wall",(8.15,1.0,18.5)),
            ("L8-north-wall",(39.9,26.7,self.level_z["L8"])),
            ("RF-west-halo-and-spokes",(8.15+7.3,8.9,73.0)),
            ("RF-east-drum-base-and-parapet",(61.2,5,68.4)),
        ]
        self.controls=[]
        for key,pos in values:
            ob=self.parts[key]
            vtx=min(ob.data.vertices,key=lambda v:(v.co-Vector(pos)).length)
            self.controls.append({"component_id":key,"vertex_index":vtx.index,"expected_xyz":self.world(*vtx.co)})

    def write_manifest(self):
        out=self.out
        manifest={k:self.campus[k] for k in ("part_id","entity_id","geometry_revision","coordinates")}
        manifest.update({"scene":self.scene.name,"collection":"Campus_Model","display_revision":self.scene["candidate_display_revision"],
                         "levels":self.levels,"rooms":self.rooms,"paths":self.paths,"site_contacts":self.site_contacts,
                         "control_points":self.controls,
                         "coverage":{"western_stair_from_public_lobby":True,"secondary_east_stair":True,
                                     "published_aboveground_levels":15,"published_roof_label":"16层",
                                     "basement_modeled_count":1,"basement_count_state":"inferred",
                                     "report_hall_fixed_chair_count":108,"report_front_chair_count":32},
                         "geometry_boundary":{"build_footprint_state":"photo_estimated","candidate_only":True,
                             "local_axis":self.design["transform"],"occupied_base_polygon_local":self.podium_outline,
                             "office_storey_polygon_local":self.office_outline,
                             "upper_storey_polygon_local":envelope.shape_for(self,"L15"),
                             "upper_storey_attachment":{"east_short_wing_top":"L15 level / L14 roof",
                                 "east_glass_tube":"independent tower above the short wing",
                                 "roof_recess_evidence":["A-CURRENT","A-PHASE1"]},
                             "scales_and_limits":self.design["uncertainty"]},
                         "metrology":{"frozen_source":"campus_input.json","terrain_mesh":"terrain_input.json.gz",
                             "grounded_mesh_control_points":len(self.site_contacts),
                             "source_not_surveyed":True,"rooms_positions_documentation":"room state is supported use; layout state separately recorded"}})
        put=lambda path,value: path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        put(out/"model.json",manifest)
        put(out/"场地放样.json",{"site_surface":"site-grade-apron-derived-V01",
             "projection":"EPSG:32649/V01 EGM2008 display, clipped frozen TIN",
             "outer_polygon_world_xy":[self.world(x,y,0)[:2] for x,y in access.OUTER],
             "finished_floor_world_z_m":self.z0,
             "extrapolations":sorted({(round(x,3),round(y,3),round(d,3)) for x,y,d in self.terrain.extrapolations}),
             "contact_points":self.site_contacts,
             "adjacent_building_group":[p["part_id"] for p in self.campus["nearby_buildings"]],
             "stage":"候选接地显示，施工标高待测"})


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out",type=Path,default=HERE)
    args.add_argument("--source",type=Path,default=HERE)
    args=args.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    Project(args.source.resolve(),args.out.resolve()).build()




