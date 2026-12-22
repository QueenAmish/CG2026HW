"""Plot the saved W10 receiver and the editable path from their actual triangles."""

import json
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
FIELD = HERE.parents[1] / "工作/精修/分栋查地/下沉梯回读"
SECTION_Y = -351.37
COLORS = {0: "#8b9d6c", 141: "#529bab", 142: "#a1927f", 143: "#776c62"}


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def polygon(points, color, outline="none"):
    positions = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{positions}" fill="{color}" stroke="{outline}"/>'


def line(a, b, color, width=1, dashed=False):
    style = 'stroke-dasharray="5 3"' if dashed else ""
    return f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{color}" stroke-width="{width}" {style}/>'


def label(x, y, text, size=13):
    return f'<text x="{x}" y="{y}" font-size="{size}">{text}</text>'


def section(triangle):
    points = []
    for a, b in zip(triangle, np.roll(triangle, -1, axis=0), strict=True):
        if min(a[1], b[1]) <= SECTION_Y < max(a[1], b[1]):
            t = (SECTION_Y - a[1]) / (b[1] - a[1])
            x, _, z = a + (b - a) * t
            points.append((x, z))
    return points if len(points) == 2 else None


def main():
    record = next(row for row in read(FIELD / "场地索引.json")["objects"] if row["key"] == "CAMPUS/TERRAIN/-2/-2/0")
    with np.load(FIELD / (record["file"] + ".npz")) as blob:
        triangles, codes = blob["tri"], blob["code"]
    low, high = triangles.min(1), triangles.max(1)
    keep = (low[:, 0] <= -453) & (high[:, 0] >= -490) & (low[:, 1] <= -331) & (high[:, 1] >= -373)
    triangles, codes = triangles[keep], codes[keep]
    walk = read(HERE / "工作/按现地三角制片.json")
    walking = np.asarray(walk["vertices"])[walk["faces"][:walk["top_face_count"]]]
    boundary = read(HERE / "西湖北岸新近步面排草.geojson")["features"][0]["geometry"]["coordinates"]
    bridge = next(row["geometry"]["coordinates"] for row in read(HERE.parent / "西湖桥头步路/桥头实铺与草木避让.geojson")["features"]
                  if row["id"].endswith("NORTH-APPROACH"))

    def plan(x, y):
        return 42 + (x + 490) * 10.6, 542 - (y + 373) * 10.6

    def profile(x, z):
        return 503 + (x + 485) * 26, 488 - (z - 11.5) * 131

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="984" height="619" viewBox="0 0 984 619">',
           '<rect width="984" height="619" fill="#faf8f2"/><g fill="#242c2d" font-family="Microsoft YaHei, sans-serif">',
           '<defs><clipPath id="plan"><rect x="42" y="97" width="392" height="445"/></clipPath>',
           '<clipPath id="cut"><rect x="503" y="134" width="442" height="354"/></clipPath></defs>',
           label(39, 42, "园西湖东北岸步路与原护岸", 27), label(42, 77, "保存地表顶视 · V01 米", 15),
           label(501, 77, "横断面  y = −351.37 m · 纵向放大约 5 倍", 15), '<g clip-path="url(#plan)">']
    for tri, code in sorted(zip(triangles, codes, strict=True), key=lambda row: np.mean(row[0][:, 2])):
        svg.append(polygon([plan(x, y) for x, y, _ in tri], COLORS.get(int(code), "#c1bbae")))
    svg.extend(polygon([plan(*xy) for xy in ring], "#e7c587", "#78521f") for ring in bridge)
    svg.extend(polygon([plan(*xy) for xy in ring], "#efece2", "#454743") for ring in boundary)
    svg.extend([line(plan(-490, SECTION_Y), plan(-453, SECTION_Y), "#803542", 1.5, True), '</g>',
                label(53, 123, "北 ↑", 15), label(42, 564, "−490", 12), label(408, 564, "−453", 12),
                label(223, 564, "东 X (m)", 12)])
    for z in (11.5, 12., 12.5, 13., 13.5, 14.):
        y = profile(-485, z)[1]
        svg.extend([line((503, y), (945, y), "#d8d6cd"), label(465, y + 5, f"{z:g}")])
    for x in (-485, -481, -477, -473, -469):
        sx, _ = profile(x, 11.5)
        svg.extend([line((sx, 134), (sx, 488), "#e7e4db"), label(sx - 13, 507, f"{x}")])
    svg.append('<g clip-path="url(#cut)">')
    for tri, code in zip(triangles, codes, strict=True):
        if span := section(tri):
            svg.append(line(*(profile(*point) for point in span), COLORS.get(int(code), "#9a9080"), 2.6))
    for tri in walking:
        if span := section(tri):
            svg.append(line(*(profile(*point) for point in span), "#3a3c3a", 2.4))
    svg.extend(['</g>', label(828, 531, "东 X (m)"), label(475, 122, "Z (m)")])
    keys = [('#529bab', '原水面'), ('#776c62', '低岸台地'), ('#a1927f', '原矿物斜岸'), ('#8b9d6c', '旧土草边'),
            ('#3a3c3a', '新增上缘步路'), ('#e7c587', '原桥头近铺')]
    for (color, name), x in zip(keys, (42, 140, 258, 396, 523, 676), strict=True):
        svg.extend([line((x, 595), (x + 20, 595), color, 3), label(x + 26, 600, name)])
    svg.append('</g></svg>')
    (HERE / "西湖北岸实网顶视与断面.svg").write_text("\n".join(svg), encoding="utf8")


if __name__ == "__main__":
    main()
