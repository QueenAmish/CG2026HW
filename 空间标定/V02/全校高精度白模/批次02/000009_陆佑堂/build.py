"""Build, save and render the editable Lu You Hall white model in Blender."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


ROOT=Path(__file__).resolve().parent
SUN="诊断日光"
VIEWS=("east","north","west","south","exterior","wall_site","east_photo_match","north_plaque","west_contact",
       "roof_detail","section","section_stair","floor_L1","floor_L2","floor_L3","floor_L4","floor_L5","interior",
       "interior_2","equipment_detail","scientist_gallery","library","lab_fifth")
INSIDE={"interior","interior_2","equipment_detail","scientist_gallery","library","lab_fifth"}
OUTSIDE={"exterior","wall_site","east_photo_match","north_plaque","west_contact","roof_detail"}
COLORS={
    "brick":(.80,.778,.745),"mortar":(.729,.716,.691),"wall":(.913,.903,.872),"plaster":(.913,.906,.872),
    "reveal":(.827,.817,.788),"stone":(.782,.786,.769),"stone_light":(.914,.902,.864),"stone_soft":(.847,.844,.808),
    "wood":(.604,.587,.552),"wood_light":(.737,.707,.663),"painted":(.691,.680,.647),"joinery":(.471,.502,.479),
    "bronze":(.473,.442,.384),"pale_bronze":(.758,.729,.635),"metal":(.527,.549,.537),"roof_shell":(.686,.746,.703),
    "roof_trim":(.518,.613,.587),"tile":(.726,.781,.741),"glazing":(.650,.711,.695),"glass_matte":(.455,.521,.5),
    "equipment":(.453,.486,.465),"fixture_light":(.969,.956,.915),"screen":(.684,.825,.727),"paper":(.967,.950,.903),
    "book_1":(.818,.800,.761),"book_2":(.695,.743,.717),"grade":(.744,.777,.722),"road":(.698,.721,.685),
    "grade_edge":(.704,.719,.674),"pave_a":(.864,.851,.811),"pave_b":(.846,.833,.785),
}


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def collection(name,parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def styles():
    out={}
    for key,rgb in COLORS.items():
        mat=bpy.data.materials.new(key)
        opacity=.48 if key=="glazing" else 1.
        mat.diffuse_color=(*rgb,opacity)
        mat.use_nodes=True
        shader=mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value=(*rgb,1)
        shader.inputs["Roughness"].default_value=.81
        if key=="glazing":
            shader.inputs["Transmission Weight"].default_value=.66
            shader.inputs["Roughness"].default_value=.19
            shader.inputs["Alpha"].default_value=.53
        if key in {"metal","bronze"}:
            shader.inputs["Metallic"].default_value=.28
            shader.inputs["Roughness"].default_value=.47
        if key in {"fixture_light","screen"}:
            shader.inputs["Emission Color"].default_value=(*rgb,1)
            shader.inputs["Emission Strength"].default_value=.52 if key=="fixture_light" else .18
        out[key]=mat
    return out


class Builder:
    def __init__(self):
        self.design=read("model.json")
        refs=self.design["design_representation"]["basis"]
        self.origin=Vector((*refs["origin"],0))
        self.x=Vector((*refs["x_hat"],0))
        self.y=Vector((*refs["y_hat"],0))
        self.z=Vector((0,0,1))
        self.part=self.design["part_id"]
        self.level={p["id"]:p["floor_z_m"] for p in self.design["levels"]}

    def world(self,p):
        return self.origin+self.x*p[0]+self.y*p[1]+self.z*p[2]

    def setup(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name=self.design["scene"]
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.
        self.scene["part_id"]=self.part
        self.scene["coordinate_frame"]="V01 shifted EPSG:32649 world XY; existing EGM2008 display Z"
        self.scene["reference_scale_m"]=1.
        self.scene["building_number"]="565"
        self.scene["name_source"]="LY-02; alias 陆佑堂 retained"
        self.asset=collection("Campus_Model", self.scene.collection)
        self.asset["part_id"]=self.part
        self.asset["geometry_revision"]=self.design["geometry_revision"]
        self.asset["entity_id"]=self.design["entity_id"]
        self.asset["separate_preview_outline_id"]="565-WHITE-DISPLAY-01"
        self.review=collection("Review Cameras and Lights",self.scene.collection)
        self.visual=collection("Temporary Geometry Diagnostics",self.scene.collection)
        self.groups={}
        self.mats=styles()
        world=bpy.data.worlds.new("Neutral daylight")
        world.use_nodes=True
        bg=world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value=(.728,.752,.743,1)
        bg.inputs["Strength"].default_value=.57
        self.scene.world=world
        self.scene.render.threads_mode="FIXED"
        self.scene.render.threads=6
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.resolution_percentage=100
        self.scene.view_settings.view_transform="AgX"
        self.shade()

    def shade(self):
        s=self.scene
        s.render.engine="BLENDER_WORKBENCH"
        q=s.display.shading
        q.light="STUDIO"
        if any(v.name=="paint.sl" for v in bpy.context.preferences.studio_lights if v.type=="STUDIO"):
            q.studio_light="paint.sl"
        q.color_type="MATERIAL"
        q.show_shadows=False
        q.show_cavity=True
        q.cavity_type="BOTH"
        q.curvature_ridge_factor=1.12
        q.curvature_valley_factor=.96
        q.cavity_ridge_factor=1.10
        q.cavity_valley_factor=1.6
        q.show_object_outline=False
        q.background_type="WORLD"
        self.scene.world.color=(.811,.828,.809)
        s.view_settings.look="None"
        s.view_settings.exposure=0.

    def tag(self,obj,key,role,group,state,sources,level="",walk=None,room=None):
        obj["part_id"]=self.part
        obj["component_id"]=key
        obj["role"]=role
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps(sources,ensure_ascii=False)
        obj["level_id"]=level
        obj["review_collection"]=group
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room

    def objects(self):
        with gzip.open(ROOT/"geometry.json.gz","rt",encoding="utf-8") as stream:
            data=json.load(stream)
        for row in data:
            group=row["group"]
            if group not in self.groups:
                self.groups[group]=collection(group,self.asset)
            m=bpy.data.meshes.new(row["id"])
            m.from_pydata(row["vertices"],[],row["faces"])
            m.update(calc_edges=True)
            slots=list(dict.fromkeys(row["materials"]))
            for key in slots:
                m.materials.append(self.mats[key])
            ids={key:i for i,key in enumerate(slots)}
            m.polygons.foreach_set("material_index",[ids[mat] for mat in row["materials"]])
            m.polygons.foreach_set("use_smooth",row["smooth"])
            obj=bpy.data.objects.new(row["name"],m)
            self.groups[group].objects.link(obj)
            self.tag(obj,row["id"],row["role"],group,row["state"],row["sources"],row["level"],row["walk"],row["room"])

    def text(self):
        font_path=Path("C:/Windows/Fonts/simkai.ttf")
        font=bpy.data.fonts.load(str(font_path)) if font_path.exists() else None
        if font is None:
            raise RuntimeError("Install an available CJK font such as KaiTi for the actual mesh relief inscriptions")
        entries=(
            ("east-inscription","陆祐堂",(19.671,0.,19.91),.263,self.y,self.x,"Exterior",("LY-03","LY-12","LY-14"),"stone_light"),
            ("north-inscription","陆祐堂",(0.,8.335,28.29),.469,-self.x,self.y,"Exterior",("LY-03","LY-04"),"stone_light"),
            ("scientists-inscription","科学家墙",(-3.3,.952,22.39),.241,self.x,-self.y,"L2",("LY-12",),"metal"),
            ("fifth-experiment-inscription","实验二区",(9.41,1.162,31.69),.265,-self.x,self.y,"L5",("LY-12",),"metal"),
        )
        for key,label,point,size,along,normal,group,refs,mat in entries:
            f=bpy.data.curves.new(key,"FONT")
            f.font=font
            f.body=label
            f.size=size
            f.align_x="CENTER"
            f.align_y="CENTER"
            f.extrude=.0026
            obj=bpy.data.objects.new(label,f)
            self.groups[group].objects.link(obj)
            obj.location=self.world(point)
            obj.rotation_euler=Matrix((along,self.z,normal)).transposed().to_euler()
            f.materials.append(self.mats[mat])
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active=obj
            bpy.ops.object.convert(target="MESH")
            self.tag(bpy.context.view_layer.objects.active,key,"trim",group,"photo_estimated",refs,group if group.startswith("L") else "")
        for f in list(bpy.data.curves):
            if f.users==0 and isinstance(f,bpy.types.TextCurve):
                bpy.data.curves.remove(f)
        bpy.data.fonts.remove(font,do_unlink=True)

    def light(self,title,where,goal,power,size):
        d=bpy.data.lights.new(title,"AREA")
        d.shape="DISK"
        d.energy=power
        d.size=size
        o=bpy.data.objects.new(title,d)
        self.review.objects.link(o)
        o.location=self.world(where)
        o.rotation_euler=(self.world(goal)-o.location).to_track_quat("-Z","Y").to_euler()
        return o

    def aim(self,o,where,goal):
        o.location=self.world(where)
        o.rotation_euler=(self.world(goal)-o.location).to_track_quat("-Z","Y").to_euler()

    def camera(self,title,where,goal,scale=None,lens=32):
        d=bpy.data.cameras.new(title)
        o=bpy.data.objects.new(title,d)
        self.review.objects.link(o)
        self.aim(o,where,goal)
        d.clip_start=.040
        d.clip_end=250.
        if scale:
            d.type="ORTHO"
            d.ortho_scale=scale
        else:
            d.lens=lens
        return o

    def visuals(self):
        h=self.level["L2"]
        t=self.level["L5"]
        choices=(
            ("north",(0,75,26.45),(0,0,26.45),52.8,35),
            ("south",(0,-76,26.45),(0,0,26.45),52.8,35),
            ("east",(78,0,26.37),(0,0,26.37),42.8,35),
            ("west",(-72,0,26.37),(0,0,26.37),42.8,35),
            ("exterior",(52,47,45.4),(0,.1,26.3),59.5,35),
            ("wall_site",(63,20.4,30.1),(19.2,.0,18.81),18.76,35),
            ("east_photo_match",(56,1.,28.86),(20.,.03,26.45),None,30.6),
            ("north_plaque",(2.54,19.,26.95),(0,8.12,28.62),None,39.5),
            ("west_contact",(-48,-28,28),(-17.2,-5.49,17.51),20.,35),
            ("roof_detail",(35.3,27.82,41.3),(15.16,1.39,33.48),21.3,33),
            ("section",(26,-73.7,46.3),(0,3.5,25.95),53.5,34),
            ("section_stair",(60,-20,41.2),(13.5,1.12,25.70),38.1,34),
            ("interior",(8.22,4.08,h+1.56),(-8.41,4.10,h+1.47),None,21.25),
            ("interior_2",(-11.02,3.46,h+1.52),(6.22,4.59,h+1.47),None,21.75),
            ("equipment_detail",(6.94,3.75,h+1.554),(3.80,5.03,h+1.08),None,31),
            ("scientist_gallery",(-11.55,-.69,h+1.55),(5.27,.81,h+1.45),None,23),
            ("library",(4.751,3.77,t+1.45),(-4.30,3.65,t+1.31),None,21.6),
            ("lab_fifth",(7.85,2.11,t+1.52),(11.0,5.07,t+1.45),None,23.2),
        )
        self.cameras={name:self.camera(name,at,target,scale,lens) for name,at,target,scale,lens in choices}
        for level,z in self.level.items():
            name="floor_"+level
            top=self.camera(name,(0.,0.,z+59),(0,0,z),44.2,34)
            top.rotation_euler=Matrix((self.x,self.y,self.z)).transposed().to_euler()
            self.cameras[name]=top

        for x in (-12.,-8.3,-4.34,0.,4.18,7.33):
            for v in (2.66,5.78):
                self.light("演示厅柔光",(x,v,h+2.176),(x-.12,v,h+.50),142,1.5)
        for x in (-11,-6.5,-1.94,2.55,7.35,16.53):
            self.light("走廊柔光",(x,0,h+2.34),(x,0,h+.41),119,1.21)
        for x in (-5.73,-3.20,-.24,2.56,4.83):
            self.light("阅览室柔光",(x,3.67,t+2.18),(x,3.67,t+.41),151,1.23)
        for x in (6.53,8.9,11.57,12.65):
            self.light("实验二区柔光",(x,4.1,t+2.30),(x,4.1,t+.59),165,1.25)
        for x in (12.66,15.33,17.8):
            a=self.level["L1"]
            self.light("门厅辅助灯",(x,0,a+2.88),(x,0,a+.52),51,1.18)
        sunlight=bpy.data.lights.new(SUN,"SUN")
        sunlight.energy=1.37
        sunlight.angle=math.radians(17)
        o=bpy.data.objects.new(SUN,sunlight)
        self.review.objects.link(o)
        o.hide_render=True
        self.scene.camera=self.cameras["exterior"]

    def walk_camera(self):
        q=self.design["paths"][0]["points"]
        pts=[Vector(v) for v in q]
        eye=self.camera("Visit | East Road through the Hall",(27,0,18),(0,0,18),None,23.5)
        frame=1
        for i,p in enumerate(pts):
            t=max(0,i-1) if i==len(pts)-1 else i
            direct=pts[t+1]-pts[t]
            direct.z=.037
            eye.location=p+Vector((0,0,1.60))
            eye.rotation_euler=direct.to_track_quat("-Z","Y").to_euler()
            eye.keyframe_insert(data_path="location",frame=frame)
            eye.keyframe_insert(data_path="rotation_euler",frame=frame)
            if i<len(pts)-1:
                frame+=max(6,round((pts[i+1]-p).length*26/1.10))
        self.scene.frame_end=frame
        self.scene.frame_set(1)
        self.scene.camera=self.cameras["exterior"]

    def save(self):
        bpy.context.preferences.filepaths.save_version=0
        self.scene.render.resolution_x=1470
        self.scene.render.resolution_y=1010
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    area.spaces.active.region_3d.view_perspective="CAMERA"
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)

    def clipped(self,obj,parts):
        corners=[obj.matrix_world@Vector(v) for v in obj.bound_box]
        for origin,normal,negative in parts:
            d=[(v-origin).dot(normal) for v in corners]
            if (negative and min(d)>.00015) or (not negative and max(d)<-.00015):
                return None
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        for origin,normal,negative in parts:
            gg=list(bm.verts)+list(bm.edges)+list(bm.faces)
            bmesh.ops.bisect_plane(bm,geom=gg,dist=.00015,plane_co=origin,plane_no=normal,
                                  clear_outer=negative,clear_inner=not negative)
        if not bm.faces:
            bm.free()
            return None
        m=bpy.data.meshes.new("Clipped "+obj.name)
        for mat in obj.data.materials:
            m.materials.append(mat)
        bm.to_mesh(m)
        bm.free()
        c=bpy.data.objects.new("Clipped "+obj.name,m)
        self.visual.objects.link(c)
        return c

    def cut(self,name):
        objs=list(self.asset.all_objects)
        edited=[]
        floor=name.startswith("floor_")
        for o in objs:
            o.hide_render=True
            label=o.get("review_collection")
            role=o.get("role")
            if label=="Site":
                continue
            if floor:
                if label=="Roof" or role=="ceiling":
                    continue
                level=name.split("_",1)[1]
                z=self.level[level]
                top=2.23 if role in {"furniture","equipment","fixture"} else 1.17
                planes=[(Vector((0,0,z-.233)),self.z,False),(Vector((0,0,z+top)),self.z,True)]
            elif name=="section":
                planes=[(self.world((0,1.27,0)),self.y,False)]
            else:
                planes=[(self.world((14.89,0,0)),self.x,True)]
            c=self.clipped(o,planes)
            if c is not None:
                edited.append(c)
        return objs,edited

    def render(self,names,quick=False):
        result=ROOT/"visual"
        result.mkdir(exist_ok=True)
        areas=[o for o in self.scene.objects if o.type=="LIGHT" and o.data.type=="AREA"]
        ordinary={o.name:o.data.energy for o in areas}
        ambient=self.scene.world.node_tree.nodes.get("Background").inputs["Strength"]
        interior_lights={
            "interior":("演示厅柔光","走廊柔光"),"interior_2":("演示厅柔光","走廊柔光"),
            "equipment_detail":("演示厅柔光",),"scientist_gallery":("走廊柔光",),
            "library":("阅览室柔光",),"lab_fifth":("实验二区柔光",),
        }
        for name in names or VIEWS:
            self.scene.camera=self.cameras[name]
            physical=(name in INSIDE or name in OUTSIDE) and not quick
            indoors=name in INSIDE
            if physical:
                self.scene.render.engine="CYCLES"
                self.scene.cycles.device="CPU"
                self.scene.cycles.samples=10 if indoors else 12
                self.scene.cycles.use_denoising=True
                self.scene.cycles.adaptive_threshold=.065
                self.scene.cycles.max_bounces=5 if indoors else 7
                self.scene.cycles.diffuse_bounces=2 if indoors else 3
                self.scene.cycles.glossy_bounces=2
                self.scene.cycles.transmission_bounces=2
                self.scene.cycles.transparent_max_bounces=5
                self.scene.cycles.light_sampling_threshold=.033
                self.scene.view_settings.look="AgX - Medium High Contrast"
                self.scene.view_settings.exposure=-.93 if indoors else -.40
                ambient.default_value=.34 if indoors else .57
                for obj in areas:
                    obj.hide_render=indoors and not obj.name.startswith(interior_lights.get(name,()))
                    obj.data.energy=ordinary[obj.name]*(.56 if indoors else 1.)
            else:
                self.shade()
            sun=self.scene.objects[SUN]
            sun.hide_render=not (physical and name in OUTSIDE)
            if not sun.hide_render:
                ray=(-.87*self.x-.62*self.y-self.z) if name!="west_contact" else (.72*self.x+.61*self.y-self.z)
                sun.rotation_euler=ray.to_track_quat("-Z","Y").to_euler()
            cut=name.startswith(("floor_","section"))
            raw,temporary=self.cut(name) if cut else ([],[])
            if name.startswith("floor_"):
                size=(1370,830) if not quick else (1040,655)
            else:
                size=(1450,970) if not quick else (1120,752)
            self.scene.render.resolution_x,self.scene.render.resolution_y=size
            self.scene.render.filepath=str(result/(name+".png"))
            bpy.ops.render.render(write_still=True)
            sun.hide_render=True
            for o in temporary:
                mesh=o.data
                bpy.data.objects.remove(o,do_unlink=True)
                bpy.data.meshes.remove(mesh)
            for o in raw:
                o.hide_render=False
        for obj in areas:
            obj.hide_render=False
            obj.data.energy=ordinary[obj.name]
        ambient.default_value=.57


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-render",action="store_true")
    parser.add_argument("--render-only",action="store_true")
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    b=Builder()
    if args.render_only:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
        b.scene=bpy.context.scene
        b.asset=bpy.data.collections["Campus_Model"]
        b.visual=bpy.data.collections["Temporary Geometry Diagnostics"]
        b.cameras={o.name:o for o in bpy.data.objects if o.type=="CAMERA"}
    else:
        b.setup()
        b.objects()
        b.text()
        b.visuals()
        b.walk_camera()
        b.save()
    if not args.no_render:
        b.render(args.views,args.quick)
