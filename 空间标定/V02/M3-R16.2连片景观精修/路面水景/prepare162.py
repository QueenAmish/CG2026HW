"""Build the registered, packable surface controls from the saved R16.1 inventory.

Run with desktop Python and NumPy/SciPy. Blender itself only reads the PNGs
and the JSON receipt.
"""

from hashlib import file_digest
from pathlib import Path
import json
import struct
import zlib

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree


ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent / "工作"
V02 = ROOT.parent.parent
OUTPUT = ROOT / "参数"
BASE_HASH = "4419c40c2df93408218d68a4ac0f6535a46a595bc8b27342f6d7983e532c9006"
LAKES = {
    "north": ("R15/CONTEXT/NORTH-LAKE", 2.5348899364, .115, 5.0),
    "song": ("R10/LAKE/VOLUME", 8.6383199692, .098, 5.0),
    "chao": ("R16/FOUNTAIN/WATER", 13.8335199356, .043, 3.1),
    "pearl": ("R15/CITY/GROUND/pearl_water", 1.2799999714, .245, 5.0),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write_png(path, rgba):
    """Write unprofiled linear fields. Register pixel centres in V01 metres."""
    height, width, channels = rgba.shape
    assert channels == 4 and rgba.dtype == np.uint8

    def chunk(name, payload):
        return (
            struct.pack(">I", len(payload)) + name + payload
            + struct.pack(">I", zlib.crc32(name + payload))
        )

    # PNG starts at the north end. Blender samples from the bottom-left.
    rows = b"".join(b"\0" + row.tobytes() for row in rgba[::-1])
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, level=6))
        + chunk(b"IEND", b"")
    )


def grid(bounds, pitch):
    bounds = np.asarray(bounds, dtype=float)
    sizes = np.ceil((bounds[2:] - bounds[:2]) / pitch).astype(int)
    step = (bounds[2:] - bounds[:2]) / sizes
    axes = [bounds[i] + (np.arange(sizes[i]) + .5) * step[i] for i in (0, 1)]
    x, y = np.meshgrid(*axes)
    return np.column_stack((x.ravel(), y.ravel())), x.shape


def publish(name, bounds, values, shape):
    image = np.rint(np.clip(np.column_stack(values), 0, 1) * 255).astype(np.uint8)
    path = OUTPUT / (name + ".png")
    write_png(path, image.reshape(*shape, 4))
    return {
        "file": path.name,
        "bounds_m": [float(v) for v in bounds],
        "pixels_xy": list(shape[::-1]),
        "sha256": sha(path),
    }


def outline(triangles):
    flat = triangles[:, :, :2].reshape(-1, 2)
    xy, indices = np.unique(flat, axis=0, return_inverse=True)
    faces = indices.reshape(-1, 3)
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [0, 2]]))
    edges, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    border = edges[counts == 1]
    if (counts > 2).any() or len(border) == 0:
        raise ValueError("Water sheet no longer has the expected outer edge.")
    neighbours = {}
    for a, b in border:
        neighbours.setdefault(int(a), []).append(int(b))
        neighbours.setdefault(int(b), []).append(int(a))
    if any(len(v) != 2 for v in neighbours.values()):
        raise ValueError("Water perimeter contains a discontinuity.")
    first, previous, current = min(neighbours), None, min(neighbours)
    order = []
    while not order or current != first:
        order.append(current)
        links = neighbours[current]
        previous, current = current, next(n for n in links if n != previous)
    if len(order) != len(border):
        raise ValueError("Water sheet has more than one connected perimeter.")
    ring = xy[order].astype(float)
    after = np.roll(ring, -1, axis=0)
    area_twice = np.sum(ring[:, 0] * after[:, 1] - ring[:, 1] * after[:, 0])
    return ring if area_twice > 0 else ring[::-1]


def sample_segments(a, b, pitch):
    def t(size):
        return np.linspace(0, 1, max(2, int(np.ceil(size / pitch)) + 1))

    center = []
    tangents = []
    for v0, v1 in zip(a, b):
        delta = v1 - v0
        size = np.linalg.norm(delta)
        if size < .0001:
            continue
        offsets = t(size)
        center.extend(v0 + offsets[:, None] * delta)
        tangents.extend([delta / size] * len(offsets))
    return np.asarray(center), np.asarray(tangents)


