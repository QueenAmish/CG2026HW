"""Generate editable V01-world white and scene-finish files for 219."""

import json
import os
import sys
from math import ceil, radians
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import basis219 as b
import exterior219 as exterior
import fixtures219 as fixtures
import interior219 as interior
from geometry219 import Building, material
from site219 import WEST_DOOR, Ground


def clip_plane(vertices, axis, value, greater):
    output = []
    for a, c in zip(vertices, vertices[1:] + vertices[:1]):
        keep_a = (a[axis] >= value) if greater else (a[axis] <= value)
        keep_c = (c[axis] >= value) if greater else (c[axis] <= value)
        if keep_a:
            output.append(a)
        if keep_a != keep_c:
            t = (value - a[axis]) / (c[axis] - a[axis])
            output.append(tuple(a[i] + t * (c[i] - a[i]) for i in range(3)))
    return output


def add_terrain_context(collection, ground):
    """Keep the frozen surface outside the display patch in the standalone scene."""
    vertices, faces = [], []
    bounds = ([(0,b.X_SITE[0],False)], [(0,b.X_SITE[1],True)],
              [(0,b.X_SITE[0],True),(0,b.X_SITE[1],False),(1,b.Y_SITE[0],False)],
              [(0,b.X_SITE[0],True),(0,b.X_SITE[1],False),(1,b.Y_SITE[1],True)])
    for tri in ground.frozen_faces:
        points = [ground.frozen_vertices[i] for i in tri]
        for band in bounds:
            polygon = points
            for axis, value, sign in band:
                polygon = clip_plane(polygon,axis,value,sign)
                if not polygon:
                    break
            if len(polygon) < 3:
                continue
            signed_area = sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(polygon,polygon[1:]+polygon[:1]))
            if abs(signed_area) < 1e-9:
                continue
            if signed_area < 0:
                polygon.reverse()
            offset = len(vertices)
            vertices.extend(b.world(*point) for point in polygon)
            faces.append(tuple(range(offset,len(vertices))))
    mesh = bpy.data.meshes.new("冻结地表 · 补片以外")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material("ground"))
    for face in mesh.polygons:
        face.use_smooth=True
    obj = bpy.data.objects.new("冻结地表 · 独立校对背景",mesh)
    obj["local_reference"] = "V01/校园显示地形"
    collection.objects.link(obj)


def camera(collection,name,eye,target, *, length=None, scale=None):
    data=bpy.data.cameras.new(name)
    data.clip_start=.035
    data.clip_end=520
    if scale:
        data.type="ORTHO"
        data.ortho_scale=scale
    elif length:
        data.lens=length
    obj=bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    obj.location=b.world(*eye)
    obj.rotation_euler=(Vector(b.world(*target))-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


def light(collection,name,kind,eye,power, *, target=None,size=None):
    data=bpy.data.lights.new(name,kind)
    data.energy=power
    if kind=="AREA":
        data.shape="DISK"
        data.size=size
    elif kind=="SUN":
        data.angle=radians(9)
    obj=bpy.data.objects.new(name,data)
    obj.location=b.world(*eye)
    if target:
        obj.rotation_euler=(Vector(b.world(*target))-obj.location).to_track_quat('-Z','Y').to_euler()
    collection.objects.link(obj)


def setup_scene(building,ground):
    scene=building.scene
    scene.name="219 拖曳水池"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene.world=bpy.data.worlds.new("219 · neutral sky")
    bg=scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.74,.80,.91,1)
    bg.inputs[1].default_value=.43
    scene.world.color=(.46,.47,.48)
    scene["display_revision"]="B29-219-R01"
    scene["coordinate_frame"]="EPSG:32649/V01 + EGM2008 display, metre"
    collection=bpy.data.collections.new("219 · 相机、照明、冻结地表对照")
    scene.collection.children.link(collection)
    add_terrain_context(collection,ground)
    scene.camera=camera(collection,"219 · 北向低空长厅",(238,47,35.4),(166,-1.2,18.9),length=25)
    camera(collection,"219 · 东侧行走入门",(217.8,7.05,18.10),(210.8,.5,17.99),length=28)
    camera(collection,"219 · 通长试验池",(211.55,-4.17,18.02),(164.0,-.12,18.65),length=24)
    light(collection,"219 · 校园天光","SUN",(224,65,82),2.8,target=(161,0,13))
    for index, u in enumerate(range(15,209,11)):
        for v in (-1.96,1.96):
            light(collection,f"219 · 池边吊灯补光 {index} {v:+}","AREA",(u,v,20.60),185,
                  target=(u,v,16),size=1.4)
    render=scene.render
    render.image_settings.file_format="PNG"
    render.resolution_x=1280
    render.resolution_y=720
    render.resolution_percentage=100
    render.engine="BLENDER_WORKBENCH"
    render.film_transparent=False
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.studio_light="paint.sl"
    shading.studiolight_rotate_z=.35
    shading.color_type="MATERIAL"
    shading.show_shadows=False
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.19
    shading.cavity_valley_factor=1.36
    shading.curvature_ridge_factor=1.17
    shading.curvature_valley_factor=1.08
    shading.show_object_outline=False
    shading.background_type="WORLD"
    scene.display.render_aa="16"
    scene.view_settings.view_transform="Standard"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view=area.spaces.active.region_3d
                view.view_location=b.world(189,0,17.8)
                view.view_distance=54
                view.view_rotation=scene.camera.rotation_euler.to_quaternion()
                view.view_perspective="PERSP"


