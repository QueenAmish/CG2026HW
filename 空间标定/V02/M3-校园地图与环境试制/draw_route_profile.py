"""Plot the pilot walking profile against the previous campus display terrain."""

from math import ceil, floor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from compose_terrain import HERE, PROJECT, Terrain, load


def main(root, project):
    pilot = load(root / "环境样段.json")
    terrain = load(project / "空间标定/V02/M2-全校园体量/校园场景数据.json.gz")["terrain_mesh"]
    reference = Terrain(terrain["vertices"], np.column_stack((terrain["faces"], terrain["face_material"])), [])
    stations = pilot["stations"]
    distance = [item["chainage_m"] for item in stations]
    trial = [item["foot_xyz_m"][2] for item in stations]
    before = [reference.z(item["foot_xyz_m"][:2]) for item in stations]
    if any(z is None for z in before):
        raise ValueError("旧显示面缺少步行剖面原始参照")
    low, high = floor(min(trial + before) * 2) / 2, ceil(max(trial + before) * 2) / 2
    image = Image.new("RGB", (1450, 680), "#f6f4ee")
    draw = ImageDraw.Draw(image)
    font_path = Path("C:/Windows/Fonts")
    font = lambda size: ImageFont.truetype(str(font_path / "msyh.ttc"), size)
    title = ImageFont.truetype(str(font_path / "msyhbd.ttc"), 39)
    draw.text((58, 41), "园东湖—亲新广场 · 步行纵断面", font=title, fill="#163e3d")
    draw.text((61, 109), "EGM2008 项目显示高程 · 采样来自组合地表和实体铺面", font=font(21), fill="#466363")
    a, b, c, d = 108, 197, 1367, 533

    def pt(x, z):
        return a + (c-a) * x / distance[-1], d - (d-b) * (z-low) / (high-low)

    for h in np.arange(low, high + .001, .25):
        _, y = pt(0,h)
        draw.line((a,y,c,y), fill="#d7dcd2", width=1)
        draw.text((27,y-13), f"{h:.2f} m", font=font(16), fill="#566b66")
    for s in range(0, int(distance[-1]) + 1, 20):
        x, _ = pt(s,low)
        draw.line((x,b,x,d), fill="#d7dcd2")
        draw.text((x-12,d+14), f"{s} m", font=font(16), fill="#566b66")
    for data, color in ((before,"#89988b"),(trial,"#aa562c")):
        draw.line([pt(x, h) for x,h in zip(distance,data)], fill=color, width=4)
    for mark,text in ((0, "湖岸起点"),(38,"园东路接点"),(distance[-1]-19,"亲新广场")):
        k=min(range(len(distance)),key=lambda i:abs(distance[i]-mark))
        x,y=pt(distance[k],trial[k]);draw.ellipse((x-5,y-5,x+5,y+5),fill="#aa562c")
        draw.text((x+9, y-43),text,font=font(19),fill="#274847",stroke_width=2,stroke_fill="#f6f4ee")
    for x,color,text in ((112,"#aa562c","试走脚面"),(334,"#89988b","原体量显示地表")):
        draw.line((x,616,x+46,616),fill=color,width=4)
        draw.text((x+54,601),text,font=font(19),fill="#274847")
    largest=max(abs(h0-h1) for h0,h1 in zip(trial,trial[1:]))
    draw.text((795,601),f"{len(stations)} 个节点，最大相邻显示高差 {largest:.3f} m",font=font(19),fill="#274847")
    image.save(root / "预览/环境步行纵断面.png")


if __name__ == "__main__":
    main(HERE, PROJECT)
