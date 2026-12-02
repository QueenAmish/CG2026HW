"""Create, reopen and render the same editable Rongguang Hall file in Blender."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
VISUAL=HERE/"visual"
FILE=HERE/"model.blend"
MAIN=("south","north","east","west","exterior","wall_site","section","interior",
      "floor_B1","floor_L1","floor_L2","floor_L3","floor_L4")
DETAIL=("north_entrance","north_inner_steps","north_threshold","entry_section","west_arcade","east_balcony",
        "roof","portrait","portrait_context","guest_single","guest_double","guest_twin","guest_bath","photo_alignment_NW",
        "cafe","historic_dining","stairs","basement_service","historic_2021")
COLOR_STUDIO="studio.sl"
ELEVATIONS={"north","east","south","west"}


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def basis_of(manifest):
    x,y=manifest["basis"]["origin_xy"]
    u=manifest["basis"]["local_east"]
    v=manifest["basis"]["local_north"]
    return Matrix(((u[0],v[0],0.,x),(u[1],v[1],0.,y),(0.,0.,1.,0.),(0.,0.,0.,1.)))


def camera_specs(data):
    out={
        "south":((.1,-68.,20.99),(.1,-8.,20.99),42.,(1540,930),None),
        "north":((-.45,64.,20.94),(-.45,-8.,20.94),42.5,(1540,930),None),
        "west":((-66.,-7.6,21.08),(0.,-7.6,21.08),25.6,(1260,1100),None),
        "east":((66.,-7.8,21.04),(0.,-7.8,21.04),25.2,(1260,1100),None),
        "exterior":((-44.,37.,38.6),(-.5,-6.50,20.0),48.1,(1580,990),None),
        "wall_site":((-33.,10.,20.7),(-13.3,-3.24,14.54),23.8,(1470,925),None),
        "section":((-23.,-61.,37.2),(-.8,-6.82,20.12),44.7,(1570,1050),None),
        "interior":((8.51,-5.97,14.71),(13.33,-3.99,14.30),None,(1430,940),18.6),
        "north_entrance":((-.08,10.4,15.7),(0.,-1.70,14.48),12.65,(1440,950),None),
        "north_inner_steps":((.231,-1.681,13.70),(.10,-4.95,13.42),None,(1370,890),19.0),
        "north_threshold":((.492,1.728,13.78),(0.,-1.84,13.07),None,(1400,875),24.3),
        "entry_section":((10.6,5.37,20.0),(-.13,-1.62,13.20),13.8,(1480,950),None),
        "west_arcade":((-32.1,-5.50,17.83),(-19.77,-8.5,14.21),18.55,(1500,920),None),
        "east_balcony":((30.,-20.9,22.41),(16.93,-11.84,17.77),15.6,(1370,950),None),
        "roof":((25.,-34.,48.),(-.5,-7.68,27.64),42.2,(1500,970),None),
        "photo_alignment_NW":((-29.166,10.026,14.22),(-4.45,-5.43,20.20),None,(1470,1065),17.9),
        "portrait":((5.46,-4.018,14.601),(5.38,-3.055,14.47),None,(1150,1290),31.5),
        "portrait_context":((4.61,-4.014,14.55),(5.38,-3.080,13.971),None,(1230,1250),18.8),
        "cafe":((-16.98,-9.04,14.51),(-15.6,-12.27,14.09),None,(1400,890),19.1),
        "historic_dining":((-8.34,-6.64,14.62),(-13.38,-3.48,14.06),None,(1430,920),19.0),
        "stairs":((8.9,-14.83,24.85),(-.12,-7.71,18.72),20.6,(1400,1170),None),
        "basement_service":((-7.0,-7.91,11.88),(-13.24,-5.10,11.21),None,(1410,925),18.9),
        "historic_2021":((-4.4,12.46,15.4),(-.1,6.11,13.7),9.8,(1400,870),None),
    }
    for row in data["levels"]:
        tag=row["id"]
        z=row["floor_z_m"]
        y=-8.53 if tag!="B1" else -9.34
        x=-1.1 if tag=="L1" else .05
        out[f"floor_{tag}"]=((x,y,z+52.),(x,y,z),39.7 if tag=="L1" else 37.4,(1590,900),None)
    rooms={q["id"]:q for q in data["rooms"]}
    for style,room in (("twin","L2-G01"),("single","L2-G02"),("double","L2-G03")):
        x0,y0,x1,y1=rooms[room]["local_bounds_m"]
        xa,ya,z=rooms[room]["door_station_local"]
        xx=x0+3.96 if style=="double" else xa-.139
        tx=x0+1.93 if style=="double" else x0+2.24
        out[f"guest_{style}"]=((xx,ya+2.72,z+1.633),(tx,ya+4.39,z+1.251),None,(1450,945),17.5)
    x0,y0,x1,y1=rooms["L2-G03"]["local_bounds_m"]
    z=rooms["L2-G03"]["floor_z_m"]
    out["guest_bath"]=((x1-1.43,y0+.925,z+1.771),(x1-.70,y0+1.55,z+.783),None,(1300,1000),16.2)
    return out


def pose_camera(obj,basis,name,config):
    location,target,width,dimensions,lens=config
    cam=obj.data
    obj.location=basis@Vector(location)
    if location[:2]==target[:2]:
        obj.rotation_euler=basis.to_quaternion().to_euler()
    else:
        obj.rotation_euler=((basis@Vector(target))-obj.location).to_track_quat("-Z","Y").to_euler()
    if width:
        cam.type="ORTHO"
        cam.ortho_scale=width
    else:
        cam.lens=lens
        cam.sensor_width=36.
    cam.clip_start=.016 if "portrait" in name else .031
    cam.clip_end=380.
    obj["size_px"]=list(dimensions)
    obj["local_target"]=target


def add_camera(group,basis,name,config):
    cam=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,cam)
    group.objects.link(obj)
    pose_camera(obj,basis,name,config)


def colors(values):
    result={}
    for name,triplet in values.items():
        value=sum(c*w for c,w in zip(triplet,(.27,.61,.12),strict=True))
        tone=(value*.92+.11,value*.92+.106,value*.92+.099,1.)
        item=bpy.data.materials.new(name)
        item.diffuse_color=tone
        item.use_nodes=True
        p=item.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=tone
        p.inputs["Roughness"].default_value=.59
        if name in {"metal","portrait_dark","vent","frame"}:
            p.inputs["Roughness"].default_value=.39
            p.inputs["Metallic"].default_value=.23 if name in {"metal","portrait_dark"} else .045
        if name=="glass":
            p.inputs["Transmission Weight"].default_value=.93
            p.inputs["Roughness"].default_value=.142
        result[name]=item
    return result


def attributes(obj,row,manifest):
    for key in ("part_id","entity_id","geometry_revision"):
        obj[key]=manifest[key]
    obj["component_id"]=row["id"]
    obj["role"]=row["role"]
    obj["evidence_state"]=row["state"]
    obj["source_ids_json"]=json.dumps(row["sources"],ensure_ascii=False)
    obj["level_id"]=row["level"]
    obj["display_layer"]="editable_custom_white_model"
    if row.get("room") is not None:
        obj["room_id"]=row["room"]
    if row.get("walk"):
        obj["walk_role"]=row["walk"]
    for key,value in row.get("extras",{}).items():
        obj[key]=value


def add_mesh(row,group,basis,palette,data):
    geo=bpy.data.meshes.new(row["id"])
    geo.from_pydata(row["vertices"],[],row["faces"])
    geo.update()
    item=bpy.data.objects.new(row["id"],geo)
    group.objects.link(item)
    item.matrix_world=basis
    attributes(item,row,data)
    for name in row.get("surface_materials",[row["material"]]):
        geo.materials.append(palette[name])
    if row.get("face_materials"):
        geo.polygons.foreach_set("material_index",row["face_materials"])
    if row["smooth"]:
        geo.polygons.foreach_set("use_smooth",[True]*len(geo.polygons))


def signage(groups,basis,palette,data):
    candidates=[Path("C:/Windows/Fonts")/name for name in ("simkai.ttf","msyh.ttc","simsun.ttc")]
    font=next((str(p) for p in candidates if p.exists()),None)
    if not font:
        raise FileNotFoundError("Chinese architectural sign font missing")
    font=bpy.data.fonts.load(font,check_existing=True)
    for record in data["signs"]:
        curve=bpy.data.curves.new(record["id"],"FONT")
        curve.body=record["text"]
        curve.font=font
        curve.align_x="CENTER"
        curve.align_y="CENTER"
        curve.size=record["font_height_m"]
        curve.extrude=.0017;curve.bevel_depth=.0002
        obj=bpy.data.objects.new(record["id"],curve)
        groups[record["level"]].objects.link(obj)
        local=Matrix.Translation(record["local_xyz"])@Matrix.Rotation(record["angle_rad"],4,"Z")@Matrix.Rotation(math.pi/2,4,"X")
        obj.matrix_world=basis@local
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        obj.data.materials.append(palette["letter"])
        attributes(obj,{"id":record["id"],"level":record["level"],"role":"sign","state":"photo_estimated",
                        "sources":record["sources"],"room":record.get("room")},data)
        obj.select_set(False)
    for leftover in list(bpy.data.curves):
        if isinstance(leftover,bpy.types.TextCurve) and not leftover.users:
            bpy.data.curves.remove(leftover)
    if font.users==0:
        bpy.data.fonts.remove(font)


def style(scene):
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="METERS"
    scene.unit_settings.scale_length=1.
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.display.render_aa="16"
    scene.world.color=(.322,.336,.350)
    style=scene.display.shading
    style.light="STUDIO"
    style.studio_light=COLOR_STUDIO
    style.color_type="MATERIAL"
    style.show_shadows=True
    style.show_cavity=True
    style.cavity_type="BOTH"
    style.curvature_ridge_factor=1.23
    style.curvature_valley_factor=1.14
    style.cavity_ridge_factor=1.09
    style.cavity_valley_factor=1.14
    style.show_specular_highlight=True
    style.background_type="WORLD"
    scene.display.light_direction=(-.471,-.512,.743)
    scene.display.shadow_shift=.065
    scene.display.shadow_focus=.34


def build():
    data=read("model.json")
    with gzip.open(HERE/"model_meshes.json.gz","rt",encoding="utf-8") as f:
        raw=json.load(f)
    if data["part_id"]!=raw["part_id"]:
        raise ValueError("Distinct model/payload building IDs")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=data["scene"]
    scene["part_id"]=data["part_id"]
    scene["geometry_revision"]=data["geometry_revision"]
    scene["world_crs"]="EPSG:32649 translated to V01"
    scene["vertical_datum"]="EGM2008 display only"
    scene["display_h0_m"]=0.
    scene["description"]="荣光堂 · 近况外壳、接待室内复原与独立 2021 史料庭院候选"
    scene.world=bpy.data.worlds.new("Neutral white-model setting")
    style(scene)
    campus=bpy.data.collections.new("Campus_Model")
    scene.collection.children.link(campus)
    basis=basis_of(data)
    palette=colors(raw["palette"])
    collections={}
    labels={"site":"Site_Display","shell":"Exterior_Masonry_and_Roofs","B1":"Historic_B1_Candidate",
            "historic_2021":"Historical_2021_Courtyard"}
    for row in raw["rows"]:
        label=row["level"]
        if label not in collections:
            collection=bpy.data.collections.new(labels.get(label,label))
            campus.children.link(collection)
            collections[label]=collection
        add_mesh(row,collections[label],basis,palette,data)
    signage(collections,basis,palette,data)
    historic=collections["historic_2021"]
    historic.hide_render=True
    historic.hide_viewport=True
    historic["review_state"]="visible in 2021 photograph; current placement unverified"
    diagnostic=bpy.data.collections.new("Review_Cameras")
    scene.collection.children.link(diagnostic)
    for name,config in camera_specs(data).items():
        add_camera(diagnostic,basis,name,config)
    scene.camera=bpy.data.objects["exterior"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.clip_end=6000.
                space.region_3d.view_distance=40.
                center=basis@Vector((-.5,-6.5,20.))
                space.region_3d.view_location=center
                space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                space.shading.color_type="MATERIAL"
                space.overlay.show_floor=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
    print("Saved",FILE.name,len(raw["rows"]),"geometric components",flush=True)


def cut_object(obj,axis,threshold,keep_higher):
    # Object coordinates are the local building basis for every structural mesh.
    av=[p[axis] for p in obj.bound_box]
    keep=(min(av)>=threshold-.001) if keep_higher else (max(av)<=threshold+.001)
    remove=(max(av)<threshold+.001) if keep_higher else (min(av)>threshold-.001)
    if keep:
        return None
    if remove or obj.get("role")=="sign":
        obj.hide_render=True
        return None
    mesh=obj.data.copy()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    plane=[0.,0.,0.]; plane[axis]=threshold
    normal=[0.,0.,0.]; normal[axis]=1.
    cut=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00012,
        plane_co=plane,plane_no=normal,clear_inner=keep_higher,clear_outer=not keep_higher)
    boundary=[edge for edge in cut["geom_cut"] if isinstance(edge,bmesh.types.BMEdge)
              and edge.is_valid and edge.is_boundary]
    if boundary and obj.get("role") in {"wall","floor","foundation","stair"}:
        bmesh.ops.holes_fill(bm,edges=boundary,sides=0)
    if not bm.faces:
        obj.hide_render=True
    bm.to_mesh(mesh)
    bm.free()
    original=obj.data
    obj.data=mesh
    return obj,original,mesh


def select_view(name,objects,data,history):
    state={obj:obj.hide_render for obj in objects}
    replaced=[]
    def cut(obj,axis,datum,keep_higher):
        r=cut_object(obj,axis,datum,keep_higher)
        if r:
            replaced.append(r)
    if name.startswith("floor_"):
        lv=name[6:]
        levels={entry["id"]:entry["floor_z_m"] for entry in data["levels"]}
        z=levels[lv]
        for obj in objects:
            level=obj.get("level_id")
            if level==lv or level=="shell":
                cut(obj,2,z+1.467,False)
                if not obj.hide_render:
                    cut(obj,2,z-.216,True)
            else:
                obj.hide_render=True
    elif name in ELEVATIONS:
        for obj in objects:
            if obj.get("level_id") in {"B1","historic_2021"} or obj.get("role")=="foundation" or obj.get("component_id")=="site.context":
                obj.hide_render=True
    elif name in {"section","entry_section","stairs"}:
        for obj in objects:
            if obj.get("level_id")=="historic_2021":
                obj.hide_render=True
            elif name=="stairs":
                if obj.get("level_id") in {"site","shell"}:
                    obj.hide_render=True
                else:
                    cut(obj,0,1.86,False)
            else:
                cut(obj,1,-13.55,True) if name=="section" else cut(obj,0,.824,False)
    history.hide_render=(name!="historic_2021")
    history.hide_viewport=(name!="historic_2021")
    return state,replaced


def elevation_ground(scene,view,basis):
    """Read the saved local ground at the facade; render its front-profile cut line."""
    search=bpy.data.objects["site.context"]
    terrain=BVHTree.FromPolygons([v.co.copy() for v in search.data.vertices],
                                 [tuple(p.vertices) for p in search.data.polygons])
    name=view.name
    long=name in {"north","south"}
    half=47. if long else 38.
    direction=1. if name in {"north","east"} else -1.
    near=52.*direction
    pivot=-7.0 if not long else 0.
    if not long:
        view.data.ortho_scale=28.6
        view.location+=basis.to_3x3()@Vector((0.,1.08,0.))
    points=[]
    def elevation(x,y):
        hit=terrain.ray_cast(Vector((x,y,25.)),Vector((0.,0.,-1.)),22.)[0]
        return float(hit.z) if hit is not None else None
    for i in range(293):
        s=pivot-half+2.*half*i/292.
        if long:
            z=elevation(s,-.437 if name=="north" else -16.035)
        else:
            flank=elevation(17.91 if name=="east" else -20.27,s)
            entry=elevation(1.895*direction,s) if s>-.98 else None
            weight=min(1.,max(0.,(s+.98)/2.04))
            z=flank
            if entry is not None:
                z=entry if flank is None else flank+(entry-flank)*weight**2*(3.-2.*weight)
        points.append((s,z))
    valid=[(s,z) for s,z in points if z is not None]
    edges=[]
    for s,z in points:
        if z is None:
            z=min(valid,key=lambda q:abs(q[0]-s))[1]
        edges.append((s,near,z) if long else (near,s,z))
    vertices=[]
    for x,y,z in edges:
        vertices.extend(((x,y,6.),(x,y,z),(x,y,z+.022)))
    faces=[]
    for k in range(len(edges)-1):
        j=k*3
        faces.extend(((j,j+3,j+4,j+1),(j+1,j+4,j+5,j+2)))
    mesh=bpy.data.meshes.new("Temporary shown-grade section")
    mesh.from_pydata(vertices,[],faces)
    obj=bpy.data.objects.new("Grade profile from saved site",mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world=basis
    mat=bpy.data.materials.new("Temporary elevation grade neutral")
    accent=bpy.data.materials.new("Temporary elevation grade contour")
    mat.diffuse_color=(.69,.70,.69,1.)
    accent.diffuse_color=(.46,.47,.46,1.)
    mesh.materials.append(mat)
    mesh.materials.append(accent)
    for i,p in enumerate(mesh.polygons):
        p.material_index=i%2
    return obj,mesh,mat,accent


def light_for(scene,view,basis,pivot):
    lighting=bpy.data.collections.new("Temporary neutral indoor inspection lights")
    scene.collection.children.link(lighting)
    if "portrait" in view.name:
        specs=((basis@Vector((4.76,-3.947,15.06)),33.,.64),
               (basis@Vector((6.13,-3.99,14.86)),22.,.76),
               (basis@Vector((5.64,-2.932,15.24)),12.,.49))
    else:
        a=view.rotation_euler.to_matrix()
        relative=((-1.12,.21,.44,158.,1.8),(1.15,.50,.48,142.,1.6),(.12,-1.24,.73,125.,1.72))
        specs=[(view.location+a@Vector((x,z,y)),w,size) for x,y,z,w,size in relative]
    for location,w,size in specs:
        lamp=bpy.data.lights.new(view.name,"AREA")
        lamp.energy=w
        lamp.shape="DISK"
        lamp.size=size
        obj=bpy.data.objects.new(view.name,lamp)
        lighting.objects.link(obj)
        obj.location=location
        obj.rotation_euler=(pivot-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.66,.71,.76,1.)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.39
    return lighting


def limit_interior_render(name,data,objects,basis):
    """Keep the viewing room, adjacent walls and exterior glazing for detail renders."""
    room_key={"portrait":"L1-HISTORY","portrait_context":"L1-HISTORY","interior":"L1-MEETING",
              "guest_single":"L2-G02","guest_double":"L2-G03","guest_twin":"L2-G01",
              "guest_bath":"L2-G03","cafe":"L1-CAFE","historic_dining":"L1-DINING","basement_service":"B1-STAFF"}
    if name in room_key:
        row=next(q for q in data["rooms"] if q["id"]==room_key[name])
        a,b,c,d=row["local_bounds_m"]
        z=next(q["floor_z_m"] for q in data["levels"] if q["id"]==row["level"])
        lower=(a-.80,b-.93,z-.250)
        upper=(c+.81,d+.85,z+3.021)
    else:
        lower=(-4.4,-9.8,12.115)
        upper=(4.5,5.98,17.76)
    unbasis=basis.inverted()
    for obj in objects:
        if obj.hide_render:
            continue
        matrix=unbasis@obj.matrix_world
        stations=[matrix@Vector(v) for v in obj.bound_box]
        if any(min(v[i] for v in stations)>upper[i] or max(v[i] for v in stations)<lower[i] for i in range(3)):
            obj.hide_render=True


def render(names,draft,cycles):
    data=read("model.json")
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False)
    scene=bpy.data.scenes[data["scene"]]
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    basis=basis_of(data)
    history=bpy.data.collections["Historical_2021_Courtyard"]
    config=camera_specs(data)
    folder=(HERE/"tmp"/"previews") if draft else VISUAL
    folder.mkdir(parents=True,exist_ok=True)
    for name in names:
        cam=bpy.data.objects[name]
        pose_camera(cam,basis,name,config[name])
        scene.camera=cam
        style(scene)
        scene.render.resolution_x,scene.render.resolution_y=cam["size_px"]
        if draft:
            scene.render.resolution_percentage=56
            scene.display.render_aa="8"
        if name in {"interior","cafe","basement_service","historic_dining","north_inner_steps","north_threshold",
                    "guest_bath","guest_single","guest_twin","guest_double","portrait","portrait_context"}:
            style_=scene.display.shading
            style_.show_shadows=False
            style_.cavity_type="BOTH"
            style_.cavity_valley_factor=1.35
        protect,cuts=select_view(name,objects,data,history)
        lighting=None
        grade=None
        try:
            if name in ELEVATIONS:
                grade=elevation_ground(scene,cam,basis)
                scene.display.shading.show_shadows=False
            if cycles and name in {"portrait","portrait_context","interior","guest_single","guest_twin","guest_double",
                                  "cafe","north_inner_steps","north_threshold","guest_bath","historic_dining",
                                  "basement_service"}:
                limit_interior_render(name,data,objects,basis)
                lighting=light_for(scene,cam,basis,basis@Vector(cam["local_target"]))
                scene.render.engine="CYCLES"
                scene.cycles.samples=8
                scene.cycles.adaptive_threshold=.06
                scene.cycles.max_bounces=4
                scene.cycles.diffuse_bounces=3
                scene.cycles.glossy_bounces=2
                scene.cycles.transmission_bounces=3
                scene.cycles.use_denoising=True
                scene.cycles.device="CPU"
            scene.render.filepath=str(folder/(name+".png"))
            bpy.ops.render.render(write_still=True)
        finally:
            for obj,old,new in reversed(cuts):
                obj.data=old
                bpy.data.meshes.remove(new)
            for obj,value in protect.items():
                obj.hide_render=value
            if grade:
                profile,mesh,*mat=grade
                bpy.data.objects.remove(profile,do_unlink=True)
                bpy.data.meshes.remove(mesh)
                for item in mat:
                    bpy.data.materials.remove(item)
            if lighting:
                for obj in list(lighting.objects):
                    bpy.data.objects.remove(obj,do_unlink=True)
                bpy.data.collections.remove(lighting)
                scene.world.use_nodes=False
        print("Rendered",name,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("build","render"))
    p.add_argument("views",nargs="*")
    p.add_argument("--draft",action="store_true")
    p.add_argument("--render-interiors",action="store_true")
    ns=p.parse_intermixed_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if ns.action=="build":
        build()
    else:
        names=ns.views or list(MAIN+DETAIL)
        render(names,ns.draft,ns.render_interiors)


if __name__=="__main__":
    main()
