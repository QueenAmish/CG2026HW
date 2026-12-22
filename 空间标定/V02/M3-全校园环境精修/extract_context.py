"""Read the exact two lake-side site meshes and the overlapping forecourt from the frozen building libraries."""

import gzip
import json
from pathlib import Path

import bpy
from mathutils import Vector


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/"M3-全校园环境集成"
REQUEST={
    "000094":("258-west-forecourt",),
    "000287":("site.lake_surface_near_386","site.lakeshore_transition",
              "lake.arc.round_column.","lake.arc.underwater_footing.","lake.arc.lower_deck.pier."),
}


def main():
    records={}
    for suffix,targets in REQUEST.items():
        row=json.loads((BASE/"装配记录"/f"{suffix}.json").read_text("utf-8-sig"))
        with bpy.data.libraries.load(str(BASE/"建筑库"/f"{suffix}.blend"),link=True,relative=False) as (src,dst):
            dst.collections=[row["exterior"]]
        group=dst.collections[0]
        bpy.context.scene.collection.children.link(group)
        bpy.context.view_layer.update()
        found={}
        for o in group.all_objects:
            key=o.get("component_id","")
            if o.type!="MESH" or not any(key==x or (x.endswith(".") and key.startswith(x)) for x in targets):
                continue
            points=[list(o.matrix_world@v.co) for v in o.data.vertices]
            coords=[o.matrix_world @ Vector(p) for p in o.bound_box]
            bounds=[[min(p[i] for p in coords) for i in range(3)],[max(p[i] for p in coords) for i in range(3)]]
            o.data.calc_loop_triangles()
            tris=[[*(int(v) for v in f.vertices),int(f.material_index)] for f in o.data.loop_triangles]
            palette=[{"name":m.name,"rgba_linear":list(m.diffuse_color)} if m else
                     {"name":"地表石材","hex":"#b2b1a5"} for m in o.data.materials]
            found[key]={"name":o.name,"bounds":bounds,"vertices":points,"faces":tris,"materials":palette,
                        "role":o.get("role"),"walk_role":o.get("walk_role")}
        if not all(any(k==p or (p.endswith(".") and k.startswith(p)) for k in found) for p in targets):
            raise ValueError(f"保存库缺少原始接点 {suffix}")
        records[suffix]={"collection":row["exterior"],"asset_sha256":row["asset_sha256"],"components":found}
    with gzip.open(ROOT/"邻接资产保存网格.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(records,stream,ensure_ascii=False,separators=(",",":"))
    print("Extracted",[len(r["components"]) for r in records.values()],flush=True)


if __name__=="__main__":
    main()
