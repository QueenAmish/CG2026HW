"""Load the wall and fixture payload, write an editable .blend and render its audit views."""

import argparse
import gzip
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree


sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FILE=HERE/"model.blend"
VISUAL=HERE/"visual"
spec=importlib.util.spec_from_file_location("liang_render_tools",HERE.parents[1]/"批次03/000051_荣光堂/build_model.py")
tools=importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)

ELEVATIONS=("east","west","north","south")
PRIMARY=(*ELEVATIONS,"exterior","wall_site","section","interior","floor_L1","floor_L2","floor_TECH")
DETAIL=("roof","east_entry","west_entry","north_gallery","south_gallery","eave_vent","front_plaque","lobby","lobby_stairs",
        "lobby_memorial","chair_detail","stage_reverse","stage_equipment","balcony_overview","balcony_holes","conference1","conference2",
        "north_wc","backstage","technical","service_join")


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def cameras():
    return {
        "east":((101.,.53,24.68),(0.,.53,24.68),52.6,(1620,1150),None),
        "west":((-106.,.21,24.70),(0.,.21,24.70),58.,(1620,1135),None),
        "north":((.85,105.,25.03),(.85,0.,25.03),73.6,(1700,1100),None),
        "south":((.85,-105.,25.03),(.85,0.,25.03),73.6,(1700,1100),None),
        "exterior":((67.,-66.,48.),(0.,-1.7,24.47),79.4,(1700,1160),None),
        "wall_site":((40.5,-17.8,23.26),(30.15,-8.85,19.08),23.6,(1560,1000),None),
        "section":((20.1,-107.,52.9),(3.7,0.,22.38),77.5,(1710,1150),None),
        "interior":((5.48,-.060,25.41),(-10.4,.01,20.78),None,(1650,1130),17.1),
        "floor_L1":((2.9,-.63,117.),(2.9,-.63,L1_CAM),69.1,(1760,1176),None),
        "floor_L2":((8.6,.33,119.),(8.6,.33,24.4),59.75,(1680,1150),None),
        "floor_TECH":((-20.55,4.80,98.),(-20.55,4.80,27.22),30.7,(1520,1040),None),
        "roof":((35.2,63.2,73.0),(-1.86,.12,29.90),72.4,(1660,1120),None),
        "east_entry":((48.7,8.0,20.41),(28.4,.13,20.33),None,(1640,1050),25.4),
        "west_entry":((-37.93,-5.62,21.44),(-25.66,3.29,18.3),23.4,(1570,1020),None),
        "north_gallery":((-20.5,42.80,23.18),(-4.75,16.6,19.20),22.2,(1550,1000),None),
        "south_gallery":((20.49,-37.22,23.86),(3.91,-16.50,21.64),17.8,(1530,1000),None),
        "eave_vent":((-.56,-23.0,29.89),(2.13,-15.5,29.48),6.8,(1360,1000),None),
        "front_plaque":((42.82,.05,26.65),(29.97,.01,25.47),7.33,(1400,860),None),
        "lobby":((29.10,-.04,20.42),(20.45,.26,20.07),None,(1520,1000),19.6),
        "lobby_stairs":((27.53,-7.78,20.18),(26.23,-15.53,21.25),None,(1460,1040),18.9),
        "lobby_memorial":((26.68,-2.09,20.34),(21.3,.05,19.99),None,(1440,1050),24.0),
        "chair_detail":((3.63,6.52,19.36),(2.42,3.73,18.36),None,(1450,1020),23.7),
        "stage_reverse":((-13.37,.78,19.53),(12.6,.10,21.92),None,(1650,1080),23.4),
        "stage_equipment":((-10.89,-5.98,21.08),(-20.61,.3,21.67),None,(1550,1050),21.4),
        "balcony_overview":((17.24,-.42,27.18),(-13.9,.16,21.38),None,(1510,1040),22.1),
        "balcony_holes":((14.1,10.00,27.35),(9.43,8.19,24.75),None,(1450,1040),20.2),
        "conference1":((25.25,-8.98,24.36),(25.57,-2.15,24.11),None,(1530,1050),17.0),
        "conference2":((25.48,1.66,24.38),(25.63,8.94,24.09),None,(1530,1050),17.3),
        "north_wc":((22.83,15.41,20.0),(22.72,17.68,19.29),None,(1330,1000),18.4),
        "backstage":((-21.86,16.17,19.31),(-25.05,19.12,18.59),None,(1420,1000),19.8),
        "technical":((-16.55,11.87,28.75),(-24.16,12.51,27.65),None,(1460,1010),20.4),
        "service_join":((-37.39,9.16,19.49),(-27.42,4.40,17.0),15.95,(1450,1000),None),
    }