def sample_line(points, spacing, elevation):
    result=[]
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        n=max(1,ceil(((x1-x0)**2+(y1-y0)**2)**.5/spacing))
        for i in range(n):
            x,y=x0+(x1-x0)*i/n,y0+(y1-y0)*i/n
            result.append((x,y,elevation(x,y)))
    result.append((*points[-1],elevation(*points[-1])))
    return result


def coordinate_controls(building):
    choices=[("wall.hall.north",(b.JOIN,b.NORTH,b.WALL_FOOT)),
             ("wall.hall.east",(b.EAST,b.NORTH-b.WALL,b.WALL_FOOT)),
             ("roof.hall.sheet",(b.ROOF_END,0.0,b.RIDGE)),
             ("floor.annex",(b.WEST+b.WALL,b.SOUTH+b.WALL,b.FLOOR)),
             ("pool.basin-floor",(b.DEEP_END,b.POOL_EDGE,b.SHALLOW_Z))]
    for key, point in choices:
        component=f"219/{key}"
        obj=building.objects[component]
        vtx=min(obj.data.vertices, key=lambda vertex:(vertex.co-Vector(point)).length_squared)
        if (vtx.co-Vector(point)).length>.002:
            raise ValueError(f"Design control not found in mesh {key} {point}")
        yield {"component_id":component,"vertex_index":vtx.index,"expected_xyz":b.world(*point)}


