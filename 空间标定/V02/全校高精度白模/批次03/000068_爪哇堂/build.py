"""Build, save and render the editable Java Hall white model in Blender."""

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
VIEWS=("east","north","west","south","exterior","wall_site","east_detail","west_detail","north_plaque","inscription",
       "west_threshold","east_threshold","roof_detail","section","section_stair","floor_L1","floor_L2","floor_L3","floor_L4",
       "interior","l1_foyer","l3_meeting","l4_office")
INSIDE={"interior","l1_foyer","l3_meeting","l4_office"}
OUTSIDE={"exterior","wall_site","roof_detail","inscription","east_threshold","west_threshold"}
COLORS={
    "brick":(.80,.778,.745),"mortar":(.729,.716,.691),"wall":(.913,.903,.872),"plaster":(.913,.906,.872),
    "reveal":(.827,.817,.788),"stone":(.782,.786,.769),"stone_light":(.914,.902,.864),"stone_soft":(.847,.844,.808),
    "wood":(.604,.587,.552),"wood_light":(.737,.707,.663),"painted":(.691,.680,.647),"joinery":(.471,.502,.479),
    "bronze":(.473,.442,.384),"pale_bronze":(.758,.729,.635),"metal":(.527,.549,.537),"roof_shell":(.686,.746,.703),
    "roof_trim":(.518,.613,.587),"tile":(.726,.781,.741),"glazing":(.650,.711,.695),"glass_matte":(.455,.521,.5),
    "equipment":(.453,.486,.465),"fixture_light":(.969,.956,.915),"screen":(.684,.825,.727),"paper":(.967,.950,.903),
    "book_1":(.818,.800,.761),"book_2":(.695,.743,.717),"grade":(.744,.777,.722),"road":(.698,.721,.685),
    "roof_tile":(.735,.778,.738),"roof_edge":(.602,.665,.615),"tile_deep":(.491,.526,.505),
    "brick_light":(.861,.837,.801),"marble":(.888,.899,.878),"incision":(.325,.338,.326),
    "plaque_id":(.553,.631,.618), "grade_edge":(.704,.719,.674),"pave_a":(.864,.851,.811),"pave_b":(.846,.833,.785),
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
        self.scene["building_number"]="555"
        self.scene["name_source"]="JH-02; Java Hall and historical dormitory name retained"
        self.asset=collection("Campus_Model", self.scene.collection)
        self.asset["part_id"]=self.part
        self.asset["geometry_revision"]=self.design["geometry_revision"]
        self.asset["entity_id"]=self.design["entity_id"]
        self.asset["separate_preview_outline_id"]="565-WHITE-DISPLAY-01"
        self.review=collection("Review Cameras and Lights",self.scene.collection)
        self.visual=collection("Temporary Geometry Diagnostics",self.scene.collection)
        self.groups={}
        self.objects_by_id={}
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
            self.objects_by_id[row["id"]]=obj
            self.tag(obj,row["id"],row["role"],group,row["state"],row["sources"],row["level"],row["walk"],row["room"])

    def font_shape(self,body,font,coords,width,height,near,far,material):
        f=bpy.data.curves.new("刻字刀模","FONT")
        f.font=font
        f.body=body
        f.size=1.0
        f.align_x="CENTER"
        f.align_y="CENTER"
        f.extrude=.012
        f.resolution_u=12
        ob=bpy.data.objects.new("刻字刀模",f)
        self.review.objects.link(ob)
        f.materials.append(self.mats[material])
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active=ob
        bpy.ops.object.convert(target="MESH")
        ob=bpy.context.view_layer.objects.active
        position=ob.data.vertices
        bounds=[tuple(fn(v.co[j] for v in position) for j in range(3)) for fn in (min,max)]
        lo,hi=bounds
        for v in position:
            local=v.co
            local.x=(local.x-(lo[0]+hi[0])/2)*width/(hi[0]-lo[0])
            local.y=(local.y-(lo[1]+hi[1])/2)*height/(hi[1]-lo[1])
            local.z=near+(local.z-lo[2])/(hi[2]-lo[2])*(far-near)
        ob.location=self.world(coords)
        ob.rotation_euler=Matrix((-self.x,self.z,self.y)).transposed().to_euler()
        return ob

    def text(self):
        font_path=Path("C:/Windows/Fonts/simkai.ttf")
        if not font_path.exists():
            raise RuntimeError("KaiTi font is required to reproduce the negative carving")
        font=bpy.data.fonts.load(str(font_path))
        p=self.design["design_representation"]["plaque_engraving_setup"]
        board=self.objects_by_id["java-plaque-stone"]
        b=len(board.data.polygons)
        for word,x,h,w,width in (("爪",-.023,22.604,.352,.344),("哇",-.011,22.166,.319,.375),("堂",-.024,21.729,.363,.363),
                                 ("容",.181,21.634,.118,.115),("庚",.181,21.478,.119,.116)):
            stamp=self.font_shape(word,font,(x,p["face_v_m"],h),width,w,-p["letter_depth_display_m"],.017,"incision")
            bpy.context.view_layer.update()
            bpy.context.view_layer.objects.active=board
            board.select_set(True)
            q=board.modifiers.new("Actual incised outline "+word,"BOOLEAN")
            q.operation="DIFFERENCE"
            q.object=stamp
            q.solver="EXACT"
            q.material_mode="TRANSFER"
            bpy.ops.object.modifier_apply(modifier=q.name)
            mm=stamp.data
            bpy.data.objects.remove(stamp,do_unlink=True)
            bpy.data.meshes.remove(mm)
        if len(board.data.polygons)<=b+15:
            raise ValueError("Plaque was not carved into the actual stone mesh")
        number=self.font_shape("555",font,(9.707,7.702,18.46),.258,.105,-.001,.003,"paper")
        self.review.objects.unlink(number)
        self.groups["Exterior"].objects.link(number)
        number.name="北侧555楼号铭牌文字"
        self.tag(number,"north-555-digit-relief","trim","Exterior","documented",["JH-05","JH-14"])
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
        p=self.level["L3"]
        q=self.level["L4"]
        a=self.level["L1"]
        places=(
            ("north",(0,79,22.72),(0,0,22.72),54.6,35),
            ("south",(0,-78,22.66),(0,0,22.66),54.6,35),
            ("east",(74,0,22.4),(0,0,22.4),29.8,35),
            ("west",(-74,0,22.4),(0,0,22.4),29.8,35),
            ("exterior",(49,47,37.26),(0,.48,22.91),56.4,36),
            ("wall_site",(9.7,45.9,41.88),(0,7.90,20.10),33.5,35),
            ("east_detail",(55,-21,29.6),(19.0,-.81,22.38),23.9,34),
            ("west_detail",(-57,-24,31.7),(-19.0,-.21,22.31),23.9,34),
            ("north_plaque",(-3.65,20.80,23.15),(0,7.71,22.23),None,46.0),
            ("inscription",(-.201,10.46,22.38),(0,7.718,22.06),None,31.5),
            ("west_threshold",(-18.9,23.2,23.54),(-10.49,7.98,17.66),8.8,34),
            ("east_threshold",(16.8,26.4,25.16),(10.49,8.30,17.35),8.9,34),
            ("roof_detail",(22.3,19.4,37.22),(3.65,1.59,27.74),26.1,35),
            ("section",(-22,69,42),(0,-3.3,22.77),51.5,34),
            ("section_stair",(53,-16,34.7),(-10.32,-1.8,22.44),36.8,33),
            ("interior",(-12.56,1.83,h+1.56),(-9.04,5.11,h+1.24),None,22),
            ("l1_foyer",(-10.45,6.88,a+1.56),(-10.08,2.50,a+1.43),None,23.8),
            ("l3_meeting",(-12.10,2.20,p+1.60),(-9.90,5.23,p+1.30),None,21.5),
            ("l4_office",(6.55,1.79,q+1.58),(4.34,5.24,q+1.33),None,21.1),
        )
        self.cameras={n:self.camera(n,at,target,s,lens) for n,at,target,s,lens in places}
        for level,z in self.level.items():
            n="floor_"+level
            camera=self.camera(n,(0,0,z+51),(0,0,z),46.3)
            camera.rotation_euler=Matrix((self.x,self.y,self.z)).transposed().to_euler()
            self.cameras[n]=camera
        for x,v,name,Z0 in (
             (-11.5,3.61,"L2科研办公",h),(-9.2,5.72,"L2科研办公",h),
             (-11.33,4.22,"L1西门厅",a),(-9.71,6.32,"L1西门厅",a),
             (-11.51,4.46,"L3研讨",p),(-9.56,6.02,"L3研讨",p),
             (4.69,3.13,"L4办公",q),(5.82,5.17,"L4办公",q)):
            self.light(name,(x,v,Z0+2.238),(x+.03,v-.11,Z0+.37),112,1.45)
        sun=bpy.data.lights.new(SUN,"SUN")
        sun.energy=1.42
        sun.angle=math.radians(16)
        day=bpy.data.objects.new(SUN,sun)
        self.review.objects.link(day)
        day.hide_render=True
        self.scene.camera=self.cameras["exterior"]

    def walk_camera(self):
        q=self.design["paths"][0]["points"]
        pts=[Vector(v) for v in q]
        eye=self.camera("Visit | North West Road through the Hall",(27,0,18),(0,0,18),None,23.5)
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
                planes=[(self.world((0,-1.30,0)),self.y,True)]
            else:
                planes=[(self.world((14.13,0,0)),self.x,True)]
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
            "interior":("L2科研办公",),"l1_foyer":("L1西门厅",),
            "l3_meeting":("L3研讨",),"l4_office":("L4办公",),
        }
        for name in names or VIEWS:
            self.scene.camera=self.cameras[name]
            physical=(name in INSIDE or name in OUTSIDE) and not quick
            indoors=name in INSIDE
            if physical:
                self.scene.render.engine="CYCLES"
                self.scene.cycles.device="CPU"
                self.scene.cycles.samples=9 if indoors else 10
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
                    obj.data.energy=ordinary[obj.name]*(.64 if indoors else .20)
            else:
                self.shade()
            sun=self.scene.objects[SUN]
            sun.hide_render=not (physical and name in OUTSIDE)
            if not sun.hide_render:
                ray=(-.72*self.x-.82*self.y-self.z) if name not in ("west_detail","west_threshold") else (.77*self.x+.43*self.y-self.z)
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
