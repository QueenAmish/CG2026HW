"""Check the full finish table one signed Blender library at a time."""

import argparse
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from check_finish17 import digest, invariants, LIBRARY
from finish_review17 import apply, for_code, GLAZING, PATCH, physical_surface, review, RULES


OUT = HERE / "逐栋保存回读"
PATCH_SHA = digest(HERE / "finish_review17.py")
CONTROLS_SHA = digest(HERE / "玻璃用途.json")


def report(code, save):
    signed = json.loads((LIBRARY / "回读" / (code + ".json")).read_text(encoding="utf-8"))
    original = LIBRARY / (code + ".blend")
    sha = digest(original)
    if signed["library_sha256"] != sha:
        raise ValueError(f"签名不匹配。{original}")
    bpy.ops.wm.open_mainfile(filepath=str(original), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    signature, slots = invariants(scene, code)
    correction = apply(scene, code)
    changes = correction["applied"]
    if not correction["passed"]:
        raise ValueError(f"存在待处理有效槽。{code} {correction['pending'][:5]}")
    if apply(scene, code) != correction:
        raise ValueError(f"重复调用得到不一致的有效槽。{code}")
    after, assigned = invariants(scene, code)
    assert after == signature
    assert len(slots) == len(assigned) and all(a[:2] == b[:2] for a, b in zip(slots, assigned, strict=True))
    physical = {}
    for obj in for_code(scene, code):
        for slot in obj.material_slots:
            m = slot.material
            if not m or not m.get(PATCH) or m.name in physical:
                continue
            surface = physical_surface(m)
            physical[m.name] = {"source": m["r17_finish_review_source"],
                                "transmission": round(surface.inputs["Transmission Weight"].default_value, 6),
                                "roughness": round(surface.inputs["Roughness"].default_value, 6)}
    saved = False
    if save:
        copy = OUT / (code + "-局部暂存.blend")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(copy), compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(copy), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        assert invariants(scene, code) == (after, assigned) and review(scene, code) == correction
        copy.unlink()
        saved = True
    out = {"code": code, "passed": True, "source_sha256": sha,
           "patch_sha256": PATCH_SHA, "glazing_controls_sha256": CONTROLS_SHA,
           "signature": signature, "objects": len(for_code(scene, code)), "all_slots": len(slots),
           "effective_slots_changed": sum(a != b for a, b in zip(slots, assigned, strict=True)),
           "patched_slots": len(changes), "saved_and_reopened": saved, "optical_materials": physical,
           "uses": changes}
    (OUT / (code + ".json")).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(code, "checked", len(changes), len(physical), saved, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--code", nargs="*")
    cli.add_argument("--save", action="store_true")
    opt = cli.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    OUT.mkdir(exist_ok=True)
    failures = []
    for building_code in opt.code or sorted(set(GLAZING) | set(RULES)):
        try:
            report(building_code, opt.save)
        except (RuntimeError, ValueError, AssertionError) as exc:
            failures.append((building_code, str(exc)))
            print(f"{building_code} failed {exc}", flush=True)
    if failures:
        raise RuntimeError(failures)
