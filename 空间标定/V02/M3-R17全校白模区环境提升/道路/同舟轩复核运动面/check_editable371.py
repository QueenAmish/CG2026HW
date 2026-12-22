"""Check and save the full local editable exterior/interior with its two revised pieces."""

from array import array
from hashlib import sha256
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit371 as audit
import check371 as views
import editable371 as native


WORK = HERE / "工作"
SOURCE = audit.STAGE / "实景精修/建筑/材质库/000274.blend"
EDITED = HERE / "000274西引道及24460根口-可编辑.blend"
REPORT = HERE / "原铺装可编辑库独立重开.json"


def mesh_stamp(obj):
    digest = sha256()
    fields = ((obj.data.vertices, "co", "f", 3), (obj.data.loops, "vertex_index", "i", 1),
              (obj.data.polygons, "material_index", "i", 1), (obj.data.polygons, "loop_total", "i", 1))
    for elements, field, fmt, width in fields:
        values = array(fmt, [0]) * (len(elements) * width)
        elements.foreach_get(field, values)
        digest.update(values.tobytes())
    matrix = array("f", (item for row in obj.matrix_world for item in row))
    digest.update(matrix.tobytes())
    digest.update(repr([(slot.link, slot.material.name if slot.material else None) for slot in obj.material_slots]).encode("utf8"))
    return digest.hexdigest()


def snapshot(scene):
    return {audit.cid(obj): mesh_stamp(obj) for obj in scene.objects if obj.type == "MESH" and obj.get("part_id") == native.PART}


def start(scene):
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("Open the original editable material library as input")
    before = snapshot(scene)
    first = native.apply(scene)
    if not first["passed"]:
        raise ValueError(first)
    after = snapshot(scene)
    altered = [name for name in before if before[name] != after[name]]
    assert set(altered) == set(native.TARGETS)
    assert native.apply(scene)["changed"] == 0 and snapshot(scene) == after
    assert native.rollback(scene)["passed"] and snapshot(scene) == before
    assert native.apply(scene)["passed"] and snapshot(scene) == after
    audit.save(WORK / "可编辑原件控制.json", {"source_sha256": audit.digest(SOURCE), "before": before, "after": after,
                                        "changed_components": altered, "collections": [group.name for group in scene.collection.children]})
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(EDITED), compress=True)


def reopen(scene):
    submitted = audit.data_load(WORK / "可编辑原件控制.json")
    actual = native.review(scene)
    after = snapshot(scene)
    current_collections = [group.name for group in scene.collection.children]
    assert actual["passed"] and after == submitted["after"] and current_collections == submitted["collections"]
    assert native.rollback(scene)["passed"] and snapshot(scene) == submitted["before"]
    assert native.apply(scene)["passed"] and snapshot(scene) == after
    audit.save(REPORT, {"passed": True, "source_sha256": submitted["source_sha256"], "edited_sha256": audit.digest(EDITED),
                        "original_component_count": len(submitted["before"]), "collections": current_collections,
                        "changed_components": submitted["changed_components"], "geometry_review": actual,
                        "untouched_other_components_exact": True, "rollback_and_reapply": True})


def context_still(scene):
    packed = scene.collection.children.get("R17_Out_000274")
    if packed is None:
        raise ValueError("The site diagnostic must carry its original packed exterior")
    scene.collection.children.unlink(packed)
    with bpy.data.libraries.load(str(EDITED), link=False) as (available, picked):
        picked.collections = [name for name in available.collections if name == "Exterior_000274"]
    if len(picked.collections) != 1:
        raise ValueError("Missing the unchanged exterior collection name")
    scene.collection.children.link(picked.collections[0])
    scene.view_layers[0].update()
    assert native.review(scene)["passed"]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    origin = Vector((*native.ROOT, 10.2))
    present, point, normal, face, obj, _ = scene.ray_cast(depsgraph, origin, Vector((0., 0., -1.)), distance=2.2)
    assert present and audit.cid(obj) == audit.HOST and abs(point.z - 9.347975730895996) < .007
    audit.save(WORK / "开口后树轴首击.json", {"object": audit.cid(obj), "root_support_z": point.z,
                                              "source_material": obj.material_slots[obj.data.polygons[face].material_index].material.name})
    eye = views.lighting(scene)
    views.render(scene, eye, views.WEST, "西引道实体水洗石收口")
    views.render(scene, eye, views.ROOT, "24460完整接地开口")


if __name__ == "__main__":
    action = sys.argv[sys.argv.index("--") + 1]
    {"start": start, "reopen": reopen, "context": context_still}[action](bpy.context.scene)
