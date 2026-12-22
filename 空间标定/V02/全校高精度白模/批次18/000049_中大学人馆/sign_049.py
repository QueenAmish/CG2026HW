from pathlib import Path
import json, hashlib, sys
from PIL import Image
directory=Path(sys.argv[1])
def sha(p):
    with p.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()
model=directory/"model.blend"
proof=json.loads((directory/"制作方独立回读.json").read_text(encoding="utf8"))
audit=json.loads((directory/"学人馆专项保存版回读.json").read_text(encoding="utf8"))
digest=sha(model)
assert proof["passed"] and audit["passed"] and audit["isolated_geometry_fingerprints_equal"]
assert audit["model_sha256"]==digest and proof["required_views_verified"]==24
names = ["model.blend","model.json","campus_input.json","terrain_input.json.gz","evidence.json","资料与建模依据.md",
         "模型交付与复核.md","独立体量与层位预审.png","制作方独立回读.json","学人馆专项保存版回读.json",
         "plan_049.py","prepare_049.py","draw_preflight.py","build_049.py","shell_049.py","metric_geometry.py",
         "layout_049.py","furnish_049.py","verify_049.py","render_049.py","sign_049.py","neutral_white_model.sl","plates_049.json.gz"]
pngs=sorted((directory/"visual").glob("*.png"))
assert len(pngs)==39,len(pngs)
for p in pngs:
    assert p.stat().st_mtime_ns>=model.stat().st_mtime_ns,p
    with Image.open(p) as image:
        lo,hi=image.convert("L").getextrema()
        assert hi-lo>=23 and hi>=49,p
    with Image.open(p) as payload:
        payload.verify()
    names.append(p.relative_to(directory).as_posix())
output={"part_id":"SYSU-SC-DRAFT-PART-000049","model_sha256":digest,"files":{p:sha(directory/p) for p in names}}
(directory/"制作方分发指纹.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps({"files":len(names),"model_sha256":digest,"render_pngs":len(pngs)},ensure_ascii=False))

