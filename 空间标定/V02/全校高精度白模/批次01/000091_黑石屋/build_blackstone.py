"""Generate the editable Blackstone Lodge white model and review views."""

from __future__ import annotations

import argparse
import bmesh
import bpy
import gzip
import json
from mathutils import Vector
from pathlib import Path
import sys
sys.dont_write_bytecode=True

FOLDER=Path(__file__).resolve().parent
sys.path.insert(0,str(FOLDER))

from blackstone_exterior import F1,F2,F3,B1,exterior
from blackstone_furniture import furnishings
from blackstone_geometry import Builder,materials,orientation
from blackstone_roof_site import roofs,site_and_entries
from blackstone_rooms import LEVELS,mark_rooms,path_records,partitions,room_vault_and_ceilings,slabs,stairs


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def settings(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.display.render_aa="32"
    d=scene.display.shading
    d.light="STUDIO"
    d.studio_light="paint.sl"
    d.color_type="MATERIAL"
    d.show_shadows=True
    d.show_cavity=True
    d.cavity_type="BOTH"
    d.curvature_ridge_factor=1.50
    d.curvature_valley_factor=1.09
    d.cavity_ridge_factor=1.32
    d.cavity_valley_factor=1.18
    d.shadow_intensity=.432
    d.background_type="WORLD"
    if scene.world is None:
        scene.world=bpy.data.worlds.new("黑石屋校核背景")
    scene.world.color=(.837,.854,.865)
    scene.view_settings.view_transform="Standard"
    scene.display.shadow_shift=.16


def camera(scene,world,key,pos,target,ortho=None,lens=39,folder=None):
    data=bpy.data.cameras.new(key)
    obj=bpy.data.objects.new(key,data)
    (folder if folder is not None else scene.collection).objects.link(obj)
    obj.location=world(pos)
    obj.rotation_euler=(Vector(world(target))-obj.location).to_track_quat("-Z","Y").to_euler()
    data.clip_start=.04
    data.clip_end=350.
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=ortho
    else:
        data.lens=lens
    return obj


VIEWS={
    "south":((-.7,-47,25.5),(-.7,-5,25.5),26.,41),
    "east":((46.,.08,25.61),(2.,.08,25.61),26.6,43),
    "north":((-.25,45.,25.54),(-.25,5.,25.54),25.3,41),
    "west":((-51.,-.08,25.81),(-6.,-.08,25.81),27.1,43),
    "exterior":((-32.2,-27.16,31.73),(-.62,-.52,24.41),31.9,41),
    "wall_site":((-16.53,19.72,25.95),(-6.38,9.24,22.46),12.95,40),
    "west_portal":((-17.9,-3.42,23.7),(-8.60,-1.16,23.82),7.83,40),
    "north_portal":((-13.23,21.08,25.35),(-5.78,9.76,23.),7.92,42),
    "interior":((-4.363,-4.08,23.49),(-6.055,-8.51,23.03),None,21),
    "foyer":((-7.80,-1.0,23.562),(-6.46,1.02,24.82),None,16),
    "spiral_close":((-5.78,-5.74,23.34),(-8.30,-5.46,24.19),None,15),
    "vault":((4.80,6.54,26.26),(7.64,6.901,26.97),None,17),
    "guest_room":((-5.57,4.16,29.08),(-7.19,6.55,28.62),None,21),
}


def world_map(settings_dict):
    u,v,t=(settings_dict[key] for key in ("u","v","translation"))

    def xyz(p):
        x,y,z=p
        return (t[0]+x*u[0]+y*v[0],t[1]+x*u[1]+y*v[1],z)
    return xyz


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="黑石屋 306 / 独立白模设计候选"
    settings(scene)
    campus=read(FOLDER/"campus_input.json")
    site=read_gzip(FOLDER/"site_model_input.json.gz")
    scene["project_crs"]="EPSG:32649"
    scene["world_origin_json"]=json.dumps(campus["coordinates"]["origin_v01"])
    scene["geometry_status"]="BS-PREVIEW-L / inferred display, R001 is frozen"
    builder=Builder(scene,campus,site,materials())
    mark_rooms(builder)
    exterior(builder,site)
    roofs(builder)
    slabs(builder)
    partitions(builder)
    room_vault_and_ceilings(builder)
    set_of_stairs=stairs(builder)
    furnishings(builder)
    w,n,contacts=site_and_entries(builder,site)
    path_records(builder,w,n,set_of_stairs)
    for key,idx in (("BS-F-F1",2),("BS-F-F3",1),("BS-E-N3-wall",0),("BS-R-Q-skin",3),("BS-W-entry-stairs",2)):
        builder.control(key,idx)
    model=builder.records
    model.update({name:campus[name] for name in ("part_id","entity_id","geometry_revision")})
    model.update({"scene":scene.name,"collection":"Campus_Model","site_contacts":contacts,
                  "display_geometry_revision":"BS-PREVIEW-L-decision1",
                  "layout_measurements_approved":False,
                  "levels":[{"id":key,"floor_z_m":value,"state":"inferred"} for key,value in LEVELS.items()],
                  "geometry_comparison":site["geometry_validation"]["comparison"],
                  "terrain_surface_note":"裁切冻结显示上下文。局部阶、石台基和薄铺地几何另记。"})
    output=FOLDER/"model.json"
    output.write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    shot_collection=bpy.data.collections.new("校核相机 / Visual review")
    scene.collection.children.link(shot_collection)
    for key,(pos,aim,ortho,lens) in VIEWS.items():
        c=camera(scene,builder.xyz,key,pos,aim,ortho,lens,shot_collection)
        if key=="exterior":
            scene.camera=c
    bpy.context.preferences.filepaths.save_version=0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_perspective="CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str(FOLDER/"model.blend"),compress=True)
    print(json.dumps({"components":len(builder.objects),"rooms":len(model["rooms"]),
                      "levels":[v["id"] for v in model["levels"]]},ensure_ascii=False))
    return scene


def read_gzip(path):
    with gzip.open(path,"rt",encoding="utf-8") as stream:
        return json.load(stream)


def sliced_mesh(obj,key,planes):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    for co,normal in planes:
        if not bm.faces:
            break
        context=[*bm.verts,*bm.edges,*bm.faces]
        flags=bmesh.ops.bisect_plane(bm,geom=context,dist=.00004,plane_co=co,plane_no=normal,
                                    use_snap_center=False,clear_outer=False,clear_inner=True)
        rim=[edge for edge in flags.get("geom_cut",[]) if isinstance(edge,bmesh.types.BMEdge)
              and edge.is_valid and edge.is_boundary]
        if 2<len(rim)<4000:
            bmesh.ops.holes_fill(bm,edges=rim,sides=0)
    if not bm.faces:
        bm.free()
        return None
    dest=bpy.data.meshes.new(key+" "+obj.name)
    for tag in obj.data.materials:
        dest.materials.append(tag)
    bm.to_mesh(dest)
    bm.free()
    return bpy.data.objects.new(key+" "+obj.name,dest)


def diagnostic_main(source,config):
    diag=bpy.data.scenes.new("黑石屋·西向切开剖视")
    settings(diag)
    u=config["transformation"]["u"]
    world=world_map(config["transformation"])
    raw_co=world((-6.74,0.,F1))
    normal=Vector((u[0],u[1],0))
    co=Vector(raw_co)
    for obj in bpy.data.collections["Campus_Model"].all_objects:
        if obj.type!="MESH" or obj["component_group"]=="Site":
            continue
        direction=[(v.co-co).dot(normal) for v in obj.data.vertices]
        if max(direction)<0.000001:
            continue
        if min(direction)>0.000001:
            diag.collection.objects.link(obj)
        else:
            dest=sliced_mesh(obj,"Section",[(co,normal)])
            if dest:
                diag.collection.objects.link(dest)
    diag.camera=camera(diag,world,"section",(-26.38,-26.48,29.18),(0.,-.97,24.73),27.2)
    return diag


def floor_diagnostic(lev,config):
    z=LEVELS[lev]
    diag=bpy.data.scenes.new("黑石屋·逐层剖视 "+lev)
    settings(diag)
    world=world_map(config["transformation"])
    stair_ids={"F2":{"BS-ST-F1","BS-ST-F1-rail","BS-ST-spiral","BS-ST-spiral-detail"},
               "F3":{"BS-ST-F2","BS-ST-F2-rail"}}
    for obj in bpy.data.collections["Campus_Model"].all_objects:
        if obj.type!="MESH":
            continue
        same_floor=obj["model_level"]==lev and obj["component_group"]!="Ceilings"
        outer=obj["component_group"]=="Exterior" and obj["role"]=="wall"
        if obj["component_id"] in stair_ids.get(lev,()):
            dest=sliced_mesh(obj,"到达平台 "+lev,[((0,0,z-1.90),(0,0,1)),((0,0,z+1.04),(0,0,-1))])
            if dest:
                diag.collection.objects.link(dest)
            continue
        if same_floor and obj["role"]=="ceiling":
            continue
        if same_floor and obj["role"] not in {"wall","door"}:
            diag.collection.objects.link(obj)
            continue
        if not (same_floor or outer and lev!="B1"):
            continue
        if max(v.co.z for v in obj.data.vertices)<z+.02 or min(v.co.z for v in obj.data.vertices)>z+1.15:
            continue
        dest=sliced_mesh(obj,"Floor slice "+lev,[((0,0,z-.012),(0,0,1)),((0,0,z+1.27),(0,0,-1))])
        if dest:
            diag.collection.objects.link(dest)
    focus={"B1":(-4.5,-6.25),"F1":(.27,-.25),"F2":(.27,-.25),"F3":(-5.3,6.44)}[lev]
    scale={"B1":14.1,"F1":32.2,"F2":32.1,"F3":14.15}[lev]
    diag.camera=camera(diag,world,"floor_"+lev,(focus[0],focus[1]-5.5,z+37),(*focus,z+.26),scale)
    return diag


def vault_diagnostic(config):
    diag=bpy.data.scenes.new("黑石屋·北翼砖拱与两侧托座")
    settings(diag)
    world=world_map(config["transformation"])
    u,v=config["transformation"]["u"],config["transformation"]["v"]
    left=world((4.477,0,0))
    south=world((0,4.785,0))
    north=world((0,10.023,0))
    planes=[(left,(*u,0)),(south,(*v,0)),(north,(-v[0],-v[1],0)),
             ((0,0,F2-.222),(0,0,1)),((0,0,29.19),(0,0,-1))]
    for obj in bpy.data.collections["Campus_Model"].all_objects:
        if obj.get("room_id")=="F2-vault":
            diag.collection.objects.link(obj)
        elif obj.get("component_id") in {"BS-F-F2","BS-E-N-wall","BS-E-N-trim",
                                            "BS-E-ES-wall","BS-E-ES-trim"}:
            partial=sliced_mesh(obj,"拱室剖开部分",planes)
            if partial:
                diag.collection.objects.link(partial)
    diag.camera=camera(diag,world,"vault-cutaway",(.64,5.678,27.31),(6.95,7.38,26.893),7.62)
    return diag


def render(names):
    bpy.ops.wm.open_mainfile(filepath=str(FOLDER/"model.blend"),load_ui=False)
    input_model=read(FOLDER/"model.json")
    source=bpy.data.scenes[input_model["scene"]]
    config=read_gzip(FOLDER/"site_model_input.json.gz")
    out=FOLDER/"visual"
    out.mkdir(exist_ok=True)
    selected=names or ["south","east","north","west","exterior","wall_site","west_portal",
                       "north_portal","interior","foyer","spiral_close","vault","guest_room","section",*("floor_"+l for l in LEVELS)]
    for key in selected:
        if key.startswith("floor_"):
            active=floor_diagnostic(key.split("_")[1],config)
        elif key=="section":
            active=diagnostic_main(source,config)
        elif key=="vault":
            active=vault_diagnostic(config)
        else:
            active=source
            active.camera=bpy.data.objects[key]
        bpy.context.window.scene=active
        active.render.resolution_x=1540 if key in {"exterior","section","interior"} else 1390
        active.render.resolution_y=1090 if key in {"exterior","section","interior"} else 986
        active.render.filepath=str(out/(key+".png"))
        bpy.ops.render.render(write_still=True,scene=active.name)
        print("IMAGE",key,active.render.filepath)
        if active!=source:
            bpy.context.window.scene=source
            bpy.data.scenes.remove(active)
    bpy.context.window.scene=source


def actual_footprint():
    """Recover bottom ring endpoints from saved ashlar host mesh vertices."""
    bpy.ops.wm.open_mainfile(filepath=str(FOLDER/"model.blend"),load_ui=False)
    config=read_gzip(FOLDER/"site_model_input.json.gz")
    u,v,t=(config["transformation"][key] for key in ("u","v","translation"))
    east, north, origin=Vector(u), Vector(v), Vector(t)
    raw=[tuple(q) for q in config["building_outer_ring"][:-1]]
    if orientation(raw)<0:
        raw.reverse()
    entities={obj.get("component_id"):obj for obj in bpy.data.collections["Campus_Model"].all_objects}
    outlines=[]
    lowest=[]
    for j,(a,b) in enumerate(zip(raw,raw[1:]+raw[:1])):
        along=(Vector(b)-Vector(a)).normalized()
        n=Vector((-along.y,along.x))
        if (Vector(b)-Vector(a)).length<.04:
            continue
        obj=entities[f"BS-P-{j:02d}"]
        points=[obj.matrix_world@vert.co for vert in obj.data.vertices]
        low=min(vec.z for vec in points)
        low_xy=[]
        for vec in points:
            if abs(vec.z-low)<1e-5:
                q=vec.xy-origin
                local=Vector((q.dot(east),q.dot(north)))-Vector(a)
                low_xy.append((local.dot(n),local.dot(along),list(vec.xy)))
        visible=min(row[0] for row in low_xy)
        ring=sorted((row for row in low_xy if abs(row[0]-visible)<.00009),key=lambda q:q[1])
        outlines.append({"id":obj["component_id"],"z_m":low,"first_xy":ring[0][2],"last_xy":ring[-1][2]})
        lowest.append(visible)
    ring=[row["first_xy"] for row in outlines]
    closes=[(Vector(a["last_xy"])-Vector(b["first_xy"])).length
            for a,b in zip(outlines,outlines[1:]+outlines[:1])]
    measured={
        "coordinate_space":"V01 campus metric local",
        "faces":outlines,
        "base_ring":ring+[ring[0]],"area_m2":abs(orientation(ring)),
        "max_closure_error_m":max(closes),
        "max_per_edge_vs_design_m":max(map(abs,lowest)),
        "state":"readback_of_white_model_display_only",
    }
    (FOLDER/"模型实读墙脚.json").write_text(json.dumps(measured,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in measured.items() if k not in {"faces","base_ring"}},ensure_ascii=False))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("build","render","footprint"))
    p.add_argument("--views",nargs="*")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        create()
    elif args.action=="render":
        render(args.views)
    else:
        actual_footprint()


if __name__=="__main__":
    main()
