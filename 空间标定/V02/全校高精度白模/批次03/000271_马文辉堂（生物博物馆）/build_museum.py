"""Generate the independent editable museum scene and its metric validation images."""

from __future__ import annotations

import argparse
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))

from metric_geometry import Builder, MeshBuffer, materials
from museum_dimensions import (CONTEXT,L1,LEVELS,PRIMARY,RADIUS,ROOF,SECONDARY,SHELL_APPROACH,STUDY,THETA,TRANSFORM,
                               U,V,arc,front,to_world)
from museum_structure import curvature_face,internal_zones,outer_straights,roof_and_floors,site_surfaces,stairs
from museum_exhibition import furnish


SCENE="马文辉堂（生物博物馆）475 栋 · 院地与五层白模"


def xyz(p):
    return (*to_world(*p[:2]),p[2])


def read_site():
    with gzip.open(DIR/"site_input.json.gz","rt",encoding="utf-8") as f:
        return json.load(f)


def setup(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.display.render_aa="16"
    d=scene.display.shading
    d.light="STUDIO"
    d.studio_light="paint.sl"
    d.color_type="MATERIAL"
    d.show_shadows=True
    d.show_cavity=True
    d.cavity_type="BOTH"
    d.curvature_ridge_factor=1.20
    d.curvature_valley_factor=1.13
    d.cavity_ridge_factor=1.12
    d.cavity_valley_factor=1.11
    d.shadow_intensity=.392
    d.background_type="WORLD"
    if scene.world is None:
        scene.world=bpy.data.worlds.new("475 白模背景")
    scene.world.color=(.84,.860,.882)
    scene.view_settings.view_transform="Standard"
    scene.display.shadow_shift=.172


def palette():
    base=materials()
    optics=bpy.data.materials.new("展柜独立薄玻璃")
    optics.use_nodes=True
    optics.diffuse_color=(.67,.715,.724,.14)
    inputs=optics.node_tree.nodes.get("Principled BSDF").inputs
    inputs["Base Color"].default_value=(.67,.715,.724,1)
    inputs["Alpha"].default_value=.14
    inputs["Metallic"].default_value=.08
    inputs["Roughness"].default_value=.22
    base["exhibit_glass"]=optics
    return base


def camera(scene,key,pos,target,ortho=None,lens=33,folder=None):
    data=bpy.data.cameras.new(key)
    obj=bpy.data.objects.new(key,data)
    (folder if folder is not None else scene.collection).objects.link(obj)
    obj.location=xyz(pos)
    obj.rotation_euler=(Vector(xyz(target))-obj.location).to_track_quat("-Z","Y").to_euler()
    data.clip_start=.05
    data.clip_end=580.
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=ortho
    else:
        data.lens=lens
    return obj


def portrait_readback_view(scene, key):
    """Locate the saved head itself and verify clear rays from inside its room."""
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects
             if o is not None and o.type=="MESH"}
    head=objects["PORTRAIT-PU"]
    base=objects["PORTRAIT-PEDESTAL-PU"]
    xyz_head=[head.matrix_world@v.co for v in head.data.vertices]
    xyz_base=[base.matrix_world@v.co for v in base.data.vertices]
    base.data.calc_loop_triangles()
    fabrics, solids = [], []
    for triangle in base.data.loop_triangles:
        material=base.data.materials[triangle.material_index].name
        (fabrics if material=="BS / fabric" else solids).append(tuple(triangle.vertices))
    cloth_tree=BVHTree.FromPolygons(xyz_base,fabrics,all_triangles=True)
    solid_tree=BVHTree.FromPolygons(xyz_base,solids,all_triangles=True)
    cloth_intersections=len(cloth_tree.overlap(solid_tree))
    if cloth_intersections:
        raise RuntimeError("Saved cloth intersects the display table or stone plinth")

    def extent(points,axis):
        return (min(p[axis] for p in points),max(p[axis] for p in points))

    minimum,maximum=extent(xyz_head,2)
    high_base=max(v.z for v in xyz_base)
    center=Vector(tuple(sum(extent(xyz_head,d))*.5 for d in range(3)))
    side=Vector((*U,0.))
    front=Vector((-V[0],-V[1],0.))
    brow=[p for p in xyz_head if minimum+.187<=p.z<=minimum+.232 and abs((p-center).dot(side))<.028]
    brow_point=max(brow,key=lambda p:p.dot(front))-front*.012
    pedestal_point=Vector((center.x,center.y,high_base-.058))
    frame_focus=Vector((center.x+front.x*.023,center.y+front.y*.023,(center.z+high_base)*.5))
    shots=(.0,.039,-.037) if key=="memorial_bust" else (.569,.471,.682,-.594)
    deps=bpy.context.evaluated_depsgraph_get()
    accepted=None
    for distance in (1.20,1.28,1.40,1.48):
        for phi in shots:
            normal=front*math.cos(phi)+side*math.sin(phi)
            eye=frame_focus+normal*distance+Vector((0.,0.,.108))
            rays=[]
            for target,expected in ((brow_point,"PORTRAIT-PU"),(pedestal_point,"PORTRAIT-PEDESTAL-PU")):
                ray=target-eye
                hit,point,_,_,ob,_=scene.ray_cast(deps,eye,ray.normalized(),distance=ray.length+.01)
                identity=ob.get("component_id") if hit and ob is not None else None
                rays.append({"target_world_xyz":list(target),"expected_component_id":expected,"first_hit":identity,
                             "hit_world_xyz":list(point) if hit else None})
            if all(r["first_hit"]==r["expected_component_id"] for r in rays):
                accepted=(eye,distance,phi,rays)
                break
        if accepted:
            break
    if accepted is None:
        raise RuntimeError("Saved memorial portrait failed the close camera visibility check")
    eye,distance,angle,rays=accepted
    data=bpy.data.cameras.new(key+" 实读相机")
    cam=bpy.data.objects.new(key+" 实读相机",data)
    scene.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=(frame_focus-eye).to_track_quat("-Z","Y").to_euler()
    # Narrow the rendering depth range for the shallow relief of the lettering and fabric.
    data.clip_start=.152
    data.clip_end=9.
    data.lens=51. if key=="memorial_bust" else 53.
    scene.camera=cam
    return {"view":key,"actual_head_AABB_center_xyz":list(center),"front_world":list(front),
            "camera_world_xyz":list(eye),"distance_m":distance,"side_angle_degrees":math.degrees(angle),
            "camera_clip_range_m":[data.clip_start,data.clip_end],"cloth_solid_intersections":cloth_intersections,
            "first_hit_rays":rays}


