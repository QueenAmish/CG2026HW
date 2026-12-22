"""Match the actual H10 bright paving to the signed local world triangles."""

from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
WORK = STAGE / "工作/精修/分栋查地"
FIELD = WORK / "下沉梯回读"
VIEW = STAGE / "实景精修/检查图/场景实景复核/H10_日间复核.json"
IMAGE = VIEW.with_suffix(".png")
SIGNATURE = "df346c903e913a778dd8f3d05d8f4e6a5c7843766e941e40869f94fe580e288d"
ACTOR = STAGE / "实景精修/装配/实网格/000091.blend"
SCOPE = (134.0, -111.0, 157.5, -92.0)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def intersecting(lo, hi):
    xmin, ymin, xmax, ymax = SCOPE
    return (hi[..., 0] > xmin) & (lo[..., 0] < xmax) & (hi[..., 1] > ymin) & (lo[..., 1] < ymax)


class Rays:
    def __init__(self, a, group, detail, face):
        self.a = a[:, 0].astype(float)
        self.b = a[:, 1].astype(float) - self.a
        self.c = a[:, 2].astype(float) - self.a
        self.unit = np.asarray(group)
        self.detail = np.asarray(detail)
        self.index = np.asarray(face)

    def hit(self, p, d):
        n = np.cross(d, self.c)
        den = np.sum(self.b * n, axis=1)
        apply = np.flatnonzero(abs(den) > 1e-9)
        if not len(apply):
            return None
        b, c, n, den = self.b[apply], self.c[apply], n[apply], den[apply]
        drift = p - self.a[apply]
        skew = np.cross(drift, b)
        u = np.sum(drift * n, axis=1) / den
        v = skew @ d / den
        t = np.sum(c * skew, axis=1) / den
        selected = np.flatnonzero((u > -.00002) & (v > -.00002) & (u + v < 1.00002) & (t > .01) & (t < 34.))
        if not selected.size:
            return None
        best = selected[t[selected].argmin()]
        shape = apply[best]
        return {"coordinates": (p + d * t[best]).tolist(), "length": float(t[best]), "component": str(self.unit[shape]),
                "material_or_role": str(self.detail[shape]), "face_index_or_tag": int(self.index[shape])}


def sources():
    field = read(FIELD / "场地索引.json")
    if field["parent"] != SIGNATURE:
        raise ValueError("Read the exact H10 ground scene, not another campus snapshot")
    terrain, pkey, material, face = [], [], [], []
    for row in field["objects"]:
        if not intersecting(np.asarray(row["minimum"]), np.asarray(row["maximum"])):
            continue
        with np.load(FIELD / (row["file"] + ".npz")) as t:
            a = t["tri"]
            mask = intersecting(a.min(1), a.max(1))
            terrain.append(a[mask])
            pkey.extend([row["key"]] * int(mask.sum()))
            material.extend(row["slots"][i] for i in t["mat"][mask])
            face.extend(t["face"][mask])
    building = read(WORK / "000091.json")
    if building["input"] != sha(ACTOR):
        raise ValueError("The actor does not match the 000091 source triangles")
    with np.load(WORK / "000091.npz") as t:
        a = t["tri"]
        chosen = intersecting(a.min(1), a.max(1))
        infos = building["parts"]
        indices = t["owner"][chosen]
        shaped = Rays(a[chosen], [infos[i]["id"] for i in indices], [infos[i]["role"] for i in indices], indices)
    return Rays(np.concatenate(terrain), pkey, material, face), shaped


def main():
    frame = read(VIEW)
    if frame["whole_source"] != SIGNATURE or frame["model_signatures"]["000091"] != sha(ACTOR):
        raise ValueError("The signed case is inconsistent")
    with Image.open(IMAGE) as im:
        width, height = im.size
    terrain, actor = sources()
    camera = np.asarray(frame["projection"])
    eye = camera[:3, 3]
    lens = 36. / frame["lens"]
    out = []
    for y in (144, 156, 166, 174, 182, 193, 202, 213, 223, 233, 244):
        for x in (588, 610, 630, 650, 680, 705, 735, 757, 780, 810, 838, 860, 887, 920, 944):
            vector = camera[:3, :3] @ np.array(((x / width - .5) * lens, (.5 - y / height) * height / width * lens, -1.))
            vector /= np.linalg.norm(vector)
            a, b = terrain.hit(eye, vector), actor.hit(eye, vector)
            hit = min([r for r in (a, b) if r is not None], key=lambda r: r["length"], default=None)
            out.append({"pixel": [x, y], "winner": hit, "public": a, "building": b})
    save(HERE / "H10石坪像素与真网首击.json", {"case": VIEW.name, "resolution": [width, height], "source": SIGNATURE, "rays": out})
    for r in out:
        if r["pixel"][0] in (630, 735, 838, 920) and r["pixel"][1] in (156, 174, 182, 193, 213, 233):
            print(r["pixel"], r["winner"])


if __name__ == "__main__":
    main()
