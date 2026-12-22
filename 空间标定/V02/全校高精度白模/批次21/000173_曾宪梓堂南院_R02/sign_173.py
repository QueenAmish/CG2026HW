"""Write a shareable 425 asset fingerprint after verifying the saved model and the image set."""
from pathlib import Path
import json
import hashlib
from PIL import Image

d=Path(__file__).resolve().parent
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def read(name):
    return json.loads((d/name).read_text(encoding="utf8"))

model=d/"model.blend"
digest=sha(model)
independent=read("425专项独立复建.json")
assert independent["passed"] and independent["model_sha256"]==digest and independent["isolated_geometry_fingerprints_equal"]
assert read("制作方保存版重开.json")["required_views_verified"]==14
assert read("425与427场地回读.json")["south_sha256"]==digest
assert read("425与427场地回读.json")["number_with_other_side_patch"]==0
assert read("425与408场地核对.json")["terrain_projected_overlap_m2"]<=1e-7
files=[
  "model.blend","model.json","campus_input.json","terrain_input.json.gz","construction_173.json.gz",
  "资料与建模依据.md","evidence.json","425预审体量和通行.png","模型交付与复核.md",
  "制作方保存版重开.json","425专项独立复建.json","425与427场地回读.json","425与408场地核对.json",
  "neutral_white_model.sl","metric_geometry.py","plan_173.py","draw_preflight_173.py","prepare_173.py","build_173.py",
  "interior_173.py","fitout_173.py","skin_173.py","roof_173.py","solid_decks_173.py","render_173.py",
  "check_yard_173.py","verify_173.py","sample_408_ground_173.py","sign_173.py","北立面柱面实景复核.md","北立面柱面修订前后.png"
]
images=sorted((d/"visual").glob("*.png"))
assert len(images)==27,len(images)
for p in images:
    assert p.stat().st_mtime_ns>=model.stat().st_mtime_ns,p
    with Image.open(p) as picture:
        picture.verify()
    with Image.open(p) as picture:
        lo,hi=picture.convert("L").getextrema()
        assert hi-lo>=22 and min(picture.size)>=760,p
    files.append(p.relative_to(d).as_posix())
packet={"part_id":"SYSU-SC-DRAFT-PART-000173","model_sha256":digest,"files":{n:sha(d/n) for n in files}}
(d/"制作方分发指纹.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(digest,len(files))
