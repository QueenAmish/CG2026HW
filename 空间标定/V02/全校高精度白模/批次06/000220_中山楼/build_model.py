"""Create the editable 474 Blender file and render its diagnostics from that saved file."""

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
PREVIOUS=HERE.parents[1]/"批次05/000135_梁銶琚堂"
spec=importlib.util.spec_from_file_location("review_geometry_helpers",PREVIOUS/"build_model.py")
shared=importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
tools=shared.tools
ELEVATIONS=("east","west","north","south")
PRIMARY=(*ELEVATIONS,"exterior","wall_site","section","interior",*(f"floor_L{i}" for i in range(1,8)))
DETAIL=("roof","clocktower","portal","north_steps","north_threshold","south_steps","courtyard","entry_section","usc_pods",
        "usc_print","south_cad_office","north_core_stairs","staff4","conference6","newsroom7")
LEVELS={f"L{i}":z for i,z in enumerate((17.58,21.19,24.62,28.03,31.42,34.81,38.10),1)}
PLAN_REVIEW={
    "wall":.246,"fine":.32,"lining_cut":.272,"lining":.52,
    "trim":.565,"stone":.525,"floor":.83,"glass":.44,"metal":.27,
    "shadow":.24,"seat_shell":.605,"seat_pad":.71,"seat_metal":.335,"desk":.54,
    "ground":.79,"reveal":.51,"paver":.83,"canopy":.53,"porcelain":.92,
}
EAST_REVIEW={
    "wall":.78,"fine":.91,"trim":.91,"stone":.57,"glass":.24,"metal":.405,"shadow":.235,
    "lining_cut":.59,"reveal":.43,"roof":.52,"canopy":.83,"road":.59,"paver":.76,
}
NORTH_REVIEW={
    "wall":.79,"fine":.90,"trim":.91,"stone":.61,"metal":.35,"glass":.38,"floor":.69,
    "lining_cut":.57,"reveal":.45,"shadow":.23,
}


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def cameras():
    res=(1700,1210)
    near=(1540,1030)
    out={
        "east":((132.,1.8,35.85),(0.,1.8,35.85),66.,res,None),
        "west":((-134.,1.8,35.85),(0.,1.8,35.85),67.5,res,None),
        "north":((-4.83,132.,34.69),(-4.83,0.,34.69),70.1,res,None),
        "south":((-4.83,-132.,34.69),(-4.83,0.,34.69),70.1,res,None),
        "exterior":((113.,-84.,63.),(-6.,1.8,33.2),93.1,(1750,1180),None),
        "wall_site":((44.,-10.55,23.07),(27.35,-2.77,19.08),24.74,near,None),
        "section":((-96.,-22.,67.),(6.1,1.3,34.35),80.6,(1740,1210),None),
        "interior":((-.88,25.38,19.22),(2.62,30.02,18.94),None,near,16.35),
        "roof":((-83.0,81.,103.),(-5.05,2.3,33.9),89.,(1690,1240),None),
        "clocktower":((63.5,-4.15,58.45),(22.7,2.29,48.84),19.1,(1370,1190),None),
        "portal":((50.3,4.72,22.76),(28.7,1.83,21.1),24.7,near,None),
        "north_steps":((4.04,51.61,25.7),(-5.02,34.31,18.25),23.2,near,None),
        "north_threshold":((-2.87,36.31,19.46),(-5.88,31.15,18.39),None,near,21.6),
        "south_steps":((12.31,-49.25,22.9),(1.0,-28.87,18.67),21.9,near,None),
        "courtyard":((-64.,8.2,31.5),(3.4,1.43,24.4),52.8,near,None),
        "entry_section":((38.,-44.,36.5),(24.35,3.01,19.6),25.35,near,None),
        "usc_pods":((-26.2,27.22,18.99),(-22.58,30.53,18.58),None,near,17.5),
        "usc_print":((-20.13,27.09,19.15),(-12.51,31.02,18.76),None,near,17.9),
        "south_cad_office":((-32.74,-22.32,19.27),(-26.01,-26.26,18.96),None,near,15.9),
        "north_core_stairs":((-34.23,30.75,24.62),(-30.45,27.89,22.85),9.79,near,None),
        "staff4":((-25.81,26.54,29.62),(-18.79,29.42,29.01),None,near,16.5),
        "conference6":((-25.83,26.65,36.44),(-18.10,29.39,35.97),None,near,16.7),
        "newsroom7":((-25.6,26.58,39.76),(-18.33,29.50,39.31),None,near,16.3),
    }
    for level,z in LEVELS.items():
        out[f"floor_{level}"]=((-3.94,2.,z+91.),(-3.94,2.,z),73.9,(1660,1520),None)
    return out


