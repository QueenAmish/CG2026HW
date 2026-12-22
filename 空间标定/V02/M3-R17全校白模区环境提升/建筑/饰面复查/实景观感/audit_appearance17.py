"""Report the effective signed/packed façade shader sockets and real control locations."""

import argparse
from collections import defaultdict
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[2]
OUT = HERE / "节点回读"
SOURCES = STAGE / "建筑/材质库"
PACKED = STAGE / "装配/实网格"


BUILDINGS = {
    "000010": re.compile(r".", re.I),
    "000091": re.compile(r"^BS-(?:E-|O-|W-|N-|R-|S-|B-|BASE|SITE)", re.I),
    "000129": re.compile(r"north|gable|eave|rail|panel|soffit", re.I),
    "000283": re.compile(r"^(?:L[123]-S-|161-SOUTH-|L1-STRUCTURAL-SLAB)", re.I),
    "000289": re.compile(r"west|entry|foyer|portal|canopy|sill|plinth|wall.south|joint|finish|paint|lobby", re.I),
}


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as raw:
            return json.load(raw)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def append(path, names):
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        selected.objects = sorted(names & set(available.objects))
    for obj in selected.objects:
        if obj:
            bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return [obj for obj in selected.objects if obj and obj.type == "MESH"]


def numeric(item):
    if isinstance(item, (float, int)):
        return round(item, 7)
    return [round(v, 7) for v in item]


def upstream(socket):
    return [[edge.from_node.type, edge.from_node.name, edge.from_socket.name] for edge in socket.links]


def profile(material):
    if material is None:
        return {}
    tree = material.node_tree
    nodes = list(tree.nodes) if tree else []
    out = next((n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    node = out.inputs["Surface"].links[0].from_node if out and out.inputs["Surface"].is_linked else None
    source = material.get("r17_source_surface")
    effective = {"name": material.name, "source_material": source.name if isinstance(source, bpy.types.Material) else None,
                 "display_rgba": numeric(material.diffuse_color), "surface": node.type if node else None}
    if node and node.type == "BSDF_PRINCIPLED":
        effective["principled"] = {k: upstream(node.inputs[k]) or numeric(node.inputs[k].default_value)
                                    for k in ("Base Color", "Roughness", "Normal", "Transmission Weight", "IOR",
                                              "Alpha", "Coat Weight", "Emission Strength", "Metallic")}
        if node.inputs["Base Color"].is_linked:
            group_node = node.inputs["Base Color"].links[0].from_node
            if group_node.type == "GROUP" and group_node.node_tree:
                keys = ("Source Color", "Color Target", "Color Mix", "Color Variation", "Micro Relief m",
                        "Material Roughness", "Moisture", "Moisture Ceiling Z", "Individual Brick Variation")
                effective["pbr_group"] = group_node.node_tree.name
                effective["active_group_parameters"] = {k: upstream(group_node.inputs[k]) or numeric(group_node.inputs[k].default_value)
                                                          for k in keys if group_node.inputs.get(k)}
    return effective


def bounds(obj):
    world = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return [numeric([fn(p[i] for p in world) for i in range(3)]) for fn in (min, max)]


def counts(obj, part=None):
    faces = obj.data.polygons
    if part is None:
        idx = np.empty(len(faces), np.int32)
        faces.foreach_get("material_index", idx)
    else:
        lo, hi = part
        idx = [p.material_index for p in faces[lo:hi]]
    return np.bincount(idx) if len(idx) else np.zeros(0, np.int32)


def record(obj, identifier, role, profiles, faces=None, measured_bounds=None):
    active = counts(obj, faces)
    selected = []
    for i, count in enumerate(active):
        if not count or i >= len(obj.material_slots):
            continue
        m = obj.material_slots[i].material
        name = m.name if m else "(no material)"
        if name not in profiles:
            profiles[name] = profile(m)
        selected.append({"index": i, "name": name, "faces": int(count)})
    return {"id": identifier, "role": role, "object": obj.name, "bounds_m": measured_bounds or bounds(obj), "slots": selected}


def inspect(code, kind):
    path = (SOURCES if kind == "signed" else PACKED) / (code + ".blend")
    profiles, result = {}, []
    geo = read(STAGE / "工作/外观构件索引.json.gz")[code]
    compiled = BUILDINGS[code]
    by_id = {r["id"]: r for r in geo if not r.get("hidden") and compiled.search(r["id"])}
    if kind == "signed":
        names = {r["name"] for r in by_id.values()}
        for obj in append(path, names):
            identifier = str(obj.get("component_id") or obj.get("feature_id") or obj.name)
            result.append(record(obj, identifier, str(obj.get("role", "")), profiles))
    else:
        mapping = read(STAGE / "装配/构件定位" / (code + ".json.gz"))
        external = mapping["parts"][f"R17_Out_{code}"]
        rows = [dict(zip(mapping["columns"], e, strict=True)) for e in external if e[0] in by_id]
        touched = append(path, {r["mesh"] for r in rows})
        objects = {o.name: o for o in touched}
        for row in rows:
            if obj := objects.get(row["mesh"]):
                first, n = row["face_start"], row["face_count"]
                cid = row["component_id"]
                result.append(record(obj, cid, row["role"], profiles, (first, first + n), by_id[cid]["bounds"]))
    OUT.mkdir(exist_ok=True)
    relevant = defaultdict(int)
    for row in result:
        for s in row["slots"]:
            relevant[profiles[s["name"]].get("pbr_group", "(no active shader17 color group)")] += s["faces"]
    output = {"code": code, "kind": kind, "sha256": digest(path), "actual_shader_group_faces": relevant,
              "components": result, "materials": profiles}
    (OUT / f"{code}-{kind}.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(code, kind, len(result), dict(relevant), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code", choices=list(BUILDINGS), required=True)
    parser.add_argument("--kind", choices=("signed", "packed"), required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    inspect(args.code, args.kind)
