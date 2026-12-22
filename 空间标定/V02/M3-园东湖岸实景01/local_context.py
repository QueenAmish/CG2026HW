"""Extract the original and revised local rendering surfaces from the same campus map."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import box, shape


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "M3-校园地图与环境试制"
sys.path.insert(0, str(BASE))
from compose_terrain import Output, Terrain, load, triangles


SCOPE = (443., -160., 679., 21.)


def crop_raw(vertices, faces, bounds):
    points = np.asarray(vertices)
    indexes = np.asarray(faces, dtype=int)
    coords = points[indexes[:, :3], :2]
    low, high = coords.min(axis=1), coords.max(axis=1)
    x0,y0,x1,y1 = bounds
    picked = indexes[(high[:,0] >= x0)&(low[:,0] <= x1)&(high[:,1] >= y0)&(low[:,1] <= y1)]
    if not len(picked):
        return {"vertices": [], "faces": []}
    keep, new_index = np.unique(picked[:, :3].ravel(), return_inverse=True)
    return {"vertices": points[keep], "faces": np.column_stack((new_index.reshape((-1,3)), picked[:,3]))}


def outline_crop(raw, domain, cut=None):
    if not len(raw["faces"]):
        return {"vertices":[],"faces":[]}
    result = Output()
    surface = Terrain(raw["vertices"], raw["faces"], [])
    for i in surface.index.query(domain, predicate="intersects"):
        poly = surface.xy[i]
        material = int(surface.faces[i,3])
        if domain.covers(poly) and (cut is None or not cut.intersects(poly)):
            result.add(surface.tri[i], material)
            continue
        clipped = sh.intersection(poly,domain,grid_size=.00001).buffer(0)
        if cut is not None:
            clipped = sh.difference(clipped,cut,grid_size=.00001).buffer(0)
        for face in triangles(clipped):
            result.add([(*xy,surface.z(xy,i)) for xy in face], material)
    return {"vertices":result.vertices,"faces":result.faces}


def case(root):
    shaped = load(root/"岸段几何.json.gz")
    main = load(BASE/"组合地表.json.gz")
    clip = box(*SCOPE)
    patch = shape(shaped["patch_world"])
    cut_surface = patch.union(shape(shaped["water_world"]))
    original = crop_raw(main["vertices"], main["faces"], SCOPE)
    earlier = outline_crop(original, clip)
    revised = outline_crop(original, clip, cut_surface)
    registered = load(BASE/"地图输入清单.json")["detailed"]
    nearby = []
    for row in registered:
        report = load(BASE/"装配记录"/f"{row['part_id'][-6:]}.json")
        a,b = report["bounds_xyz"]
        if not box(a[0],a[1],b[0],b[1]).intersects(clip):
            continue
        nearby.append({"name":row["name"],"asset":row["asset"],"part_id":row["part_id"],"exterior":report["exterior"],
                       "external_mesh_count":report["exterior_mesh_objects"],"source_sha256":row["source_sha256"],
                       "asset_sha256":report["asset_sha256"]})
    states = {"original":[],"revised":[],"common":[]}
    for legacy in load(BASE/"环境样段.json")["objects"]:
        key = legacy["key"]
        raw = crop_raw(legacy["vertices"],legacy["faces"],SCOPE)
        if not len(raw["faces"]):
            continue
        label = {"name":legacy["name"],"hex":legacy["hex"],"key":key}
        if key in {"shore","seat","curb"}:
            # These contextual trial solids remain available in the previous-state scene.
            states["original"].append(label|{"vertices":raw["vertices"].tolist(),"faces":raw["faces"].tolist()})
        elif key=="walk":
            states["original"].append(label|outline_crop(raw,clip))
            states["revised"].append(label|outline_crop(raw,clip,patch))
        else:
            states["common"].append(label|outline_crop(raw,clip))

    # Fixed V01 world coordinates and the original file fingerprints are attached to the review project.
    inputs={}
    for filename in ("底图输入.blend","组合地表.json.gz","环境样段.json","中山大学南校园_校园地图.blend"):
        with (BASE/filename).open("rb") as s:
            inputs[filename]=hashlib.file_digest(s,"sha256").hexdigest()
    output={"scope":SCOPE,"assets":nearby,"inputs":inputs,"frames":{"original":earlier,"revised":revised},
            "legacy_trial_layers":states,"materials":main["materials"]}
    with gzip.open(root/"局部地图背景.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(output,stream,ensure_ascii=False,separators=(",", ":"))
    print(json.dumps({"context_assets":len(nearby),"original_triangles":len(earlier["faces"]),
                      "cut_triangles":len(revised["faces"])},ensure_ascii=False))


if __name__=="__main__":
    case(HERE)
