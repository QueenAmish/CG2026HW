"""Reopen a candidate and measure terrain inside occupied space and at kept outdoor works."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
DEFAULT_SCENE=HERE.parent/"园北路与北门滨江_连续白模R15.blend"
RECEIVING_SITE_IDS=("R15/CONTEXT/GROUND","local-frozen-land-display-contact-and-entry-transition","SITE-graded-surface")
INTERIOR_STEP=.43
EXTERIOR_STEP=.31
HEIGHT_LIMIT=.03


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def mesh_bvh(o):
    m=o.data
    m.calc_loop_triangles()
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],
                               [f.vertices[:] for f in m.loop_triangles],all_triangles=True)


def height(tree,x,y):
    p=tree.ray_cast((float(x),float(y),30.),(0.,0.,-1.),35.)[0]
    return float(p.z) if p is not None else None


def contains_ring(ring,xy):
    prior=np.asarray(ring[:-1])
    later=np.asarray(ring[1:])
    test=np.zeros(len(xy),bool)
    x,y=xy.T
    for (xa,ya),(xb,yb) in zip(prior,later,strict=True):
        if abs(yb-ya)<1.e-10:
            continue
        crossing=(ya>y)!=(yb>y)
        test ^= crossing & (x<xa+(xb-xa)*(y-ya)/(yb-ya))
    return test


def parts(g):
    return g["coordinates"] if g["type"]=="MultiPolygon" else [g["coordinates"]]


def stations(g,step):
    for outer,*holes in parts(g):
        lows,highs=np.asarray(outer).min(0),np.asarray(outer).max(0)
        x,y=np.meshgrid(np.arange(lows[0]+step*.5,highs[0],step),
                          np.arange(lows[1]+step*.5,highs[1],step))
        xy=np.column_stack((x.ravel(),y.ravel()))
        xy=xy[contains_ring(outer,xy)]
        for ring in holes:
            xy=xy[~contains_ring(ring,xy)]
        yield from xy


def inspect_inside(by,receiving,features):
    outputs={}
    for f in features:
        p=f["properties"]
        part=p["part_id"]
        low=p["slab_m"]
        if part.endswith("049"):
            next_decks={"B1":by["L1-structural-floor"],"L1":by["L2-structural-floor"]}
        else:
            next_decks={"L1":by["L2-slab"]}
        slabs=p["floor_elevations_m"]
        below={label:min((obj.matrix_world@v.co).z for v in obj.data.vertices) for label,obj in next_decks.items()}
        scope=[k for k in receiving if k==RECEIVING_SITE_IDS[0] or
               by[k].get("part_id")==part]
        intersections=[]
        raised=[]
        count=0
        for x,y in stations(f["geometry"],INTERIOR_STEP):
            count+=1
            for key in scope:
                z=height(receiving[key],x,y)
                if z is None:
                    continue
                if z>low+HEIGHT_LIMIT:
                    raised.append({"xy_m":[float(x),float(y)],"height_m":z,"terrain_component":key})
                for level,floor in slabs.items():
                    if floor+HEIGHT_LIMIT<z<below[level]-.002:
                        intersections.append({"xy_m":[float(x),float(y)],"level":level,"height_m":z,
                                              "penetration_m":z-floor,"terrain_component":key})
        outputs[part]={"stations_in_covered_building":count,"lowest_slab_m":low,"room_clear_bottom_m":slabs,
                       "room_ceiling_undersides_m":below,"raised_above_lowest_model_slab":len(raised),
                       "room_volume_intersection_count":len(intersections),
                       "by_level":dict(Counter(r["level"] for r in intersections)),
                       "by_terrain_object":dict(Counter(r["terrain_component"] for r in intersections)),
                       "max_penetration":max(intersections,key=lambda a:a["penetration_m"], default=None),
                       "representative_occupied_space_crossings":intersections[::max(1,len(intersections)//32)][:36]}
    return outputs


def inspect_exterior(receiving,by,before=None):
    objects=load(HERE/"室外接地保留域.geojson")["features"]
    controls={}
    for f in objects:
        key=f["properties"]["source_component"]
        if key not in by:
            raise KeyError(key)
        body=mesh_bvh(by[key])
        raw=[]
        old_rows=before.get(key,{}).get("samples",[]) if before else []
        points=[old["xy_m"] for old in old_rows] if before else list(stations(f["geometry"],EXTERIOR_STEP))
        for point in points:
            x,y=point
            z=height(body,x,y)
            base=height(receiving[RECEIVING_SITE_IDS[0]],x,y)
            raw.append({"xy_m":[float(x),float(y)],"structure_z":z,"context_grade_z":base})
        moved=[]
        vanished=0
        if before:
            for old,new in zip(old_rows,raw,strict=True):
                for field in ("structure_z","context_grade_z"):
                    if old[field] is None:
                        continue
                    if new[field] is None:
                        vanished+=1
                    else:
                        moved.append(abs(new[field]-old[field]))
        controls[key]={"point_count":len(raw),"height_difference_max_m":max(moved,default=0.) if before else None,
                       "missing_previously_present_surfaces":vanished if before else None,"samples":raw}
    return controls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scene",type=Path,default=DEFAULT_SCENE)
    ap.add_argument("--output",type=Path,default=HERE/"现场白模_室内地表独立回读.json")
    ap.add_argument("--baseline",type=Path)
    ap.add_argument("--require-clear",action="store_true")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    sig=digest(args.scene)
    bpy.ops.wm.open_mainfile(filepath=str(args.scene),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    all_meshes={o.get("component_id"):o for o in bpy.context.scene.objects
                if o.type=="MESH" and o.get("component_id") and not o.hide_render}
    receiving={key:mesh_bvh(all_meshes[key]) for key in RECEIVING_SITE_IDS if key in all_meshes}
    if RECEIVING_SITE_IDS[0] not in receiving:
        raise RuntimeError("Candidate needs the saved R15 context ground component")
    verified=inspect_inside(all_meshes,receiving,load(HERE/"室内地表保护域.geojson")["features"])
    old=load(args.baseline)["outdoors"] if args.baseline else None
    outside=inspect_exterior(receiving,all_meshes,old)
    report={"candidate_sha256":sig,"terrain_components":list(receiving),"interior_spacing_m":INTERIOR_STEP,
            "outdoor_spacing_m":EXTERIOR_STEP,"inside":verified,"outdoors":outside,
            "meshes_in_candidate_read_only":digest(args.scene)==sig}
    if not report["meshes_in_candidate_read_only"]:
        raise RuntimeError("Scene fingerprint changed during readback")
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    for part,row in verified.items():
        print(part,row["stations_in_covered_building"],row["by_level"],row["max_penetration"],flush=True)
    if args.require_clear:
        assert not any(row["room_volume_intersection_count"] for row in verified.values())
        assert not any(r["missing_previously_present_surfaces"] or (r["height_difference_max_m"] or 0)>.03
                       for r in outside.values())


if __name__=="__main__":
    main()
