"""Read the frozen V01 scene and check a small sample in a temporary scene."""

import json
import math
import sys
from pathlib import Path

import bpy


raw, calibration_dir, frozen_blend, scratch = (Path(value) for value in sys.argv[sys.argv.index("--") + 1:])
sys.dont_write_bytecode = True
sys.path.insert(0, str(calibration_dir))
from blender_calibration import LAYERS, POINTS, add_collection, add_feature, verify


payload = json.loads(raw.read_text(encoding="utf-8"))
verify(payload, frozen_blend, scratch / "v01-readback.json")
frozen_scene = bpy.context.scene
paired_faces = 0
for key, (name, _color, _radius, hidden) in LAYERS.items():
    collection = bpy.data.collections[name]
    assert collection.hide_render == hidden
    for obj, source in zip(collection.objects, payload["layers"][key]):
        assert all(abs(angle) < 1e-10 for angle in obj.rotation_euler)
        if "faces" in source:
            assert [list(face.vertices) for face in obj.data.polygons] == source["faces"], obj.name
            paired_faces += len(source["faces"])
assert len(frozen_scene.objects) == sum(len(layer) for layer in payload["layers"].values()) + len(payload["checks"])
assert bpy.data.collections[POINTS].objects

reference = payload["reference"]
origin = reference["origin"]
for key, value in {
    "origin_longitude": origin["longitude"], "origin_latitude": origin["latitude"],
    "origin_easting_m": origin["easting_m"], "origin_northing_m": origin["northing_m"],
    "origin_reference_height_m": origin["reference_height_m"],
}.items():
    assert frozen_scene[key] == value, key
assert frozen_scene["axis_description"] == "X 投影东向，Y 投影北向，Z 向上"
assert frozen_scene["terrain_vertical_reference"] == reference["vertical_preview_reference"]

# Only five objects are reconstructed, in a separate scene held in memory.
sample_scene = bpy.data.scenes.new("M2 read-only audit sample")
sample_scene.unit_settings.system = "METRIC"
sample_scene.unit_settings.scale_length = 1.0
collection = add_collection(sample_scene, "Audit sample")
material = bpy.data.materials.new("Audit sample")
samples = []
for key, source_id in {
    "boundary": None,
    "terrain": None,
    "buildings": "relation/4003340",
    "roads": "way/519914718",
    "water": "way/262345157",
}.items():
    item = next(i for i in payload["layers"][key] if source_id is None or i["properties"]["source_id"] == source_id)
    obj = add_feature(collection, item, material, LAYERS[key][2], key == "terrain")
    assert math.dist(obj.location, item["anchor"]) < 0.001
    result = {"layer": key, "source_id": obj.get("source_id"), "type": obj.type}
    if obj.type == "MESH":
        assert len(obj.data.vertices) == len(item["vertices"])
        assert [list(face.vertices) for face in obj.data.polygons] == item["faces"]
        result.update(vertices=len(obj.data.vertices), faces=len(obj.data.polygons))
        if key == "buildings":
            # The expected area already subtracts the library's courtyard.
            area = sum(face.area for face in obj.data.polygons)
            expected = item["properties"]["projected_area_m2"]
            assert math.isclose(area, expected, abs_tol=0.01), (area, expected)
            result.update(area_m2=area, expected_area_m2=expected)
    else:
        assert [len(s.points) for s in obj.data.splines] == [len(p) for p in item["paths"]]
        result["splines"] = len(obj.data.splines)
    samples.append(result)

(scratch / "blender-probe.json").write_text(json.dumps({
    "frozen_scene_object_count": len(frozen_scene.objects),
    "face_connectivity_replayed": paired_faces,
    "sample_objects_reimported": samples,
    "saved_scene_files": 0,
}, ensure_ascii=False, indent=2), encoding="utf-8")
