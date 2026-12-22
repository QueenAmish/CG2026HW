"""Solar environment and light rigs for tiled, daylight and windowed rooms."""
import math
import bpy
from mathutils import Vector

from scene_io import CONFIG
from site_materials import connect, node


def set_environment(scene, parent, config):
    world = bpy.data.worlds.new("广州 · 早间散射天光")
    world.use_nodes = True
    tree = world.node_tree
    sky = node(tree,"ShaderNodeTexSky","晴天多重散射",(-710,60))
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    elevation = math.radians(config["sun_elevation_deg"])
    bearing = math.radians(config["sun_from_north_deg"])
    sky.sun_elevation,sky.sun_rotation = elevation, math.pi-bearing
    sky.altitude=20.
    sky.air_density=1.13
    sky.aerosol_density=1.35
    sky.ozone_density=1.
    ambient=tree.nodes.get("Background")
    ambient.location=(-85,80)
    ambient.inputs[1].default_value=config["sky_strength"]
    # Give the finite crop an atmospheric horizon without increasing indirect lighting.
    ray=node(tree,"ShaderNodeLightPath","背景观察方向",(-750,-215))
    horizon=node(tree,"ShaderNodeMixRGB","远处空气色 · 相机光线",(-390,60))
    horizon.blend_type="LIGHTEN"
    connect(tree,horizon.inputs[0],ray.outputs["Is Camera Ray"])
    connect(tree,horizon.inputs[1],sky.outputs["Color"])
    horizon.inputs[2].default_value=(2.6,3.05,3.42,1.)
    connect(tree,ambient.inputs[0],horizon.outputs[0])
    scene.world=world
    p=Vector((math.sin(bearing)*math.cos(elevation), math.cos(bearing)*math.cos(elevation), math.sin(elevation)))
    light=bpy.data.lights.new("东南日光 · 方位与高度可调","SUN")
    light.angle=math.radians(config["solar_disc_deg"])
    light.energy=config["sun_strength"]
    light.color=(1.,.908,.778)
    obj=bpy.data.objects.new("东南日光",light)
    obj.rotation_euler=(-p).to_track_quat("-Z","Y").to_euler()
    obj.location=Vector((271.,358.,12.))+p*85.
    parent.objects.link(obj)
    obj["status"]="inferred_lighting"


def area(parent, name, xyz, size, power, color, angle=0., source=None):
    data=bpy.data.lights.new(name,"AREA")
    data.shape="RECTANGLE"
    data.size, data.size_y=size
    data.energy=power
    data.color=color
    obj=bpy.data.objects.new(name,data)
    obj.location=xyz
    obj.rotation_euler.z=angle
    obj["status"]="inferred_light_transport"
    obj["source_component"]=source or "room plan"
    parent.objects.link(obj)


def interiors(collection, info):
    neutral=(1.,.948,.863)
    warm=(1.,.815,.620)
    # Place a direct emitter below the observed fixture, leaving the fixture itself emissive.
    for cue in info["000287"]["light_candidates"]:
        key=cue["id"]
        if not any(term in key for term in (".linear_light",".ceiling_light",".curve_light")):
            continue
        a,b=map(Vector,cue["bounds"])
        pos=(a+b)/2
        pos.z=a.z-.045
        size=max(b.x-a.x,b.y-a.y)
        span=max(.8,min(6.2,size*.8))
        if key.startswith("M203."):
            power=710.
            shape=(2.45,span*1.4)
            tint=warm
        else:
            power=65.+min(90.,size*11.)
            shape=(.32,span)
            tint=neutral
        area(collection,"386 / "+key,pos,shape,power,tint,math.radians(-9.827),key)
    for i,(x,y,z,w,h,power) in enumerate([
        (347.4,372.8,12.34,2.5,2.9,142.),(350.06,372.93,12.34,2.3,2.8,125.),
        (341.,366.8,12.33,2.6,2.3,135.),(339.8,368.25,12.33,2.,1.7,110.),
        (339.6,370.65,12.36,2.2,2.3,145.),(340.,375.,12.30,2.2,2.,125.),
        (346.1,377.1,12.2,2.8,.5,91.),(349.2,378.05,12.18,2.3,.5,91.)]):
        area(collection,f"371 / 室内漫射 {i+1:02d}",(x,y,z),(w,h),power,warm,math.radians(20.45))
    levels={row["id"]:row["floor_z_m"] for row in info["000278"]["levels"]}
    for room in info["000278"]["room_records"]:
        if "bounds_xy_m" not in room or room["level"] not in levels:
            continue
        if room["use"] in {"roof","terrace","court","outdoor","atrium"}:
            continue
        x1,y1,x2,y2=room["bounds_xy_m"]
        w,h=x2-x1,y2-y1
        if min(w,h) < 1.6:
            continue
        z=levels[room["level"]]+3.04
        nx=max(1,round(w/11))
        ny=max(1,round(h/10))
        for i in range(nx):
            for j in range(ny):
                x,y=x1+w*(i+.5)/nx,y1+h*(j+.5)/ny
                area(collection,f"359 / {room['id']} {i+1}.{j+1}",(x,y,z),
                     (min(4.2,w/nx*.61),min(3.,h/ny*.6)),min(430.,80.+w*h/(nx*ny)*3.4),
                     warm if room["level"]=="L4" else neutral,source=room["id"])
    for n,(x,y,z,size,watt) in enumerate(((419.,333.,17.02,4.,190.),(402.,334.,29.,5.,750.),
            (376.,332.5,16.97,6.,475.),(393.,333.5,22.5,5.,575.),(427.3,324.,28.71,4.,300.),
            (422.55,320.92,28.71,3.,300.))):
        area(collection,f"359 / 中庭与西餐重点 {n+1}",(x,y,z),(size,size*.7),watt,warm)
    # Broad, editable approximation of the entrance pupil of the open, shaded court.
    area(collection,"386 / 院口漫射补光",(220.6,380.8,27.45),(13.,11.),1450.,(.77,.86,1.),
         math.radians(-9.82671),source="photographic shade match / switchable skylight approximation")


def configure_gi(scene):
    scene.render.engine="CYCLES"
    scene.render.resolution_x=1600
    scene.render.resolution_y=1000
    scene.render.resolution_percentage=100
    scene.cycles.device="CPU"
    scene.cycles.samples=80
    scene.cycles.max_bounces=12
    scene.cycles.diffuse_bounces=4
    scene.cycles.glossy_bounces=4
    scene.cycles.transmission_bounces=8
    scene.cycles.transparent_max_bounces=12
    scene.cycles.volume_bounces=2
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.028
    scene.cycles.caustics_reflective=False
    scene.cycles.caustics_refractive=False
    scene.cycles.sample_clamp_indirect=8.
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=CONFIG["light"]["scene_exposure"]
    scene.render.film_transparent=False
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.fps=CONFIG["water"]["fps"]
    scene.frame_start=1
    scene.frame_end=int(CONFIG["water"]["loop_seconds"]*scene.render.fps)
