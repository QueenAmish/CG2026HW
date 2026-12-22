"""Repair the 371 substrate while retaining the verified west approach paving."""

from array import array
from hashlib import sha256
from math import hypot
from pathlib import Path
import sys

from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit371 as audit


REV = "R171-371-WEST-GROUND-R01"
TAG = "r171_371_west_ground"
ORIGINAL = "r171_371_historical_material"
ROOT_ID = "R17_CHM_24460"
ROOT = (326.83660888671875, 368.1494140625)
NOTCH = (.265, .325)
SLOT_SOURCE = "全校 · 371 ground"
CODE = 120
START = (324.95, 366.66)
END = (332.88, 369.62)


def host_in(scene):
    sites = [obj for obj in scene.objects if obj.type == "MESH" and not obj.hide_render and audit.cid(obj) == audit.HOST]
    if len(sites) != 1:
        raise ValueError("Expected one active 371 public ground tile")
    return sites[0]


def stamp(host):
    h = sha256()
    mesh = host.data
    signature = (mesh.vertices, "co", "f", 3), (mesh.loops, "vertex_index", "i", 1), (
        mesh.polygons, "material_index", "i", 1), (mesh.polygons, "loop_total", "i", 1), (
        mesh.attributes["source_surface_code"].data, "value", "i", 1)
    for elements, key, storage, width in signature:
        raw = array(storage, [0]) * (len(elements) * width)
        elements.foreach_get(key, raw)
        h.update(raw.tobytes())
    h.update(array("f", (v for row in host.matrix_world for v in row)).tobytes())
    return h.hexdigest()


def candidate(host):
    matches = [index for index, slot in enumerate(host.material_slots) if slot.material
               and slot.material.get("source_surface_material") == SLOT_SOURCE
               and slot.material.get("r17_alumni_approach_washed_stone")]
    if len(matches) != 1:
        raise ValueError("The signed, 371-only object material slot was not found")
    index = matches[0]
    attribute = host.data.attributes.get("source_surface_code")
    if attribute is None or attribute.domain != "FACE":
        raise ValueError("The native 371 terrain needs its saved face classification")
    codes = {attribute.data[poly.index].value for poly in host.data.polygons if poly.material_index == index}
    if codes != {CODE}:
        raise ValueError(f"This material slot is shared by other site codes: {codes}")
    return index, host.material_slots[index]


