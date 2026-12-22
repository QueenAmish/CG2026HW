"""Check retained neighboring road geometry with the latest 169 and 168 saves."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("building","neighbor","baseline_169","output"):
        parser.add_argument(key,type=Path)
    a=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    reference=a.baseline_169.resolve() / "scripts"
    sys.path.insert(0,str(reference))
    from verify_facades_and_lane_169 import collision_and_lane

    saved=a.building.resolve() / "model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False)
    file_images=[i.name for i in bpy.data.images if i.source in {"FILE","MOVIE","SEQUENCE"}]
    if file_images:
        raise ValueError(f"Source media is embedded in or referenced by the blend: {file_images}")
    root=bpy.data.collections["Campus_Model"]
    objects=[o for o in root.all_objects if o.type=="MESH"]
    guide=next(p for p in reference.iterdir() if p.name.endswith(".json") and p.name != "cameras.json")
    result=collision_and_lane(objects,a.neighbor.resolve() / "model.blend",guide)
    if not result["passed"]:
        raise ValueError("Shared road or neighbor mesh conflict remains")
    with saved.open("rb") as src:
        result["169_sha256"]=hashlib.file_digest(src,"sha256").hexdigest()
    result["external_file_images"]=file_images
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False))

