"""Prepare the measured imagery trace and the limited authentic R09 support strip."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box, mapping, shape


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
NPZ = R09 / "接地网格/精修后连续地表.npz"
REVISION = "R11-NORTH-PLAZA-01"
CONTEXT = (369.0, 434.0, 482.0, 504.4)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def polygon_parts(geom):
    if geom.geom_type == "Polygon":
        if geom.area:
            yield geom
    elif hasattr(geom,"geoms"):
        for part in geom.geoms:
            yield from polygon_parts(part)


def convex_parts(geometry):
    for piece in polygon_parts(geometry):
        for tri in shapely.constrained_delaunay_triangles(piece).geoms:
            vertices=np.asarray(tri.exterior.coords[:3])
            a,b=vertices[1]-vertices[0],vertices[2]-vertices[0]
            yield (vertices if a[0]*b[1]-a[1]*b[0]>0 else vertices[::-1]).tolist()


def layout():
    png=read(HERE/"取证暂存/航图像素对应.json")
    project=read(R09/"冻结空间索引.json")
    outline=png["features"]
    walls={r["part_id"][-6:]:shape(r["shape"]) for r in project["mass_outlines"] if r["part_id"].endswith(("000277","000278"))}
    # Main paving from the imagery trace. Trim at the two road handoffs and the actual building sides.
    main=Polygon(outline["north_apron"]["xy_m"]).intersection(box(370.66,355.9,472.0,396.8))
    shoulder=Polygon([(371.19,390.63),(395.8,391.2),(410.8,391.43),(435.9,390.2),(462.5,386.2),
                      (472.,384.44),(472.,398.80),(463.54,399.96),(438.67,402.39),(398.65,405.21),
                      (372.15,405.87),(371.16,399.69)])
    joining=Polygon([(370.8,389.6),(402.8,389.9),(411.6,390.2),(435.7,389.4),(463.3,383.9),(472.0,382.7),
                     (472.0,388.8),(455.8,390.9),(431.2,392.4),(409.3,393.0),(377.0,393.6),(370.8,394.0)])
    south_of_gym=shoulder.difference(walls["000277"].buffer(-.02))
    frozen_body=walls["000278"].buffer(-.08)
    lawn_l=Polygon(outline["gym_west_lawn"]["xy_m"]).intersection(box(378.,391.,399.75,404.75))
    lawn_r=Polygon(outline["gym_east_lawn"]["xy_m"]).intersection(box(437.9,388.9,463.45,402.0))
    lawns=[lawn_l.difference(walls["000277"]),lawn_r.difference(walls["000277"])]
    greens=shapely.union_all(lawns)
    hard=shapely.union_all([main,south_of_gym,joining]).difference(frozen_body).difference(greens).buffer(0)
    designed={"revision":REVISION,"hard_ids":["R11/PLAZA/SONGTAO-NORTH","R11/PLAZA/GYM369-SOUTH"],
              "hard_shape":mapping(hard),"grass_shapes":[mapping(g) for g in lawns],"hard_area_m2":hard.area,
              "soft_area_m2":greens.area,"plaza_bounds_xy_m":hard.bounds,
              "working_context_outside_R10_xy_m":CONTEXT,
              "building_axes":{k:mapping(v) for k,v in walls.items()},
              "accepted_mask_triangles":{"paving":list(convex_parts(hard)),"lawn":list(convex_parts(greens))},
              "road_interface":{"way":"way/301016530","preserved_material_codes":[2,9,201,202,203,204],
                                "maintain_world_height":True,"west_elbow_xy_m":[368.923,386.675],"east_elbow_xy_m":[476.,378.621],
                                "west_plaza_handoff_x_m":370.66,"east_plaza_handoff_x_m":472.,"plaza_path_source":"R10 201 routing and approved continuous grading"},
              "photo_control_ids":["PL-ORT19","PL-OPEN20","PL-DR24","PL-ACT26","PL-GYM369"],
              "fit_status":"photo_estimated"}
    write(HERE/"广场边线.json",designed)
    return designed


def r09_context():
    # Only the real ground beyond R10's north crop, needed under the appended 369 shell.
    a,b,c,d=CONTEXT
    with np.load(NPZ) as data:
        vertices,inds=data["vertices"],data["faces"]
    xyz=vertices[inds[:,:3],:2]
    keep=(xyz[:,:,0].max(1)>=a)&(xyz[:,:,0].min(1)<=c)&(xyz[:,:,1].max(1)>=b)&(xyz[:,:,1].min(1)<=d)
    bound=box(a,b,c,d)
    lookup={}
    output=[]
    faces=[]
    for raw in inds[keep]:
        original=vertices[raw[:3]]
        flat=Polygon(original[:,:2])
        if flat.area < 2.e-8:
            continue
        normal=np.cross(original[1]-original[0],original[2]-original[0]); direction=-normal[:2]/normal[2]
        for poly in polygon_parts(flat.intersection(bound)):
            for tri in convex_parts(poly):
                refs=[]
                for x,y in tri:
                    z=original[0,2]+np.dot(np.asarray([x,y])-original[0,:2],direction)
                    key=(round(x,6),round(y,6),round(z,6))
                    index=lookup.get(key)
                    if index is None:
                        index=len(output); lookup[key]=index; output.append(key)
                    refs.append(index)
                if len(set(refs))==3:
                    faces.append([*refs,int(raw[3])])
    destination=HERE/"R09北缘承托.npz"
    np.savez_compressed(destination,vertices=np.asarray(output),faces=np.asarray(faces,dtype=np.int32))
    return {"asset":destination.name,"asset_sha256":digest(destination),"source_r09_sha256":digest(NPZ),
            "bounds_xy_m":CONTEXT,"output_vertices":len(output),"output_triangles":len(faces),
            "relation_to_R10":"adjoins retained 434.000 m north edge; no overlay"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    plan=layout()
    plan["retained_r09_support"]=r09_context()
    write(HERE/"广场边线.json",plan)
    print(plan["plaza_bounds_xy_m"],round(plan["hard_area_m2"],2), round(plan["soft_area_m2"],2),
          len(plan["accepted_mask_triangles"]["paving"]),plan["retained_r09_support"])


if __name__=="__main__":
    main()