L1_CAM=18.45


def mesh_data(name,row,palette):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(row["vertices"],[],row["faces"])
    for material in row["materials"]:
        mesh.materials.append(palette[material])
    mesh.polygons.foreach_set("material_index",row["face_materials"])
    mesh.update()
    return mesh


def bind(obj,row,data):
    tools.attributes(obj,dict(row,extras=row.get("extra",{})),data)
    obj["display_layer"]="Liang Qiuju Hall white model, separate preview"
    obj["component_group"]=row.get("group","")
    if row.get("xyz") is not None:
        obj["local_instance_xyz"]=row["xyz"]
        obj["seat_prototype"]=row["prototype"]


def build():
    data=read("model.json")
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as src:
        raw=json.load(src)
    if raw["part_id"]!=data["part_id"]:
        raise ValueError("Saved payload and identity do not agree")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=data["scene"]
    scene.world=bpy.data.worlds.new("Neutral architectural display")
    scene["part_id"]=data["part_id"]
    scene["geometry_revision"]=data["geometry_revision"]
    scene["world_crs"]="EPSG:32649 translated to V01"
    scene["display_vertical_reference"]="EGM2008 reference display, H0 = 0 m"
    scene["scene_license"]= "Project white model. Public reference photographs kept as source links."
    scene["display_status"]="independent_preview_no_survey_claim"
    tools.style(scene)
    basis=tools.basis_of(data)
    materials=tools.colors(raw["palette"])
    root=bpy.data.collections.new("Campus_Model")
    scene.collection.children.link(root)
    labels={"site":"Local_Site_Display","shell":"Recorded_Exterior_and_Roofs","L1":"Main_Lobby_Stalls_and_Stage",
            "L2":"Balcony_and_Conference_Rooms","TECH":"Technical_Maintenance_Candidate","ceiling":"Acoustic_Ceiling_and_Lights"}
    groups={}
    instances={}
    for tag,label in labels.items():
        grp=bpy.data.collections.new(label)
        root.children.link(grp)
        groups[tag]=grp
    for level in ("L1","L2"):
        item=bpy.data.collections.new(f"Documented_Seat_Count_{level}")
        groups[level].children.link(item)
        instances[level]=item
    for row in raw["objects"]:
        geo=mesh_data(row["id"],row,materials)
        obj=bpy.data.objects.new(row["id"],geo)
        groups[row["level"]].objects.link(obj)
        obj.matrix_world=basis
        bind(obj,row,data)
    shared={tag:mesh_data(tag,obj,materials) for tag,obj in raw["instanced_meshes"].items()}
    for row in raw["instances"]:
        obj=bpy.data.objects.new(row["id"],shared[row["prototype"]])
        group=instances[row["level"]] if row["role"]=="seat" else groups[row["level"]]
        group.objects.link(obj)
        obj.matrix_world=basis@Matrix.Translation(row["xyz"])@Matrix.Rotation(row["angle"],4,"Z")
        bind(obj,row,data)
    data["signs"]=[dict(s,font_height_m=s["height_m"]) for s in data["signs"]]
    tools.signage(groups,basis,materials,data)
    for loaded in list(bpy.data.fonts):
        if loaded.filepath and loaded.filepath!="<builtin>":
            bpy.data.fonts.remove(loaded,do_unlink=True)
    diag=bpy.data.collections.new("Review_Cameras")
    scene.collection.children.link(diag)
    for name,setup in cameras().items():
        tools.add_camera(diag,basis,name,setup)
    authored_lights(scene,basis,materials)
    scene.camera=bpy.data.objects["exterior"]
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.clip_end=6000.
                space.region_3d.view_distance=71.7
                space.region_3d.view_location=basis@Vector((1.6,0.,25.2))
                space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                space.overlay.show_floor=False
                space.shading.color_type="MATERIAL"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
    print(f"Saved {len(raw['objects'])} assemblies and {len(raw['instances'])} instanced, editable physical objects",flush=True)


