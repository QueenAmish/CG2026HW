"""Pack directional rainfall and dampness fields from existing XYZ features."""
from collections import Counter
from dataclasses import dataclass
from hashlib import blake2b, sha256
import json
from math import ceil, cos, radians, sin
from pathlib import Path
import re

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from fabric_rules import PARAMETERS

HERE = Path(__file__).resolve().parent
SIDES = ("east", "west", "north", "south")
AXIS = ((0, 1, 1), (0, -1, 1), (1, 1, 0), (1, -1, 0))
PADDING = 4
OUTLETS = re.compile(r"sill|sunhood|window[-/._ ]ledge|gutter|drain|drip|downpipe|downspout|condenser")
LEDGES = re.compile(r"eave|coping|rain[-/._ ]portico|rain[-/._ ]canopy|entry[-/._ ]canopy|lintel|压顶|散水")
SIDE_TOKEN = re.compile(r"(?:^|[./_-])(?P<side>east|west|north|south|e|w|n|s)(?:[./_-]|$)")


@dataclass
class Atlas:
    image: bpy.types.Image
    origin: tuple
    theta: float
    extent: tuple
    row_height: int
    summary: dict


def values(collection, key, count, dtype):
    array = np.empty(count * len(collection), dtype=dtype)
    collection.foreach_get(key, array)
    return array


def read_environment():
    return json.loads((HERE / "周边遮阴与地面.json").read_text(encoding="utf-8"))


def _world_positions(mesh, matrix):
    vertices = values(mesh.vertices, "co", 3, "f").reshape(-1, 3)
    return vertices @ np.asarray(matrix.to_3x3()).T + np.asarray(matrix.translation)


def _world_normals(mesh, matrix):
    normals = values(mesh.polygons, "normal", 3, "f").reshape(-1, 3)
    normal_matrix = np.asarray(matrix.to_3x3().inverted_safe()).T
    normals = normals @ normal_matrix.T
    return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1.0e-9)


def _walls(records):
    vertices = []
    faces = []
    offset = 0
    for r in records:
        structural = {"wall", "arcade", "column", "foundation", "portal", "canopy", "trim", "brick_relief", "plinth", "stone_post"}
        is_gate_stone = r.part == "GATE" and r.cid.endswith(("/lintel", "/brackets", "/foot-scroll", "/carved"))
        if r.where not in {"outside", "court"} or not (r.role in structural or is_gate_stone):
            continue
        o = r.object
        me = o.data
        if not me.polygons or r.span[2] < .12 or r.cid.startswith(("interior.", "guardian.")):
            continue
        n = _world_normals(me, o.matrix_world)
        area = values(me.polygons, "area", 1, "f")
        selected = np.where((abs(n[:, 2]) < .63) & (area >= .008))[0]
        if len(selected) == 0:
            continue
        ws = _world_positions(me, o.matrix_world)
        vertices.extend(ws.tolist())
        faces.extend(tuple(v+offset for v in me.polygons[int(i)].vertices) for i in selected)
        offset += len(ws)
    if not faces:
        return None
    return BVHTree.FromPolygons(vertices, faces)


def _source_type(r):
    if r.where == "inside" or r.role in {"stair", "sign", "lettering"}:
        return None
    m = OUTLETS.search(r.cid)
    if m:
        token = m.group()
        if "condenser" in token:
            return "condensate"
        if token in {"drain", "gutter", "downpipe", "downspout"}:
            return "drain"
        return "sill"
    if LEDGES.search(r.cid) or r.role in {"eave", "chimney_cap"}:
        return "ledge"
    if r.role == "window" and any(
        m is not None and ("sill" in m.name.lower() or "stone" in m.name.lower() or m.get("r16_finish_key") in {"step", "stone_light"})
        for m in r.original
    ):
        return "sill"
    if r.role == "trim" and "elevational-trim" in r.cid:
        return "sill"
    if r.part == "GATE" and re.search(r"/(?:beam|finial|gable|coping|top|head|cap)[^/]*$", r.cid):
        return "ledge"
    return None


