"""Read the active exterior ground meshes and the library stair anchors in R06."""

from pathlib import Path
import gzip
import json
import sys

import bpy
import numpy as np


ROOT=Path(__file__).resolve().parent
R05=ROOT.parent/"M3-中轴景观道精修R05"
sys.path[:0]=[str(R05/"共用")]
from blender_campus_environment import sha


SITE_NAMES=("terrain","ground","forecourt","outer_slab","landscape","site","apron","plaza",
            "level_pad","grading","slope","pavement","paving","court_surface","earth","grade",
            "regrade","hardstand","sidewalk","wall_site","场地","接地","地坪","前场",
            "坡道","地形","地面","铺地","广场","铺装","场坪")
SKIP=("roof","interior","furniture","floor_","l1_","l2_","l3_","l4_","l5_","l6_")


def vertices(obj):
    p=np.empty(len(obj.data.vertices)*3,np.float32)
    obj.data.vertices.foreach_get("co",p)
    mat=np.asarray(obj.matrix_world)
    return p.reshape((-1,3)) @ mat[:3,:3].T + mat[:3,3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    coords=np.empty(len(obj.data.loop_triangles)*3,np.int32)
    obj.data.loop_triangles.foreach_get("vertices",coords)
    groups=np.empty(len(obj.data.loop_triangles),np.int32)
    obj.data.loop_triangles.foreach_get("material_index",groups)
    return np.column_stack([coords.reshape((-1,3)),groups])


def main():
    source=Path(sys.argv[-1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    root=bpy.data.collections["现有白模 · 高精度外观"]
    registered=[c for c in root.children_recursive if c.get("integration_scope")=="exterior"]
    out=[]
    saved=[]
    examined=set()
    for group in registered:
        part=group.get("part_id","")[-6:]
        examined.add(part)
        for obj in group.all_objects:
            if obj.type!="MESH" or not len(obj.data.polygons):
                continue
            identifier=str(obj.get("component_id",obj.name))
            role=obj.get("role","")
            token=(identifier+" "+role+" "+obj.name).lower()
            landmark=part=="000288" and any(y in identifier.upper() for y in (
                "W-STAIR","W-STEPS","W-SIDE","W-PLAZA","W-APRON","GROUND","W-EDGE","W-APPROACH",
                "W-TREAD","WEST-STEPS","WEST-PLATFORM","WEST-APPROACH","W-PAV",
            ))
            site=(not obj.get("room_id") and not any(y in token for y in SKIP)
                  and any(y in token for y in SITE_NAMES))
            if not site and not landmark:
                continue
            v=vertices(obj)
            f=triangles(obj)
            tri=v[f[:,:3]]
            normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            top=normal[:,2]>.00005
            area=float(normal[top,2].sum()/2.)
            record={"name":obj.name,"component":identifier,"part":part,"role":role,
                    "area_top_m2":area,"vertices":v.tolist(),"faces":f.tolist(),
                    "top_ids":np.flatnonzero(top).tolist(),
                    "materials":[{"name":m.name,"rgba_linear":list(m.diffuse_color)}
                                 if m else {"name":"中性灰","rgba_linear":[.44,.45,.43,1.]}
                                 for m in obj.data.materials]}
            if landmark or part in {"000049","000011","000291"} and area>15.:
                saved.append(record)
            if site and area>=2.2:
                out.append(record)
    if len(examined)!=98:
        raise ValueError(f"保存版白模数量变化 {len(examined)}")
    with gzip.open(ROOT/"R06场地保存网格.json.gz","wt",encoding="utf-8") as fp:
        json.dump({"scene_sha256":sha(source),"ground_candidates":out,"selected_supports":saved,
                   "building_parts":sorted(examined)},fp,ensure_ascii=False,separators=(",",":"))
    print("SITE INVENTORY",len(examined),len(out),len(saved),flush=True)
    for p in saved:
        a=np.asarray(p["vertices"])
        print(p["part"],p["component"],round(p["area_top_m2"],1),np.round(a.min(axis=0),3).tolist(),
              np.round(a.max(axis=0),3).tolist(),flush=True)


if __name__=="__main__":
    main()
