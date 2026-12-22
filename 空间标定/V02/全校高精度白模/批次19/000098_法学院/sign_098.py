"""Verify media and produce the 505 shareable-file SHA-256 manifest."""
import hashlib
import json
from pathlib import Path

from PIL import Image

folder = Path(__file__).resolve().parent

def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()

names = [
    "model.blend", "model.json", "campus_input.json", "terrain_input.json.gz",
    "evidence.json", "资料与建模依据.md", "模型交付与复核.md",
    "独立体量与构造预审.png", "轮廓叠合和北门接地剖面.png", "制作方独立回读.json",
    "505专项保存与复建回读.json", "505与507接边.json", "507接边参考三角片.json",
    "plan_098.py", "prepare_098.py", "draw_preflight_098.py", "draw_site_098.py",
    "build_098.py", "shell_098.py", "metric_geometry.py", "rooms_098.py",
    "verify_098.py", "seam_098.py", "render_098.py", "sign_098.py",
    "neutral_white_model.sl", "plates_098.json.gz",
]
model = folder / "model.blend"
audit = json.loads((folder / "505专项保存与复建回读.json").read_text(encoding="utf8"))
readback = json.loads((folder / "制作方独立回读.json").read_text(encoding="utf8"))
assert audit["passed"] and audit["isolated_geometry_fingerprints_equal"]
assert audit["model_sha256"] == digest(model) and readback["passed"]
assert readback["required_views_verified"] == 12
for image in sorted((folder / "visual").glob("*.png")):
    assert image.stat().st_mtime_ns >= model.stat().st_mtime_ns
    with Image.open(image) as probe:
        probe.verify()
    with Image.open(image) as probe:
        lo, hi = probe.convert("L").getextrema()
        assert min(probe.size) >= 760 and hi - lo >= 24, image
    names.append(image.relative_to(folder).as_posix())
assert len(names) == 49, len(names)
payload = {"part_id": "SYSU-SC-DRAFT-PART-000098", "model_sha256": digest(model),
           "files": {name: digest(folder / name) for name in names}}
(folder / "制作方分发指纹.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print(payload["model_sha256"], len(names))
