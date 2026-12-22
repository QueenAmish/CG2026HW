"""Verify the 610 slab and the 609 grade interface from Blender mesh readback."""
from pathlib import Path
import json,sys
from shapely.geometry import Polygon,shape
from shapely.ops import unary_union

def projection(rows):
    tris=[Polygon([p[:2] for p in item]) for item in rows]
    return unary_union([i for i in tris if i.area>1e-8])

def main(home,neighbor,src):
    own=json.loads((home/"model.json").read_text(encoding="utf8"))
    other=json.loads((neighbor/"model.json").read_text(encoding="utf8"))
    data=json.loads(src.read_text(encoding="utf8"))
    a=data["610"]["areas"]
    b=data["609"]["areas"]
    p=shape(own["frozen_outline"])
    neighbor_plan=other.get("frozen_outline")
    if neighbor_plan is None:
        neighbor_plan=json.loads((neighbor/"campus_input.json").read_text(encoding="utf8"))["frozen_plan"]
    q=shape(neighbor_plan)
    saved=projection(a["610-deck-1"]["triangles"])
    own_site=projection(a["610-site"]["triangles"])
    next_site=unary_union([projection(x["triangles"]) for x in b.values() if x["role"]=="site"])
    floors=[x for x in b.values() if x.get("label") in {"L1",1,"1","01"} and x["role"]!="site"]
    other_body=unary_union([projection(x["triangles"]) for x in floors]) if floors else q
    measurements={"610_saved_sha256":data["610"]["sha256"],"609_saved_sha256":data["609"]["sha256"],
        "frozen_outline_m2":p.area,"actual_saved_L1_top_m2":saved.area,
        "footprint_iou":saved.intersection(p).area/saved.union(p).area,
        "geometry_hausdorff_m":saved.hausdorff_distance(p),
        "buildings_saved_footprint_gap_m":saved.distance(other_body),
        "site_to_609_building_gap_m":own_site.distance(other_body),
        "site_to_site_gap_m":own_site.distance(next_site),
        "site_to_site_overlap_m2":own_site.intersection(next_site).area,
        "neighbor_footprint_source":"saved mesh" if floors else "frozen GIS fallback",
        "609_grade_meshes":sum(row["role"]=="site" for row in b.values())}
    measurements["passed"]=measurements["geometry_hausdorff_m"]<.01 and saved.distance(other_body)>0 and own_site.distance(other_body)>0 and next_site.area>0 and measurements["site_to_site_overlap_m2"]<.001
    (home/"与609保存网格接边.json").write_text(json.dumps(measurements,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(json.dumps(measurements,ensure_ascii=False))
    if not measurements["passed"]:
        raise SystemExit(1)

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))

