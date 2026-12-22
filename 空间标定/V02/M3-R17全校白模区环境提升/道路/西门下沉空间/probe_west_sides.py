"""Find real side construction before authoring exposed public-terrain edge closure."""

from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture_west import id_of, triangles, world
from west_common import HERE, archive, read, write


def record(scene):
    transform=read(archive("000102")/"预审骨架.json")["transform"]
    origin=np.asarray(transform["v01_origin_of_local_grid"])
    frame=np.asarray([transform["east_along_long_axis"],transform["north_inward_axis"]])
    world_at=lambda u,v,z:(*(np.asarray((u,v))@frame+origin),z)
    group=scene.collection.children["000102 · 单栋核对选件"]
    solids=[]; owners=[];points=[]; first=0
    for obj in group.objects:
        if obj.type!="MESH" or obj.hide_render or obj.get("role") not in ("wall","floor","foundation","stair", "site","detail","door","equipment"):
            continue
        if id_of(obj) in ("L1-metro-independent-down-flight", "site-metro-external-risers"):
            continue
        vert=world(obj)
        local=(vert[:,:2]-origin)@frame.T
        if local[:,0].min()>18.7 or local[:,0].max()<8.8 or local[:,1].min()>6.0 or local[:,1].max()<-2.5 or vert[:,2].min()>16.0:
            continue
        face,_=triangles(obj)
        solids.extend((face+first).tolist());points.extend(vert.tolist())
        owners.extend([id_of(obj)]*len(face));first+=len(vert)
    index=BVHTree.FromPolygons(points,solids,all_triangles=True)
    values=[]
    for side,offset,axis in (("west",11.05,-frame[0]),("east",16.61,frame[0])):
        for v in np.arange(-.60,4.43,.22):
            step=14.05-(min(15,int((v+1.17)/.356)+1)*2.75/15.)
            for level in (.09,.39,.72):
                at=index.ray_cast(world_at(offset,v,step+level),(*axis,0.),.79)
                values.append({"side":side,"station":float(v),"relative_to_tread":level,"hit_id":owners[at[2]] if at[0] is not None else None,
                               "distance_m":float(at[3]) if at[0] is not None else None})
    write(HERE/"南部门洞原侧壁实测.json",{"control_ray_count":len(values),"ray_hits":sum(bool(v["hit_id"]) for v in values),"rows":values})
    for x in ("west","east"):
        pick=[q for q in values if q['side']==x and q["relative_to_tread"]==.39]
        print(x,[(round(q["station"],2),q["hit_id"]) for q in pick],flush=True)


if __name__=="__main__":
    record(bpy.context.scene)
