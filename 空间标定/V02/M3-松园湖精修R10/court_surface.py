"""Use the true projection of the 386 courtyard floor to keep the garden outside the classrooms."""
import bpy
import numpy as np
from scene_io import DATA,read
from site_refit import (matrix_coords, triangles, ground_tree, earthwork,
                        updates_for_roots, garden_adjustments)


def fit_under_slab(scene):
    obj=next(o for o in scene.objects if o.get("component_id")=="R10/SITE/GROUND")
    xyz=matrix_coords(obj)
    faces=triangles(obj)
    dz=np.zeros(len(xyz))
    with np.load(DATA/"廊前调坡.npz") as job:
        indices=job["ids"]
        if np.max(abs(xyz[indices,:2]-job["xy"]))>.00005 or np.max(abs(xyz[indices,2]-job["old"]))>.00005:
            raise ValueError("善思堂廊前区域被上一道工序改变")
        dz[indices]=job["dz"]
    revised=xyz.copy()
    revised[:,2]+=dz
    changes=earthwork(xyz,faces,dz)
    bounds=[changes["transition_triangle_bounds_xy_m"]]
    old=ground_tree(xyz,faces)
    updated=ground_tree(revised,faces)
    trees=updates_for_roots(scene,old,updated,bounds)
    garden=garden_adjustments(scene,old,updated,bounds)
    obj.data.vertices.foreach_set("co",revised.astype(np.float32).ravel())
    obj.data.update()
    for root,shift,record in trees:
        root.location.z+=shift
        if "root_z_display" in root:
            root["root_z_display"]=float(root["root_z_display"])+shift
    for part,coords,record in garden:
        part.data.vertices.foreach_set("co",coords.ravel())
        part.data.update()
    bpy.context.view_layer.update()
    return {"status":"inferred_display","extent":read(DATA/"廊前调坡.json"),
            "earthwork":changes,"roots":[item[-1] for item in trees],"garden":[item[-1] for item in garden]}
