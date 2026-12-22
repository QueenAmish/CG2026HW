"""Reopen the saved 343 model and produce the orthographic and diagnostic images.

Blender -b -t 5 -P render_press.py
For a selected subset, append -- south exterior section floor_L1
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
VISUAL=ROOT/"visual"
VISUAL.mkdir(exist_ok=True)
MODEL=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
frame=MODEL["frame"]
origin=Vector(frame["origin_xy_m"])
u=Vector(frame["x_axis"])
v=Vector(frame["y_axis"])
L=frame["plan_length_m"]
W=frame["plan_depth_m"]
mid=L/2
levels={row["id"]:row["floor_z_m"] for row in MODEL["levels"]}
base=levels["L1"]


def world(p):
    x,y,z=p
    q=origin+x*u+y*v
    return Vector((q.x,q.y,z))


def axes(side, dist):
    theta={"south":(0,-1),"north":(0,1),"east":(1,0),"west":(-1,0)}[side]
    world_x=theta[0]*dist
    world_y=theta[1]*dist
    return (mid+world_x*u.x+world_y*u.y,W*.49+world_x*v.x+world_y*v.y,21.15)


def open_scene():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    scene=bpy.data.scenes[MODEL["scene"]]
    bpy.context.window.scene=scene
    bulb=ROOT/"neutral_white_model.sl"
    lights=bpy.context.preferences.studio_lights
    if lights.get(bulb.name) is None:
        lights.load(str(bulb),"STUDIO")
    scene.display.shading.studio_light=bulb.name
    scene.view_settings.view_transform="Standard"
    scene.world.color=(.85,.85,.85)
    return scene


def shot(scene,location,target,scale,width=1440,height=1000,perspective=False,lens=23):
    camera=scene.camera
    camera.location=world(location)
    point=world(target)
    camera.rotation_euler=(point-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="PERSP" if perspective else "ORTHO"
    camera.data.lens=lens
    camera.data.ortho_scale=scale
    camera.data.clip_start=.04
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.render.image_settings.color_mode="RGB"
    scene.display.render_aa="16" if perspective else "8"


def slice_meshes(scene, planes, omit_site=False, site_only=False):
    all_objects=list(bpy.data.collections["Campus_Model"].all_objects)
    cut_material=bpy.data.materials.get("Review | cut surface")
    if cut_material is None:
        cut_material=bpy.data.materials.new("Review | cut surface")
        cut_material.diffuse_color=(.47,.47,.46,1)
    for obj in all_objects:
        if site_only and obj.get("role") not in {"site","site_detail"}:
            continue
        if omit_site and obj.get("role") in {"site","site_detail"}:
            obj.hide_render=True
            continue
        values=[(p,n,[(obj.matrix_world@Vector(co)-p).dot(n) for co in obj.bound_box]) for p,n in planes]
        if any(max(distances)<-1e-5 for _,_,distances in values):
            obj.hide_render=True
            continue
        needs=[(p,n) for p,n,distances in values if min(distances)<-1e-5]
        if not needs:
            continue
        mesh=obj.data.copy()
        mesh.materials.append(cut_material)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        for p,n in needs:
            if not bm.faces:
                break
            working=list(bm.verts)+list(bm.edges)+list(bm.faces)
            res=bmesh.ops.bisect_plane(bm,geom=working,dist=.0001,plane_co=p,plane_no=n,
                                       clear_inner=True,clear_outer=False)
            # Preserve original faces on the cut and add caps only on closed loops.
            edges=[e for e in res["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if not edges or obj.get("role") in {"site","site_detail","roof"}:
                continue
            incident={}
            for edge in edges:
                for vert in edge.verts:
                    incident.setdefault(vert,[]).append(edge)
            pending=set(edges)
            for first in edges:
                if first not in pending:
                    continue
                a,b=first.verts
                loop=[a,b]
                pending.remove(first)
                while len(incident.get(b,()))==2 and b!=a:
                    following=[edge for edge in incident[b] if edge in pending]
                    if not following:
                        break
                    edge=following[0]
                    pending.remove(edge)
                    b=edge.other_vert(b)
                    if b!=a:
                        loop.append(b)
                if b==a and len(loop)>=3:
                    try:
                        face=bm.faces.new(loop)
                        face.material_index=len(mesh.materials)-1
                    except ValueError:
                        pass
        if bm.faces:
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.normal_update()
            bm.to_mesh(mesh)
            mesh.update()
            obj.data=mesh
        else:
            obj.hide_render=True
        bm.free()


def section_plane_y(y):
    return world((0,y,0)),Vector((v.x,v.y,0))


def section_plane_x(x):
    return world((x,0,0)),Vector((u.x,u.y,0))


def elevation_site(scene,side):
    # Crop distant terrain while retaining the surveyed slope in front of the wall.
    # A temporary earth section masks the actual basement in the unsectioned elevations.
    mesh_obj=next(obj for obj in bpy.data.collections["Campus_Model"].all_objects
                  if obj.get("component_id")=="site-native-cut")
    terrain=BVHTree.FromPolygons([mesh_obj.matrix_world@vert.co for vert in mesh_obj.data.vertices],
                                [list(face.vertices) for face in mesh_obj.data.polygons])
    polygon=MODEL["site_model"]["replaces_frozen_surface_inside_xy"]
    xy=[((Vector(p)-origin).dot(u),(Vector(p)-origin).dot(v)) for p in polygon]
    x0,x1=min(p[0] for p in xy)+.008,max(p[0] for p in xy)-.008
    y0,y1=min(p[1] for p in xy)+.008,max(p[1] for p in xy)-.008
    if side in {"south","north"}:
        line=-2.33 if side=="south" else W+.68
        point,normal=section_plane_y(line)
        if side=="north":
            normal=-normal
        profile=[(x0+(x1-x0)*i/160,line) for i in range(161)]
    else:
        line=-1.15 if side=="west" else L+.95
        point,normal=section_plane_x(line)
        if side=="east":
            normal=-normal
        profile=[(line,y0+(y1-y0)*i/160) for i in range(161)]
    top=[]
    for x,y in profile:
        hit=terrain.ray_cast(world((x,y,42)),Vector((0,0,-1)),38)[0]
        if hit is not None:
            top.append(hit)
    if len(top)<2:
        raise ValueError(f"Missing grade section for {side}")
    floor_z=levels["B1"]-3
    verts=[tuple(p) for p in top]+[(p.x,p.y,floor_z) for p in top]
    count=len(top)
    faces=[(i,i+1,count+i+1,count+i) for i in range(count-1)]
    if side in {"east","south"}:
        faces=[f[::-1] for f in faces]
    mesh=bpy.data.meshes.new("Review | ground masking section")
    mesh.from_pydata(verts,[],faces)
    mat=bpy.data.materials.new("Review | earth section")
    mat.diffuse_color=(.72,.72,.70,1)
    mesh.materials.append(mat)
    curtain=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(curtain)
    slice_meshes(scene,[(point,normal)],site_only=True)


def activate(scene, name):
    if name in {"exterior","roof","wall_site","corner_northeast",
                "corner_southeast","entry_south","frozen_comparison"}:
        for obj in bpy.data.objects:
            if obj.get("review_only")=="context":
                obj.hide_render=False
    else:
        scene.display.shading.show_shadows=False
    if name in {"south","east","north","west"}:
        elevation_site(scene,name)
        loc=axes(name,43)
        target=(mid,W*.49,21.15)
        scale=24.7 if name in ("south","north") else 19.7
        shot(scene,loc,target,scale,width=1536,height=960)
        return
    if name.startswith("floor_"):
        lev=name[6:]
        z=levels[lev]
        slice_meshes(scene,[(world((0,0,z-.20)),Vector((0,0,1))),
                            (world((0,0,z+1.46)),Vector((0,0,-1)))],omit_site=True)
        shot(scene,(mid,W*.49,52),(mid,W*.49,z),21.6,width=1512,height=1000)
        return
    if name=="section":
        slice_meshes(scene,[section_plane_y(4.63)])
        shot(scene,(mid,-39,23.8),(mid,W*.51,20.74),23.4,width=1580,height=1024)
        return
    if name=="site_section":
        slice_meshes(scene,[section_plane_x(mid)])
        shot(scene,(-36,1.15,23.0),(mid,1.35,20.68),19.85,width=1490,height=1148)
        return
    if name=="section_stairs":
        slice_meshes(scene,[section_plane_y(4.63)])
        shot(scene,(7.65,-22.8,22.5),(6.40,5.5,19.88),12.9,width=1220,height=1180)
        return
    if name=="frozen_comparison":
        for obj in bpy.data.objects:
            if obj.get("review_only") in {"frozen_outline","site_seam"}:
                obj.hide_render=False
        shot(scene,(mid+12,-17,48),(mid,W*.34,20.6),29.6,width=1440,height=1130)
        return
    views={
        "exterior":((mid-15.1,-28,31.6),(mid-1.35,W*.45,21.50),29.4,1500,1080,False,42),
        "wall_site":((-10.0,-15.0,22.6),(4.58,1.3,18.71),17.7,1440,960,False,42),
        "corner_northeast":((31.6,W+17.3,29.7),(L-2.9,W-1.1,20.97),19.7,1400,1050,False,42),
        "corner_southeast":((L+16.8,-14.8,28.5),(L-1.9,1.25,21.60),18.8,1400,1070,False,43),
        "entry_south":((mid-2.96,-9.00,21.23),(mid,0,19.85),8.1,1320,1056,False,42),
        "roof":((mid-5.8,-5.7,43),(mid,W*.50,25.72),22.2,1440,1080,False,40),
        "roof_hip_detail":((L+4.4,W+3.2,31.9),(L-2.78,W*.58,26.06),7.5,1440,1040,False,45),
        "interior":((.69,2.40,levels["L2"]+1.48),(4.09,1.35,levels["L2"]+1.13),0,1400,992,True,19),
        "room_meeting":((12.20,2.63,levels["L2"]+1.53),(14.43,1.44,levels["L2"]+1.06),0,1320,990,True,20),
        "room_proof":((10.65,5.29,base+1.53),(14.23,6.46,base+1.09),0,1320,990,True,21),
        "room_archive":((6.27,2.04,levels["B1"]+1.40),(2.71,1.03,levels["B1"]+1.00),0,1320,990,True,19),
    }
    loc,target,scale,w,h,kind,lens=views[name]
    shot(scene,loc,target,scale,w,h,kind,lens)


NAMES=("south","east","north","west","exterior","wall_site","section","interior",
       "floor_B1","floor_L1","floor_L2","roof","corner_northeast","corner_southeast",
       "entry_south","site_section","section_stairs","room_archive","room_meeting","room_proof","frozen_comparison",
       "roof_hip_detail")
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
for name in args or NAMES:
    if name not in NAMES:
        raise ValueError(name)
    start=time.perf_counter()
    scene=open_scene()
    activate(scene,name)
    scene.render.filepath=str(VISUAL/(name+".png"))
    bpy.ops.render.render(write_still=True)
    print(f"{name}: {time.perf_counter()-start:.2f} sec",flush=True)