def _from_world(v, origin, cosine, sine):
    xy = v[..., :2] - origin[:2]
    return np.stack((cosine*xy[..., 0] + sine*xy[..., 1], -sine*xy[..., 0] + cosine*xy[..., 1], v[..., 2] - origin[2]), axis=-1)


def _to_world(v, origin, cosine, sine):
    return Vector((cosine*v[0]-sine*v[1]+origin[0], sine*v[0]+cosine*v[1]+origin[1], v[2]+origin[2]))


def _direction(cid, spread, centre, footprint_centre):
    if "珠江一面" in cid:
        return 2
    if "校内一面" in cid:
        return 3
    match = SIDE_TOKEN.search(cid)
    dominant_axis = int(spread[1] < spread[0])
    if match:
        name = match["side"]
        side = next(i for i, n in enumerate(SIDES) if n.startswith(name))
        if AXIS[side][0] == dominant_axis or max(spread[:2]) < .55:
            return side
    side_axis, u = (0, 1) if dominant_axis == 0 else (1, 0)
    return 2*side_axis + int(centre[side_axis] < footprint_centre[side_axis])


def _rectangles(r, local, kind):
    lo, hi = local.min(0), local.max(0)
    spread = hi - lo
    if kind in {"drain", "condensate"} and (max(spread[:2]) < 2.8 or (min(spread[:2]) < .22 and spread[2] > 2.)):
        yield (lo, hi, lo[2] + (.06 if kind == "condensate" else .0))
        return
    me = r.object.data
    area_min = .018 if kind != "ledge" else .04
    areas = values(me.polygons, "area", 1, "f")
    norm = _world_normals(me, r.object.matrix_world)
    indices = np.where((norm[:, 2] > .80) & (areas >= area_min))[0]
    if r.role == "window" and kind == "sill":
        mat_index = values(me.polygons, "material_index", 1, "i")
        slots = {i for i, m in enumerate(r.original) if m and any(
            des in m.name.lower() for des in ("stone", "sill", "石", "brick")
        )}
        if slots:
            indices = indices[np.isin(mat_index[indices], list(slots))]
    for i in indices:
        xyz = local[np.asarray(me.polygons[int(i)].vertices, dtype=int)]
        a, b = xyz.min(0), xyz.max(0)
        sizes = np.sort((b-a)[:2])
        if kind == "sill" and not (.035 <= sizes[0] <= 1.15 and .25 <= sizes[1] <= 14 and sizes[1] > sizes[0]*1.7):
            continue
        if kind == "ledge" and not (.025 <= sizes[0] <= 5 and sizes[1] > .30):
            continue
        yield (a, b, float(xyz[:, 2].mean()) - (.065 if kind == "sill" else .11))


def _features(records, origin, angle, footprint_centre):
    shell = _walls(records)
    if shell is None:
        return [], {}, {}
    cosine, sine = cos(angle), sin(angle)
    sources = []
    attempted = Counter()
    linked = Counter()
    existing = set()
    for r in records:
        kind = _source_type(r)
        if not kind:
            continue
        local = _from_world(_world_positions(r.object.data, r.object.matrix_world), origin, cosine, sine)
        if len(local) == 0:
            continue
        for lo, hi, z in _rectangles(r, local, kind):
            centre = (lo+hi)*.5
            side = _direction(r.cid, hi-lo, centre, footprint_centre)
            d, sign, u = AXIS[side]
            run_width = float(hi[u]-lo[u])
            if kind == "sill":
                loops = [min(.18, run_width*.17), max(.04, run_width-min(.18, run_width*.17))]
            elif kind in {"drain", "condensate"}:
                loops = [run_width*.5]
            else:
                loops = [run_width*.18, run_width*.72]
                if run_width > 12:
                    loops = [f*run_width for f in (.12, .28, .48, .73, .88)]
            for station in loops:
                pos = centre.copy()
                pos[u] = lo[u]+station
                pos[d] = (hi if sign == 1 else lo)[d]
                pos[2] = z-.07
                flag = (side, round(float(pos[u])*6), round(float(pos[d])*5), round(float(z)*6), kind)
                if flag in existing:
                    continue
                existing.add(flag)
                attempted[kind] += 1
                start = pos.copy()
                start[d] += sign*.2
                end = pos.copy()
                end[d] -= sign
                from_ = _to_world(start, origin, cosine, sine)
                to_ = _to_world(end, origin, cosine, sine)
                direction = (to_-from_).normalized()
                hit, n, _, dist = shell.ray_cast(from_, direction, 1.9 if kind == "ledge" else 1.22)
                if hit is None or n.dot(-direction) < .22 or dist < .03:
                    continue
                projected = _from_world(np.asarray(hit), origin, cosine, sine)
                linked[kind] += 1
                sources.append((str(r.object.get("component_id", r.object.name)), kind, side,
                                float(pos[u]), float(z), float(projected[d])))
    return sources, dict(attempted), dict(linked)