def authored_lights(scene,basis,materials):
    rig=bpy.data.collections.new("Neutral_Clay_View_Lighting")
    scene.collection.children.link(rig)
    def wash(name,point,target,size,power):
        lamp=bpy.data.lights.new(name,"AREA")
        lamp.energy=power
        lamp.shape="DISK"
        lamp.size=size
        obj=bpy.data.objects.new(name,lamp)
        rig.objects.link(obj)
        obj.location=basis@Vector(point)
        obj.rotation_euler=(basis@Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    for k,x in enumerate((-9.,-2.,5.,11.),1):
        for s in (-1,1):
            wash(f"Hall panel wash {k}/{s}",(x,s*6.8,28.36),(x+1.8,s*4.6,16.4),6.2,1620.)
    for s in (-1,1):
        wash(f"Stage high wash {s}",(-15.5,s*6.82,25.42),(-19.21,s*1.3,17.48),6.0,1520.)
        wash(f"Stage arch reflector {s}",(-10.08,s*7.7,23.46),(-13.77,0.4*s,24.5),4.8,830.)
        for y in (2.44,5.4,8.01):
            wash(f"Boardroom light {y}/{s}",(25.52,s*y,25.69),(25.48,s*y,23.1),2.16,148.)
        wash(f"Boardroom ceiling lift {s}",(25.64,s*6.22,24.59),(25.64,s*5.5,26.4),3.45,82.)
        wash(f"Lobby wash {s}",(25.61,s*4.63,21.97),(24.49,s*3.33,18.45),3.82,279.)
    wash("Audience under balcony",(15.13,-1.22,22.21),(10.28,0.,17.55),5.3,500.)
    wash("Balcony rear lift",(17.66,0.,28.31),(10.1,-.3,24.28),5.4,730.)
    wash("Courtyard diffuse fill",(56.,-41.,61.),(0.,0.,17.),43.,33570.)
    wash("Courtyard west fill",(-57.,39.,48.),(0.,0.,18.),24.,15750.)
    lamp=materials["lamp"].node_tree.nodes["Principled BSDF"]
    lamp.inputs["Emission Color"].default_value=(.94,.934,.905,1.)
    lamp.inputs["Emission Strength"].default_value=1.18


def make_elevation_mask(scene,basis,side):
    raw=bpy.data.objects["site.context"].data
    tree=BVHTree.FromPolygons([tuple(v.co) for v in raw.vertices],[tuple(p.vertices) for p in raw.polygons],all_triangles=True)
    is_long=side in {"north","south"}
    line=(24.7 if side=="north" else -24.25) if is_long else (36.17 if side=="east" else -33.52)
    d=1. if side in {"north","east"} else -1.
    range_max=41.0 if is_long else 29.2
    drafted=[]
    for j in range(211):
        t=-range_max+2.*range_max*j/210
        x,y=(t,line) if is_long else (line,t)
        hit=tree.ray_cast(Vector((x,y,35.)),Vector((0.,0.,-1.)),25.)[0]
        if hit is not None:
            z=hit.z-.021
            plane=(t,d*54.) if is_long else (d*63.,t)
            drafted.extend([(*plane,13.40),(*plane,z),(*plane,z+.017)])
    quads=[]
    for i in range(0,len(drafted)-3,3):
        quads.extend(((i,i+3,i+4,i+1),(i+1,i+4,i+5,i+2)))
    mesh=bpy.data.meshes.new("Temporary projection ground seal")
    mesh.from_pydata(drafted,[],quads)
    for tag,r in (("review ground",.72),("ground trace",.525)):
        m=bpy.data.materials.new(tag);m.diffuse_color=(r,r,r-.009,1.)
        mesh.materials.append(m)
    for n,p in enumerate(mesh.polygons):
        p.material_index=n%2
    obj=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world=basis
    return obj,mesh,list(mesh.materials)


def remove_layer_faces(obj,matname):
    import bmesh
    candidates=[i for i,m in enumerate(obj.data.materials) if m and m.name==matname]
    if not candidates:
        return None
    old=obj.data
    new=old.copy()
    bm=bmesh.new();bm.from_mesh(new)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in candidates],context="FACES")
    bm.to_mesh(new);bm.free()
    if not new.polygons:
        obj.hide_render=True
    obj.data=new
    return obj,old,new