def title_geometry(builder):
    font_file=next((Path(p) for p in ("C:/Windows/Fonts/msyh.ttc","C:/Windows/Fonts/simkai.ttf",
                                     "C:/Windows/Fonts/simsun.ttc") if Path(p).exists()),None)
    z=L1+7.255
    m=MeshBuffer()
    size=2.89
    start=THETA-size/(2*RADIUS)
    end=THETA+size/(2*RADIUS)
    from museum_structure import polar_slice
    polar_slice(m,start,end,RADIUS+.031,RADIUS+.092,z-.347,z+.292,"frame",24)
    builder.emit("ARCH-FACADE-NAMEPLATE","弧窗外的马文辉堂匾底",m,"equipment",("MW-03","MW-09","MW-14"),
                 "documented",group="弧立面")
    if font_file is None:
        return
    fs=bpy.data.fonts.load(str(font_file),check_existing=True)
    letters=MeshBuffer()
    for k,glyph in enumerate("马文辉堂"):
        g=bpy.data.curves.new("匾字","FONT")
        g.body=glyph
        g.font=fs
        g.size=.331
        g.extrude=.006
        g.align_x="CENTER"
        holder=bpy.data.objects.new("pending glyph",g)
        builder.scene.collection.objects.link(holder)
        bpy.context.view_layer.update()
        active=holder.evaluated_get(bpy.context.evaluated_depsgraph_get())
        rendered=active.to_mesh()
        angle=THETA+((k+.5)/4-.5)*size/RADIUS
        points=[]
        for node in rendered.vertices:
            x,y,h=node.co
            radius=RADIUS+.097+h
            px,py=arc(angle+x/RADIUS,radius)
            points.append((px,py,z-.119+y))
        letters.add(points,[tuple(p.vertices) for p in rendered.polygons],"ivory")
        active.to_mesh_clear()
        bpy.data.objects.remove(holder,do_unlink=True)
        bpy.data.curves.remove(g)
    if letters.faces:
        builder.emit("ARCH-FACADE-GLYPHS","马文辉堂汉字浮雕近似",letters,"equipment",("MW-03","MW-14"),
                     "photo_estimated",group="弧立面")
    bpy.data.fonts.remove(fs)


