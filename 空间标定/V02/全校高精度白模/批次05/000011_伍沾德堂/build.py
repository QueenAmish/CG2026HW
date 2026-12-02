"""Assemble and render the independent 586 Blender white model."""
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
from sculpture import install

VIEWS=("east","north","south","west","exterior","roof_plan","roof_detail","wall_site","north_site","west_site","south_site","columns_seat",
       "section","section_stair","floor_L1","floor_L2","floor_L3","floor_L4","floor_L5","floor_L6",
       "interior","meeting214","meeting214_reverse","meeting214_detail","room103","office302","office412",
       "lounge_L5","upper_L6","bust_close","bust_back")
INSIDE={"interior","meeting214","meeting214_reverse","meeting214_detail",
        "room103","office302","office412","lounge_L5","upper_L6","bust_close","bust_back"}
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
    "sculpture":(.652,.639,.609),"sky-glass":(.617,.716,.698),
    "grade_edge":(.590,.604,.572),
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
        self.scene["campus_number"]="586"
        self.scene["horizontal_reference"]="EPSG:32649, V01 offset; XYZ in metres"
        self.scene["vertical_reference"]="EGM2008 display only; H0=0"
        self.scene["real_floor_and_ridge_measured"]=False
        self.scene["storey_rule"]="L1 to L6 with demarcated glazed roof above"
        self.asset=child("Campus_Model",self.scene.collection)
        for key in ("part_id","entity_id","geometry_revision"):
            self.asset[key]=self.model[key]
        self.asset["preview_outline_id"]="586-WHITE-MODEL-PREVIEW-01"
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
            q.studio_light="studio.sl" if any(a.name=="studio.sl" for a in bpy.context.preferences.studio_lights) else "paint.sl"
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

    def letters(self):
        k=Path("C:/Windows/Fonts/simkai.ttf")
        times=Path("C:/Windows/Fonts/times.ttf")
        font=bpy.data.fonts.load(str(k))
        english=bpy.data.fonts.load(str(times))
        def sign(key,body,location,width,height,mat,tangent,group,refs,
                 active_font=font,relief=.007,level="",room=None):
            shape=bpy.data.curves.new("实体凸字 "+body,"FONT")
            shape.font=active_font
            shape.body=body
            shape.size=1.0
            shape.align_x="CENTER"
            shape.align_y="CENTER"
            shape.extrude=.005
            shape.resolution_u=8
            ob=bpy.data.objects.new(body,shape)
            self.groups[group].objects.link(ob)
            bpy.context.view_layer.objects.active=ob
            ob.select_set(True)
            bpy.ops.object.convert(target="MESH")
            ob=bpy.context.view_layer.objects.active
            ob.select_set(False)
            vertices=ob.data.vertices
            a=[min(p.co[j] for p in vertices) for j in range(3)]
            b=[max(p.co[j] for p in vertices) for j in range(3)]
            for p in vertices:
                c=p.co
                c.x=(c.x-(a[0]+b[0])/2)*width/(b[0]-a[0])
                c.y=(c.y-(a[1]+b[1])/2)*height/(b[1]-a[1])
                c.z*=(relief/.005)
            ob.location=self.world(location)
            ob.rotation_euler=Matrix((tangent,self.Z,tangent.cross(self.Z))).transposed().to_euler()
            ob.data.materials.append(self.mats[mat])
            self.tags(ob,key,"sign","documented",refs,group,level,room=room)

        z=self.levels["L1"]
        sign("front-chinese-letters","堂 德 沾 伍",(0,-17.288,z+3.511),4.99,.332,"joinery",self.U,"Exterior",
             ["WZ-04","WZ-05"],relief=.012)
        sign("front-english-letters","J. T. WU HALL - LINGNAN ADMINISTRATION CENTRE",(0,-17.293,z+3.181),9.18,.229,
             "joinery",self.U,"Exterior",["WZ-04","WZ-05"],english,.009)
        sign("lobby-department-lettering","岭 南 行 政 中 心",(0,-12.254,z+2.838),3.98,.239,"bronze",self.U,
             "Exterior",["WZ-04","WZ-05"],relief=.009)
        sign("wu-pedestal-lettering","伍沾德",(0,-4.457,z+.771),.315,.096,"pale_bronze",self.U,"L1",["WZ-21"],
             relief=.004,level="L1",room="L1-FOYER")
        for room in self.model["design_representation"]["plan_uses"]:
            layer,n=room["id"].split("-",1)
            if not n.isdigit():
                continue
            z=self.levels[layer]
            a,b,c,d=room["bounds_local_m"]
            for j,(side,center,wide) in enumerate(room["door_rules"]):
                k=wide*.5+.19
                if side=="N":
                    pos=(center-k,d+.111,z+1.586); tangent=-self.U
                elif side=="S":
                    pos=(center+k,b-.111,z+1.586); tangent=self.U
                elif side=="W":
                    pos=(a-.111,center-k,z+1.586); tangent=-self.V
                else:
                    pos=(c+.111,center+k,z+1.586); tangent=self.V
                sign(f"room-number-{n}-{j}",n,pos,.129,.055,"paper",tangent,layer,room["references"],
                     level=layer,room=room["id"])
        for shape in list(bpy.data.curves):
            if shape.users==0 and isinstance(shape,bpy.types.TextCurve):
                bpy.data.curves.remove(shape)
        for used in (font,english):
            bpy.data.fonts.remove(used,do_unlink=True)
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
        z1,z2,z3,z4,z5,z6=self.levels.values()
        setup={
            "east":((0,-94,17.5),(0,0,17.5),46.8,34,(1760,1250)),
            "west":((0,94,17.55),(0,0,17.55),46.8,34,(1760,1250)),
            "north":((91,-1.65,17.42),(0,-1.65,17.42),38.5,34,(1390,1380)),
            "south":((-91,-1.65,17.51),(0,-1.65,17.51),38.5,34,(1390,1380)),
            "exterior":((42.2,-57,42.7),(0,-.46,17.20),56.,38,(1740,1210)),
            "roof_detail":((24.8,-27.33,41.7),(4.28,-.1,28.85),30.8,38,(1510,1080)),
            "wall_site":((5.65,-27.8,14.1),(0,-13.6,9.81),22.9,38,(1530,1090)),
            "north_site":((29.5,-22.82,14.65),(18.89,-7.68,8.52),21.8,38,(1510,1080)),
            "west_site":((-9.6,27.9,14.65),(-4.76,12.96,9.16),19.7,38,(1510,1080)),
            "south_site":((-27.8,19.95,15.1),(-18.04,8.62,9.21),21.4,39,(1480,1070)),
            "columns_seat":((18.77,-25.95,15.18),(6.28,-12.65,12.15),16.3,39,(1510,1050)),
            "section":((4.1,-74,36.8),(0.,1.7,17.3),47.8,36,(1710,1200)),
            "section_stair":((37.,-38,32.9),(-10.6,-4.6,17.9),36.1,33,(1490,1240)),
            "interior":((1.73,-11.54,z1+1.64),(-.03,-3.87,z1+1.49),None,23.9,(1530,1070)),
            "bust_close":((1.34,-6.16,z1+1.76),(0.,-4.16,z1+1.21),None,48,(1420,1100)),
            "bust_back":((-1.45,-2.32,z1+1.59),(0.,-4.16,z1+1.18),None,49,(1410,1080)),
            "meeting214":((-18.17,-2.77,z2+1.68),(-16.22,-9.61,z2+1.52),None,24,(1520,1070)),
            "meeting214_reverse":((-16.26,-11.45,z2+1.67),(-16.51,-2.96,z2+1.38),None,24.5,(1540,1080)),
            "meeting214_detail":((-18.56,-7.86,z2+1.88),(-15.14,-4.71,z2+1.15),None,26,(1510,1050)),
            "upper_L6":((-8.13,-.17,z6+1.62),(6.42,.15,z6+2.77),None,22,(1500,1080)),
        }
        rooms={r["id"]:r for r in self.model["design_representation"]["plan_uses"]}
        for name,id in (("room103","L1-103"),("office302","L3-302"),("office412","L4-412"),("lounge_L5","L5-REST5")):
            q=rooms[id]; a,b,c,d=q["bounds_local_m"]
            z=self.levels[id[:2]]
            u=(a+c)/2
            if q["door_rules"][0][0]=="S":
                camera=(u-.81,b+1.14,z+1.61)
                target=(u+.17,d-.82,z+1.19)
            else:
                camera=(u-.87,d-1.19,z+1.62)
                target=(u+.10,b+1.07,z+1.23)
            setup[name]=(camera,target,None,24.4,(1450,1040))
        self.cameras={}
        self.image_sizes={}
        for name,(where,target,scale,lens,sizes) in setup.items():
            self.cameras[name]=self.camera(name,where,target,scale,lens)
            self.image_sizes[name]=sizes
        for key,h in [*[(k,v) for k,v in self.levels.items()],("Roof",28.12)]:
            view="floor_"+key if key!="Roof" else "roof_plan"
            cam=self.camera(view,(0,-.35,77.),(0,-.35,h),46.6)
            cam.rotation_euler=Matrix((self.U,self.V,self.Z)).transposed().to_euler()
            self.cameras[view]=cam
            self.image_sizes[view]=(1650,1240)
        self.scene.camera=self.cameras["exterior"]
        l1=[(0,-5.63,z1+2.47),(-2.4,-9.51,z1+2.51),(2.19,-9.70,z1+2.53),(2.2,-5.77,z1+2.48)]
        l2=[(-16.3,-7.18,z2+2.49),(-17.2,-3.31,z2+2.47),(-14.97,-9.28,z2+2.48)]
        self.lights={}
        for name,positions in (("lobby",l1),("214",l2),("high",[(-6,.1,z6+2.91),(1,.1,z6+2.90),(6,.1,z6+2.87)])):
            self.lights[name]=[self.area("Soft "+name+str(i),p,(p[0],p[1],p[2]-1.62),235,2.2) for i,p in enumerate(positions)]
        self.lights["out"]=[self.area("Exterior key",(19,-64,61),(0,0,17),6500,24.0)]
        sun=bpy.data.lights.new("Diagnostic sun","SUN")
        sun.energy=1.38
        sun.angle=math.radians(20)
        ob=bpy.data.objects.new("Diagnostic sun",sun)
        self.review.objects.link(ob)
        self.aim(ob,(21,-49,56),(0,0,14))
        ob.hide_render=True
        self.lights["out"].append(ob)

    def exterior_walk(self):
        walks=self.model["paths"][0]["points"]
        c=self.camera("From east path into 586",(0,-34,10),(0,0,10),None,26)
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
        section_material=None
        for at,normal,keep in planes:
            items=list(bm.verts)+list(bm.edges)+list(bm.faces)
            d=bmesh.ops.bisect_plane(bm,geom=items,dist=.00010,plane_co=at,plane_no=normal,
                                  clear_outer=keep,clear_inner=not keep)
            if keep and normal.z>.975 and obj.get("role") in {"wall","door","column"}:
                edge=[e for e in d["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
                if edge:
                    caps=bmesh.ops.holes_fill(bm,edges=edge,sides=0)["faces"]
                    if caps:
                        section_material=bpy.data.materials.get("Diagnostic cut wall")
                        if section_material is None:
                            section_material=bpy.data.materials.new("Diagnostic cut wall")
                            section_material.diffuse_color=(.919,.921,.892,1.)
                        for cap in caps:
                            cap.material_index=len(obj.data.materials)
                            cap.smooth=False
        if not bm.faces:
            bm.free()
            return None
        m=bpy.data.meshes.new("Review "+obj.name)
        for material in obj.data.materials:
            m.materials.append(material)
        if section_material is not None:
            m.materials.append(section_material)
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
                planes=[(self.world((0,-4.68,0)),self.V,False)]
            else:
                planes=[(self.world((-8.52,0,0)),self.U,True)]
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
                if name.startswith("meeting214"):
                    key="214"
                elif name in {"interior","bust_close","bust_back"}:
                    key="lobby"
                elif name=="upper_L6":
                    key="high"
                else:
                    key="out"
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
        install(b)
        b.model["input_sha256"]["evidence.json"]=hashlib.sha256((ROOT/"evidence.json").read_bytes()).hexdigest()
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