def prepare_water(data, owners):
    result = {}
    for name, (owner, z, pitch, reach) in LAKES.items():
        faces = data[owners[owner]["token"]]
        ring = outline(faces)
        bounds = np.r_[ring.min(0) - .30, ring.max(0) + .30]
        a = ring
        b = np.roll(ring, -1, axis=0)
        keep = np.ones(len(a), dtype=bool)
        if name == "pearl":
            a0 = (.5 * (a + b))
            # The saved west/east/north clip edges are open river, outside
            # the shoreline response. The southern border is the mapped quay.
            keep = (
                (a0[:, 0] > bounds[0] + .32)
                & (a0[:, 0] < bounds[2] - .32)
                & (a0[:, 1] < bounds[3] - 1.0)
                & (np.minimum(a[:, 1], b[:, 1]) > bounds[1] - .01)
            )
        wall, orientation = sample_segments(a[keep], b[keep], pitch / 3)
        points, shape = grid(bounds, pitch)
        distance, nearest = cKDTree(wall).query(points, workers=3)
        wind = np.array((.68, .733))
        facing = np.abs(orientation[nearest, 0] * wind[1] - orientation[nearest, 1] * wind[0])
        result[name] = publish(
            "岸线_" + name,
            bounds,
            (distance / reach, facing, np.zeros(len(points)), np.ones(len(points))),
            shape,
        )
        result[name].update(
            owner=owner,
            water_z_m=z,
            shoreline_limit_m=reach,
            border_vertex_count=len(ring),
            sampled_bank_segments=int(keep.sum()),
            ring_xy_m=ring.tolist() if name in ("chao", "pearl") else None,
            channels={"R": "shore distance divided by recorded limit", "G": "shore normal exposure"},
        )
    return result


def routes(data, names):
    return [np.asarray(data[k], dtype=float) for k in names if k in data]


def along_route(points, distance):
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    segment = int(np.clip(np.searchsorted(arc, distance) - 1, 0, len(points) - 2))
    vector = points[segment + 1] - points[segment]
    length = np.linalg.norm(vector)
    return points[segment] + ((distance - arc[segment]) / length) * vector, vector / length


def route_field(points, paths):
    lines = [
        sample_segments(line[:-1], line[1:], .13)
        for line in paths
    ]
    axes = np.concatenate([xy for xy, _ in lines])
    tangents = np.concatenate([orientations for _, orientations in lines])
    distance, idx = cKDTree(axes).query(points, workers=3)
    delta = points - axes[idx]
    tangent = tangents[idx]
    lateral = delta[:, 0] * tangent[:, 1] - delta[:, 1] * tangent[:, 0]
    lateral = np.where(distance > np.abs(lateral) + .22, np.sign(lateral + .0001) * distance, lateral)
    return distance, lateral


def patch_field(points, patches, shape):
    infill = np.zeros(len(points))
    seal = np.zeros(len(points))
    for xy, tangent, length, width, tone in patches:
        d = points - xy
        along = d @ tangent
        across = d[:, 0] * tangent[1] - d[:, 1] * tangent[0]
        # Saw-cut patches are broadly square, with slightly broken cold edges.
        u = np.abs(along + .038 * np.sin(across * 21.1)) - length * .5 + .090
        v = np.abs(across + .025 * np.sin(along * 16.8)) - width * .5 + .090
        outside = np.hypot(np.maximum(u, 0), np.maximum(v, 0))
        signed = outside + np.minimum(np.maximum(u, v), 0) - .090
        infill = np.maximum(infill, tone * np.clip(.5 - signed * 12, 0, 1))
        seal = np.maximum(seal, tone * np.exp(-((signed + .014) / .035) ** 2))
    return (gaussian_filter(x.reshape(shape), sigma=.36).ravel() for x in (infill, seal))


