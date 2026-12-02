"""Save and render the independent 583 Blender white model from the generated metric stream."""

import argparse
import gzip
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


ROOT=Path(__file__).resolve().parent
ZI=(0.,0.,1.)
COLORS={
    "wall":(.83,.83,.806),"plaster":(.90,.899,.871),
    "brick":(.752,.728,.699),"mortar":(.703,.695,.673),
    "stone":(.752,.756,.730),"stone_soft":(.709,.718,.69),"stone_light":(.885,.881,.847),
    "floor":(.725,.731,.705),"wood":(.643,.617,.565),"wood_light":(.787,.772,.725),
    "metal":(.562,.599,.590),"joinery":(.426,.459,.445),"glazing":(.625,.692,.673),
    "glass_matte":(.528,.595,.572),"roof_shell":(.755,.783,.748),"roof_trim":(.611,.643,.603),
    "roof_edge":(.697,.712,.664),"sky-glass":(.608,.696,.678),"equipment":(.602,.645,.618),
    "trim":(.741,.777,.747),"fixture_light":(.95,.953,.924),"screen":(.697,.735,.701),
    "paper":(.958,.952,.921),"book_1":(.862,.83,.78),"book_2":(.749,.793,.746),
    "fabric":(.635,.67,.654),"grade":(.797,.801,.765),"road":(.749,.766,.731),
    "bronze":(.645,.599,.524)
}
PHOTO_VIEWS={
    "east":((147.,-1.6,23.8),(0,-1.6,23.8),113.,38,(1740,1120)),
    "west":((-143.,-.2,24.8),(0,-.2,24.8),113.,38,(1740,1120)),
    "north":((-.7,140.,23.7),(-.7,0.,23.7),113.,38,(1690,1100)),
    "south":((1.4,-140.,23.5),(1.4,0.,23.5),112.,38,(1690,1100)),
    "exterior":((109.,-118.,91.),(-2.4,-.5,18.2),126.,42,(1790,1180)),
    "east_north":((106.,101.,58.),(-2.0,-.22,19.66),120.,40,(1750,1130)),
    "roof_detail":((60.,30.,72.),(-6.25,3.8,34.8),89.,39,(1750,1100)),
    "wall_site":((47.0,-20.5,20.8),(28.7,-.2,13.30),43.6,42,(1650,1050)),
    "column_bases":((39.7,-5.3,13.6),(31.7,.20,10.65),42.,40,(1700,1020)),
    "east_stair_north_close":((38.81,23.17,13.95),(33.42,16.4,9.34),14.8,40,(1450,1020)),
    "east_stair_south_close":((38.96,-25.8,14.25),(34.0,-15.31,9.74),16.2,40,(1450,1020)),
    "east_stair_center_close":((41.9,-2.2,15.1),(32.88,1.71,9.82),17.0,38,(1550,1020)),
    "north_site":((55.2,51.,20.2),(35.4,32.1,9.91),31.5,44,(1530,960)),
    "south_site":((49.3,-52.,19.3),(29.8,-34.8,11.11),36.,45,(1550,1020)),
    "west_site":((-55.,2.,16.7),(-34.0,-3.9,9.4),64.,42,(1570,960)),
    "section":((112.,-47.,68.),(-4.6,0.,22.6),105.,39,(1750,1140)),
    "section_east":((22,117.,56.),(-2.5,1.1,19.4),113.,38,(1650,1140)),
    "interior":((23.64,-1.38,11.95),(17.82,3.6,11.76),None,19.8,(1550,1040)),
    "A101_hall":((16.58,-16.62,11.86),(15.18,-30.45,11.67),None,23.,(1610,1030)),
    "A101_hall_reverse":((17.38,-31.65,11.20),(14.73,-19.13,11.44),None,22.,(1600,1030)),
    "A101_seat_detail":((21.23,-25.42,11.0),(19.24,-27.14,10.01),None,37.,(1530,1030)),
    "A106":((20.11,8.48,11.96),(21.67,16.71,11.77),None,20.,(1510,990)),
    "A106_reverse":((18.70,17.96,11.99),(21.05,10.68,11.49),None,20.,(1530,1000)),
    "A402":((22.32,6.24,23.52),(19.9,16.81,23.47),None,22.,(1550,1000)),
    "A403":((19.78,-13.97,23.37),(16.16,-17.89,22.99),None,24.,(1500,960)),
    "B_atrium":((-19.2,-20.90,25.68),(-4.1,-24.15,30.15),None,21.,(1550,1000)),
    "B_atrium_low":((-19.45,-23.9,10.52),(2.90,-23.55,23.1),None,22.,(1540,1070)),
    "B_laboratory":((-26.14,-17.66,13.81),(-25.83,-13.16,13.99),None,19.,(1520,1000)),
    "B6_laboratory":((-26.7,-17.6,29.33),(-24.33,-13.22,29.09),None,20.,(1500,980)),
    "C401_electronics":((-21.46,15.03,20.68),(-30.74,12.03,20.05),None,21.,(1560,1040)),
    "C502_electronics":((-3.07,15.03,24.41),(-15.33,12.77,23.93),None,21.,(1510,991)),
    "C7_physics":((-21.4,15.1,31.93),(-31.29,11.77,31.43),None,20.,(1510,995)),
    "C_lift":((11.17,19.22,9.43),(11.31,24.13,9.08),None,24.,(1500,983)),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def collection(name,parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c


class Scene:
    def __init__(self):
        self.model=read(ROOT/"model.json")
        basis=self.model["design_representation"]["basis"]
        self.O=Vector((*basis["origin"],0.))
        self.B=Vector((*basis["x_hat"],0.))
        self.C=Vector((*basis["y_hat"],0.))
        self.Z=Vector(ZI)
        self.levels={a["id"]:a["floor_z_m"] for a in self.model["levels"]}

    def world(self,p):
        return self.O+p[0]*self.B+p[1]*self.C+p[2]*self.Z

    def children(self,tag):
        if tag not in self.groups:
            self.groups[tag]=collection(tag,self.model_collection)
        return self.groups[tag]

    def init(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name=self.model["scene"]
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.
        self.scene["display_name"]="丰盛堂"
        self.scene["campus_number"]="583"
        self.scene["coordinates"]="EPSG:32649 with V01 horizontal origin, metric"
        self.scene["vertical_reference"]="EGM2008-derived display points and architectural design estimates"
        self.scene["part_id"]=self.model["part_id"]
        self.scene["true_absolute_height_measured"]=False
        self.scene["true_base_measured"]=False
        self.scene["active_display_profile"]="null"
        self.model_collection=collection("Campus_Model",self.scene.collection)
        self.model_collection["part_id"]=self.model["part_id"]
        self.model_collection["entity_id"]=self.model["entity_id"]
        self.model_collection["geometry_revision"]=self.model["geometry_revision"]
        self.model_collection["design_revision_id"]="583-SYSU-SC-WHITE-PRV-01"
        self.camera_collection=collection("Review cameras",self.scene.collection)
        self.groups={}
        self.materials={}
        self.objects={}
        self.camera_pars={}
        self.world_data=bpy.data.worlds.new("Neutral backdrop")
        self.scene.world=self.world_data
        self.world_data.color=(.853,.866,.852)
        for k,rgb in COLORS.items():
            m=bpy.data.materials.new(k)
            m.diffuse_color=(*rgb,1.)
            m.use_nodes=True
            surf=m.node_tree.nodes.get("Principled BSDF")
            surf.inputs["Base Color"].default_value=(*rgb,1.)
            surf.inputs["Roughness"].default_value=.79
            if k in {"glazing","sky-glass"}:
                surf.inputs["Transmission Weight"].default_value=.58
                surf.inputs["Roughness"].default_value=.23
            elif k=="metal":
                surf.inputs["Metallic"].default_value=.41
                surf.inputs["Roughness"].default_value=.43
            if k=="fixture_light":
                surf.inputs["Emission Color"].default_value=(*rgb,1.)
                surf.inputs["Emission Strength"].default_value=.65
            self.materials[k]=m

    def apply_renderer(self):
        scene=self.scene
        scene.render.engine="BLENDER_WORKBENCH"
        scene.render.threads_mode="FIXED"
        scene.render.threads=4
        scene.render.image_settings.file_format="PNG"
        scene.render.resolution_percentage=100
        scene.view_settings.view_transform="Standard"
        scene.view_settings.look="None"
        scene.display.render_aa="16"
        shade=scene.display.shading
        shade.light="STUDIO"
        if any(x.name=="studio.sl" for x in bpy.context.preferences.studio_lights if x.type=="STUDIO"):
            shade.studio_light="studio.sl"
        shade.color_type="MATERIAL"
        shade.show_shadows=False
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.cavity_ridge_factor=1.23
        shade.cavity_valley_factor=1.42
        shade.curvature_ridge_factor=1.07
        shade.curvature_valley_factor=1.1
        shade.background_type="WORLD"
        shade.show_object_outline=False

    def tag(self,o,r):
        for key,data in (("part_id",self.model["part_id"]),("component_id",r["id"]),("role",r["role"]),
                         ("evidence_state",r["state"]),("level_id",r["level"]),("review_group",r["group"]),
                         ("source_ids_json",json.dumps(r["sources"],ensure_ascii=False))):
            o[key]=data
        if r.get("walk"):
            o["walk_role"]=r["walk"]
        if r.get("room"):
            o["room_id"]=r["room"]

    def geometry(self):
        with gzip.open(ROOT/"geometry.json.gz","rt",encoding="utf-8") as stream:
            rows=json.load(stream)
        for r in rows:
            k=r["id"]
            mesh=bpy.data.meshes.new(k)
            mesh.from_pydata(r["vertices"],[],r["faces"])
            mesh.update(calc_edges=True)
            materials=list(dict.fromkeys(r["materials"]))
            for mat in materials:
                mesh.materials.append(self.materials[mat])
            mi={mat:j for j,mat in enumerate(materials)}
            mesh.polygons.foreach_set("material_index",[mi[n] for n in r["materials"]])
            mesh.polygons.foreach_set("use_smooth",r["smooth"])
            obj=bpy.data.objects.new(r["name"],mesh)
            self.children(r["group"]).objects.link(obj)
            self.tag(obj,r)
            self.objects[k]=obj

    def signs(self):
        font=bpy.data.fonts.load("C:/Windows/Fonts/simkai.ttf")
        def make(id,label,body,loc,w,h,tangent,grp,state,sources,level,room=None):
            shape=bpy.data.curves.new(label,"FONT")
            shape.font=font
            shape.body=body
            shape.align_x="CENTER"
            shape.size=1.0
            shape.align_y="CENTER"
            shape.extrude=.006
            shape.resolution_u=9
            obj=bpy.data.objects.new(label,shape)
            self.children(grp).objects.link(obj)
            bpy.context.view_layer.objects.active=obj
            obj.select_set(True)
            bpy.ops.object.convert(target="MESH")
            obj=bpy.context.view_layer.objects.active
            obj.select_set(False)
            verts=obj.data.vertices
            lo=[min(v.co[i] for v in verts) for i in (0,1)]
            hi=[max(v.co[i] for v in verts) for i in (0,1)]
            for p in verts:
                p.co.x=(p.co.x-(lo[0]+hi[0])/2)*w/(hi[0]-lo[0])
                p.co.y=(p.co.y-(lo[1]+hi[1])/2)*h/(hi[1]-lo[1])
                p.co.z*=1.7
            obj.data.materials.append(self.materials["bronze" if id=="main-lettering" else "joinery"])
            obj.location=self.world(loc)
            obj.rotation_euler=Matrix((tangent,self.Z,tangent.cross(self.Z))).transposed().to_euler()
            self.tag(obj,{"id":id,"role":"sign","state":state,"sources":sources,
                          "group":grp,"level":level,"room":room})
        make("main-lettering","主门立体字　豐盛堂","豐　盛　堂",(25.607,.02,14.078),4.28,.438,
             self.C,"A1","documented",["FS-06","FS-07","FS-08","FS-26"],"A1")
        to_sign={"A1-101":"A101", "A1-106":"A106", "A1-107":"A107","A4-402":"A402","A4-403":"A403",
                 "C1-102":"C102","C1-106":"C106","C2-202":"C202","C4-401":"C401",
                 "C5-501":"C501","C5-502":"C502","C5-503":"C503","B1-102":"B102","B1-107":"B107","B1-108":"B108"}
        for room in self.model["design_representation"]["rooms_local"]:
            k=room["id"]
            if k not in to_sign:
                continue
            x,y,nx,ny,w=room["portal"]
            a=Vector((nx,ny,0.))
            direction=(-ny*self.B+nx*self.C)
            q=-(w*.5+.128)
            pos=(x+nx*.037-ny*q,y+ny*.037+nx*q,self.levels[k.split("-")[0]]+1.606)
            target=k.split("-")[0]
            refs=next((a["sources"] for a in self.source_rows_cache if a["id"]==k+"-door"),["FS-04"])
            make("room-number-"+k,"门牌 "+to_sign[k],to_sign[k],pos,.186,.087,
                 direction,target,"documented",refs,target,k)
        for c in list(bpy.data.curves):
            if c.users==0 and isinstance(c,bpy.types.TextCurve):
                bpy.data.curves.remove(c)
        bpy.data.fonts.remove(font,do_unlink=True)

    def camera(self,name,position,target,ortho,lens):
        data=bpy.data.cameras.new(name)
        pose=bpy.data.objects.new(name,data)
        self.camera_collection.objects.link(pose)
        pose.location=self.world(position)
        pose.rotation_euler=(self.world(target)-pose.location).to_track_quat("-Z","Y").to_euler()
        data.clip_start=.026
        data.clip_end=340.
        if ortho is None:
            data.lens=lens
        else:
            data.type="ORTHO"
            data.ortho_scale=ortho
        return pose

    def create_cameras(self):
        for name,(pos,pt,ortho,lens,size) in PHOTO_VIEWS.items():
            self.camera(name,pos,pt,ortho,lens)
        for lvl,height in self.levels.items():
            wing=lvl[0]
            x,y,scale={"A":(17.4,-6.72,53.),"B":(-12.1,-23.35,65.),"C":(-12.6,23.0,68.)}[wing]
            if lvl=="A1":
                x,y,scale=14.70,-7.11,85.0
            if lvl=="B1":
                x,y,scale=-2.01,-28.7,87.
            if lvl=="C1":
                x,y,scale=-1.72,25.96,90.
            pose=self.camera("floor_"+lvl,(x,y,95.),(x,y,height),scale,38.)
            pose.rotation_euler=Matrix((self.B,self.C,self.Z)).transposed().to_euler()
        pose=self.camera("roof_plan",(-1.,-.8,127.),(-1.,-.8,30.),112.,38.)
        pose.rotation_euler=Matrix((self.B,self.C,self.Z)).transposed().to_euler()
        cam=self.camera("Walk East entry",(0.,-50.,12.),(0.,0.,12.),None,26.)
        key=self.model["paths"][0]
        n=1
        points=[Vector(q) for q in key["points"]]
        for i,q in enumerate(points):
            a=points[i+1] if i<len(points)-1 else q
            b=q if i<len(points)-1 else points[i-1]
            d=a-b
            cam.location=q+Vector((0.,0.,1.60))
            cam.rotation_euler=Vector((d.x,d.y,.018)).to_track_quat("-Z","Y").to_euler()
            cam.keyframe_insert(data_path="location",frame=n)
            cam.keyframe_insert(data_path="rotation_euler",frame=n)
            n+=max(5,int(d.length*25))
        self.scene.frame_end=n
        self.scene.frame_set(1)
        self.scene.camera=bpy.data.objects["exterior"]

    def viewport(self):
        camera=bpy.data.objects["exterior"]
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    sp=area.spaces.active
                    sp.overlay.show_floor=False
                    sp.overlay.show_axis_x=False
                    sp.overlay.show_axis_y=False
                    sp.region_3d.view_distance=137.
                    sp.region_3d.view_location=self.world((-1.2,0,19))
                    sp.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                    sp.shading.color_type="MATERIAL"

    def save(self):
        self.init()
        self.apply_renderer()
        self.geometry()
        with gzip.open(ROOT/"geometry.json.gz","rt",encoding="utf-8") as stream:
            self.source_rows_cache=[{"id":r["id"],"sources":r["sources"]} for r in json.load(stream)]
        self.signs()
        self.create_cameras()
        self.viewport()
        bpy.context.preferences.filepaths.save_version=0
        self.scene.render.resolution_x=1750
        self.scene.render.resolution_y=1120
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)

    def load(self):
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"))
        self.scene=bpy.context.scene
        self.model_collection=bpy.data.collections["Campus_Model"]
        self.apply_renderer()

    def slice_collection(self,objects,norm,point):
        c=collection("temporary rendered section",self.scene.collection)
        for el in objects:
            if el.hide_render or el.type!="MESH":
                continue
            matrix=el.matrix_world.copy()
            coss=[(matrix@Vector(p)-point).dot(norm) for p in el.bound_box]
            if max(coss)<=0:
                continue
            el.hide_render=True
            if min(coss)>0:
                continue
            sign=el.copy()
            sign.data=el.data.copy()
            c.objects.link(sign)
            sign.matrix_world=matrix
            bm=bmesh.new()
            bm.from_mesh(sign.data)
            normal=matrix.to_3x3().transposed()@norm
            p0=matrix.inverted_safe()@point
            bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.000003,plane_co=p0,plane_no=normal,
                                   clear_outer=True,clear_inner=False)
            if bm.faces:
                bm.to_mesh(sign.data)
                sign.hide_render=False
            else:
                sign.hide_render=True
            bm.free()
        return c

    def render(self,names,quick):
        self.load()
        all_objects=list(self.model_collection.all_objects)
        output_path=ROOT/"visual"
        output_path.mkdir(exist_ok=True)
        for name in names:
            cam=bpy.data.objects[name]
            self.scene.camera=cam
            temporary=None
            for ob in all_objects:
                ob.hide_render=False
            if name.startswith("floor_"):
                target=name[6:]
                number=int(target[1:])
                arriving={f"{target[0]}{number-1}-up-stairs",f"{target[0]}{number-1}-up-handrails"} if number>1 else set()
                for other in all_objects:
                    belongs=other.get("level_id")==target or other.get("component_id") in arriving
                    other.hide_render=(not belongs or other.get("role") in {"ceiling","roof","sign","column"}
                                       or other.get("review_group") in {"Portico","Contact plinths"})
                size=(1580,1020)
                if target=="A1":
                    size=(1700,1230)
            elif name=="roof_plan":
                size=(1600,1400)
            else:
                size=PHOTO_VIEWS[name][4]
            if name=="section":
                # Slice the building looking westward across both reference wings.
                temporary=self.slice_collection(all_objects,self.B,self.world((-13.,0.,0.)))
            if name=="section_east":
                temporary=self.slice_collection(all_objects,self.C,self.world((0.,8.3,0.)))
            if quick:
                size=(max(760,int(size[0]*.58)),max(500,int(size[1]*.58)))
            self.scene.render.resolution_x,self.scene.render.resolution_y=size
            self.scene.render.filepath=str(output_path/f"{name}.png")
            bpy.ops.render.render(write_still=True)
            for ob in all_objects:
                ob.hide_render=False
            if temporary:
                for ob in list(temporary.objects):
                    me=ob.data
                    bpy.data.objects.remove(ob,do_unlink=True)
                    bpy.data.meshes.remove(me)
                bpy.data.collections.remove(temporary)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--save",action="store_true")
    parser.add_argument("--render",nargs="*")
    parser.add_argument("--quick",action="store_true")
    arguments=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    j=Scene()
    if arguments.save:
        j.save()
    if arguments.render is not None:
        requested=arguments.render or [*PHOTO_VIEWS,"roof_plan",*("floor_"+n for n in j.levels)]
        j.render(requested,arguments.quick)


if __name__=="__main__":
    main()

