"""Open the signed editable 000113 components and verify the optional markings edit."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SOURCE = STAGE / "实景精修/建筑/材质库/000113.blend"
SIGNATURE = STAGE / "实景精修/建筑/材质库/回读/000113.json"
REPORT = HERE / "000113停车构件真实承托.json"
FIXTURE = HERE / "000113停车短时复验.blend"
sys.path.insert(0, str(HERE))
import garage_marks113 as marks


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(result):
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(scene):
    with SOURCE.open("rb") as stream:
        signature = file_digest(stream, "sha256").hexdigest()
    assert signature == read(SIGNATURE)["library_sha256"]
    ids = {marks.B1, marks.B2, *marks.DECKS.values(), marks.RAMP}
    with bpy.data.libraries.load(str(SOURCE), link=False) as (available, chosen):
        chosen.objects = [name for name in available.objects if any(key in name for key in ids)]
    if len(chosen.objects) != 5:
        raise ValueError(f"Unexpected five named 705 fixture objects: {chosen.objects}")
    for obj in chosen.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    return signature


def test(scene, retain):
    sig = load(scene)
    got = marks.objects(scene)
    signatures = {k:marks.mesh_sha(o) for k,o in got.items()}
    baseline = marks.audit(scene)
    print("705 white paint, stops", {k:(v["white_strips"],len(v["crossing_strips"]),v["stops"],len(v["unsupported_stops"])) for k,v in baseline.items()}, flush=True)
    result = marks.apply(scene)
    if not result["passed"]:
        raise ValueError(result)
    assert marks.apply(scene)["added"] == 0
    assert marks.undo(scene)["passed"]
    assert {k:marks.mesh_sha(o) for k,o in got.items()} == signatures
    assert marks.apply(scene)["passed"]
    write({"passed": True, "editable_building_sha256": sig, "editable_parts_loaded": sorted(got),
           "source_meshes": signatures, "original_support": baseline, "after": result, "undo_and_reapply": True})
    if retain:
        for item in list(bpy.data.user_map()):
            if not item.library and item.use_fake_user:
                item.use_fake_user = False
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), check_existing=False, compress=True)


def reopen(scene):
    existing = read(REPORT)
    checked = marks.review(scene)
    assert checked["passed"], checked
    assert marks.undo(scene)["passed"] and marks.apply(scene)["passed"]
    existing["reopened"] = {"passed": True, "bytes": FIXTURE.stat().st_size,
                             "number_of_vertices_changed": len(checked["changed_vertex_indices"])}
    write(existing)
    print(existing["reopened"], flush=True)


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "check"
    if mode == "reopen":
        reopen(bpy.context.scene)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        test(bpy.context.scene, mode == "store")
