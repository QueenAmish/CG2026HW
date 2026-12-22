"""Reopen saved 277 white model and produce the recorded review cameras."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from build124 import D, ENTRY_X, PYN, W, Z, local, world


VIEWS = {
    "south":((W/2,-100,24.05),(W/2,7,24.05),70,False,None),
    "east":((W+90,13.1,24.05),(W/2,13.1,24.05),36,False,None),
    "north":((W/2,101,24.05),(W/2,10,24.05),71,False,None),
    "west":((-100,13.1,24.05),(W/2,13.1,24.05),36,False,None),
    "exterior":((23.3,84,50),(W/2,4.7,23.45),73,False,None),
    "roof":((31,13,86),(31,13,24),69,False,"straight"),
    "wall_site":((39,-17,22.1),(47.3,.57,20.26),22.7,False,"site"),
    "north_entry":((17.75,17.55,21.25),(ENTRY_X+.30,PYN,23.53),23.5,True,None),
    "north_approach":((17.8,19.85,21.42),(ENTRY_X+.25,11.91,21.05),20.,True,"approach"),
    "turn_northeast":((72,40,38),(50,15,24),38,False,None),
    "turn_southwest":((-19,-19,27),(11,4.1,23.18),31,False,None),
    "porch_railing":((14.70,13.95,25.58),(16.81,10.34,24.80),39,True,None),
    "section":((W*.48,-80,30.1),(W*.49,6.44,24.46),68.5,False,"long"),
    "stair_section":((47.0,1.8,26.72),(42.,8.2,23.8),12.6,False,"stair"),
    "interior":((24.6,9.78,Z[0]+1.65),(18.73,8.66,Z[0]+.97),23.,True,None),
    "radiography":((43.82,2.83,Z[0]+1.58),(40.08,1.57,Z[0]+1.07),23.,True,None),
    "dentistry":((4.58,2.63,Z[1]+1.58),(1.26,1.69,Z[1]+.98),23.,True,None),
    "floor_L1":((29.65,13.3,80),(29.65,13.3,Z[0]),65.6,False,"floor0"),
    "floor_L2":((29.65,13.3,80),(29.65,13.3,Z[1]),65.6,False,"floor1"),
    "floor_L3":((29.65,13.3,80),(29.65,13.3,Z[2]),65.6,False,"floor2"),
    "comparison_after":((51,74,49),(29.7,8.5,24.1),72.,False,None),
    "comparison_before":((51,74,49),(29.7,8.5,24.1),72.,False,"legacy"),
}

# Use a fixed colour temperature and subdued neutral surfaces across the camera set.
def set_style(scene, category):
    scene.render.engine = "BLENDER_WORKBENCH"
    shading=scene.display.shading
    shading.light = "STUDIO"
    shading.studio_light = "paint.sl"
    shading.color_type = "MATERIAL"
    shading.show_shadows = category != "plan"
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.cavity_ridge_factor = 1.16
    shading.cavity_valley_factor = 1.18
    shading.curvature_ridge_factor = 1.16
    shading.curvature_valley_factor = 1.22
    shading.show_object_outline = False
    shading.background_type = "WORLD"
    scene.world.color = (.39,.39,.39)
    scene.render.film_transparent = False
    scene.display.render_aa = "16"
    scene.view_settings.view_transform="Standard"
    scene.render.resolution_x,scene.render.resolution_y=(1560,970) if category=="plan" else (1460,890)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"


def sliced(obj, pos, normal):
    wm = obj.matrix_world
    if not obj.data.vertices:
        return
    dd = [(wm @ vert.co - pos).dot(normal) for vert in obj.data.vertices]
    if min(dd)>-.0001:
        obj.hide_render=True
        return
    if max(dd)<.0001:
        return
    inv=wm.inverted()
    clone=obj.data.copy()
    obj.data=clone
    bm=bmesh.new()
    bm.from_mesh(clone)
    geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
    info=bmesh.ops.bisect_plane(bm,geom=geom,dist=.0001,plane_co=inv@pos,
         plane_no=wm.to_3x3().transposed() @ normal,clear_outer=True)
    rim=[e for e in info["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if rim:
        bmesh.ops.holes_fill(bm,edges=rim,sides=0)
    bm.to_mesh(clone)
    bm.free()


def legacy(scene):
    path=ROOT/"prior_R193_body.npz"
    with np.load(path) as data:
        loops,starts=data["loops"],data["start"]
        fed=np.append(starts,len(loops))
        faces=[tuple(loops[i:j].tolist()) for i,j in zip(fed,fed[1:])]
        mesh=bpy.data.meshes.new("R19.3 124 archived body")
        mesh.from_pydata(data["v"].tolist(),[],faces)
        mesh.update()
        for j in range(12):
            mat=bpy.data.materials.new("archive display "+str(j))
            h=.40 if j in (3,5) else .57 if j in (0,4,7,8,10) else .64
            mat.diffuse_color=(h,h,h-.019,1)
            mesh.materials.append(mat)
        for p,slot in zip(mesh.polygons,data["slot"]):
            p.material_index=int(slot)
    old=bpy.data.objects.new("R19.3 124 archived body",mesh)
    scene.collection.objects.link(old)


def site_context(scene, mode):
    # Context is shown only in these diagnostic views. It is outside Campus_Model.
    with np.load(ROOT/"site_context.npz") as src:
        source=src["tri"]
    if mode=="site":
        planes=((1,True,-.018),(1,False,-11),(0,False,28),(0,True,68))
    else:
        planes=((1,False,D+.018),(1,True,24),(0,False,10),(0,True,34))
    verts,faces=[],[]
    for triangle in source:
        poly=[np.array(local(p),dtype=float) for p in triangle]
        for axis,maximum,value in planes:
            if not poly:
                break
            result=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                inside_a=a[axis]<=value if maximum else a[axis]>=value
                inside_b=b[axis]<=value if maximum else b[axis]>=value
                if inside_a:
                    result.append(a)
                if inside_a!=inside_b:
                    fraction=(value-a[axis])/(b[axis]-a[axis])
                    result.append(a+(b-a)*fraction)
            poly=result
        if len(poly)>=3:
            start=len(verts)
            verts.extend(world((p[0],p[1],p[2]-.004)) for p in poly)
            faces.append(tuple(range(start,start+len(poly))))
    m=bpy.data.meshes.new("R19.3 ground readback excerpt")
    m.from_pydata(verts,[],faces)
    m.update()
    mat=bpy.data.materials.new("R19.3 terrain context neutral")
    mat.diffuse_color=(.49,.487,.469,1.)
    m.materials.append(mat)
    o=bpy.data.objects.new(m.name,m)
    scene.collection.objects.link(o)


def picture(name,blend_path=None):
    source=blend_path if blend_path is not None else ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene=bpy.context.scene
    building=bpy.data.collections["Campus_Model"]
    location,target,focal,perspective,mode=VIEWS[name]
    data=bpy.data.cameras.new("Verification "+name)
    cam=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(cam)
    cam.location=world(location)
    cam.rotation_euler=(Vector(world(target))-cam.location).to_track_quat("-Z","Y").to_euler()
    data.type="PERSP" if perspective else "ORTHO"
    data.lens=focal if perspective else 36
    if not perspective:
        data.ortho_scale=focal
    data.clip_start=.045
    scene.camera=cam
    set_style(scene,"plan" if mode and mode.startswith("floor") else "")
    if name.startswith("match_"):
        scene.render.resolution_x,scene.render.resolution_y=1440,1080
    if mode=="legacy":
        for ob in list(building.all_objects):
            ob.hide_render=True
        legacy(scene)
    if mode in {"site","approach"}:
        site_context(scene,mode)
    if mode=="straight":
        cam.rotation_euler.z=math.atan2(world((1,0,0))[1]-world((0,0,0))[1],
                                        world((1,0,0))[0]-world((0,0,0))[0])
    if mode and mode.startswith("floor"):
        lev=int(mode[-1])
        cam.rotation_euler=(0,0,math.atan2(world((1,0,0))[1]-world((0,0,0))[1],
                                          world((1,0,0))[0]-world((0,0,0))[0]))
        for ob in list(building.all_objects):
            if ob.get("building_level")==f"L{lev+1}":
                sliced(ob,Vector((0,0,Z[lev]+1.52)),Vector((0,0,1)))
            else:
                ob.hide_render=True
    elif mode in {"long","stair"}:
        pos=Vector(world((0,5.22 if mode=="long" else 7.11,24)))
        normal=(Vector(world((0,-1,0)))-Vector(world((0,0,0)))).normalized()
        for ob in list(building.all_objects):
            sliced(ob,pos,normal)

    dst=ROOT/"visual"
    dst.mkdir(exist_ok=True)
    scene.render.filepath=str(dst/f"{name}.png")
    bpy.ops.render.render(write_still=True)
    return {"name":name,"position_xyz":list(world(location)),"target_xyz":list(world(target)),
            "lens_mm_or_ortho_scale":focal,"mode":mode,"perspective":perspective}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names",nargs="*",metavar="VIEW")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    names=args.names or VIEWS
    if set(names)-VIEWS.keys():
        parser.error(f"Unknown view: {set(names)-VIEWS.keys()}")
    records=[picture(name) for name in names]
    path=ROOT/"visual"/"cameras.json"
    prev=json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    prev.update({i["name"]:i for i in records})
    prev["model_sha256"]=hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest()
    path.write_text(json.dumps(prev,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()
