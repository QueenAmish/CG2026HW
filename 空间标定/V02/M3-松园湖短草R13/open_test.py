"""Test an isolated, unpacked copy with no source files opened."""
from pathlib import Path
import sys,json,hashlib
import bpy
from collections import Counter

def main():
    root=Path(__file__).resolve().parent
    blend=root/"松园湖_短草与林下R13.blend"
    with blend.open("rb") as f:stamp=hashlib.file_digest(f,"sha256").hexdigest()
    record=json.loads((root/"复核/装配记录.json").read_text(encoding="utf8"))
    assert stamp==record["scene"]
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert not bpy.data.libraries
    assert not any(m.source=="FILE" and m.type=="IMAGE" and not m.packed_file for m in bpy.data.images)
    assert sc.camera.name.startswith("45_") and dict(Counter(o.type for o in sc.objects))==record["types"]
    assert len([o for o in sc.objects if o.get("component_id","").startswith("R13/TURF/")])==5
    ng=bpy.data.node_groups[record["turf"]["palette"]["name"]]
    for amount in (.05,.7):
        sc['草坪 · 02 枯黄比例']=amount
        sc.update_tag()
        sc.frame_set(1)
        bpy.context.view_layer.update()
        ev=ng.evaluated_get(bpy.context.evaluated_depsgraph_get())
        assert abs(ev.nodes["枯黄比例"].outputs[0].default_value-amount)<1.e-5
    assert all(f.driver.is_valid and f.driver.is_simple_expression for f in ng.animation_data.drivers)
    print("PORTABLE R13 VERIFIED",stamp,flush=True)

if __name__=="__main__":main()
