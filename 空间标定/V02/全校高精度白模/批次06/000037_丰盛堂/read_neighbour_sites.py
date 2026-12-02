"""Derive a portable read-only record of the adjoining frozen 576/586 display surfaces."""

import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from shapely import Polygon, box, set_precision, geometry
from shapely.ops import unary_union

from design import ROOT, local


LAYERS=(
    ("586","批次05","000011_伍沾德堂",("site-ground",)),
    ("576","批次01","000010_伍舜德图书馆",("site/world_display_surface/site","site/world_display_surface/paving"))
)


def main():
    target=box(-48.51,-51.71,46.41,45.01)
    clip=target.buffer(3.)
    batch_parent=ROOT.parents[1]
    output={"coordinate_basis":"583 local U/V on V01 translated UTM, same absolute display Z",
            "meaning":"Reduced snapshot from the sealed neighbouring Blender geometry streams; working display surface only.",
            "records":[]}
    for label,batch_id,folder,groups in LAYERS:
        address=batch_parent/batch_id/folder
        stream=address/"geometry.json.gz"
        with gzip.open(stream,"rt",encoding="utf-8") as content:
            rows=json.load(content)
        rows=rows["meshes"] if isinstance(rows,dict) else rows
        eligible=[]
        full=[]
        z_samples=[]
        for row in rows:
            if row["id"] not in groups:
                continue
            nums=np.asarray(row["vertices"])
            points=np.c_[local(nums[:,:2]),nums[:,2]]
            for facet in row["faces"]:
                xyz=points[facet]
                p=Polygon(xyz[:,:2])
                if p.is_empty or not p.is_valid or p.area<1.e-8:
                    continue
                full.append(p)
                if p.intersects(clip):
                    eligible.append(p)
                    x=np.round(xyz,7).tolist()
                    z_samples.append(x)
        merged=unary_union([set_precision(g,.00001) for g in full])
        footprint=merged.intersection(clip)
        output["records"].append({"campus_number":label,"source_components":groups,
            "blend_sha256":hashlib.sha256((address/"model.blend").read_bytes()).hexdigest(),
            "source_stream_sha256":hashlib.sha256(stream.read_bytes()).hexdigest(),
            "overlap_before_clip_m2":float(target.intersection(footprint).area),
            "reduced_footprint":geometry.mapping(footprint),"neighbor_support_triangles_local_xyz":z_samples,
            "region_unmodified":True})
        print(label,len(z_samples),target.intersection(footprint).area)
    (ROOT/"邻栋场地接口.json").write_text(json.dumps(output,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
