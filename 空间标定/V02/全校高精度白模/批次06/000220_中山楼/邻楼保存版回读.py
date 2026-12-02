"""Read neighbouring deliverable meshes in their existing V01 world basis."""

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NEIGHBOURS={486:ROOT/"批次04/000106_张弼士堂",487:ROOT/"批次05/000135_梁銶琚堂"}
ROLES={"wall","roof","roof_edge","canopy","portico","step","stair","site","column","foundation","floor","ramp","rail","wall_trim"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def min_to_max(values):
    return [float(min(values)),float(max(values))]


def mesh_outline(obj):
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    if not points:
        return None
    bounds=[min_to_max([p[i] for p in points]) for i in range(3)]
    xy=[Vector((q.x,q.y)) for q in points]
    polygon=[list(xy[i]) for i in convex_hull_2d(xy)]
    return bounds,polygon


def read_one(number,folder):
    plan=read(folder/"campus_input.json")
    properties=read(folder/"model.json")
    blend=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    scene=bpy.data.scenes.get(properties["scene"])
    root=bpy.data.collections.get(properties["collection"])
    if scene is None or root is None or scene.unit_settings.scale_length!=1.0:
        raise ValueError(f"Missing saved-metre scene {number}")
    meshes,terrain=[],[]
    for obj in root.all_objects:
        if obj.type!="MESH" or obj.get("role") not in ROLES:
            continue
        key=obj.get("component_id",obj.name)
        out=mesh_outline(obj)
        if out is None:
            continue
        extents,polygon=out
        if len(polygon)<3:
            continue
        record=dict(id=key,role=obj.get("role"),bounds_xyz=extents,conservative_projected_hull=polygon)
        looks_ground=key.lower() in {"site.context","terrain","site","terrain.context"} or (obj.get("role")=="site" and
                        max(b-a for a,b in extents[:2])>65.0)
        if looks_ground:
            terrain.append(dict(id=key,bounds_xyz=extents,reason="context terrain extent, separate from structure projections"))
            continue
        meshes.append(record)
    if number==486:
        relevant=[r for r in properties["paths"] if r["id"].startswith(("L1_entry","site","approach"))]
    else:
        relevant=[r for r in properties["paths"] if r["id"] in {"L1-arrival-East","L1-service-West","L1-exterior-north-walk","L1-exterior-south-walk"}]
    return dict(campus_number=number,part_id=plan["part_id"],geometry_revision=plan["geometry_revision"],
                source_model_path=blend.relative_to(ROOT).as_posix(),source_model_sha256=sha(blend),frozen_plan=plan["frozen_plan"],
                component_envelopes=meshes,terrain_context_excluded=terrain,
                contact_stations=properties["site_contacts"],usable_entry_paths=relevant)


if __name__=="__main__":
    out={num:read_one(num,p) for num,p in NEIGHBOURS.items()}
    (HERE/"邻楼保存版回读.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Neighbour saved-mesh records",{num:len(p["component_envelopes"]) for num,p in out.items()})
