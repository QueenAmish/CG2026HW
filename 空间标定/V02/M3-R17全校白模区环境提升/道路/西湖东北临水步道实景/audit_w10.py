"""Resolve the foreground of the signed W10 frame to actual shore and terrain triangles."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
FIELD = STAGE / "工作/精修/分栋查地/下沉梯回读"
SHOT = STAGE / "实景精修/检查图/场景实景复核/W10_日间复核.json"
SOURCE = "df346c903e913a778dd8f3d05d8f4e6a5c7843766e941e40869f94fe580e288d"
RECEIVER = "CAMPUS/TERRAIN/-2/-2/0"
ROI = (-487.0, -376.2, -455.1, -335.8)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def covers(low, high, limit):
    return (low[..., 0] <= limit[2]) & (high[..., 0] >= limit[0]) & (low[..., 1] <= limit[3]) & (high[..., 1] >= limit[1])


def read_tile(index, key=RECEIVER):
    record = next(r for r in index["objects"] if r["key"] == key)
    path = FIELD / (record["file"] + ".npz")
    with np.load(path) as blob:
        data = {k: blob[k] for k in blob.files}
    return data, record, path


def read_inputs():
    index = read(FIELD / "场地索引.json")
    if index["parent"] != SOURCE or read(SHOT)["whole_source"] != SOURCE:
        raise ValueError("The local public arrays do not match the signed W10 image")
    packed = []
    for row in index["objects"]:
        if not covers(np.asarray(row["minimum"]), np.asarray(row["maximum"]), ROI):
            continue
        data, _, path = read_tile(index, row["key"])
        tri = data["tri"]
        keep = covers(tri.min(1), tri.max(1), ROI)
        if keep.any():
            packed.append((data["tri"][keep].astype(float), row["key"], data["face"][keep], data["mat"][keep], data["code"][keep], row["slots"], path))
    return packed


class Raycast:
    def __init__(self, blocks):
        t = np.concatenate([item[0] for item in blocks])
        self.a = t[:, 0]
        self.u = t[:, 1] - self.a
        self.v = t[:, 2] - self.a
        self.bearing = np.cross(self.u, self.v)
        self.identity = np.asarray([block[1] for block in blocks for _ in block[0]])
        self.faces = np.concatenate([block[2] for block in blocks])
        self.material = np.asarray([label for item in blocks for label in (item[5][i] for i in item[3])])
        self.code = np.concatenate([block[4] for block in blocks])

    def first(self, position, direction):
        turn = np.cross(direction, self.v)
        denominator = np.sum(self.u * turn, axis=1)
        supported = np.flatnonzero(abs(denominator) > 1.e-9)
        if not len(supported):
            return None
        uu, vv = self.u[supported], self.v[supported]
        local = position - self.a[supported]
        d0 = denominator[supported]
        follow = np.cross(local, uu)
        a = np.sum(local * turn[supported], axis=1) / d0
        b = follow @ direction / d0
        t = np.sum(vv * follow, axis=1) / d0
        available = np.flatnonzero((a >= -.00002) & (b >= -.00002) & (a + b <= 1.00002) & (t > .002) & (t < 85.))
        if not len(available):
            return None
        pick = available[t[available].argmin()]
        face = supported[pick]
        n = self.bearing[face] / np.linalg.norm(self.bearing[face])
        diff = position + direction * t[pick]
        return {"id": str(self.identity[face]), "xyz": diff.tolist(), "code": int(self.code[face]), "face": int(self.faces[face]),
                "normal": n.tolist(), "grade_pct": 100. * np.linalg.norm(n[:2]) / max(.0001, abs(n[2])),
                "slot_material": str(self.material[face])}


def main():
    blocks = read_inputs()
    source = Raycast(blocks)
    station = read(SHOT)
    with Image.open(SHOT.with_suffix(".png")) as scene:
        image_size = scene.size
    width, height = image_size
    camera = np.asarray(station["projection"])
    s = 36. / station["lens"]
    rows = []
    for y in (356, 372, 397, 424, 450, 478, 502, 526, 551, 574, 591):
        for x in (423, 450, 478, 510, 540, 578, 615, 658, 695, 735, 785, 830, 879, 926, 951):
            vector = camera[:3, :3] @ np.asarray(((x / width - .5) * s, (.5 - y / height) * height / width * s, -1.))
            vector /= np.linalg.norm(vector)
            result = source.first(camera[:3, 3], vector)
            rows.append({"pixel": [x, y], "first": result})
    topics = Counter((r["first"]["id"], r["first"]["code"]) for r in rows if r["first"])
    save(HERE / "W10前景真实三角首击.json", {"scene_sha256": SOURCE, "projection_source": SHOT.name, "image_size": image_size,
             "materials_and_components": [[key, code, n] for (key, code), n in topics.items()], "rays": rows})
    print([(key, code, n) for (key, code), n in topics.items()], flush=True)


if __name__ == "__main__":
    main()