def grass(host):
    choices = [slot.material for slot in host.material_slots if slot.material is not None
               and slot.material.name.startswith("R17 · 校园土草过渡") and "背景地表" in slot.material.name]
    if len(choices) != 1:
        raise ValueError("The neighbouring soil and grass shader is missing")
    chosen = choices[0]
    output = next(n for n in chosen.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    socket = audit.source(output.inputs["Surface"])
    if socket is None or socket.node.type != "GROUP" or "土、腐叶与草底" not in socket.node.node_tree.name:
        raise ValueError("The neighbouring grass and soil graph has changed")
    return socket


def transition(material, grass_source):
    current = material.copy()
    current.name = "371 同舟轩 · 既有草土、原引道与树脚"
    graph = current.node_tree
    nodes, links = graph.nodes, graph.links
    old_mask, terminal = audit.socket_data(current)
    if old_mask is None or terminal is None or terminal.node.type != "MIX_SHADER":
        raise ValueError("Failed to locate the saved route-only mix")
    old_mix = terminal.node
    if audit.source(old_mix.inputs[0]) != old_mask.outputs["Result"]:
        raise ValueError("The active route no longer uses the saved mask")
    inherited = nodes.new("ShaderNodeGroup")
    inherited.node_tree = grass_source.node.node_tree
    inherited.label = "本瓦片现用的草土、阴湿与腐叶"
    inherited.name = "R171_371_LIVE_GRASS"
    inherited.location = (-470., 165.)
    for a, b in zip(grass_source.node.inputs, inherited.inputs, strict=True):
        if a.is_linked:
            raise ValueError("The shared soil needs externally linked group inputs")
        if hasattr(a, "default_value"):
            b.default_value = audit.value(a)
    links.new(inherited.outputs[grass_source.name], old_mix.inputs[1])

    geo = nodes.new("ShaderNodeNewGeometry")
    geo.location = (-1120., -370.)
    flat = nodes.new("ShaderNodeVectorMath")
    flat.operation = "MULTIPLY"
    flat.inputs[1].default_value = (1., 1., 0.)
    flat.location = (-955., -370.)
    links.new(geo.outputs["Position"], flat.inputs[0])
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (*ROOT, 0.)
    distance.label = "保留原树轴 · R17_CHM_24460"
    distance.location = (-785., -370.)
    links.new(flat.outputs["Vector"], distance.inputs[0])
    exposed = nodes.new("ShaderNodeMapRange")
    exposed.name = "R171_371_ROOT_NOTCH"
    exposed.label = "通向草地的低根颈"
    exposed.interpolation_type = "SMOOTHSTEP"
    exposed.clamp = True
    exposed.inputs["From Min"].default_value, exposed.inputs["From Max"].default_value = NOTCH
    exposed.location = (-610., -368.)
    links.new(distance.outputs["Value"], exposed.inputs["Value"])
    retained = nodes.new("ShaderNodeMath")
    retained.name = "R171_371_STONE_EFFECTIVE"
    retained.label = "原引道遮罩与根边共同控制"
    retained.operation = "MULTIPLY"
    retained.location = (-246., -110.)
    links.new(old_mask.outputs["Result"], retained.inputs[0])
    links.new(exposed.outputs["Result"], retained.inputs[1])
    links.new(retained.outputs[0], old_mix.inputs[0])
    current[TAG] = REV
    current[ORIGINAL] = material
    current["r171_approved_root_id"] = ROOT_ID
    current["r171_native_surface_code"] = CODE
    return current


def controls():
    extent = (END[0] - START[0], END[1] - START[1])
    length = hypot(*extent)
    axis = tuple(x / length for x in extent)
    for row in audit.data_load(audit.OBS)["root_checks"]:
        yield row["id"], row["root_xyz"], 0.
    for i in range(31):
        s = .38 + (length - .76) * i / 30
        pt = tuple(START[j] + axis[j] * s for j in range(2))
        yield "original_pavement_centre", pt, 1.


def review(scene):
    try:
        host = host_in(scene)
        index, slot = candidate(host)
        material = slot.material
        if material.get(TAG) != REV or material.get(ORIGINAL) is None:
            return {"passed": False, "error": "The original 371 material is still assigned"}
        graph = material.node_tree
        original_mask, final = audit.socket_data(material)
        stone = graph.nodes.get("R171_371_STONE_EFFECTIVE")
        soil = graph.nodes.get("R171_371_LIVE_GRASS")
        if original_mask is None or final is None or soil is None or stone is None:
            return {"passed": False, "error": "The west approach graph is disconnected"}
        grass_ok = audit.source(final.node.inputs[1]).node == soil and soil.node_tree == grass(host).node.node_tree
        stone_ok = audit.source(final.node.inputs[0]).node == stone and audit.source(stone.inputs[0]).node == original_mask
        checks, defects = [], []
        for label, coordinates, expected in controls():
            xy = coordinates[:2]
            hit = audit.ray(host, *xy)
            if hit is None:
                defects.append((label, xy, "missing ground"))
                continue
            z, polygon, normal = hit
            active = host.material_slots[host.data.polygons[polygon].material_index].material
            mask, _ = audit.socket_data(active)
            effect = stone.outputs[0] if active == material else mask.outputs["Result"]
            factor = audit.formula(effect, Vector((*xy, z)))
            dz = 0. if len(coordinates) == 2 else coordinates[2] - z
            checks.append({"id": label, "xy": xy, "waterwashed_stone": factor, "support_error_m": dz})
            if abs(factor - expected) > .012 or abs(dz) > .027:
                defects.append((label, xy, factor, dz))
        return {"passed": bool(grass_ok and stone_ok and not defects), "revision": REV,
                "code": CODE, "material_slot": index, "native_soil_input": soil.node_tree.name,
                "original_paving_mask_active": bool(stone_ok), "root_neck_radius_range_m": NOTCH,
                "minimum_local_paving_width_m": .825 + (.7356 - NOTCH[1]), "controls": checks, "exceptions": defects,
                "geometry_sha256": stamp(host)}
    except (ValueError, AttributeError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    try:
        terrain = host_in(scene)
        _, slot = candidate(terrain)
        if slot.material.get(TAG) == REV:
            return {"rebound": 0, **review(scene)}
        original = slot.material
        geom = stamp(terrain)
        staged = transition(original, grass(terrain))
        slot.link = "OBJECT"
        slot.material = staged
        outcome = review(scene)
        if not outcome["passed"] or geom != stamp(terrain):
            slot.material = original
            return {"rebound": 0, **outcome, "passed": False}
        return {"rebound": 1, **outcome}
    except (ValueError, AttributeError) as error:
        return {"passed": False, "rebound": 0, "error": str(error)}


def rollback(scene):
    terrain = host_in(scene)
    _, slot = candidate(terrain)
    if slot.material.get(TAG) != REV:
        return {"passed": True, "rebound": 0}
    historical = slot.material.get(ORIGINAL)
    if historical is None:
        return {"passed": False, "error": "The saved historical material is missing"}
    slot.material = historical
    return {"passed": True, "rebound": 1}