def view_schedule():
    b,c,d,e=[LEVELS[x] for x in ("L2","L3","L4","L5")]
    return {
        "north":((-5.2,62.0,25.4),(-5.2,8.,25.4),44.6,37),
        "south":((-5.2,-61.,25.4),(-5.2,-6.,25.4),44.6,37),
        "east":((57.,4.63,25.4),(5.,4.63,25.4),45.9,37),
        "west":((-65.,4.63,25.4),(-13.,4.63,25.4),45.9,37),
        "exterior":((40.,-46.,51.8),(-5.7,3.18,24.3),61.2,38),
        "entry":((*front(RADIUS+12.3,-3.95),20.13),(*front(RADIUS+.026),24.1),None,29),
        "wall_site":((*front(RADIUS+7.23,4.47),17.78),(*front(RADIUS+.21,.06),17.54),None,26),
        "approach_east":((19.79,-7.41,17.26),(9.65,-9.02,17.7),None,24),
        "approach_south":((7.45,-26.60,17.13),(6.51,-9.01,18.3),None,32),
        "roof_detail":((28.55,-21.14,52.11),(-2.1,4.42,32.82),41.4,32),
        "interior":((6.08,-6.28,L1+1.7),(-2.95,-7.15,L1+1.68),None,23),
        "elephant_pair":((3.37,-4.58,L1+1.71),(-2.14,-7.45,L1+1.66),None,25),
        "elephant_detail":((2.65,-4.96,L1+2.061),(-.97,-6.46,L1+1.85),None,35),
        "polar_bear":((-8.73,-11.56,L1+1.58),(-10.29,-8.28,L1+1.29),None,33),
        "fossil_panel":((4.88,15.97,L1+1.61),(1.08,16.02,L1+1.56),None,52),
        "fossil_gallery":((4.11,8.56,L1+1.55),(2.27,20.88,L1+1.61),None,24),
        "insect_cases":((-19.89,-1.82,L1+1.53),(-20.66,-4.58,L1+1.36),None,28),
        "donor_bust":((4.49,-8.057,L1+1.50),(2.58,-6.87,L1+1.30),None,51),
        "donor_collar":((4.79,-7.92,L1+1.46),(2.57,-6.87,L1+1.15),None,49),
        "life_gallery":((2.40,-8.17,b+1.59),(8.14,-4.03,b+1.43),None,25),
        "marine_gallery":((-10.38,-5.04,c+1.65),(-10.7,-10.2,c+1.42),None,28),
        "marine_detail":((-10.96,-6.71,c+1.64),(-12.16,-10.20,c+1.60),None,46),
        "marine_turtle":((-10.18,-7.61,c+1.70),(-10.36,-9.67,c+.835),None,47),
        "peacock_case":((-2.93,-3.09,c+1.57),(-2.94,-6.69,c+1.41),None,37),
        "bird_cases":((-.94,1.72,c+1.55),(-3.47,-1.63,c+1.28),None,31),
        "aquatic_storage":((3.95,15.51,c+1.57),(2.02,21.8,c+1.46),None,24),
        "memorial":((-20.26,-6.10,d+1.52),(-20.31,-2.05,d+1.40),None,30),
        "memorial_bust":((-20.33,-3.365,d+1.34),(-20.33,-2.05,d+1.193),None,49),
        "memorial_bust_threequarter":((-19.39,-3.438,d+1.36),(-20.33,-2.06,d+1.215),None,51),
        "working_floor":((7.03,17.19,e+1.57),(5.07,21.29,e+1.33),None,22),
        "main_stair":((9.75,5.42,b+1.43),(9.65,10.12,b+1.98),None,22),
    }


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=SCENE
    setup(scene)
    scene["project_crs"]="EPSG:32649 in fixed V01 local metric XY"
    scene["world_origin_json"]=json.dumps(CONTEXT["coordinates"]["origin_v01"])
    scene["z_base_reference"]="EGM2008 campus display altitude"
    scene["geometry_status"]=STUDY["display_revision"]
    site=read_site()
    builder=Builder(scene,CONTEXT,{"transformation":TRANSFORM},palette())
    outer_straights(builder)
    curvature_face(builder,site)
    roof_and_floors(builder,site)
    site_surfaces(builder,site)
    internal_zones(builder)
    stairs(builder)
    furnish(builder)
    title_geometry(builder)
    for objid,i in (("PLATE-L1",2),("PLATE-L5",3),("ARC-PLINTH",3),("ENTRY-THREE-ARCS",3),
                   ("WALL-24-L1",1),("ROOF-POD-north-tip",2),("STAIRS-PUBLIC",0),("COURTYARD-DISPLAY",4)):
        builder.control(objid,i)
    model=builder.records
    model.update({k:CONTEXT[k] for k in ("part_id","entity_id","geometry_revision")})
    model.update({"scene":SCENE,"collection":"Campus_Model","site_contacts":[{"id":p["id"],"xyz":xyz(p["xyz"])} for p in site["site_contacts"]],
                  "display_geometry_revision":STUDY["display_revision"],"display_height_unapproved":True,
                  "true_height_m":None,"true_base_H_m":None,"layout_measurements_approved":False,
                  "levels":[{"id":key,"floor_z_m":z,"state":"inferred"} for key,z in LEVELS.items()],
                  "gallery_length_m":builder.gallery_line_m,"asset_contacts":builder.asset_contacts,
                  "diagnostic_glazing_objects":builder.emit_case_glass,"old_to_evidence_projection_comparison":STUDY["areas"],
                  "floor_plate_design_areas_m2":site["floor_areas_m2"],"roof_z_m":ROOF,"road_ties":site["road_ties"],
                  "local_site_works":site["work_preview"],"sector_y_north_basis":V})
    (DIR/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    guide=bpy.data.collections.new("相机与核验")
    scene.collection.children.link(guide)
    for key,args in view_schedule().items():
        obj=camera(scene,key,*args,folder=guide)
        if key=="exterior":
            scene.camera=obj
    bpy.context.preferences.filepaths.save_version=0
    for s in bpy.data.screens:
        for area in s.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_perspective="CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str(DIR/"model.blend"),compress=True)
    print(json.dumps({"components":len(builder.objects),"levels":len(LEVELS),"rooms":len(model["rooms"]),
                      "fixtures":sum(len(r["fixture_ids"]) for r in model["rooms"]),
                      "gallery_length_m":model["gallery_length_m"]},ensure_ascii=False))


def slice_mesh(obj,label,planes):
    source=obj.data
    bm=bmesh.new()
    bm.from_mesh(source)
    for point,normal in planes:
        if not bm.faces:
            break
        info=bmesh.ops.bisect_plane(bm,geom=[*bm.faces,*bm.edges,*bm.verts],dist=.000041,
                                    plane_co=point,plane_no=normal,clear_inner=True,clear_outer=False)
        border=[e for e in info["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if 2<len(border)<2400:
            bmesh.ops.holes_fill(bm,edges=border,sides=0)
    if not bm.faces:
        bm.free()
        return None
    mesh=bpy.data.meshes.new(label+" "+obj.name)
    for p in source.materials:
        mesh.materials.append(p)
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(label+" "+obj.name,mesh)


def section_view(name):
    s=bpy.data.scenes.new("切开复核 / "+name)
    setup(s)
    objs=[o for o in bpy.data.collections["Campus_Model"].all_objects if o is not None and o.type=="MESH"]
    if name=="section":
        run=(*V,0)
        cut=xyz((0.,-7.42,L1))
        for obj in objs:
            if obj.get("role") in {"exhibit_glazing","site"}:
                continue
            distance=[(v.co-Vector(cut)).dot(Vector(run)) for v in obj.data.vertices]
            if min(distance)>.001:
                s.collection.objects.link(obj)
            elif max(distance)>.001:
                tip=slice_mesh(obj,"section",[(cut,run)])
                if tip:
                    s.collection.objects.link(tip)
        s.camera=camera(s,name,(31.,-52.,36.9),(-6.54,3.1,23.93),50.65)
        return s
    lev=name.split("_",1)[1]
    z=LEVELS[lev]
    for obj in objs:
        key=obj["component_id"]
        role=obj["role"]
        if role=="exhibit_glazing" or obj.get("component_group") in {"场地显示","屋面","外壳接地","外部踏步"}:
            continue
        if obj["model_level"]==lev and role not in {"wall","door","window","stair","rail","equipment"}:
            s.collection.objects.link(obj)
            continue
        if obj["model_level"]!=lev and obj.get("component_group") not in {"弧立面","楼梯电梯"}:
            continue
        if obj.get("room_id") and role not in {"wall","door","window"}:
            if not key.startswith("LIGHTS-"):
                s.collection.objects.link(obj)
            continue
        zz=[p.co.z for p in obj.data.vertices]
        if min(zz)>z+1.14 or max(zz)<z-.35:
            continue
        tip=slice_mesh(obj,name,[((0,0,z-.279),(0,0,1)),((0,0,z+1.145),(0,0,-1))])
        if tip:
            s.collection.objects.link(tip)
    s.camera=camera(s,name,(-5.45,.78,z+54.),(-5.45,4.7,z),56.45)
    return s


def render(which):
    bpy.ops.wm.open_mainfile(filepath=str(DIR/"model.blend"),load_ui=False)
    s=bpy.data.scenes[SCENE]
    folder=DIR/"visual"
    folder.mkdir(exist_ok=True)
    names=which or [*view_schedule(),"section",*("floor_"+x for x in LEVELS)]
    portrait_envelope={}
    for name in names:
        diag=name=="section" or name.startswith("floor_")
        active=section_view(name) if diag else s
        bpy.context.window.scene=active
        saved=[]
        if not diag:
            active.camera=bpy.data.objects[name]
            objs=[o for o in bpy.data.collections["Campus_Model"].all_objects if o is not None]
            for obj in objs:
                closed_case=obj.get("role")=="exhibit_glazing"
                pure=name in {"north","south","west","east"} and obj.get("component_group")=="场地显示"
                if closed_case or pure:
                    saved.append((obj,obj.hide_render))
                    obj.hide_render=True
        if name in {"memorial_bust","memorial_bust_threequarter"}:
            portrait_envelope[name]=portrait_readback_view(active,name)
            (DIR/"纪念像取景实读.json").write_text(json.dumps(portrait_envelope,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        size=(1460,1036) if name in {"exterior","section","elephant_detail","polar_bear","fossil_panel"} else (1320,917)
        active.render.resolution_x,active.render.resolution_y=size
        active.render.filepath=str(folder/(name+".png"))
        try:
            bpy.ops.render.render(write_still=True,scene=active.name)
        finally:
            for obj,value in saved:
                obj.hide_render=value
        print("RENDER",name,flush=True)
        if diag:
            bpy.context.window.scene=s
            bpy.data.scenes.remove(active)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","render"))
    parser.add_argument("--views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        create()
    else:
        render(args.views)