def _unit_seed(value):
    digest = blake2b(value.encode(), digest_size=4).digest()
    return int.from_bytes(digest, "little") / (2**32-1)


def _bleeds(pixels, sources, profile, extent, width, height):
    step_z = extent[4] / height
    origin_z = extent[5]
    for cid, kind, side, u, z, depth in sources:
        d, _, along = AXIS[side]
        umin, span_u = extent[2*along:2*along+2]
        dmin, span_d = extent[2*d:2*d+2]
        cell = span_u / width
        noise = _unit_seed(f"{cid}:{side}:{u:.3f}")
        base_length, base_width, amplitude = {
            "sill": (.65, .072, .72), "ledge": (.74, .088, .56),
            "drain": (1.16, .105, .83), "condensate": (.48, .075, .53),
        }[kind]
        if cid == "east-rain-portico":
            base_length *= 1.4
            amplitude *= 1.25
        length = base_length*(.55+.94*noise) * (.68+.43*profile["rain"])
        breadth = max(cell*.71, base_width*(.68+.77*(1-noise)))
        low_u = max(0, int((u-4.0*breadth-umin)/cell))
        high_u = min(width, 1+int((u+4.0*breadth-umin)/cell))
        low_z = max(0, int((z-2.5*length-origin_z)/step_z))
        high_z = min(height, 1+int((z-origin_z+.045)/step_z))
        if low_u >= high_u or low_z >= high_z:
            continue
        x = umin + (np.arange(low_u, high_u)+.5)*cell - u
        down = z - origin_z - (np.arange(low_z, high_z)+.5)*step_z
        drift = (noise-.49)*down*.055 + .012*np.sin(down*10+u*.31)
        width_factor = breadth*(1.0+np.maximum(0., down)*.34)
        spread = np.exp(-.5*((x[None, :]-drift[:, None])/width_factor[:, None])**2)
        fade = np.exp(-np.maximum(0., down)*2.25/length) * np.clip((down+.045)/.095, 0, 1)
        stain = spread * fade[:, None] * amplitude
        offset = side*(height+2*PADDING)+PADDING
        patch = pixels[offset+low_z:offset+high_z, low_u:high_u, :]
        stronger = stain > patch[:, :, 0]
        patch[:, :, 0] = np.maximum(patch[:, :, 0], stain)
        patch[:, :, 2][stronger] = np.clip((depth-dmin)/span_d, 0.001, .999)


