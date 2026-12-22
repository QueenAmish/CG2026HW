"""Package original validated R16 construction with its packed materials and measured identifiers."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
OLD = STAGE.parent / "M3-R16北湖西岸岭南学院连续景观"
sys.path.insert(0, str(OLD))
from ground_finish16 import fountain_water, mapped_uv, metal, paving_material, set_tone, surface_single

ARC = OLD / "建筑/岭南堂入口/工作/577北门独立复验.blend"
POOL = OLD / "建筑/超泉/工作/实际主网裁口样件.blend"
KIT = HERE / "岭南堂局部精细构件.blend"
DATA = HERE / "读取/南庭旧砖板片.npz"
ASSET_NAMES = {
    "R16/FOUNTAIN/BASIN": "pool/structure",
    "R16/FOUNTAIN/BEDDING": "pool/footing",
    "R16/FOUNTAIN/COPING": "pool/coping",
    "R16/FOUNTAIN/LINING": "pool/lining",
    "R16/FOUNTAIN/NOZZLES": "pool/nozzles",
    "R16/FOUNTAIN/SUPPLY": "pool/supply",
    "R16/FOUNTAIN/WATER": "pool/static-water",
    "R16/FOUNTAIN/JETS": "pool/demonstration",
    "R16/ENTRY038/CURVED-LANDING": "north/curved-steps",
}


def sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def pick(path, checker):
    with bpy.data.libraries.load(str(path), link=False) as (existing, chosen):
        chosen.objects = [o for o in existing.objects if checker(o)]
    return [o for o in chosen.objects if o and o.type == "MESH"]


def stamp(o, prior, suffix):
    o["r171_lingnan_asset"] = True
    o["source_component_id"] = prior
    o["source_part_id"] = "SYSU-SC-DRAFT-PART-000038"
    o["component_id"] = "R17/LINGNAN/" + suffix
    o["geometry_revision"] = "R17.1-LINGNAN-COURT"
    o.name = "R17.1 岭南堂 · " + o.name


def pavers(family, archive, material):
    planar = archive[family+"_xy"]
    if len(planar) < 10:
        return None
    unit = archive[family+"_id"]
    coords = np.column_stack((planar.reshape(-1,2), np.repeat(unit,3)))
    xyz, correspondence = np.unique(coords, axis=0, return_inverse=True)
    mesh = bpy.data.meshes.new("岭南堂南庭旧砖板 · " + family)
    mesh.from_pydata(np.column_stack((xyz[:,:2], np.zeros(len(xyz)))).tolist(), [], correspondence.reshape(-1,3).tolist())
    mesh.update()
    mesh.materials.append(material)
    idx = mesh.attributes.new("r16_paving_unit", "INT", "FACE")
    idx.data.foreach_set("value", unit)
    obj = bpy.data.objects.new(mesh.name, mesh)
    stamp(obj, "R16/WALK/" + family, "south/" + family)
    obj["role"] = "paving"
    obj["walk_role"] = "support"
    return obj


def main():
    group = bpy.data.collections.new("R17.1 岭南堂南北庭及超泉 · 独立构件")
    bpy.context.scene.collection.children.link(group)
    models = pick(ARC, lambda name: name == "577 北门弧形低阶及狮座平台")
    models += pick(POOL, lambda name: name.startswith("超泉") and "场地环接" not in name)
    keys = {o.get("component_id") for o in models}
    if keys != ASSET_NAMES.keys():
        raise ValueError(f"缺少精细源件 {ASSET_NAMES.keys()-keys}")
    tile = paving_material("blue_tile")
    solid = paving_material("coping")
    soil = paving_material("brick")
    edge = paving_material("edge")
    mats = {"pool_structure": tile, "pool_lining_tile": tile, "pool_coping_stone": solid, "stone_step": solid,
            "fountain_metal": metal("超泉铜合金与暗色喷口",(.228,.191,.092)),
            "fountain_water": fountain_water(False), "fountain_jets": fountain_water(True)}
    for o in models:
        cid = o["component_id"]
        group.objects.link(o)
        o.animation_data_clear()
        hidden = cid.endswith("/JETS")
        o.hide_render = o.hide_viewport = hidden
        stamp(o, cid, ASSET_NAMES[cid])
        material = mats[o["r16_surface_finish"]]
        surface_single(o, material)
        if material.get("kind"):
            mapped_uv(o)
    archive = np.load(DATA)
    for family, mat in (("brick", soil), ("edge", edge)):
        obj = pavers(family, archive, mat)
        if obj:
            group.objects.link(obj)
            mapped_uv(obj)
            set_tone(obj)
    bpy.context.view_layer.update()
    bpy.data.libraries.write(str(KIT), {group}, fake_user=True, compress=True)
    result = {"kit_name": KIT.name, "kit_sha256": sha(KIT), "selection_sha256": sha(DATA),
              "saved_source_sha256": {p.name: sha(p) for p in (ARC, POOL)},
              "components": [{"id": o["component_id"], "origin": o["source_component_id"], "name": o.name,
                              "faces": len(o.data.polygons), "slots": [s.material.name for s in o.material_slots]}
                             for o in group.all_objects],
              "packed_maps": [im.name for im in bpy.data.images if im.packed_file and im.users]}
    (HERE / "构件源回执.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(KIT, len(group.all_objects), len(result["packed_maps"]), flush=True)


if __name__ == "__main__":
    main()