def prepare_projection(name,scene,basis,objects):
    changes=[]
    saved={obj:obj.hide_render for obj in objects}
    def trim(obj,axis,z,above):
        edit=tools.cut_object(obj,axis,z,above)
        if edit:
            changes.append(edit)
    if name in ELEVATIONS:
        bpy.data.objects["site.context"].hide_render=True
        mask=make_elevation_mask(scene,basis,name)
    else:
        mask=None
    if name in {"floor_L1","floor_L2","floor_TECH"}:
        level=name[6:]
        ceiling={"L1":20.58,"L2":26.47,"TECH":29.08}[level]
        datum={"L1":15.6,"L2":22.62,"TECH":26.99}[level]
        for obj in objects:
            group=obj.get("component_group")
            loc=obj.get("local_instance_xyz")
            key=obj.get("level_id")
            if key not in {"shell",level} or group in {"roof","auditorium_lining","technical"} and level!="TECH":
                obj.hide_render=True
                continue
            if loc is None:
                trim(obj,2,ceiling,False)
                if level!="L1" and not obj.hide_render:
                    trim(obj,2,datum,True)
    if name=="section":
        for obj in objects:
            loc=obj.get("local_instance_xyz")
            if loc is not None:
                obj.hide_render=(loc[1]<.035)
            elif obj.get("role")=="sign" and not obj.get("photo_tracing"):
                obj.hide_render=True
            else:
                trim(obj,1,.025,True)
    if name in {"east_entry","lobby_stairs"}:
        for obj in objects:
            if obj.get("component_group") in {"glass","glass_door"}:
                result=remove_layer_faces(obj,"glass")
                if result:
                    changes.append(result)
    return saved,changes,mask


def neutral_backdrop(scene):
    scene.render.film_transparent=True
    nodegroup=bpy.data.node_groups.new("Review neutral matte", "CompositorNodeTree")
    nodegroup.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    origin=nodegroup.nodes.new("CompositorNodeRLayers")
    color=nodegroup.nodes.new("CompositorNodeRGB")
    color.outputs[0].default_value=(3.30,3.34,3.34,1.)
    over=nodegroup.nodes.new("CompositorNodeAlphaOver")
    output=nodegroup.nodes.new("NodeGroupOutput")
    nodegroup.links.new(color.outputs[0],over.inputs.get("Background") or over.inputs[1])
    nodegroup.links.new(origin.outputs["Image"],over.inputs.get("Foreground") or over.inputs[2])
    nodegroup.links.new(over.outputs[0], output.inputs["Image"])
    scene.compositing_node_group=nodegroup