def prepare_roads(campus, city):
    main = []
    for ids in ((509576236, 291549767, 291549768), (443805251, 440447744, 440439559)):
        p = np.unique(np.concatenate(routes(city, ids)), axis=0)
        main.append(p[np.argsort(p[:, 0])])
    city_turns = routes(city, (292244578, 292244579, 292244584, 292244585, 292244586))
    city_walk = np.array([[-68, 731], [-24, 745.5], [7.5, 770], [145, 737.0], [196, 734.8], [323, 736], [412, 736.5]])
    slow = np.unique(np.concatenate(routes(city, (699236923, 699236924, 699236925))), axis=0)
    campus_motor = routes(campus, ("way/301016543",))
    campus_foot = routes(campus, ("way/300917758", "way/1554389150", "way/300949482"))
    gym = [
        np.array([[371.1, 404.0], [369.1, 440.5], [370.4, 453.1], [372.1, 501.0]]),
        np.array([[476.5, 397.0], [478.2, 410.0], [482.6, 456.0], [485.3, 491.0]]),
        np.array([[347.9, 455.0], [354.8, 453.6], [366.8, 452.7]]),
    ]
    song_foot = routes(campus, ("way/301016548",)) + [
        np.array([[307.5, 330.0], [310.0, 343.7], [302.8, 354.4], [298.3, 373.5], [292.0, 389.5]]),
        np.array([[368.1, 377.0], [398.0, 381.4], [431.0, 380.9], [472.5, 390.7]]),
    ]
    ln_foot = campus_foot + [
        np.array([[52.0, 426.0], [64.0, 423.9], [86.5, 419.1], [100.0, 416.3], [107.5, 414.8]]),
        np.array([[88.5, 368.3], [95.0, 366.9], [106.0, 364.7]]),
        np.array([[100.9, 463.7], [109.8, 461.7], [116.0, 460.2]]),
    ]
    cases = {
        "city_motor": ((-70, 630, 414, 767), .19, main + city_turns, city_turns, (0.94, 2.45), 3.35,
                       [(main[0], 55, 1.2, 5.7, .76, .55), (main[1], 154, -1.48, 3.9, 1.1, .59),
                        (main[0], 251, -2.67, 6.5, .62, .40), (main[1], 328, 2.61, 3.1, .63, .55),
                        (main[0], 415, 1.83, 2.4, .79, .61)]),
        "city_walk": ((-70, 626, 414, 770), .23, [city_walk, slow[np.argsort(slow[:, 0])]], [], (.35,), 2.1, []),
        "campus_motor": ((168, 507, 498, 648), .185, campus_motor, [], (.64, 1.93), 2.40,
                         [(campus_motor[0][::-1], 32, -1.36, 2.1, .63, .5),
                          (campus_motor[0][::-1], 94, 1.21, 3.6, .85, .42),
                          (campus_motor[0][::-1], 145, -1.33, 1.78, .62, .54)]),
        "campus_walk": ((74, 480, 227, 733), .20, campus_foot, [], (.31,), 1.8, []),
        "song_motor": ((160, 270, 493, 509), .205, gym, [], (.64, 1.98), 2.9,
                       [(gym[0], 35, 1.1, 1.9, .75, .37), (gym[1], 38, 1.92, 1.4, .53, .45)]),
        "song_walk": ((160, 270, 495, 505), .23, song_foot, [], (.28,), 1.6, []),
        "lingnan": ((-44, 315, 162, 520), .20, ln_foot, [], (.27,), 1.75, []),
    }
    result = {}
    for name, (bounds, pitch, paths, spurs, wheels, edge, repairs) in cases.items():
        points, shape = grid(bounds, pitch)
        distance, lateral = route_field(points, paths)
        wear = np.maximum.reduce([np.exp(-((np.abs(lateral) - w) / .29) ** 2) for w in wheels])
        if name.endswith("walk") or name == "lingnan":
            wear = np.exp(-(distance / 1.10) ** 2)
        if spurs:
            d, spur_lateral = route_field(points, spurs)
            wear = np.where(d < distance, np.exp(-((np.abs(spur_lateral) - .75) / .32) ** 2) * .65, wear)
        verge = np.exp(-((distance - edge) / .55) ** 2)
        patches = []
        for line, station, side, length, width, tone in repairs:
            xy, heading = along_route(line, station)
            xy += side * np.array((heading[1], -heading[0]))
            patches.append((xy, heading, length, width, tone))
        fill, lip = patch_field(points, patches, shape)
        row = publish("路道_" + name, bounds, (wear, verge, fill, lip), shape)
        row["inferred_repairs"] = [
            {"xy_m": xy.tolist(), "heading_xy": direction.tolist(), "length_m": length, "width_m": width, "tone_factor": tone}
            for xy, direction, length, width, tone in patches
        ]
        row["channels"] = {"R": "path use", "G": "near-edge exposure", "B": "repair", "A": "sealed repair perimeter"}
        result[name] = row
    return result


def main():
    OUTPUT.mkdir(exist_ok=True, parents=True)
    inventory = WORK / "地表索引.json"
    mesh_file = WORK / "场地.npz"
    campus_file = V02 / "M3-核心区步行接合R09" / "冻结空间索引.json"
    city_file = V02 / "M3-园北路北门滨江衔接R15" / "市政道路" / "市政分层道路.geojson"
    owners = {r["key"]: r for r in read(inventory)}
    campus = {
        r["osm_id"]: r["geometry_local"]["coordinates"]
        for r in read(campus_file)["roads"]
        if r["geometry_local"]["type"] == "LineString"
    }
    city = {
        r["properties"]["osm_id"]: r["geometry"]["coordinates"]
        for r in read(city_file)["features"]
        if r["geometry"]["type"] == "LineString"
    }
    receipt = {
        "baseline_sha256": BASE_HASH,
        "input_sha256": {p.name: sha(p) for p in (inventory, mesh_file, campus_file, city_file)},
        "units": "EPSG:32649 V01 local metres, EGM2008 project display",
        "controls": prepare_roads(campus, city),
    }
    with np.load(mesh_file) as data:
        receipt["water"] = prepare_water(data, owners)
    (OUTPUT / "铺面水岸控制.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print("Registered controls:", len(receipt["controls"]), len(receipt["water"]), flush=True)


if __name__ == "__main__":
    main()
