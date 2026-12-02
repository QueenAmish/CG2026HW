"""Blender 5.2 builder, save-to-disk delivery and geometry-based visual review."""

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
SITE_REVIEW_SUN="入口场地诊断 | 柔和日照"
PALETTE={
    "mortar":(.77,.751,.710,1), "brick":(.876,.843,.785,1), "wall":(.871,.864,.832,1),
    "white":(.953,.941,.907,1), "plaster":(.904,.887,.846,1),
    "stone":(.777,.784,.748,1), "stone_cap":(.892,.881,.842,1),
    "stone_medium":(.687,.696,.665,1),
    "wood":(.445,.431,.412,1),"wood_inset":(.534,.515,.481,1),"wood_dark":(.279,.284,.265,1),
    "ceramic":(.594,.644,.601,1),"tile":(.672,.724,.678,1),"tile-light":(.746,.786,.740,1),
    "roof":(.566,.629,.582,1),"glass":(.572,.626,.618,.33),
    "metal":(.466,.503,.480,1),"equipment":(.337,.367,.350,1),"screen":(.725,.745,.724,1),
    "fixture_light":(.978,.967,.922,1),"fabric":(.814,.813,.779,1),"paper":(.951,.939,.901,1),
    "paving":(.832,.835,.793,1),"paving_tile":(.858,.854,.808,1),
    "paving_tile_shade":(.844,.842,.800,1),"terrain":(.765,.784,.724,1),
    "terrain_edge":(.746,.743,.701,1),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def materials():
    out={}
    for key,value in PALETTE.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=value
        mat.use_nodes=True
        p=mat.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=value
        p.inputs["Roughness"].default_value=.53 if key in {"glass","metal","stone_cap","screen"} else .77
        if key=="glass":
            p.inputs["Transmission Weight"].default_value=.70
            p.inputs["Roughness"].default_value=.16
            p.inputs["Alpha"].default_value=.43
        if key=="metal":
            p.inputs["Metallic"].default_value=.30
        if key in {"fixture_light","screen"}:
            p.inputs["Emission Color"].default_value=(*value[:3],1.)
            p.inputs["Emission Strength"].default_value=.39 if key=="fixture_light" else .1
        out[key]=mat
    return out


class Builder:
    def __init__(self):
        self.data=read(ROOT/"model.json")
        self.part=self.data["part_id"]
        q=self.data["design_representation"]["campus_basis_transform"]
        self.origin=Vector((*q["origin"],0))
        self.x_hat=Vector((*q["x_hat"],0))
        self.y_hat=Vector((*q["y_hat"],0))
        self.z_hat=Vector((0,0,1))
        self.site_z=17.482
        self.level={d["id"]:d["floor_z_m"] for d in self.data["levels"]}

    def local(self,p):
        return self.origin+self.x_hat*p[0]+self.y_hat*p[1]+self.z_hat*p[2]

    def collection(self,name,root):
        c=bpy.data.collections.new(name)
        root.children.link(c)
        return c

    def light(self,title,loc,target,power,size,shape="DISK"):
        lu=bpy.data.lights.new(title,"AREA")
        lu.energy=power
        lu.shape=shape
        lu.size=size
        obj=bpy.data.objects.new(title,lu);self.review.objects.link(obj)
        obj.location=self.local(loc)
        obj.rotation_euler=(self.local(target)-obj.location).to_track_quat("-Z","Y").to_euler()

    def setup(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name=self.data["scene"]
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1
        self.scene["part_id"]=self.part
        self.scene["coordinate_frame"]="V01 shifted EPSG:32649 world XY; EGM2008 campus display Z"
        self.scene["building_number"]="492"
        self.scene["evidence_manifest"]="evidence.json"
        self.scene["reference_scale_m"]=1.
        self.asset=self.collection("Campus_Model",self.scene.collection)
        self.asset["part_id"]=self.part
        self.asset["entity_id"]=self.data["entity_id"]
        self.asset["geometry_revision"]=self.data["geometry_revision"]
        self.review=self.collection("Review Cameras and Lights", self.scene.collection)
        self.visual=self.collection("Temporary Geometry Diagnostics", self.scene.collection)
        self.mats=materials()
        world=bpy.data.worlds.new("Neutral Studio")
        world.use_nodes=True
        bg=world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value=(.746,.745,.716,1)
        bg.inputs["Strength"].default_value=.58
        self.scene.world=world
        self.scene.render.threads_mode="FIXED"
        self.scene.render.threads=6
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.resolution_percentage=100
        self.scene.render.film_transparent=False
        self.scene.view_settings.view_transform="AgX"
        self.shade("outdoor")

    def shade(self,kind):
        s=self.scene
        s.render.engine="BLENDER_WORKBENCH"
        q=s.display.shading
        q.light="STUDIO"
        available={v.name for v in bpy.context.preferences.studio_lights if v.type=="STUDIO"}
        if "paint.sl" in available:
            q.studio_light="paint.sl"
        q.studiolight_rotate_z=.39 if kind=="outdoor" else -.25
        q.color_type="MATERIAL"
        q.show_shadows=True
        q.show_cavity=True
        q.cavity_type="BOTH"
        q.curvature_ridge_factor=1.25
        q.curvature_valley_factor=.91
        q.cavity_ridge_factor=1.09
        q.cavity_valley_factor=1.15
        q.show_object_outline=False
        q.show_specular_highlight=True
        q.background_type="WORLD"
        self.scene.world.color=(.818,.834,.803)
        s.display.shadow_shift=.12
        s.display.shadow_focus=.62
        s.view_settings.look="None"
        s.view_settings.exposure=0

    def objects(self):
        with gzip.open(ROOT/"geometry.json.gz","rt",encoding="utf-8") as src:
            records=json.load(src)
        self.index={}
        groups={}
        for r in records:
            group=r["group"]
            if group not in groups:
                groups[group]=self.collection(group,self.asset)
            mesh=bpy.data.meshes.new(r["id"])
            mesh.from_pydata(r["vertices"],[],r["faces"])
            mesh.update(calc_edges=True)
            slots=list(dict.fromkeys(r["materials"]))
            for m in slots:
                mesh.materials.append(self.mats[m])
            keys={k:i for i,k in enumerate(slots)}
            mesh.polygons.foreach_set("material_index",[keys[v] for v in r["materials"]])
            mesh.polygons.foreach_set("use_smooth",r["smooth"])
            obj=bpy.data.objects.new(r["name"],mesh)
            groups[group].objects.link(obj)
            obj["part_id"]=self.part
            obj["component_id"]=r["id"]
            obj["role"]=r["role"]
            obj["evidence_state"]=r["state"]
            obj["source_ids_json"]=json.dumps(r["sources"],ensure_ascii=False)
            obj["level_id"]=r["level"]
            obj["review_collection"]=r["group"]
            if r["walk"]:
                obj["walk_role"]=r["walk"]
            if r["room"]:
                obj["room_id"]=r["room"]
            self.index[r["id"]]=obj

    def alphanumeric(self):
        # System font outlines are converted to actual meshes before the .blend
        # is saved. The deliverable contains no linked font or image assets.
        fontfile=Path("C:/Windows/Fonts/simkai.ttf")
        if not fontfile.exists():
            return
        try:
            font=bpy.data.fonts.load(str(fontfile))
        except RuntimeError:
            return
        lev=self.level["L1"]
        detail=next(c for c in self.asset.children if c.name=="Exterior")
        lines=[
            ("北入口西侧题名","懷\n士\n堂",(-2.98,-2.051,lev+3.19),.225),
            ("北入口东侧云石","立志做大事\n不可做大官",(2.98,-2.051,lev+3.19),.124),
        ]
        for i,(title,body,pt,size) in enumerate(lines,1):
            f=bpy.data.curves.new(title,"FONT")
            f.font=font
            f.body=body
            f.align_x="CENTER"
            f.align_y="CENTER"
            f.size=size
            f.extrude=.0008
            o=bpy.data.objects.new(title,f);detail.objects.link(o)
            # X of this font points towards building west when seen from the north.
            transform=Matrix(((-self.x_hat.x,0,self.y_hat.x),
                              (-self.x_hat.y,0,self.y_hat.y),(0,1,0)))
            # A stable face normal, readable looking through the front colonnade.
            o.rotation_euler=transform.to_euler()
            o.location=self.local(pt)
            f.materials.append(self.mats["wood_dark"])
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True);bpy.context.view_layer.objects.active=o
            bpy.ops.object.convert(target="MESH")
            o["component_id"]=f"front-plaques-{i}"
            o["part_id"]=self.part
            o["role"]="trim"
            o["evidence_state"]="photo_estimated"
            o["source_ids_json"]=json.dumps(["HS-03","HS-05","HS-16"])
            o["level_id"]=""
            o["review_collection"]="Exterior"
        for curve in list(bpy.data.curves):
            if hasattr(curve,"body") and curve.users==0:
                bpy.data.curves.remove(curve)
        bpy.data.fonts.remove(font,do_unlink=True)

    def camera(self,name,where,goal,scale=None,lens=33):
        data=bpy.data.cameras.new(name)
        o=bpy.data.objects.new(name,data);self.review.objects.link(o)
        o.location=self.local(where)
        o.rotation_euler=(self.local(goal)-o.location).to_track_quat("-Z","Y").to_euler()
        data.clip_start=.037
        data.clip_end=240
        if scale is not None:
            data.type="ORTHO"
            data.ortho_scale=scale
        else:
            data.lens=lens
        self.scene.camera=o
        return o

    def views_and_lights(self):
        a=self.level["L1"]
        self.cameras={}
        ground_near=Vector((-11.73,13.70,21.20))
        ground_target=Vector((-3.18,.08,19.33))
        # Retract along the same ortho rays so the lower edge starts above grade.
        ground_view=ground_near+28*(ground_near-ground_target).normalized()
        views = [
            ("north",(0,49.0,25.3),(0,-14.6,25.3),39.4,32),
            ("south",(0,-76.5,25.68),(0,-13.1,25.68),39.5,32),
            ("east",(63.8,-16.12,25.26),(0,-16.12,25.26),45.8,33),
            ("west",(-62.5,-16.12,25.41),(0,-16.12,25.41),45.8,33),
            ("exterior",(34.8,43.3,35.33),(0,-10.0,24.72),43.5,33),
            ("rear_aerial",(-26.6,-48.5,43.75),(0,-17.25,26.33),48.1,33),
            ("wall_site",ground_view,ground_target,15.75,33),
            ("roof_detail",(12.88,-41.75,35.5),(.11,-25.3,27.6),16.4,33),
            ("interior",(.26,-9.21,a+1.755),(.31,-26.9,a+2.71),None,23.5),
            ("arch",(0,-10.26,a+1.69),(0,-6.7,a+2.62),None,19.4),
            ("door_threshold",(.11,-4.67,a+1.23),(0,-2.34,a+.17),None,25.0),
            ("stage_detail",(.19,-24.58,a+1.83),(.27,-31.20,a+2.60),None,21.8),
            ("alumni_detail",(.59,-13.27,self.level["B1"]+1.62),(.34,-23,18.01),None,24.0),
            ("section",(-52.8,-7.6,36.5),(.58,-15.57,24.11),44.5,35.),
        ]
        for name,where,goal,scale,lens in views:
            self.cameras[name]=self.camera(name,where,goal,scale,lens)
        for level,z in self.level.items():
            y=-15.7 if level in {"B1","L1"} else -4.5
            where=(.05,y+1e-6,z+63)
            ob=self.camera("floor_"+level,where,(.05,y,z),41.8 if level in {"B1","L1"} else 35.7)
            ob.rotation_euler=Matrix((self.x_hat,self.y_hat,self.z_hat)).transposed().to_euler()
            self.cameras["floor_"+level]=ob
        for Y in (-9.8,-14.60,-19.32,-23.9,-29.42):
            self.light("客座厅柔光",(0.25,Y,24.04),(.25,Y-.2,20.12),265,2.85)
        for Y in (-11.18,-17.45,-23.67):
            for X in (-3.9,4.58):
                self.light("侧窗柔光",(X,Y,22.89),(.15,Y,20.71),96,1.31)
        self.light("舞台左洗墙",(-3.09,-26.,23.56),(-1.,-31.,21.61),229,2.53)
        self.light("舞台右洗墙",(3.45,-26.,23.56),(1.58,-31.,21.62),228,2.55)
        self.light("门廊前室",(0,-4.35,22.55),(0,-6.41,20.),262,2.50)
        for Y in (-14.30,-18.70,-24.30):
            self.light("南一层顶面柔光",(.48,Y,18.62),(.57,Y-.18,16.50),118,2.17)
        sunlight=bpy.data.lights.new(SITE_REVIEW_SUN,"SUN")
        sunlight.energy=1.55
        sunlight.angle=math.radians(20)
        sun=bpy.data.objects.new(SITE_REVIEW_SUN,sunlight)
        self.review.objects.link(sun)
        skyward=-.44*self.x_hat+.62*self.y_hat+self.z_hat
        sun.rotation_euler=(-skyward).to_track_quat("-Z","Y").to_euler()
        sun.hide_render=True
        self.scene.camera=self.cameras["exterior"]

    def walk_camera(self):
        # Leave a second discrete camera with a keyframed visit path inside the artifact.
        # Path points are the very same trace used in geometric checks.
        points=[Vector(p) for p in self.data["paths"][0]["points"]]
        o=self.camera("Visit | North Steps to Stage",(0,5,20),(0,0,21),None,23.5)
        frame=1
        for i,p in enumerate(points):
            o.location=p+Vector((0,0,1.61))
            v=(points[min(i+1,len(points)-1)]-p) if i<len(points)-1 else p-points[i-1]
            v.z=.015 if i<14 else .12
            o.rotation_euler=v.to_track_quat("-Z","Y").to_euler()
            o.keyframe_insert(data_path="location",frame=frame)
            o.keyframe_insert(data_path="rotation_euler",frame=frame)
            if i+1<len(points):
                frame+=max(7,round((points[i+1]-p).length*25/1.10))
        self.scene.frame_end=frame
        self.scene.frame_set(1)
        self.scene.camera=self.cameras["exterior"]

    def save(self):
        self.scene.camera=self.cameras["exterior"]
        bpy.context.preferences.filepaths.save_version=0
        self.scene.render.resolution_x=1460
        self.scene.render.resolution_y=995
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    area.spaces.active.region_3d.view_perspective="CAMERA"
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)

    def geometry_copy(self,obj,parts):
        if any(
            (not keep_negative and max((obj.matrix_world@Vector(v)-p).dot(d) for v in obj.bound_box)<-.00016)
            or (keep_negative and min((obj.matrix_world@Vector(v)-p).dot(d) for v in obj.bound_box)>.00016)
            for p,d,keep_negative in parts
        ):
            return None
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        for p,d,keep_negative in parts:
            vertices=list(bm.verts); edges=list(bm.edges); faces=list(bm.faces)
            bmesh.ops.bisect_plane(bm,geom=vertices+edges+faces,dist=.00016,plane_co=p,plane_no=d,
                                  clear_outer=keep_negative,clear_inner=not keep_negative)
        if len(bm.faces)==0:
            bm.free()
            return None
        mesh=bpy.data.meshes.new("Clip "+obj.name)
        for mat in obj.data.materials:
            mesh.materials.append(mat)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        o=bpy.data.objects.new("Clip "+obj.name,mesh)
        self.visual.objects.link(o)
        o.hide_render=False
        return o

    def cutaway(self,name):
        original=list(self.asset.all_objects)
        objects=[]
        if name=="section":
            N=self.x_hat
            base=self.local((.28,0,0))
            for o in original:
                o.hide_render=True
                if o.get("review_collection")=="Site":
                    continue
                mesh=self.geometry_copy(o,[(base,N,False)])
                if mesh:
                    objects.append(mesh)
        else:
            level=name.split("_",1)[1]
            z=self.level[level]
            for o in original:
                o.hide_render=True
                group=o.get("review_collection")
                role=o.get("role","")
                if group in {"Site","Roof"} or role=="ceiling":
                    continue
                if level=="B1" and o.get("component_id") in {"north-stone-steps","north-stone-brackets"}:
                    continue
                parts=[(Vector((0,0,z-.234)),self.z_hat,False),
                       (Vector((0,0,z+1.11 if role not in {"furniture","equipment","fixture","column"} else z+2.42)),
                        self.z_hat,True)]
                ob=self.geometry_copy(o,parts)
                if ob:
                    objects.append(ob)
        return original,objects

    def render(self,names,quick=False):
        result=ROOT/"visual"
        result.mkdir(exist_ok=True)
        order=["north","south","east","west","exterior","wall_site","section","interior",
               "floor_B1","floor_L1","floor_L2","floor_L3","roof_detail","rear_aerial",
               "arch","door_threshold","stage_detail","alumni_detail"]
        interior={"interior","arch","door_threshold","stage_detail","alumni_detail"}
        for name in names or order:
            self.scene.camera=self.cameras[name]
            site_preview=name in {"wall_site","exterior","rear_aerial"} and not quick
            if (name in interior or site_preview) and not quick:
                self.scene.render.engine="CYCLES"
                self.scene.cycles.device="CPU"
                self.scene.cycles.samples=14 if name=="interior" else 12
                self.scene.cycles.use_denoising=True
                self.scene.cycles.light_sampling_threshold=.019
                self.scene.view_settings.look="AgX - Medium High Contrast"
                self.scene.view_settings.exposure=-.45 if site_preview else -.24
            else:
                self.shade("outdoor" if not name.startswith("floor") else "floor")
            if name.startswith("floor"):
                self.scene.render.resolution_x=1310
                self.scene.render.resolution_y=1320 if name in {"floor_B1","floor_L1"} else 900
            else:
                self.scene.render.resolution_x=1250 if quick else (1380 if name in interior else 1470)
                self.scene.render.resolution_y=860 if quick else (920 if name in interior else 1010)
            cut=name=="section" or name.startswith("floor_")
            originals,temporary=self.cutaway(name) if cut else ([],[])
            self.scene.render.filepath=str(result/(name+".png"))
            sun=self.scene.objects[SITE_REVIEW_SUN]
            default_sun=sun.rotation_euler.copy()
            if name=="rear_aerial" and site_preview:
                skyward=-.44*self.x_hat-.62*self.y_hat+self.z_hat
                sun.rotation_euler=(-skyward).to_track_quat("-Z","Y").to_euler()
            sun.hide_render=not site_preview
            bpy.ops.render.render(write_still=True)
            sun.hide_render=True
            sun.rotation_euler=default_sun
            for clip in temporary:
                m=clip.data
                bpy.data.objects.remove(clip,do_unlink=True)
                bpy.data.meshes.remove(m)
            for o in originals:
                o.hide_render=False


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--no-render",action="store_true")
    arg.add_argument("--render-only",action="store_true")
    arg.add_argument("--quick",action="store_true")
    arg.add_argument("--views",nargs="*")
    values=arg.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    builder=Builder()
    if values.render_only:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"))
        builder.scene=bpy.context.scene
        builder.asset=bpy.data.collections["Campus_Model"]
        builder.visual=bpy.data.collections["Temporary Geometry Diagnostics"]
        builder.cameras={o.name:o for o in bpy.data.objects if o.type=="CAMERA"}
    else:
        builder.setup()
        builder.objects()
        builder.alphanumeric()
        builder.views_and_lights()
        builder.walk_camera()
        builder.save()
    if not values.no_render:
        builder.render(values.views,values.quick)
