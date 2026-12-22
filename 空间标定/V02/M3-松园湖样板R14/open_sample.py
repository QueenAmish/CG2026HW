"""Portable smoke test for a copy unpacked without the frozen source project."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import bpy


def main():
    root=Path(__file__).resolve().parent
    model=root/"松园湖_道路与植被样板R14.blend"
    record=json.loads((root/"复核/装配记录.json").read_text(encoding="utf-8"))
    with model.open("rb") as src:
        stamp=file_digest(src,"sha256").hexdigest()
    assert stamp==record["scene_hash"]
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert sc.unit_settings.scale_length==1.0 and sc["edition"]=="R14"
    assert sc.camera.name.startswith("45_")
    assert not bpy.data.libraries
    assert all(image.packed_file for image in bpy.data.images if image.type=="IMAGE" and image.source=="FILE")
    assert dict(Counter(obj.type for obj in sc.objects))==record["types"]
    assert sum(bool(image.packed_file) for image in bpy.data.images)==record["packed_images"]
    assert sc["植被 · 草坪品质"]==0 and sc["照明 · 00 时段"]==0
    ids={obj.get("component_id","") for obj in sc.objects}
    assert {"R14/ROAD/YUANBEI/W","R14/ROAD/YUANBEI/MID","R14/ROAD/YUANBEI/E",
            "R14/ROAD/GYM369/NORTH-CONTACT","R10/LAKE/VOLUME"} <= ids
    assert sum(i.startswith("R14/APPROACH/") for i in ids)==7
    assert sum(i.startswith("R13/TURF/") for i in ids)==5
    graph=bpy.data.node_groups["R13 · 草叶与草底共用的色场"]
    for t in (.04,.72):
        sc["草坪 · 02 枯黄比例"]=t
        sc.update_tag()
        sc.frame_set(1)
        bpy.context.view_layer.update()
        value=graph.evaluated_get(bpy.context.evaluated_depsgraph_get()).nodes["枯黄比例"].outputs[0].default_value
        assert abs(value-t)<1e-6
    assert all(curve.driver.is_simple_expression and curve.driver.is_valid for curve in graph.animation_data.drivers)
    print("PORTABLE R14 VERIFIED",stamp,flush=True)


if __name__=="__main__":
    main()