def studio(scene):
    tools.style(scene)
    neutral=bpy.context.preferences.studio_lights.load(str(PREVIOUS/"验收中性灯.sl"),"STUDIO")
    shade=scene.display.shading
    shade.studio_light=neutral.name
    shade.show_shadows=False
    shade.cavity_valley_factor=1.43
    shade.curvature_valley_factor=1.27
    shade.curvature_ridge_factor=1.20
    scene.world.color=(.747,.756,.769)
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=.06
    return shade


def bind(obj,row,data):
    tools.attributes(obj,dict(row,extras=row.get("extra",{})),data)
    obj["display_layer"]="474 Zhongshan building editable display preview"
    obj["building_number"]=474
    obj["component_group"]=row.get("group","")
    if row.get("xyz") is not None:
        obj["local_instance_xyz"]=row["xyz"]
        obj["fixture_prototype"]=row["prototype"]


def smooth_rounded_mesh(mesh):
    mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(29.))


def build():
    data=read("model.json")
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as source:
        raw=json.load(source)
    if raw["part_id"]!=data["part_id"]:
        raise ValueError("Payload part_id does not match the project manifest")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=data["scene"]
    scene.world=bpy.data.worlds.new("Neutral daylight background")
    scene["part_id"]=data["part_id"]
    scene["geometry_revision"]=data["geometry_revision"]
    scene["campus_number"]=474
    scene["world_crs"]="EPSG:32649 translated to V01"
    scene["display_vertical_reference"]="EGM2008 reference, H0=0 m, unapproved"
    scene["display_status"]="independent_preview_without_measured_building_heights"
    scene["floor_count_above_grade"]=7
    studio(scene)
    basis=tools.basis_of(data)
    materials=tools.colors(raw["palette"])
    collection=bpy.data.collections.new("Campus_Model")
    scene.collection.children.link(collection)
    collection["building_number"]=474
    collection["part_id"]=data["part_id"]
    collection["revision"]=data["geometry_revision"]
    labels={"site":"01_Site_and_Approaches","shell":"02_C_Shell_and_Clock_Tower",
            **{level:f"{i+2:02d}_{level}_Floors_Stairs_and_Rooms" for i,level in enumerate(LEVELS,1)}}
    groups={}
    furniture={}
    for key,note in labels.items():
        group=bpy.data.collections.new(note)
        collection.children.link(group)
        groups[key]=group
        if key in LEVELS:
            fitted=bpy.data.collections.new(key+"_Removable_Furniture_and_Equipment")
            group.children.link(fitted)
            furniture[key]=fitted
    for row in raw["objects"]:
        geo=shared.mesh_data(row["id"],row,materials)
        if row["group"] in {"curved_acoustic_pod_seat","floor_mounted_stationary_cycle"}:
            smooth_rounded_mesh(geo)
        obj=bpy.data.objects.new(row["id"],geo)
        tagged=row["role"] in {"furniture","equipment","fixture","light"} and row["room"]
        group=furniture[row["level"]] if tagged else groups[row["level"]]
        group.objects.link(obj)
        obj.matrix_world=basis
        bind(obj,row,data)
    presets={key:shared.mesh_data(key,info,materials) for key,info in raw["instanced_meshes"].items()}
    for m in presets.values():
        smooth_rounded_mesh(m)
    for row in raw["instances"]:
        obj=bpy.data.objects.new(row["id"],presets[row["prototype"]])
        furniture[row["level"]].objects.link(obj)
        obj.matrix_world=basis@Matrix.Translation(row["xyz"])@Matrix.Rotation(row["angle"],4,"Z")
        bind(obj,row,data)
    data["signs"]=[dict(row,font_height_m=row["height_m"]) for row in data["signs"]]
    tools.signage(groups,basis,materials,data)
    cameras_group=bpy.data.collections.new("Review_Photography")
    scene.collection.children.link(cameras_group)
    for key,view in cameras().items():
        tools.add_camera(cameras_group,basis,key,view)
    scene.camera=bpy.data.objects["exterior"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.clip_end=6000.
                space.region_3d.view_distance=91.7
                space.region_3d.view_location=basis@Vector((-2.03,2.15,30.1))
                space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                space.overlay.show_floor=False
                space.shading.color_type="MATERIAL"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
    print(f"Saved {len(raw['objects'])} editable assemblies and {len(raw['instances'])} linked chair fixtures",flush=True)


def elevation_datum(scene,basis,view):
    """Show terrain on structural elevations with floor-level cut-off masks."""
    building=bpy.data.collections["Campus_Model"]
    vertices,faces=[],[]
    for obj in building.all_objects:
        if obj.get("walk_role")!="support" or obj.get("level_id")!="site":
            continue
        start=len(vertices)
        vertices.extend(tuple(v.co) for v in obj.data.vertices)
        faces.extend([tuple(start+j for j in p.vertices) for p in obj.data.polygons])
    tree=BVHTree.FromPolygons(vertices,faces)
    north_south=view in ("north","south")
    positive=view in ("north","east")
    plane=37.8 if north_south else 33.63 if positive else -40.8
    plane=plane if positive or not north_south else -33.7
    coords=[];polys=[]
    start,end=(-46.0,46.7) if north_south else (-42.9,44.8)
    for slot in range(233):
        q=start+(end-start)*slot/232
        u,v=(q,plane) if north_south else (plane,q)
        hit=tree.ray_cast(Vector((u,v,22.)),Vector((0.,0.,-1.)),15.)[0]
        if hit is None:
            continue
        far=74 if positive else -74
        x,y=(q,far) if north_south else (far,q)
        z=hit.z-.07
        k=len(coords)
        coords.extend([(x,y,z-.90),(x,y,z),(x,y,z+.019)])
        if k>0:
            polys.extend([(k-3,k,k+1,k-2),(k-2,k+1,k+2,k-1)])
    obj_data=bpy.data.meshes.new("Temporary elevation grade slice")
    obj_data.from_pydata(coords,[],polys)
    for tag,tone in (("elevation grade neutral",.72),("trace",.535)):
        m=bpy.data.materials.new(tag)
        m.diffuse_color=(tone,tone,tone,1.)
        obj_data.materials.append(m)
    for i,p in enumerate(obj_data.polygons):
        p.material_index=i%2
    obj=bpy.data.objects.new(obj_data.name,obj_data)
    scene.collection.objects.link(obj)
    obj.matrix_world=basis
    return obj,obj_data,list(obj_data.materials)


def local_bound(obj,basis_inverse,axis):
    if obj.get("local_instance_xyz") is None and obj.get("role")!="sign":
        return [point[axis] for point in obj.bound_box]
    trans=basis_inverse@obj.matrix_world
    return [(trans@Vector(v))[axis] for v in obj.bound_box]


def prepare(view,scene,basis,objects):
    original={obj:obj.hide_render for obj in objects}
    modified=[]
    temporary=None
    inv=basis.inverted()
    face_fill=bpy.data.materials.get("Neutral section plane")
    if face_fill is None:
        face_fill=bpy.data.materials.new("Neutral section plane")
    face_fill.diffuse_color=(.19,.198,.204,1.) if view.startswith("floor_") else (.522,.526,.524,1.)
    def cut(obj,axis,datum,retain_high):
        if obj.get("local_instance_xyz") is not None or obj.get("role")=="sign":
            ext=local_bound(obj,inv,axis)
            if retain_high and min(ext)<datum or not retain_high and max(ext)>datum:
                obj.hide_render=True
            return
        item=tools.cut_object(obj,axis,datum,retain_high)
        if item:
            modified.append(item)
            if obj.get("role") in {"wall","floor","stair"}:
                m=item[2]
                m.materials.append(face_fill)
                index=len(m.materials)-1
                for poly in m.polygons:
                    if all(abs(m.vertices[i].co[axis]-datum)<.00030 for i in poly.vertices):
                        poly.material_index=index
    if view in ELEVATIONS:
        temporary=elevation_datum(scene,basis,view)
        for o in objects:
            if o.get("component_id")=="site.context":
                o.hide_render=True
    elif view.startswith("floor_"):
        level=view[6:]
        z=LEVELS[level]
        prior=f"L{int(level[1:])-1}"
        for o in objects:
            group=o.get("component_group")
            key=o.get("level_id")
            if key==prior and group in {"stair_structure","stair_railing"}:
                cut(o,2,z-1.16,True)
                if not o.hide_render:
                    cut(o,2,z+.88,False)
                continue
            if key not in {"shell",level} or group in {"roof","tower","interior_lighting"} or o.get("role")=="light":
                o.hide_render=True
                continue
            if key=="shell":
                cut(o,2,z+1.52,False)
                if not o.hide_render:
                    cut(o,2,z-.259,True)
            elif group in {"slab","partition","stair_partition","interior_elevator"}:
                cut(o,2,z+1.54,False)
    elif view=="section":
        for o in objects:
            cut(o,0,14.48,True)
    elif view=="entry_section":
        for o in objects:
            cut(o,1,1.58,True)
    elif view=="north_core_stairs":
        for o in objects:
            if o.get("level_id") not in {"L1","L2","L3"}:
                o.hide_render=True
                continue
            cut(o,0,-34.69,True)
            if not o.hide_render:
                cut(o,0,-27.56,False)
            if not o.hide_render:
                cut(o,1,24.37,True)
    elif view in {"interior","usc_pods","usc_print","south_cad_office","staff4","conference6","newsroom7"}:
        for o in objects:
            if o.get("role")=="window" and o.get("level_id")=="shell":
                change=shared.remove_layer_faces(o,"glass")
                if change:
                    modified.append(change)
    return original,modified,temporary


def review_palette(view):
    """Apply neutral review contrast to this render only."""
    if view.startswith("floor_"):
        profile=PLAN_REVIEW
    elif view=="east":
        profile=EAST_REVIEW
    elif view in ("north_steps","north_threshold"):
        profile=NORTH_REVIEW
    else:
        return {}
    states={}
    for name,tone in profile.items():
        material=bpy.data.materials.get(name)
        if material:
            states[material]=tuple(material.diffuse_color)
            material.diffuse_color=(tone,tone,tone,1.)
    return states


def render(views,draft):
    data=read("model.json")
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False)
    scene=bpy.data.scenes[data["scene"]]
    basis=tools.basis_of(data)
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    output=HERE/("取证暂存/验证摄影" if draft else "visual")
    output.mkdir(parents=True,exist_ok=True)
    shade=studio(scene)
    shared.neutral_backdrop(scene)
    for name in views:
        # Restore the evaluated bounds of the uncut geometry before the next view.
        bpy.context.view_layer.update()
        camera=bpy.data.objects.get(name)
        if camera is None:
            # New review cameras can inspect the archived scene without saving over it.
            tools.add_camera(bpy.data.collections["Review_Photography"],basis,name,cameras()[name])
            camera=bpy.data.objects[name]
        scene.camera=camera
        tools.pose_camera(scene.camera,basis,name,cameras()[name])
        scene.render.resolution_x,scene.render.resolution_y=scene.camera["size_px"]
        if draft:
            scene.render.resolution_percentage=47
            scene.display.render_aa="8"
        shadow=name in ("exterior","roof","courtyard","wall_site","clocktower","north_steps","south_steps","portal")
        shade.show_shadows=shadow
        shade.show_object_outline=name in ELEVATIONS or name.startswith("floor_") or name.endswith("section")
        shade.object_outline_color=(.09,.10,.105) if name.startswith("floor_") or name=="east" else (.23,.234,.237)
        tone_before=review_palette(name)
        shade.shadow_intensity=.315
        if shadow:
            scene.display.light_direction=(basis.to_3x3()@Vector((.70,-.52,1.))).normalized()
        state,clipped,temporary=prepare(name,scene,basis,objects)
        try:
            scene.render.filepath=str(output/(name+".png"))
            bpy.ops.render.render(write_still=True)
        finally:
            for obj,old,new in reversed(clipped):
                obj.data=old
                bpy.data.meshes.remove(new)
            for obj,before in state.items():
                obj.hide_render=before
            for material,initial in tone_before.items():
                material.diffuse_color=initial
            if temporary:
                obj,mesh,mats=temporary
                bpy.data.objects.remove(obj,do_unlink=True)
                bpy.data.meshes.remove(mesh)
                for m in mats:
                    bpy.data.materials.remove(m)
        print("Rendered",name,flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("build","render"))
    cli.add_argument("views",nargs="*")
    cli.add_argument("--draft",action="store_true")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        build()
    else:
        views=PRIMARY+DETAIL if not args.views or args.views==["all"] else args.views
        render(views,args.draft)


if __name__=="__main__":
    main()
