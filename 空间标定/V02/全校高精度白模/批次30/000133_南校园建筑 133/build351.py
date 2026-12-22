"""Save the world-positioned white model and the matching prepared campus asset."""

import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

import basis351 as b
import exterior351
import interior351
from mesh351 import Building
import site351
import stairs351


def write_json(name, data):
    path=b.HERE/name
    staged=path.with_suffix(path.suffix+".r03.tmp")
    staged.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    staged.replace(path)


def coordinates(points):
    return [tuple(round(v,7) for v in b.world(*p)) for p in points]


def routes(site, main, west):
    result=[]
    z1=b.LEVELS["L1"]
    b1=b.LEVELS["B1"]
    first_y=sum(stairs351.MAIN.first_lane)/2
    last_y=sum(stairs351.MAIN.next_lane)/2
    p=site["dorm"]

    def record(name,level,points,width=.27):
        result.append(dict(id=name,level=level,clearance_m=width,points=coordinates(points)))

    record("songyuan_to_residence_L1","L1",p+[(b.CORRIDOR_X,47.43,z1),(16.41,47.43,z1)])
    shop_interior=[(48.4,3.76,z1),(42.0,3.70,z1),(33.,3.63,z1),(23.57,3.63,z1),
                   (23.57,37.77,z1),(34.19,37.77,z1)]
    record("yuandong_to_supermarket_L1","L1",site["shop"]+shop_interior,.30)
    parcel = site["post"]+[(7.5,42.22,b1),(13.72,42.22,b1),(17.63,42.22,b1),(19.56,42.22,b1),
                         (19.56,30.00,b1),(19.56,23.44,b1),(25.43,23.44,b1),(25.43,first_y,b1)]
    record("songyuan_to_post_B1","B1",parcel)
    record("street_B1_to_sleeping_L1","L1",parcel+main["B1"]+[(25.43,last_y,z1),(21.12,last_y,z1)],.25)

    def base(points, z):
        return points+[(25.43,last_y,z),(25.43,first_y,z)]

    progressive=p+[(b.CORRIDOR_X,first_y,z1),(25.43,first_y,z1)]
    ascending=[("L1","L2"),("L2","L3"),("L3","L4"),("L4","L5"),("L5","L6"),
               ("L6","L7"),("L7","L8"),("L8","L9"),("L9","RF")]
    for lower,level in ascending:
        progressive+=main[lower]
        if level=="RF":
            record("songyuan_to_roof_service","RF",progressive+[(25.20,last_y,b.ROOF),(24.58,last_y,b.ROOF),
                                                                (23.55,last_y,b.ROOF),(22.36,last_y,b.ROOF)],.235)
            break
        z=b.LEVELS[level]
        points=progressive+[(23.98,last_y,z),(21.12,last_y,z),(21.12,47.43,z),(32.16,47.43,z)]
        record(f"songyuan_to_upper_{level}",level,points)
        progressive=base(progressive,z)

    alt=site["dorm"]+[(b.CORRIDOR_X,47.43,z1),(1.38,47.43,z1),(1.38,44.82,z1)]
    for lower in (f"L{i}" for i in range(1,9)):
        iz=int(lower[1:])+1
        level=f"L{iz}"
        z=b.LEVELS[level]
        alt+=west[lower]+[(3.3775,46.90,z)]
        if iz>=2:
            record(f"songyuan_west_stair_{level}",level,alt+[(10.04,47.43,z)],.22)
        alt += [(1.38,46.90,z),(1.38,44.82,z)]
    return result


def controls(building):
    definition = [
        ("L2/shell.northeast", (55.0,36.72,18.283)),
        ("L5/shell.south", (17.42,-1.22,27.133)),
        ("L1/floor", (0.0,58.0,b.LEVELS["L1"])),
        ("B1/floor", (b.BASEMENT_EAST,58.0,b.LEVELS["B1"])),
        ("roof/deck", (55.0,58.0,b.ROOF)),
    ]
    for suffix, local in definition:
        component=f"351/{suffix}"
        point=Vector(local)
        saved=building.objects[component].data
        vertex=min(saved.vertices,key=lambda v:(v.co-point).length_squared)
        if (vertex.co-point).length > .001:
            raise ValueError(f"Missing physical design control {suffix}, {tuple(vertex.co)} != {local}")
        yield dict(component_id=component,vertex_index=vertex.index,expected_xyz=b.world(*local))


def manifest(building, site, main, west):
    data={key:b.CAMPUS[key] for key in ("part_id","entity_id","geometry_revision","coordinates")}
    levels=[dict(id=k,floor_z_m=z,state="inferred",
                 source_ids=["AIR-2021","DESIGN-351", "POST-351" if k=="B1" else "DORM-351"])
            for k,z in b.LEVELS.items()]
    levels.append(dict(id="RF",floor_z_m=b.ROOF,state="inferred",use="roof_maintenance",
                       source_ids=["AIR-2021","LOC-351","DESIGN-351"]))
    building.room("RF-SERVICE","RF","屋面检修和设备","roof_maintenance")
    for suffix, obj in building.objects.items():
        role=obj.get("role")
        if suffix.startswith("351/roof/") and role=="equipment":
            obj["room_id"]="RF-SERVICE"
    index={item["id"]:item for item in building.rooms}
    for component, obj in building.objects.items():
        if obj.get("room_id"):
            index[obj["room_id"]]["fixture_ids"].append(component)
    room_routes=[dict(room_id=item["room_id"],level=item["level"],clearance_m=item["clearance_m"],
                      points=coordinates(item["points_local"])) for item in building.room_routes]

    data.update(name="东北区 351 栋",display_revision=b.REVISION,
                scene=building.scene.name,collection="Campus_Model",
                scene_collections=[building.outside.name,building.inside.name],
                levels=levels, rooms=building.rooms, room_routes=room_routes,
                control_points=list(controls(building)), paths=routes(site,main,west),
                site_contacts=[dict(id=key,xyz=coordinates([p])[0]) for key,p in site["contacts"].items()],
                footprint_v01=[b.world(*p) for p in (*b.OUTLINE,b.OUTLINE[0])],
                basement_candidate_v01=[b.world(*p) for p in (*b.BASEMENT,b.BASEMENT[0])],
                design_local=dict(origin_xy=b.ORIGIN,east=b.AXIS,north=b.NORTH),
                frozen_roof_z_m=b.CAMPUS["display_roof_z_m"], proposal_roof_z_m=b.ROOF,
                site_integration="site_handoff.geojson",
                history={"elevator":"documented 2020 addition","retail_m2":1199.36,
                         "postal_m2":300.0,"water_service_m2":115.50},
                limits="工程候选。开间、入口点位、层面高程、室内分室、下层边界和设备落位待实测。")
    write_json("model.json",data)