def write_manifest(building,ground,site,west_steps):
    house=[("L1-TANK","拖曳水池长厅","research","documented"),
           ("L1-STAGE","东端装配与竞赛准备区","lab_staging","photo_estimated"),
           ("L1-CONTROL","西端控制间","control","inferred"),
           ("L1-SERVICE","西端维护间","mechanical","inferred")]
    rooms=[{"id":room,"level":"L1","name":name,"use":use,"state":state,
            "fixture_ids":[key for key, obj in building.objects.items() if obj.get("room_id")==room]}
           for room,name,use,state in house]
    road_to_entry=sample_line([(217.55,8.69),(217.55,b.ENTRY_Y),(b.EAST+.045,b.ENTRY_Y)],.8,ground.at)
    road_to_entry.append((b.EAST-.035,b.ENTRY_Y,b.FLOOR))

    def along_deck(points):
        return sample_line(points,2.75,lambda _u,_v:b.FLOOR)

    west_north=road_to_entry+along_deck([(211.26,b.ENTRY_Y),(211.26,4.02),(4.462,4.02),
                                          (4.462,exterior.WEST_CONTROL_DOOR),(1.42,exterior.WEST_CONTROL_DOOR)])
    west_south=road_to_entry+along_deck([(211.26,b.ENTRY_Y),(211.26,-4.12),(4.462,-4.12),
                                          (4.462,exterior.WEST_HALL_SERVICE_DOOR),(1.44,exterior.WEST_HALL_SERVICE_DOOR)])
    from_west=west_steps+along_deck([(b.WEST+.11,WEST_DOOR),(1.52,WEST_DOOR)])
    platform_y=2.45
    to_station=road_to_entry+along_deck([(211.25,b.ENTRY_Y),(211.25,platform_y),(210.65,platform_y)])
    station_steps=[(b.POOL_END+.18+(k+.51)*.276,platform_y,17.18-.185*k) for k in (3,2,1,0)]
    to_station.extend([*station_steps,(b.POOL_END-.44,platform_y,17.18)])

    routes=[("east-campus-road-north-deck-control",west_north,.26), ("east-campus-road-south-deck-service",west_south,.26),
            ("west-exterior-steps-to-service",from_west,.24), ("east-campus-road-to-shallow-working-platform",to_station,.24)]
    paths=[{"id":key,"level":"L1","points":[b.world(*point) for point in points],"clearance_m":width}
           for key,points,width in routes]
    samples=[("west-south",b.WEST-.13,b.SOUTH-.13),("west-north",b.WEST-.13,b.ANNEX_NORTH+.13),
             ("annex-return",b.JOIN-.12,b.ANNEX_NORTH+.13),("north-west",b.JOIN+.14,b.NORTH+.13),
             ("east-south",b.EAST+.12,b.SOUTH-.12),("east-north",b.EAST+.12,b.NORTH+.13),
             ("east-landing",b.EAST+.17,b.ENTRY_Y), ("north-walk-end",217.55,8.69),
             ("west-stair-toe",west_steps[0][0],WEST_DOOR)]
    for i, u in enumerate((35.,82.,111.,164.,203.)):
        samples.extend([(f"north-{i+1}",u,b.NORTH+.12),(f"south-{i+1}",u,b.SOUTH-.12)])
    contacts=[{"id":key,"xyz":b.world(u,v,ground.at(u,v))} for key,u,v in samples]
    record={key:b.INPUT[key] for key in ("part_id","entity_id","geometry_revision","coordinates")}
    record.update({"display_revision":"B29-219-R01","name":"219栋 南校园拖曳水池","scene":building.scene.name,
                   "collection":"Campus_Model","pbr_library_collections":[building.outside.name,building.inside.name],
                   "levels":[{"id":"L1","floor_z_m":b.FLOOR,"state":"inferred","source_ids":["HALL-2024","V01-SITE-219"]}],
                   "rooms":rooms,"control_points":list(coordinate_controls(building)),"paths":paths,"site_contacts":contacts,
                   "site_display":site,"wall_plan_world_xy":[b.world(*pt) for pt in b.WALL_RING],
                   "axis_local":{"origin_xy":b.ORIGIN,"east_axis_xy":b.AXIS},
                   "design_dimensions":{
                       "length_m":round(b.EAST-b.WEST,3),"main_length_m":round(b.EAST-b.JOIN,3),
                       "width_m":round(b.NORTH-b.SOUTH,3),"eave_display_H_m":b.EAVE,"ridge_display_H_m":b.RIDGE,
                       "tank_length_m":round(b.POOL_END-b.POOL_BEGIN,3),"tank_width_m":b.POOL_EDGE*2,
                       "deep_length_m":100,"deep_height_m":3.30,"shallow_length_m":104,"shallow_height_m":.80,
                       "tank_water_display_H_m":b.WATER_Z,"rail_top_display_H_m":b.RAIL_TOP,
                       "deep_end_direction":{"value":"west","state":"inferred"},
                       "main_entry_direction":{"value":"east","state":"inferred"},
                   }})
    output=b.ROOT/"model.json"
    output.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def save(name):
    target=b.ROOT/name
    staged=target.with_suffix(".next.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(staged), compress=True)
    os.replace(staged,target)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    building=Building()
    ground=Ground()
    changes=ground.create_patch(building)
    steps=ground.west_steps(building)
    exterior.walls(building)
    exterior.annex(building)
    exterior.roof(building,ground)
    interior.floors(building)
    interior.tank(building)
    interior.carriage(building)
    interior.steel_platforms(building)
    interior.wave_systems(building)
    interior.rafters(building)
    fixtures.control_room(building)
    fixtures.service_room(building)
    fixtures.staging(building)
    setup_scene(building,ground)
    bpy.context.view_layer.update()
    write_manifest(building,ground,changes,steps)
    save("model.blend")
    for obj in building.scene.objects:
        if obj.type == "MESH":
            for slot in obj.material_slots:
                slot.material=material(slot.material["finish_key"],scene_finish=True)
    scene=building.scene
    scene.render.engine="CYCLES"
    scene.cycles.samples=16
    scene.cycles.use_denoising=True
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.25
    save("scene.blend")
    print(f"Built {len(building.objects)} components and {len(building.supports)} support meshes.",flush=True)


if __name__ == "__main__":
    main()
