"""Open the unpacked scene without the parent project or optional scripts."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("--white",action="store_true")
args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
name="园北路与北门滨江_连续白模R15.blend" if args.white else "松园湖至北门滨江_接续精修R15.blend"
rec=json.loads((root/"复核"/("白模装配记录.json" if args.white else "R15精修装配记录.json")).read_text(encoding="utf-8"))
key="saved_sha256" if args.white else "scene_sha256"
with (root/name).open("rb") as src:
    stamp=file_digest(src,"sha256").hexdigest()
assert stamp==rec[key]
bpy.ops.wm.open_mainfile(filepath=str(root/name),load_ui=False,use_scripts=False)
scene=bpy.context.scene
assert scene.unit_settings.scale_length==1.
assert scene.camera.name.startswith("N01_")
assert not bpy.data.libraries
assert not any(i.source=="FILE" and i.type=="IMAGE" and not i.packed_file for i in bpy.data.images)
ids={o.get("component_id","") for o in scene.objects}
assert {"R14/ROAD/YUANBEI/W","R15/ROAD/NATIVE-GROUND","R15/NORTH/PLAZA-BEARING-DECK",
        "R15/CITY/GROUND/carriageway","R15/CITY/STRUCT/BOX/ROOF",
        "R15/CITY/GROUND/slow_covered_concrete"} <= ids
assert all(any(o.get("part_id")==f"SYSU-SC-DRAFT-PART-{part}" for o in scene.objects)
           for part in ("000049","000289"))
if not args.white:
    assert scene["edition"]=="R15"
    assert scene["植被 · 草坪品质"]==0
    assert sum(bool(i.packed_file) for i in bpy.data.images)==rec["packed_images"]
    assert any(o.get("evidence_state")=="inferred_lighting" for o in scene.objects if o.type=="LIGHT")
print("R15 PORTABLE",stamp,flush=True)
