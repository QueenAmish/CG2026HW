"""Verify model, render set and the deliverable whitelist prior to staging."""
import hashlib
import json
from pathlib import Path
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union

root=Path(__file__).resolve().parent
def read(name):
    return json.loads((root/name).read_text(encoding="utf8"))
def hash_of(p):
    with p.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()

ground = read("neighbor_triangles_tmp.json")
patch={}
for k,values in ground.items():
    polygons=(Polygon([row[:2] for row in xyz]) for xyz in values)
    patch[k]=unary_union([p for p in polygons if p.area>1e-8])
overlap=patch["471"].intersection(patch["474"]).area
assert abs(overlap)<=1e-8
stats={"saved_terrain_triangle_counts":{key:len(rows) for key,rows in ground.items()},
       "projected_overlap_m2":overlap, "minimum_distance_m":patch["471"].distance(patch["474"]),
       "gap_context":"Reuse the campus reference terrain between the bounded local display patches."}
(root/"与474场地核对.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

proof=read("制作方保存网格回读.json")
audit=read("471专项与独立复建.json")
blend=root/"model.blend"
sha=hash_of(blend)
assert audit["passed"] and audit["isolated_geometry_fingerprints_equal"] and audit["model_sha256"]==sha
assert proof["passed"] and proof["required_views_verified"]==14 and proof["levels"]==6
files=[
    "model.blend","model.json","campus_input.json","terrain_input.json.gz","derived_269.json.gz",
    "evidence.json","资料与建模依据.md","模型交付与复核.md","471独立体量与通行预审.png",
    "制作方保存网格回读.json","471专项与独立复建.json","与474场地核对.json",
    "neutral_white_model.sl","metric_geometry.py","sample_neighbor_269.py","plan_269.py",
    "prepare_269.py","draw_preflight_269.py","build_269.py","render_269.py","interior_269.py",
    "shell_269.py","verify_269.py","sign_269.py",
]
visuals=sorted((root/"visual").glob("*.png"))
assert len(visuals)==27
for path in visuals:
    assert path.stat().st_mtime_ns >= blend.stat().st_mtime_ns,path
    with Image.open(path) as image:
        image.verify()
    with Image.open(path) as image:
        lo,hi=image.convert("L").getextrema()
        assert min(image.size)>=760 and hi-lo>=23, path
    files.append(path.relative_to(root).as_posix())
manifest={"part_id":"SYSU-SC-DRAFT-PART-000269","model_sha256":sha,"files":{p:hash_of(root/p) for p in files}}
(root/"制作方分发指纹.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(sha,len(files),stats)
