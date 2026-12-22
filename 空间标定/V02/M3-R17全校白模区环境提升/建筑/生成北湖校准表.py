"""从 R16.2 的建筑、材质清单提取同部件校准参数，读取原记录无需打开整区场景。"""

from collections import defaultdict
from dataclasses import astuple
from hashlib import file_digest
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "M3-R16.2连片景观精修" / "建筑年代"
TARGET = HERE / "R16.2对应饰面.json"
PARTS = ("000002", "000010", "000011", "000037", "000038", "000049", "000274", "000277", "000278", "000287", "000289")
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOURCE))
from fabric_rules import choose, eligible, location


def read(relative):
    return json.loads((SOURCE / relative).read_text(encoding="utf-8-sig"))


def sha256(relative):
    with (SOURCE / relative).open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def material_properties(original):
    properties = original.get("metadata", {})
    principled = next((record[1] for record in original.get("nodes", {}).values()
                       if record[0] == "BSDF_PRINCIPLED"), {})
    if not original.get("rgba"):
        return None
    return {
        "rgba_linear": [round(float(color), 6) for color in original["rgba"]],
        "finish_key": next((properties[k] for k in ("r16_finish_key", "r15_finish_key", "r10_finish_key")
                            if properties.get(k)), ""),
        "family": next((properties[k] for k in ("r16_finish_family", "r15_surface_family", "r10_finish_family", "r12_surface_family")
                        if properties.get(k)), ""),
        **{key: round(float(principled[key]), 6) for key in ("Metallic", "Roughness", "Transmission Weight", "IOR")
           if isinstance(principled.get(key), (int, float))},
    }


def main():
    raw_object_data = "工作/原建筑材质与部件.json"
    raw_shaders = "工作/原材质节点.json"
    raw_recipe = "部位参数.json"
    data = read(raw_object_data)
    materials = read(raw_shaders)
    climates = read(raw_recipe)
    usages, catalog, recipes = {}, {}, {}
    for part in PARTS:
        by_component = defaultdict(list)
        for row in data[part]:
            prop = row["props"]
            cid, role, room = (str(prop.get(k, "")).lower() for k in ("component_id", "role", "room_id"))
            groups = row["collection"]
            if row["type"] != "MESH" or not row.get("slots") or not eligible(part, cid, role, groups):
                continue
            where = location(part, cid, role, room, groups)
            spans = [high - low for low, high in zip(row["min"], row["max"], strict=True)]
            slots = []
            for name, _, faces in row["slots"]:
                if name not in materials or not faces:
                    slots.append([None, faces, None])
                    continue
                if name not in catalog:
                    catalog[name] = material_properties(materials[name])
                recipe = choose(part, cid, role, room, where, name, materials[name].get("metadata", {}), spans)
                recipe_id = recipes.setdefault(astuple(recipe), len(recipes)) if recipe else None
                slots.append([name if catalog[name] else None, faces, recipe_id])
            if any(name for name, _, _ in slots):
                bounds = [list(map(lambda x: round(x, 4), row[key])) for key in ("min", "max")]
                by_component[row["id"]].append({"bounds": bounds, "slots": slots, "faces": row["faces"],
                                               "role": prop.get("role", "")})
        controls = climates[part]
        usages[part] = {"parameters": {k: controls[k] for k in ("name", "number", "axis_deg", "foot_reference_z_m", "damp", "rain", "roof", "touch")},
                        "components": by_component}
    result = {"origin": "R16.2 建筑饰面第 04 版的底色、部位和保养参数",
              "sources": {f: sha256(f) for f in (raw_object_data, raw_shaders, raw_recipe, "fabric_rules.py")},
              "parts": usages, "recipes": list(recipes), "source_materials": {k: v for k, v in catalog.items() if v}}
    TARGET.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print({part: len(row["components"]) for part, row in usages.items()})


if __name__ == "__main__":
    main()
