"""Assemble and render the independent 571 Blender white model."""
import argparse
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from ornament_assets import FILES, support_fit

VIEWS=("north","east","south","west","exterior","wall_site","site_east","site_west",
       "north_plaque","roof_detail","roof_gable","ridge_side","ridge_reverse","section","section_stair","floor_L1","floor_L2",
       "floor_L3","floor_L4","interior","lab_101","lab_104","lab_109","lab_209","lab_305",
       "auditorium_front","auditorium_seats","meeting_405","meeting_405_relief")
INSIDE={"interior","lab_101","lab_104","lab_109","lab_209","lab_305",
        "auditorium_front","auditorium_seats","meeting_405","meeting_405_relief"}
COLORS={
    "wall":(.81,.81,.78),"plaster":(.94,.924,.87),"brick":(.790,.757,.71),
    "brick_light":(.842,.803,.752),"mortar":(.692,.682,.634),"stone":(.752,.752,.707),
    "stone_light":(.906,.895,.84),"stone_soft":(.786,.778,.733),"reveal":(.752,.750,.71),
    "floor":(.666,.667,.621),"attic-floor":(.612,.63,.59),"wood":(.568,.532,.474),
    "wood_light":(.746,.718,.659),"painted":(.696,.636,.555),"metal":(.554,.582,.560),
    "joinery":(.347,.390,.370),"bronze":(.531,.491,.418),"pale_bronze":(.794,.761,.684),
    "roof_shell":(.681,.709,.668),"roof_trim":(.491,.548,.509),"roof_tile":(.672,.709,.658),
    "roof_tile_light":(.721,.754,.705),"roof_edge":(.532,.575,.535),"tile_deep":(.42,.479,.452),
    "glazing":(.511,.585,.556),"glass_matte":(.368,.454,.419),"equipment":(.498,.532,.511),
    "trim":(.713,.735,.697),"fixture_light":(.982,.975,.933),"screen":(.71,.81,.746),
    "paper":(.944,.940,.892),"book_1":(.866,.821,.767),"book_2":(.704,.754,.705),
    "fabric":(.543,.58,.558),"plaque_id":(.408,.505,.471),"grade":(.746,.776,.723),
    "road":(.710,.730,.677),"paving_joint":(.734,.736,.68),
}


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))


def child(name,parent):
    collection=bpy.data.collections.new(name)
    parent.children.link(collection)
    return collection


def materials():
    rows={}
    for k,rgb in COLORS.items():
        m=bpy.data.materials.new(k)
        m.diffuse_color=(*rgb,1.)
        m.use_nodes=True
        p=m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=(*rgb,1.)
        p.inputs["Roughness"].default_value=.77
        if k=="glazing":
            p.inputs["Transmission Weight"].default_value=.49
            p.inputs["Roughness"].default_value=.22
            p.inputs["Alpha"].default_value=.69
        if k in {"metal","bronze"}:
            p.inputs["Metallic"].default_value=.28
            p.inputs["Roughness"].default_value=.43
        if k=="fixture_light":
            p.inputs["Emission Color"].default_value=(*rgb,1)
            p.inputs["Emission Strength"].default_value=.47
        rows[k]=m
    return rows


