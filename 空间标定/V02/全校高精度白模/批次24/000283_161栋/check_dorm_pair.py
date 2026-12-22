"""Read both saved dormitory files and sample their common courtyard in V01 coordinates."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def jread(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def saved_views(root, ids):
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    result={}
    for ob in bpy.context.scene.objects:
        if ob.type!="MESH":
            continue
        cid=ob.get("component_id",ob.name)
        if cid in ids:
            result[cid]=tree(ob)
    if set(result)!=set(ids):
        raise ValueError(f"Missing saved ground components: {set(ids)-set(result)}")
    return result

def tree(ob):
    return BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
                                [tuple(p.vertices) for p in ob.data.polygons])


def original(root):
    with gzip.open(root/"terrain_input.json.gz","rt",encoding="utf-8") as io:
        data=json.load(io)
    return BVHTree.FromPolygons([Vector(v) for v in data["vertices"]],data["faces"])


def frame(data,angle_key):
    x,y=data["origin_xy_m"]
    a=math.radians(data[angle_key])
    s,c=math.sin(a),math.cos(a)
    return lambda u,v:(x+c*u-s*v,y+s*u+c*v)


def ray(surface,xy,reverse=False):
    start=(*xy,4.16 if reverse else 40)
    v=surface.ray_cast(Vector(start),Vector((0,0,1 if reverse else -1)),45)[0]
    return v.z if v is not None else None


def run(south,north,output):
    a=saved_views(south,{"161-SITE-TRANSITION","161-CONTEXT-FROZEN-OUTSIDE","161-SITE-STRUCTURAL-PLINTH"})
    b=saved_views(north,{"SITE-GRADE","CTX-FROZEN-TIN","B1-ROOF-DECK"})
    pa,ca=a["161-SITE-TRANSITION"],a["161-CONTEXT-FROZEN-OUTSIDE"]
    pb,cb=b["SITE-GRADE"],b["CTX-FROZEN-TIN"]
    fa,fb=original(south),original(north)
    south_data=jread(south/"骨架参数.json")
    north_data=jread(north/"设计定位.json")
    xy_a=frame(south_data,"axis_deg_east_to_north")
    xy_b=frame(north_data,"u_azimuth_ccw_from_world_east_deg")
    groups={"south_patch_rim":[],"common_frozen_strip":[],"north_patch_rim":[]}
    gaps=[]
    # Stations extend across the frontages and away from trimmed end wedges.
    for u in range(7,116,6):
        va=xy_a(u,22.985)
        vb=xy_b(u-55.,-15.588)
        edge_a=ray(pa,va)
        edge_b=ray(pb,vb)
        ea,eb=ray(fa,va),ray(fb,vb)
        if None not in (edge_a,ea):
            image_n=ray(cb,va)
            groups["south_patch_rim"].append({"xy":va,"saved_161":edge_a,"frozen":ea,"saved_162_context":image_n,
                                              "error":max(abs(edge_a-ea),abs(edge_a-image_n) if image_n is not None else 0)})
        if None not in (edge_b,eb):
            image_s=ray(ca,vb)
            groups["north_patch_rim"].append({"xy":vb,"saved_162":edge_b,"frozen":eb,"saved_161_context":image_s,
                                              "error":max(abs(edge_b-eb),abs(edge_b-image_s) if image_s is not None else 0)})
        gaps.append(vb[1]-va[1])
        for fraction in (.22,.5,.76):
            pt=tuple(p+(q-p)*fraction for p,q in zip(va,vb))
            h1,h2=ray(ca,pt),ray(cb,pt)
            raw=ray(fa,pt)
            if None not in (h1,h2,raw):
                groups["common_frozen_strip"].append({"xy":pt,"saved_161_context":h1,
                                                      "saved_162_context":h2,"frozen":raw,
                                                      "error":max(abs(h1-h2),abs(h1-raw),abs(h2-raw))})
    support_a=a["161-SITE-STRUCTURAL-PLINTH"]
    slab_b=b["B1-ROOF-DECK"]
    overlaps=[]
    for x in south_data["arcade"]["column_centres_x"]:
        xy=xy_a(x,18.69)
        pier_bottom,garage_top=ray(support_a,xy,True),ray(slab_b,xy)
        if None not in (pier_bottom,garage_top):
            overlaps.append({"xy":xy,"161_pier_bottom":pier_bottom,"162_B1_deck_top":garage_top,
                             "vertical_clearance":pier_bottom-garage_top})
    errors={k:max((p["error"] for p in v),default=None) for k,v in groups.items()}
    best=min((p["vertical_clearance"] for p in overlaps),default=None)
    good=all(v is not None and v<=.03 for v in errors.values()) and min(gaps)>0 and (best is None or best>=.03)
    result={"passed":good,"method":"Direct ray readback of both saved Campus_Model terrain patches and their saved frozen context",
            "south_sha256":digest(south/"model.blend"),"north_sha256":digest(north/"model.blend"),
            "shared_gap_in_world_y_range_m":[min(gaps),max(gaps)],"samples":groups,
            "maximum_errors_m":errors,"basement_contact_examples":overlaps,
            "minimum_161_pier_to_162_B1_clr_m":best}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if not good:
        raise SystemExit(f"Courtyard mesh failed: {errors}, vertical clearance {best}")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("south",type=Path)
    p.add_argument("north",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    run(args.south.resolve(),args.north.resolve(),args.output.resolve())

