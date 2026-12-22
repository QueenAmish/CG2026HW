"""Read only the actual per-face finish slots in signed R17 building libraries."""

import argparse
from collections import defaultdict
from pathlib import Path
import json
import re
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
LIB = HERE.parent / "材质库"
OUT = HERE / "逐栋扫描"
SRC = "r17_source_surface"
GLASS = re.compile(r"glass|glaz|frost|windowpane|transom.pane|window.light|玻璃|采光板|磨砂", re.I)
WALL = re.compile(r"plaster|mortar|brick|joint|paint|render|stucco|ivory|cladding|tile|白色|石灰|抹灰|清水砖|墙砖|灰缝", re.I)
ROLE = re.compile(r"window|wall|glaz|stair|entry|door|trim|column|facade|canopy|墙|窗", re.I)


def rgb(socket):
    if not socket:
        return None
    if socket.is_linked:
        return {"linked": [[link.from_node.type, link.from_socket.name] for link in socket.links]}
    value = socket.default_value
    return round(value, 6) if isinstance(value, float) else [round(channel, 6) for channel in value]


def material_profile(m):
    if m is None:
        return {}
    tree = m.node_tree
    nodes = list(tree.nodes) if tree else []
    out = next((n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    surf = out.inputs["Surface"].links[0].from_node if out and out.inputs["Surface"].is_linked else None
    profile = {"name": m.name, "source": (m.get(SRC).name if isinstance(m.get(SRC), bpy.types.Material) else
                                        (m.get("r17_source_material_name") or m.name)), "render_method": m.surface_render_method,
               "family": m.get("r17_finish_family") or m.get("r17_finish_kind"),
               "active_shader": surf.type if surf else None, "nodes": sorted({n.type for n in nodes}),
               "display_rgba": [round(x, 5) for x in m.diffuse_color]}
    if surf and surf.type == "BSDF_PRINCIPLED":
        for key in ("Base Color", "Roughness", "Metallic", "IOR", "Alpha", "Transmission Weight",
                    "Emission Strength", "Coat Weight", "Specular IOR Level"):
            profile[key] = rgb(surf.inputs.get(key))
    tex = [n for n in nodes if n.type == "TEX_BRICK"]
    if tex:
        profile["brick_texture"] = [
            {"Color1": rgb(n.inputs.get("Color1")), "Color2": rgb(n.inputs.get("Color2")),
             "Mortar": rgb(n.inputs.get("Mortar")), "Mortar Size": rgb(n.inputs.get("Mortar Size")),
             "Row Height": rgb(n.inputs.get("Row Height"))}
            for n in tex]
    return profile


def classification(profile, area, faces):
    if not profile and faces:
        return ["empty-slot"]
    if not faces:
        return []
    name = profile["source"]
    tint = profile.get("Base Color")
    neutral = isinstance(tint, list) and max(tint[:3]) - min(tint[:3]) < .095
    glass = GLASS.search(name)
    trans = profile.get("Transmission Weight")
    alpha = profile.get("Alpha")
    unmodified = not profile["name"].startswith("R17 ")
    diffuse = (not isinstance(trans, dict) and (trans or 0.) < .48 and
               not isinstance(alpha, dict) and (alpha is None or alpha > .94))
    result = []
    if glass and diffuse and neutral and unmodified:
        result.append("preserved-diffuse-glass")
    if neutral and WALL.search(name) and unmodified and area >= .5 and min(tint[:3]) >= .72:
        result.append("preserved-neutral-finish")
    if unmodified and re.search(r"[/·_]\s*alt(?:[.0-9]+)?$", name, re.I) and neutral and area > .8:
        result.append("preserved-alt")
    if profile.get("brick_texture") and area > 2:
        result.append("large-procedural-brick")
    return result


def rows_for(code):
    scene = bpy.context.scene
    objects = [obj for obj in scene.objects if obj.type == "MESH" and len(obj.data.polygons)]
    materials = {}
    faces_by_material = defaultdict(lambda: defaultdict(lambda: {"faces": 0, "area_m2": 0., "objects": 0}))
    detailed, flagged = [], []
    for obj in objects:
        poly = obj.data.polygons
        tags = np.empty(len(poly), dtype=np.int32)
        area = np.empty(len(poly), dtype=np.float32)
        poly.foreach_get("material_index", tags)
        poly.foreach_get("area", area)
        index = np.bincount(tags)
        size = np.bincount(tags, weights=area)
        cid = str(obj.get("component_id") or obj.get("feature_id") or obj.name)
        role = str(obj.get("role") or "")
        group = "exterior" if any("Exterior" in c.name or "R17_Out_" in c.name for c in obj.users_collection) else "interior"
        hidden = obj.hide_render or obj.hide_viewport
        if hidden:
            group = "hidden"
        current = []
        for i, face_count in enumerate(index):
            if not face_count:
                continue
            m = obj.material_slots[i].material if i < len(obj.material_slots) else None
            name = m.name if m else "(empty)"
            if name not in materials:
                materials[name] = material_profile(m)
            row = faces_by_material[name][group]
            row["faces"] += int(face_count)
            row["area_m2"] += float(size[i])
            row["objects"] += 1
            slot = {"slot": i, "name": name, "faces": int(face_count), "area_m2": round(float(size[i]), 4)}
            current.append(slot)
            warnings = classification(materials[name], float(size[i]), face_count) if not hidden else []
            if warnings and (group == "exterior" or ROLE.search(role) or code in {"000091", "000218"}):
                flagged.append({"cid": cid, "role": role, "group": group, **slot, "suspicions": warnings})
        if code in {"000091", "000218"}:
            detailed.append({"cid": cid, "name": obj.name, "role": role, "group": group, "hidden": hidden,
                             "room": str(obj.get("room_id") or ""), "slots": current})
    summaries = {k: {"pbr": materials[k], "coverage": value} for k, value in faces_by_material.items()}
    return {"code": code, "mesh_objects": len(objects), "materials": summaries, "flagged": flagged, "detailed": detailed}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--code", nargs="*")
    cli.add_argument("--remaining", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    OUT.mkdir(exist_ok=True)
    paths = [LIB / (code + ".blend") for code in args.code] if args.code else sorted(LIB.glob("*.blend"))
    for path in paths:
        out = OUT / (path.stem + ".json")
        if args.remaining and out.exists():
            continue
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        result = rows_for(path.stem)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(path.stem, result["mesh_objects"], len(result["materials"]), len(result["flagged"]), flush=True)


if __name__ == "__main__":
    main()
