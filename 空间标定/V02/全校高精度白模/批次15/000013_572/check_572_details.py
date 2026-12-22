"""Measure open wall passages and adjacent terrain in the saved 572 model."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent


def vertices(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def bvh(obj):
    return BVHTree.FromPolygons(vertices(obj),[tuple(f.vertices) for f in obj.data.polygons])


def mean_xyz(points):
    return sum(points,Vector())/len(points)


def hit_z(tree,xyz):
    point=tree.ray_cast(Vector((xyz[0],xyz[1],42)),Vector((0,0,-1)),45)[0]
    if point is None:
        raise ValueError(f"No terrain below {xyz[:2]}")
    return point.z


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,nargs="?",default=ROOT)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    root=args.directory.resolve()
    file=root/"model.blend"
    model=json.loads((root/"model.json").read_text(encoding="utf-8"))
    grades=json.loads((root/"显示场地与剖面.json").read_text(encoding="utf-8"))
    frozen=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()).decode("utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    objs={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects}
    bpy.context.view_layer.update()
    walls={k:bvh(obj) for k,obj in objs.items() if obj["role"]=="wall"}
    window_count,door_count=0,0
    for key,obj in objs.items():
        if obj["role"]=="window":
            parent=key.rsplit("-window-",1)[0]
            corners=vertices(obj)
            center=mean_xyz(corners)
            normal=(mean_xyz(corners[4:8])-mean_xyz(corners[:4])).normalized()
            station=center+Vector((0,0,.18))
            window_count+=1
        elif obj["role"]=="door_frame":
            parent=re.sub(r"(-door-\d+|-opening)-jamb$","",key)
            corners=vertices(obj)
            center=mean_xyz(corners[:16])
            normal=(mean_xyz(corners[4:8])-mean_xyz(corners[:4])).normalized()
            station=center+Vector((0,0,.30))
            door_count+=1
        else:
            continue
        shell=walls[parent]
        screen=shell.ray_cast(station-normal*.38,normal,.82)[0]
        reinforcement=shell.ray_cast(Vector((center.x,center.y,max(c.z for c in corners)+.19))-normal*.38,normal,.82)[0]
        if screen is not None or reinforcement is None:
            raise ValueError(f"Opening or header failed {key}")

    actual=bvh(objs["site-local-south-courtyard-and-road-shoulders"])
    native=BVHTree.FromPolygons([Vector(v) for v in frozen["vertices"]],frozen["faces"])
    t=model["transform"]
    def world(x,y):
        return [t["translation"][i]+x*t["u"][i]+y*t["v"][i] for i in (0,1)]

    (xmin,xmax),(ymin,ymax)=grades["display_patch_local_rectangle"]
    offset=.00025
    samples=[]
    for i in range(133):
        f=(i+.5)/133
        x=xmin+(xmax-xmin)*f
        y=ymin+(ymax-ymin)*f
        samples.extend((world(x,ymin+offset),world(x,ymax-offset),world(xmin+offset,y),world(xmax-offset,y)))
    differences=[hit_z(actual,xy)-hit_z(native,xy) for xy in samples]
    seam=max(map(abs,differences))
    if seam>.03:
        raise ValueError(f"Terrain boundary differs by {seam:.6f} m")

    foundation=vertices(objs["foundation-perimeter-and-plinth"])
    count=len(model["local_outline"])
    saved_outline=[list(p)[:2] for p in foundation[:count]]
    offset_max=max(min(math.dist(u,v) for u in model["world_outline"]) for v in saved_outline)
    if offset_max>.01:
        raise ValueError("Footprint boundary changed in the saved mesh")
    embed=[hit_z(actual,p)-p.z for p in foundation[:count]]
    if min(embed)<=0:
        raise ValueError("At least one foundation base corner is above the saved terrain")

    pier_counts={}
    porch_floor=bvh(objs["L1-concrete-slab"])
    for key in ("L1-porch-pier-1","L1-porch-pier-2"):
        point=mean_xyz(vertices(objs[key])[:8])
        z=hit_z(porch_floor,point)
        pier_counts[key]=abs(z-model["levels"][0]["floor_z_m"])
    if max(pier_counts.values())>.03:
        raise ValueError("Porch pier does not reach the saved slab")
    entry=grades["entry"]
    x,y=entry["local_xy"]
    run=entry["tread_run_m"]
    treads=bvh(objs["L1-court-entry-four-solid-risers"])
    z_toe=hit_z(actual,world(x,y-4*run-.001))
    step_tops=[hit_z(treads,world(x,y-(3.5-i)*run)) for i in range(4)]
    steps=[b-a for a,b in zip([z_toe,*step_tops],step_tops)]
    departure=max(abs(h-entry["riser_height_m"]) for h in steps)
    if departure>.03:
        raise ValueError(f"Saved entry has a riser discontinuity of {departure:.6f} m")

    with file.open("rb") as stream:
        fingerprint=hashlib.file_digest(stream,"sha256").hexdigest()
    result={"passed":True,"part_id":model["part_id"],"model_sha256":fingerprint,
            "wall_openings_checked":{"windows_with_real_openings":window_count,"doors_with_real_openings":door_count},
            "terrain_boundary":{"samples":len(samples),"max_native_to_display_difference_m":seam,
                                "patch_boundary_sample_inset_m":offset},
            "saved_footprint_boundary_xy":saved_outline,"saved_footprint_manifest_max_delta_m":offset_max,
            "min_foundation_base_below_display_m":min(embed),
            "porch_pier_to_slab_difference_m":pier_counts,"entry_tread_heights_m":step_tops,
            "entry_tread_riser_register_max_delta_m":departure}
    if args.output:
        args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()