class Building:
    def __init__(self):
        self.model=read("model.json")
        basis=self.model["design_representation"]["basis"]
        self.O=Vector((*basis["origin"],0))
        self.U=Vector((*basis["x_hat"],0))
        self.V=Vector((*basis["y_hat"],0))
        self.Z=Vector((0,0,1))
        self.levels={x["id"]: x["floor_z_m"] for x in self.model["levels"]}

    def world(self,point):
        return self.O+point[0]*self.U+point[1]*self.V+point[2]*self.Z

    def stage(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name=self.model["scene"]
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.
        self.scene["part_id"]=self.model["part_id"]
        self.scene["campus_number"]="571"
        self.scene["horizontal_reference"]="EPSG:32649, V01 offset; XYZ in metres"
        self.scene["vertical_reference"]="EGM2008 display only; H0=0"
        self.scene["real_floor_and_ridge_measured"]=False
        self.scene["storey_rule"]="L1–L3 exterior; L4 roof inset"
        self.asset=child("Campus_Model",self.scene.collection)
        for key in ("part_id","entity_id","geometry_revision"):
            self.asset[key]=self.model[key]
        self.asset["preview_outline_id"]="571-WHITE-MODEL-PREVIEW-01"
        self.review=child("Review Cameras and Lighting",self.scene.collection)
        self.cutaways=child("Review temporary visual cuts",self.scene.collection)
        self.groups={}
        self.mesh={}
        self.mats=materials()
        self.world_data=bpy.data.worlds.new("Neutral white model background")
        self.scene.world=self.world_data
        self.world_data.color=(.83,.845,.827)
        self.world_data.use_nodes=True
        bg=self.world_data.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value=(.786,.814,.798,1.)
        bg.inputs["Strength"].default_value=.53
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.threads_mode="FIXED"
        self.scene.render.threads=5
        self.scene.render.resolution_percentage=100
        self.scene.view_settings.look="None"
        self.workbench()

    def workbench(self):
        self.scene.render.engine="BLENDER_WORKBENCH"
        self.scene.view_settings.view_transform="Standard"
        q=self.scene.display.shading
        q.light="STUDIO"
        if any(light.name=="paint.sl" for light in bpy.context.preferences.studio_lights if light.type=="STUDIO"):
            q.studio_light="paint.sl"
        q.color_type="MATERIAL"
        q.show_shadows=False
        q.show_cavity=True
        q.cavity_type="BOTH"
        q.cavity_ridge_factor=1.28
        q.cavity_valley_factor=1.58
        q.curvature_ridge_factor=1.05
        q.curvature_valley_factor=1.05
        q.background_type="WORLD"
        q.show_object_outline=False
        self.scene.display.render_aa="16"

    def tags(self,obj,key,role,state,sources,group,level="",walk=None,room=None):
        for k,v in (
            ("part_id",self.model["part_id"]),("component_id",key),("role",role),
            ("evidence_state",state),("source_ids_json",json.dumps(sources,ensure_ascii=False)),
            ("review_group",group),("level_id",level)):
            obj[k]=v
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room

    def import_geometry(self):
        with gzip.open(ROOT/"geometry.json.gz","rt",encoding="utf-8") as stream:
            rows=json.load(stream)
        for row in rows:
            key=row["id"]
            group=row["group"]
            if group not in self.groups:
                self.groups[group]=child(group,self.asset)
            m=bpy.data.meshes.new(key)
            m.from_pydata(row["vertices"],[],row["faces"])
            m.update(calc_edges=True)
            slot=list(dict.fromkeys(row["materials"]))
            for name in slot:
                m.materials.append(self.mats[name])
            change={a:i for i,a in enumerate(slot)}
            m.polygons.foreach_set("material_index",[change[k] for k in row["materials"]])
            m.polygons.foreach_set("use_smooth",row["smooth"])
            obj=bpy.data.objects.new(row["name"],m)
            self.groups[group].objects.link(obj)
            self.tags(obj,key,row["role"],row["state"],row["sources"],group,row["level"],row["walk"],row["room"])
            self.mesh[key]=obj
        for row in self.model["design_representation"]["ornament_interfaces"]:
            self.mesh[row["slot_id"]]["ornament_interface_json"]=json.dumps(row,ensure_ascii=False)

    def letters(self):
        font_path=Path("C:/Windows/Fonts/simkai.ttf")
        if not font_path.exists():
            raise RuntimeError("KaiTi system font is required for direct architectural sign relief")
        font=bpy.data.fonts.load(str(font_path))

        def text(key,body,where,width,height,sign,tangent,group,sources,level="",room=None):
            f=bpy.data.curves.new("Physical inscription "+body,"FONT")
            f.font=font
            f.body=body
            f.size=1.
            f.align_x="CENTER"
            f.align_y="CENTER"
            f.extrude=.006
            f.resolution_u=7
            obj=bpy.data.objects.new(body,f)
            self.groups[group].objects.link(obj)
            bpy.context.view_layer.objects.active=obj
            obj.select_set(True)
            bpy.ops.object.convert(target="MESH")
            obj=bpy.context.view_layer.objects.active
            obj.select_set(False)
            points=obj.data.vertices
            a=[min(v.co[i] for v in points) for i in range(3)]
            b=[max(v.co[i] for v in points) for i in range(3)]
            for vertex in points:
                p=vertex.co
                p.x=(p.x-(a[0]+b[0])*.5)*width/(b[0]-a[0])
                p.y=(p.y-(a[1]+b[1])*.5)*height/(b[1]-a[1])
                p.z*=.47
            obj.location=self.world(where)
            obj.rotation_euler=Matrix((tangent,self.Z,tangent.cross(self.Z))).transposed().to_euler()
            obj.data.materials.append(self.mats[sign])
            for p in obj.data.polygons:
                p.material_index=0
            self.tags(obj,key,"sign","documented",sources,group,level,room=room)
        z=self.levels["L1"]
        text("571-sign-relief","571",(1.43,8.340,z+1.736),.217,.097,"paper",-self.U,"Exterior",["ZS-11"],"L1")
        text("571-platform-plaque-top","物理学院",(-2.39,8.341,z+1.716),.48,.074,"joinery",-self.U,"Exterior",["ZS-11"],"L1")
        text("571-platform-plaque","公共科研平台",(-2.39,8.342,z+1.603),.48,.056,"joinery",-self.U,"Exterior",["ZS-11"],"L1")
        text("571-physics-school-plaque","物理学院",(2.37,8.341,z+1.694),.48,.073,"joinery",-self.U,"Exterior",["ZS-11"],"L1")
        for row in self.model["design_representation"]["room_layout"]:
            level,number=row["room_id"].split("-",1)
            if not number.isdigit():
                continue
            z=self.levels[level]
            a,b,c,d=row["bounds_m"]
            sign=row["door"]
            center=sign["center_m"]
            t=sign["clear_m"]*.5+.20
            if sign["side"]=="S":
                point=(center+t,b-.112,z+1.608)
                u=self.U
            elif sign["side"]=="N":
                point=(center-t,d+.112,z+1.608)
                u=-self.U
            elif sign["side"]=="W":
                point=(a-.112,center-t,z+1.608)
                u=-self.V
            else:
                point=(c+.112,center+t,z+1.608)
                u=self.V
            text("room-sign-"+number,number,point,.152,.060,"paper",u,level,row["sources"],level,row["room_id"])
        for td in list(bpy.data.curves):
            if td.users==0 and isinstance(td,bpy.types.TextCurve):
                bpy.data.curves.remove(td)
        bpy.data.fonts.remove(font,do_unlink=True)

    def aim(self,obj,p,target):
        obj.location=self.world(p)
        obj.rotation_euler=(self.world(target)-obj.location).to_track_quat("-Z","Y").to_euler()

    def camera(self,name,where,at,scale=None,lens=37):
        data=bpy.data.cameras.new(name)
        cam=bpy.data.objects.new(name,data)
        self.review.objects.link(cam)
        self.aim(cam,where,at)
        data.clip_start=.032
        data.clip_end=252.
        if scale is not None:
            data.type="ORTHO"
            data.ortho_scale=scale
        else:
            data.lens=lens
        return cam

    def area(self,title,p,at,energy,size):
        L=bpy.data.lights.new(title,"AREA")
        L.shape="DISK"
        L.energy=energy
        L.size=size
        ob=bpy.data.objects.new(title,L)
        self.review.objects.link(ob)
        self.aim(ob,p,at)
        ob.hide_render=True
        return ob

    def scenes(self):
        z1,z2,z3,z4=self.levels.values()
        setup={
            "north":((0,87,25.18),(0,0,25.18),54.9,32,(1680,1090)),
            "south":((0,-84,25.18),(0,0,25.18),54.9,32,(1680,1090)),
            "east":((85,0,25.12),(0,0,25.12),28.8,33,(1170,1250)),
            "west":((-85,0,25.12),(0,0,25.12),28.8,33,(1170,1250)),
            "exterior":((65,64,45.3),(0,0,23.4),59.8,38,(1740,1210)),
            "wall_site":((-6.90,25.59,19.0),(0,8.60,16.82),None,45,(1500,1080)),
            "site_east":((33.8,-20.48,20.4),(19.40,-6.43,16.4),17.9,39,(1420,1080)),
            "site_west":((-31.88,-18.30,19.7),(-19.63,-5.7,16.2),13.8,40,(1420,1080)),
            "north_plaque":((.82,13.23,25.64),(0,8.53,26.45),None,33,(1500,1000)),
            "roof_detail":((32.55,15.89,31.92),(22.19,8.57,28.79),None,54,(1490,1090)),
            "roof_gable":((47.0,6.6,36.65),(17.60,.0,31.20),20.2,39,(1380,1090)),
            "ridge_side":((22.6,17.65,30.03),(21.97,8.51,28.78),4.84,35,(1520,1030)),
            "ridge_reverse":((30.50,2.80,31.91),(21.97,8.51,28.66),5.09,38,(1510,1030)),
            "section":((9.61,-65,44.4),(0.,.83,25.08),53.0,35,(1740,1150)),
            "section_stair":((28.2,-33.5,38.46),(-10.7,-.85,24.85),33.8,38,(1450,1170)),
            "interior":((11.01,.02,z3+2.26),(19.46,.19,z3+1.57),None,22,(1590,1090)),
            "auditorium_front":((13.48,5.91,z3+1.72),(19.73,.24,z3+1.44),None,26,(1520,1070)),
            "auditorium_seats":((18.13,1.66,z3+1.76),(12.8,-.85,z3+1.20),None,22.5,(1520,1070)),
            "lab_101":((-19.98,2.57,z1+1.62),(-17.27,5.79,z1+1.18),None,23,(1480,1050)),
            "lab_104":((-8.81,2.31,z1+1.58),(-7.05,5.57,z1+1.18),None,24,(1480,1050)),
            "lab_109":((8.90,-2.36,z1+1.64),(5.93,-5.29,z1+1.17),None,24,(1480,1050)),
            "lab_209":((-19.88,2.57,z2+1.54),(-16.73,5.66,z2+1.19),None,26,(1480,1050)),
            "lab_305":((-19.35,2.38,z3+1.61),(-16.56,5.29,z3+1.18),None,23,(1480,1050)),
            "meeting_405":((-5.57,2.12,z4+1.62),(-11.07,3.44,z4+1.39),None,25,(1510,1070)),
            "meeting_405_relief":((2.73,1.91,z4+1.48),(-2.80,3.56,z4+1.32),None,24,(1510,1070)),
        }
        self.cameras={}
        self.image_sizes={}
        for name,(where,goal,scale,lens,frames) in setup.items():
            self.cameras[name]=self.camera(name,where,goal,scale,lens)
            self.image_sizes[name]=frames
        for level,z in self.levels.items():
            name="floor_"+level
            scale=35.8 if level=="L4" else 47.4
            self.cameras[name]=self.camera(name,(0,0,z+60),(0,0,z),scale)
            self.cameras[name].rotation_euler=Matrix((self.U,self.V,self.Z)).transposed().to_euler()
            self.image_sizes[name]=(1700,880 if level=="L4" else 995)
        self.scene.camera=self.cameras["exterior"]
        self.lights={}
        for key,positions in {
            "307":[(13.7,-2.9,z3+3.11),(15.8,3.51,z3+3.10),(18.8,.1,z3+3.09)],
            "101":[(-18.9,4.6,z1+3.55),(-16.6,5.6,z1+3.54)],
            "104":[(-8.2,4.6,z1+3.55),(-6.0,5.9,z1+3.55)],
            "109":[(5.3,-5.4,z1+3.50),(8.1,-4.45,z1+3.51)],
            "209":[(-18.3,5.8,z2+3.38),(-15.8,4.6,z2+3.32)],
            "305":[(-18.4,5.7,z3+3.17),(-15.3,4.3,z3+3.17)],
            "405":[(-10.6,3.28,z4+3.04),(-5.66,3.22,z4+3.05),(-.4,3.22,z4+3.05)],
        }.items():
            self.lights[key]=[self.area("Soft "+key+str(i),p,(p[0],p[1],p[2]-1.7),165,2.2)
                              for i,p in enumerate(positions)]
        self.lights["out"]=[self.area("Exterior key",(2,47,61),(0,0,17),6000,18.0)]
        sun=bpy.data.lights.new("Diagnostic sun","SUN")
        sun.energy=1.27
        sun.angle=math.radians(22)
        sun_ob=bpy.data.objects.new("Diagnostic sun",sun)
        self.review.objects.link(sun_ob)
        self.aim(sun_ob,(2,47,60),(0,0,13))
        sun_ob.hide_render=True
        self.lights["out"].append(sun_ob)

    def exterior_walk(self):
        walks=self.model["paths"][0]["points"]
        c=self.camera("From north road into 571",(.0,18,16),(0,0,16),None,26)
        frame=1
        vectors=[Vector(x) for x in walks]
        for i,p in enumerate(vectors):
            a,b=(vectors[i-1],p) if i==len(vectors)-1 else (p,vectors[i+1])
            direct=b-a
            direct.z=.013
            c.location=p+Vector((0,0,1.60))
            c.rotation_euler=direct.to_track_quat("-Z","Y").to_euler()
            c.keyframe_insert(data_path="location",frame=frame)
            c.keyframe_insert(data_path="rotation_euler",frame=frame)
            if i<len(vectors)-1:
                frame+=max(7,round((b-a).length*23))
        self.scene.frame_end=frame
        self.scene.frame_set(1)
        self.scene.camera=self.cameras["exterior"]

    def save(self):
        bpy.context.preferences.filepaths.save_version=0
        self.scene.render.resolution_x,self.scene.render.resolution_y=self.image_sizes["exterior"]
        for s in bpy.data.screens:
            for area in s.areas:
                if area.type=="VIEW_3D":
                    area.spaces.active.region_3d.view_perspective="CAMERA"
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)

    def clip(self,obj,planes):
        vertices=[obj.matrix_world@Vector(v) for v in obj.bound_box]
        for at,normal,keep_negative in planes:
            values=[(v-at).dot(normal) for v in vertices]
            if (min(values)>.00012 and keep_negative) or (max(values)<-.00012 and not keep_negative):
                return None
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        for at,normal,keep in planes:
            items=list(bm.verts)+list(bm.edges)+list(bm.faces)
            bmesh.ops.bisect_plane(bm,geom=items,dist=.00010,plane_co=at,plane_no=normal,
                                  clear_outer=keep,clear_inner=not keep)
        if not bm.faces:
            bm.free()
            return None
        m=bpy.data.meshes.new("Review "+obj.name)
        for p in obj.data.materials:
            m.materials.append(p)
        bm.to_mesh(m)
        bm.free()
        o=bpy.data.objects.new("Review "+obj.name,m)
        self.cutaways.objects.link(o)
        return o

    def cutset(self,name):
        source=list(self.asset.all_objects)
        cut=[]
        is_floor=name.startswith("floor_")
        for o in source:
            o.hide_render=True
            if o.get("review_group")=="Site":
                continue
            if is_floor:
                role=o.get("role")
                if o.get("review_group")=="Roof" or role in {"ceiling","structure"}:
                    continue
                level=name.split("_",1)[-1]
                z=self.levels[level]
                if role=="fixture" and o.get("component_id","").startswith(("luminaires","lighting")):
                    continue
                top=2.16 if role in {"furniture","equipment","fixture"} else 1.28
                planes=[(Vector((0,0,z-.238)),self.Z,False),(Vector((0,0,z+top)),self.Z,True)]
            elif name=="section":
                planes=[(self.world((0,-.23,0)),self.V,False)]
            else:
                planes=[(self.world((-7.85,0,0)),self.U,True)]
            if c:=self.clip(o,planes):
                cut.append(c)
        return source,cut

    def renders(self,names,quick=False,physical=False):
        output=ROOT/"visual"
        output.mkdir(exist_ok=True)
        for name in names:
            self.scene.camera=self.cameras[name]
            width,height=self.image_sizes[name]
            self.scene.render.resolution_x=width if not quick else width//2
            self.scene.render.resolution_y=height if not quick else height//2
            lights=[]
            if physical and name in INSIDE|{"exterior","wall_site","roof_detail","roof_gable"}:
                self.scene.render.engine="CYCLES"
                self.scene.view_settings.view_transform="AgX"
                self.scene.cycles.samples=22
                self.scene.cycles.use_denoising=True
                key=({"interior":"307","auditorium_front":"307","auditorium_seats":"307",
                      "meeting_405":"405","meeting_405_relief":"405"}.get(name,name.split("_")[-1])
                     if name in INSIDE else "out")
                lights=self.lights[key]
                for o in lights:
                    o.hide_render=False
                bg=self.scene.world.node_tree.nodes.get("Background")
                bg.inputs["Strength"].default_value=.31 if name in INSIDE else .57
            else:
                self.workbench()
            source,cut=[],[]
            if name.startswith("floor_") or name in {"section","section_stair"}:
                source,cut=self.cutset(name)
            self.scene.render.filepath=str(output/f"{name}.png")
            bpy.ops.render.render(write_still=True)
            for o in source:
                o.hide_render=False
            for o in cut:
                mesh=o.data
                bpy.data.objects.remove(o,do_unlink=True)
                bpy.data.meshes.remove(mesh)
            for o in lights:
                o.hide_render=True