def camera(building,name,eye,focus,*,lens=38.,ortho=None):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    building.lights.objects.link(obj)
    obj.location=b.world(*eye)
    obj.rotation_euler=(Vector(b.world(*focus))-obj.location).to_track_quat("-Z","Y").to_euler()
    data.lens=lens
    data.clip_start=.025
    data.clip_end=680.
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=ortho
    return obj


def lighting(building):
    scene=building.scene
    sky=bpy.data.worlds.new("351 · 广州侧天光")
    sky.use_nodes=True
    sky.color=(.67,.70,.72)
    bg=sky.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.66,.78,.92,1)
    bg.inputs[1].default_value=.46
    scene.world=sky
    source=bpy.data.lights.new("351 · 校道日光","SUN")
    source.energy=2.43
    source.angle=radians(7.0)
    sun=bpy.data.objects.new(source.name,source)
    building.lights.objects.link(sun)
    sun.location=b.world(-43,-28,77)
    sun.rotation_euler=(Vector(b.world(29,29,18))-sun.location).to_track_quat("-Z","Y").to_euler()

    for name,position,energy,size,color in (
        ("超市迎门",(48.,3.80,17.88),298.,6.,(1.0,.92,.78)),
        ("商厅采光",(34.1,41.8,17.90),409.,9.,(.81,.91,1.0)),
        ("快递货架",(7.1,44.0,14.91),290.,6.,(1.0,.93,.83)),
        ("宿舍陈设",(11.37,53.21,20.78),117.,3.3,(.92,.96,1.0)),
    ):
        light=bpy.data.lights.new("351 · "+name,"AREA")
        light.shape="DISK"
        light.energy=energy
        light.size=size
        light.color=color
        obj=bpy.data.objects.new(light.name,light)
        building.lights.objects.link(obj)
        obj.location=b.world(*position)


def setup(building):
    scene=building.scene
    scene.name="东北区 351 栋"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.0
    scene["coordinate_frame"]="V01 EPSG:32649 offsets, EGM2008 display, metres"
    scene["display_revision"]=b.REVISION
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.resolution_x=1180
    scene.render.resolution_y=790
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard"
    scene.display.render_aa="8"
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.studio_light="paint.sl"
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.16
    shading.cavity_valley_factor=1.33
    shading.curvature_ridge_factor=1.14
    shading.curvature_valley_factor=1.13
    shading.show_object_outline=False
    shading.background_type="WORLD"
    lighting(building)
    scene.camera=camera(building,"351 · 西南低空",(-62.,-48.,66.),(26.,28.,26.),lens=36)
    camera(building,"351 · 园东路迎超市",(67.72,1.71,16.18),(55.,3.78,16.82),lens=25)
    camera(building,"351 · 松园路宿舍步口",(16.5,-11.2,15.93),(21.48,-1.24,16.55),lens=25)
    camera(building,"351 · 快递低侧入口",(-10.4,39.91,14.38),(-.13,42.28,14.50),lens=29)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.clip_end=680
                view=space.region_3d
                view.view_location=b.world(27,29,25)
                view.view_distance=90
                view.view_rotation=scene.camera.rotation_euler.to_quaternion()
                view.view_perspective="PERSP"


def save(name):
    bpy.context.preferences.filepaths.save_version=0
    path=b.HERE/name
    staged=path.with_name(".r03-"+path.name)
    result=bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"Unable to save {name}")
    staged.replace(path)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data=json.loads((b.HERE/"mesh_preparation.json").read_text(encoding="utf-8"))
    building=Building()
    print("351 site",flush=True)
    site=site351.build(building,data)
    print("351 shell",flush=True)
    exterior351.build(building,data)
    print("351 stairs and rooms",flush=True)
    main,west=stairs351.build(building)
    interior351.build(building,data)
    setup(building)
    manifest(building,site,main,west)
    for font in tuple(bpy.data.fonts):
        if font.filepath.endswith("msyh.ttc"):
            bpy.data.fonts.remove(font,do_unlink=True)
    bpy.context.view_layer.update()
    counts=len(building.objects),len(building.rooms)
    print("351 geometry and rooms",counts,flush=True)
    save("model.blend")
    building.site_color()
    for mat in tuple(bpy.data.materials):
        if mat.users==0:
            bpy.data.materials.remove(mat)
    building.scene["surface_finish"]="Procedural scene PBR. Building groups are located in V01 metres."
    building.scene.render.engine="CYCLES"
    building.scene.cycles.device="CPU"
    building.scene.cycles.samples=24
    building.scene.cycles.use_denoising=True
    building.scene.view_settings.view_transform="AgX"
    save("scene.blend")


if __name__ == "__main__":
    build()
