"""Verify stair elevation and lake-path transitions in the two saved scene copies."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene_readback import HERE, R10, WORK, digest, faces, open_copy, vertices

sys.path.insert(0,str(R10/"园林/场地修正"))
from site_refit import ground_tree, matrix_coords, saved_part, triangles
from verify_refit import probe_sets


CONTACTS={"湖岸西段双级踏步": (248.25015,377.73810),"北岸转东侧林径": (297.49325,370.21477),
          "林径折向沿湖东路": (309.2,366.3),"沿湖东路至车行道": (322.1,329.4),
          "湖东北林径至同舟轩": (324.95,366.66),"亭台向南接引道": (291.58,335.32)}


def review(scene):
    bpy.context.view_layer.update()
    source=next(obj for obj in scene.objects if obj.get("component_id")=="R10/SITE/GROUND")
    ground=ground_tree(matrix_coords(source),triangles(source))
    stairs=saved_part(scene,"000278","south-steps")
    xyz=vertices(stairs)
    face=faces(stairs)[0]
    a,b=xyz[face[:,1]]-xyz[face[:,0]],xyz[face[:,2]]-xyz[face[:,0]]
    normals=np.cross(a,b)[:,2]
    bands={
        "positive_winding_z_m":np.unique(xyz[face[normals>.00005]][:,:,2].round(5)).tolist(),
        "negative_winding_z_m":np.unique(xyz[face[normals<-.00005]][:,:,2].round(5)).tolist(),
    }
    contacts=[{k:v for k,v in row.items() if k not in {"samples","probes_detail"}}
              for row in probe_sets(scene,ground,ground) if row.get("name",row.get("id","")).startswith("359")]
    if len(contacts)!=4:
        result=probe_sets(scene,ground,ground)[-4:]
        contacts=[{k:v for k,v in row.items() if k not in {"samples","probes_detail"}} for row in result]
    entries={}
    for name,xy in CONTACTS.items():
        near=[]
        for dx,dy in ((0.,0.),(-.30,0.),(.30,0.),(0.,-.30),(0.,.30)):
            h,_,index,_=ground.ray_cast((xy[0]+dx,xy[1]+dy,66.),(0.,0.,-1.),85.)
            if h is None:
                raise ValueError(f"湖边接点缺失承托 {name}")
            code=int(source.data.attributes["source_surface_code"].data[index].value)
            near.append([float(h.z),code])
        entries[name]={"xy_m":xy,"support_z_and_code":near}
    return {"stairs_winding":bands,"south_arcs":contacts,"lake_transition_controls":entries}


def main():
    scene=open_copy()
    old=review(scene)
    result=WORK/"R11道路独立复件.blend"
    bpy.ops.wm.open_mainfile(filepath=str(result),load_ui=False,use_scripts=False)
    new=review(bpy.context.scene)
    if old!=new:
        raise ValueError("道路修复改变了南弧踏面或湖岸接点的保存版回读。")
    out={"after_scene_sha256":digest(result),"same_as_R10":True,"records":new}
    (HERE/"南弧与湖岸接点回读.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print("R11 STEPS",new["stairs_winding"],"SOUTH CONTACTS",len(new["south_arcs"]),"LAKE NODES",len(CONTACTS),flush=True)


if __name__=="__main__":
    main()