def render(names,draft,lit):
    data=read("model.json")
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False)
    scene=bpy.data.scenes[data["scene"]]
    basis=tools.basis_of(data)
    all_objects=list(bpy.data.collections["Campus_Model"].all_objects)
    target=HERE/("取证暂存/灯光预览" if lit else "取证暂存/预览") if draft else VISUAL
    target.mkdir(parents=True,exist_ok=True)
    neutral=bpy.context.preferences.studio_lights.load(str(HERE/"验收中性灯.sl"),"STUDIO")
    if not lit:
        neutral_backdrop(scene)
    for name in names:
        if name not in cameras():
            raise KeyError(name)
        camera=bpy.data.objects[name]
        tools.pose_camera(camera,basis,name,cameras()[name])
        scene.camera=camera
        tools.style(scene)
        shade=scene.display.shading
        shade.studio_light=neutral.name
        shade.show_shadows=False
        shade.cavity_valley_factor=1.62
        shade.curvature_valley_factor=1.48
        shade.curvature_ridge_factor=1.18
        if not lit:
            scene.view_settings.look="AgX - Medium High Contrast"
            scene.view_settings.exposure=.10
        if name in ELEVATIONS or name=="section":
            shade.show_object_outline=True
            shade.object_outline_color=(.20,.204,.203)
        if name in ELEVATIONS or name in {"exterior","roof"}:
            shade.show_shadows=True
            shade.shadow_intensity=.36
            direct={"east": (1.,.47,.61),"west":(-1.,.55,.61),"north":(.54,1.,.62),"south":(-.54,-1.,.62)}
            u,v,z=direct.get(name,(.76,-.45,1.05))
            scene.display.light_direction=basis.to_3x3()@Vector((u,v,z)).normalized()
        if name.startswith("floor_"):
            shade.show_object_outline=True
            shade.object_outline_color=(.21,.214,.212)
            shade.cavity_ridge_factor=1.19
        scene.world.color=(.775,.789,.789)
        scene.render.resolution_x,scene.render.resolution_y=camera["size_px"]
        if draft:
            scene.render.resolution_percentage=55
            scene.display.render_aa="8"
        if lit:
            scene.render.engine="CYCLES"
            scene.cycles.device="CPU"
            scene.cycles.samples=12 if draft else 22
            scene.cycles.adaptive_threshold=.037
            scene.cycles.max_bounces=6
            scene.cycles.diffuse_bounces=3
            scene.cycles.use_denoising=True
            scene.world.use_nodes=True
            background=scene.world.node_tree.nodes.get("Background")
            background.inputs["Color"].default_value=(.84,.865,.875,1.)
            background.inputs["Strength"].default_value=.20
            scene.view_settings.exposure=-.92
            scene.view_settings.look="AgX - Medium High Contrast"
        state,projected,mask=prepare_projection(name,scene,basis,all_objects)
        try:
            scene.render.filepath=str(target/(name+".png"))
            bpy.ops.render.render(write_still=True)
        finally:
            for obj,old,new in reversed(projected):
                obj.data=old
                bpy.data.meshes.remove(new)
            for obj,prior in state.items():
                obj.hide_render=prior
            if mask:
                obj,mesh,materials=mask
                bpy.data.objects.remove(obj,do_unlink=True)
                bpy.data.meshes.remove(mesh)
                for m in materials:
                    bpy.data.materials.remove(m)
        print("Rendered",name,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","render"))
    p.add_argument("views",nargs="*")
    p.add_argument("--draft",action="store_true")
    p.add_argument("--lit",action="store_true")
    opts=p.parse_intermixed_args(sys.argv[sys.argv.index("--")+1:])
    if opts.action=="build":
        build()
    else:
        requested=opts.views or list(PRIMARY)
        if "all" in requested:
            requested=[*PRIMARY,*DETAIL]
        render(requested,opts.draft,opts.lit)


if __name__=="__main__":
    main()
