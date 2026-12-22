"""Reopen both deliverables and verify the editable tread and public receiving contacts."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from l02_data import ASSET, FINAL, HERE, RESULT, read,sha,write
from l02_finish import review_building,review_site


def main():
    editable=HERE/"000291西阶收短可编辑派生.blend"
    bpy.ops.wm.open_mainfile(filepath=str(editable),load_ui=False,use_scripts=False)
    a=review_building(bpy.context.scene)
    a["sha256"]=sha(editable)
    write(HERE/"一教西阶合批前回读.json",a)
    if not a["passed"]:
        raise ValueError("分件派生踏面出现偏差")
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    b=read(RESULT)
    b.update(review_site(bpy.context.scene))
    b.update({"sha256":sha(FINAL),"kit_sha256":sha(ASSET)})
    write(RESULT,b)
    print("L02_FINAL_CHECK",b["passed"],b["empty_support_locations"],len(a["route_anchors"]),
          len(b["south_north_ends"]),b["kit_sha256"],flush=True)
    if not b["passed"]:
        raise ValueError("独立合件出现不连续支承")


if __name__=="__main__":
    main()
