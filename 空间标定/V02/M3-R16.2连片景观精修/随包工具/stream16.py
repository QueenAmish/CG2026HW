"""Conservative render-only residency. Never writes the edited copy to the source file."""
import bpy,math
import numpy as np
from mathutils import Vector
from budget16 import memory

def prepare(scene,keys,release=True):
    indoor=all(k.startswith(("I","H")) for k in keys)
    cameras=[next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(k+"_")) for k in keys]
    # Frustum bounds are intentionally enlarged. Keep a full local neighbourhood for reflections and shadows.
    def frustum(cam):
        eye=cam.matrix_world.translation
        inv=cam.matrix_world.inverted()
        is_ortho=cam.data.type=="ORTHO"
        half=cam.data.ortho_scale*.5 if is_ortho else cam.data.sensor_width*.5/cam.data.lens
        def visible(center,radius,guard):
            p=inv@center
            d=-p.z
            r=radius+guard
            if d < -r:return False
            if is_ortho:return abs(p.x)<half+r and abs(p.y)<.92*half+r
            return abs(p.x)<d*half+r*(1+half*half)**.5 and abs(p.y)<d*.86*half+r*(1+.78*half*half)**.5
        return visible,eye
    queries=[frustum(cam) for cam in cameras]
    scene.camera=cameras[0]
    scene.frame_set(1);bpy.context.view_layer.update()
    removed=[];polygons=0
    overhead=all(c.data.type=="ORTHO" for c in cameras)
    for o in scene.objects:
        if o.type not in ("MESH","CURVE","FONT","LIGHT"):continue
        if o.type=="LIGHT" and o.data.type=="SUN":continue
        if o.hide_render and o.type=="MESH":continue
        cid=o.get("component_id","")
        pid=o.get("part_id","")
        role=o.get("role","")
        points=o.type=="MESH" and len(o.data.polygons)==0
        if o.type=="LIGHT":
            p=o.matrix_world.translation;r=2.
        else:
            a=o.matrix_world@Vector(o.bound_box[0]);b=o.matrix_world@Vector(o.bound_box[6])
            p=(a+b)*.5;r=(a-b).length*.5
        dist=min((p-eye).length for _,eye in queries)-r
        guard=25. if points or role in ("woody_geometry","crown") else 18.
        keep=any(inside(p,r,guard) for inside,_ in queries)
        if dist<34.:keep=True
        # The original high models retain the actual furniture of each room. Skip only fine
        # room contents in far buildings, behind their exterior walls and distant glazing.
        if role in ("furniture","equipment") and dist>73. and not indoor:keep=False
        if indoor:
            if any(str(pid).endswith("0000"+k[1:]) for k in keys):keep=True
            elif dist>95. and (points or role in ("furniture","sculpture","equipment","sign") or o.type=="LIGHT"):keep=False
            elif pid and not str(pid).endswith(("000010","000011","000037","000038")) and dist>42.:keep=False
            if dist>74. and not str(pid).endswith(("000010","000011","000037","000038")) and r<44.:keep=False
            if dist>125. and o.type!="LIGHT" and r<22.:keep=False
            if cid.startswith(("R152/TURF/","R16/PLANTING/TURF/","R13/")) and points:keep=False
            if o.type=="LIGHT" and not o.get("component_id","").startswith("R16/") and dist>45.:keep=False
        if o.type=="LIGHT" and dist<50.:keep=True
        if indoor and not any(str(pid).endswith("0000"+k[1:]) for k in keys) and dist>46. and role in ("furniture","equipment","sculpture","sign"):keep=False
        if overhead and o.type=="LIGHT":keep=False
        if overhead and (cid.startswith(("R16/PLANTING/TURF/","R152/TURF/"))):keep=False
        if not keep:
            removed.append(o)
            if o.type=="MESH":polygons+=len(o.data.polygons)
    # No deletion of linked data, no file writes. Keep the full master openable.
    if release:
        # This process is render-only. Release unreferenced datablocks before the Cycles BVH build.
        # Never remove parent objects or files from disk.
        protected=set(o.parent for o in scene.objects if o.parent)
        disposable=set(removed)-protected
        for obj in protected.intersection(removed):obj.hide_render=True
        if disposable:
            bpy.data.batch_remove(ids=list(disposable))
            bpy.data.orphans_purge(do_recursive=True)
    else:
        for o in removed:o.hide_render=True
    scene.view_layers[0].update()
    print("Render-only nonresident",len(removed),polygons,flush=True)
    memory()
    return {"outside_or_far_indoor_detail":len(removed),"camera_guard_m":18.,"full_near_radius_m":34.,
            "indoor_window_grass_level":"root shader" if indoor else "camera LOD"}