def _ground_feet(pixels, environment, profile, extent, width, height, origin_z):
    z = extent[5] + (np.arange(height)+.5)*extent[4]/height + origin_z
    by_side = environment.get("sides", {})
    for direction, side in enumerate(SIDES):
        _, _, along = AXIS[direction]
        u = extent[2*along] + (np.arange(width)+.5)*extent[2*along+1]/width
        samples = np.array(by_side.get(side, ()), dtype=float)
        if not samples.size:
            continue
        sample_u, grade, shade = samples.T
        ground = np.interp(u, sample_u, grade)
        shadow = np.interp(u, sample_u, shade)
        above = z[:, None]-ground[None, :]
        dry_rate = .24 + .38*shadow + .24*profile["damp"]
        fine = np.clip((above + .12)/.12, 0, 1)
        damping = np.exp(-np.maximum(above, 0)*2.45/dry_rate[None, :]) * fine
        aspect = (.82, 1.0, 1.09, .75)[direction]
        weighted = damping*(.27+.73*shadow)*aspect
        lo = direction*(height+2*PADDING)+PADDING
        pixels[lo:lo+height, :, 1] = np.clip(weighted, 0, 1)


def make_atlas(part, records, environment):
    p = PARAMETERS[part]
    stored = environment.get(part, {})
    focus = np.array(stored.get("origin", tuple(np.mean([r.bounds.mean(0) for r in records], axis=0))))
    focus[2] = p["foot_reference_z_m"]
    angle = radians(p["axis_deg"])
    cosine, sine = cos(angle), sin(angle)
    outer = [r for r in records if r.where != "inside" and r.role not in {"floor", "site", "site_path"}]
    ext = np.array([a for r in outer or records for a in r.bounds])
    local = _from_world(ext, focus, cosine, sine)
    lo, hi = local.min(0) - (1.2, 1.2, .4), local.max(0) + (1.2, 1.2, .4)
    span = hi-lo
    extent = (float(lo[0]), float(span[0]), float(lo[1]), float(span[1]), float(span[2]), float(lo[2]))
    width = min(920, max(205, ceil(max(span[:2])/.060)))
    height = min(522, max(120, ceil(span[2]/.065)))
    pixels = np.zeros(((PADDING*2+height)*4, width, 4), dtype="f")
    pixels[:, :, 3] = 1.
    sources, attempted, linked = _features(records, focus, angle, np.zeros(2))
    _bleeds(pixels, sources, p, extent, width, height)
    _ground_feet(pixels, stored, p, extent, width, height, focus[2])
    pixels[:, :, 2] *= pixels[:, :, 0]
    for i in range(4):
        lo = i*(height+2*PADDING)
        pixels[lo:lo+PADDING] = pixels[lo+PADDING]
        pixels[lo+PADDING+height:lo+height+2*PADDING] = pixels[lo+PADDING+height-1]
    image = bpy.data.images.new(f"R16.2 {part} · 实际檐口和窗台 / 墙脚", width=width, height=pixels.shape[0], alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    priority = {"east-rain-portico": 0, "drain": 1, "condensate": 2, "ledge": 3, "sill": 4}
    examples = sorted(sources, key=lambda row: (priority.get(row[0], priority[row[1]]), row[0]))[:18]
    summary = {
        "component_candidates": attempted,
        "matched_wall_projections": linked,
        "matched_examples": [{"component_id": cid, "kind": kind, "side": SIDES[side],
                              "u_m": round(u, 3), "z_m": round(z+focus[2], 3), "depth_m": round(depth, 3)}
                             for cid, kind, side, u, z, depth in examples],
        "distinct_source_components": len({cid for cid, *_ in sources}),
        "scale_m_per_texel": [round(span[0]/width, 4), round(span[1]/width, 4), round(span[2]/height, 4)],
        "atlas_size": [width, int(pixels.shape[0])],
        "packed_sha256": sha256(image.packed_file.data).hexdigest(),
        "runoff_peak": round(float(pixels[:, :, 0].max()), 4),
        "base_damp_peak": round(float(pixels[:, :, 1].max()), 4),
        "ground_side_samples": {side: len(data) for side, data in stored.get("sides", {}).items()},
    }
    image["r162_fabric_part"] = part
    image["r162_fabric_projection"] = json.dumps(summary, ensure_ascii=False)
    return Atlas(image, tuple(focus), angle, extent, height, summary)
