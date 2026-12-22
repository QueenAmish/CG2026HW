"""Compare world-coordinate projections and seam heights read out of saved meshes."""
import gzip
import json
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree

HERE=Path(__file__).resolve().parent
SITE_BY_PART={"000268":"266-frozen-ground","000071":"site-terrain-and-xichang-court-transition",
              "000273":"site-v01-adjustment"}


def surface(row):
    key=SITE_BY_PART[row["part_id"][-6:]]
    xyz=np.asarray(row["site_triangles_xyz"][key])
    polys=[Polygon(tri[:,:2]) for tri in xyz]
    planes=np.linalg.solve(np.concatenate([xyz[:,:,:2],np.ones((len(xyz),3,1))],axis=2),xyz[:,:,2,None])[:,:,0]
    return unary_union(polys),STRtree(polys),planes


def level(key,point):
    _,lookup,planes=key
    coeff=planes[lookup.nearest(point)]
    return float(np.dot(coeff,[point.x,point.y,1]))


def compare(home,neighbor):
    shell0=unary_union([Polygon(xy) for xy in home["solid_triangles_xy"]])
    shell1=unary_union([Polygon(xy) for xy in neighbor["solid_triangles_xy"]])
    first=surface(home)
    second=surface(neighbor)
    a,b=nearest_points(shell0,shell1)
    projection_intersection=shell0.intersection(shell1).area
    terrain_overlap=first[0].intersection(second[0]).area
    seam_gap=first[0].distance(second[0])
    line_parts=getattr(second[0].boundary,"geoms",[second[0].boundary])
    seams=[]
    for line in line_parts:
        for t in np.arange(0.0,line.length,.10):
            point=line.interpolate(t)
            if first[0].distance(point)<=.003:
                seams.append((point,level(first,point),level(second,point)))
    max_gap=max((abs(z0-z1) for point,z0,z1 in seams),default=None)
    return {"part_id":neighbor["part_id"],"accepted_display_revision":neighbor["display_revision"],
            "mesh_solid_projection_minimum_clearance_m":round(a.distance(b),5),
            "closest_candidate_xy":[round(a.x,5), round(a.y,5)],
            "closest_neighbor_xy":[round(b.x,5), round(b.y,5)],
            "solid_projection_overlap_m2":round(projection_intersection,6),
            "site_surface_overlap_m2":round(terrain_overlap,6),"minimum_site_gap_m":round(seam_gap,6),
            "seam_sample_count":len(seams),"vertical_seam_maximum_m":round(max_gap,6) if max_gap is not None else None,
            "representative_sections":[[round(point.x,5),round(point.y,5),round(z0,6),round(z1,6)]
                                      for point,z0,z1 in seams[::max(len(seams)//8,1)]],
            "passed":projection_intersection<1e-4 and terrain_overlap<.002 and seam_gap<.003
                     and max_gap is not None and max_gap<.03}


def main():
    with gzip.open(HERE/"邻栋保存面复核输入.json.gz","rt",encoding="utf-8") as file:
        rows=json.load(file)
    own=next(item for item in rows if item["part_id"].endswith("000268"))
    neighbors=[item for item in rows if not item["part_id"].endswith("000268")]
    pairs=[compare(own,neighbor) for neighbor in neighbors]
    result={"part_id":own["part_id"],"from_saved_triangles":True,"test":"投影净距与现场模型裁片接边",
            "pairs":pairs,"passed":all(p["passed"] for p in pairs)}
    (HERE/"邻栋保存网格与场地接边.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for row in pairs:
        print(json.dumps({k:v for k,v in row.items() if k!="representative_sections"},ensure_ascii=False))
    if not result["passed"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