def main():
    options=argparse.ArgumentParser()
    options.add_argument("--views",nargs="*")
    options.add_argument("--quick",action="store_true")
    options.add_argument("--physical",action="store_true")
    options.add_argument("--save-only",action="store_true")
    options.add_argument("--render-only",action="store_true")
    args=options.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    b=Building()
    if args.render_only:
        b.scene=bpy.context.scene
        b.asset=bpy.data.collections["Campus_Model"]
        b.review=bpy.data.collections["Review Cameras and Lighting"]
        b.cutaways=bpy.data.collections["Review temporary visual cuts"]
        b.cameras={name:bpy.data.objects[name] for name in VIEWS}
        b.image_sizes=json.loads(b.scene["review_image_sizes_json"])
        b.lights={}
        for ob in b.scene.objects:
            if ob.type=="LIGHT":
                key=ob.name.removeprefix("Soft ")[:-1] if ob.name.startswith("Soft ") else "out"
                b.lights.setdefault(key,[]).append(ob)
    else:
        b.stage()
        b.import_geometry()
        fitting=support_fit(b,b.model["design_representation"]["ornament_interfaces"])
        b.model["design_representation"]["ornament_fittings"]=fitting
        for name,check in FILES.values():
            b.model["input_sha256"]["Tripo原始/"+name]=check
        (ROOT/"model.json").write_text(json.dumps(b.model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        b.letters()
        b.scenes()
        b.exterior_walk()
        b.scene["review_image_sizes_json"]=json.dumps(b.image_sizes)
        b.save()
    if not args.save_only:
        b.renders(args.views or VIEWS,args.quick,args.physical)


if __name__=="__main__":
    main()

