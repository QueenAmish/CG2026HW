"""Assemble the saved comparison views, plan and elevation sections."""

from hashlib import file_digest
import json
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties


ROOT = Path(__file__).resolve().parent
VIEW = ROOT / "预览"
FONT = Path("C:/Windows/Fonts/msyh.ttc")
PAPER = "#eeebe2"
TEXT = "#20322d"
NOTE = "#52655b"


def read(path):
    return json.loads(path.read_text("utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def sheet():
    shots = [
        ("02_伍沾德堂南侧", "伍沾德堂与北湖方向", "撤下侵入道路的旧封底，接回连续下坡。"),
        ("01_一教外侧", "第一教学楼西侧", "校道横向铺面收平，衔接一教原有台阶与草坡。"),
        ("04_数学楼支路", "中轴东道与横向支路", "同层路口用同一连续面收边，分缝延续到支路。"),
        ("03_双侧游线", "北草坪两侧", "从俯视检查东西两道、跨道支路和相邻建筑的关系。"),
    ]
    width, cells = 1592, 716
    lefts = (54, 822)
    panel_height = 561
    out = Image.new("RGB", (width, 122 + panel_height * len(shots)), PAPER)
    draw = ImageDraw.Draw(out)
    large = ImageFont.truetype(str(FONT), 38)
    middle = ImageFont.truetype(str(FONT), 25)
    small = ImageFont.truetype(str(FONT), 19)
    draw.text((36, 25), "中山大学南校园 · 中轴景观道同机位复核", TEXT, font=large)
    draw.text((38, 82), "同一镜头、比例和白模照明。左为 R04，右为 R05。", NOTE, font=small)
    for i, (key, title, note) in enumerate(shots):
        y = 119 + panel_height * i
        draw.rounded_rectangle((25, y, width - 25, y + panel_height - 13), radius=15, fill="#faf8f0")
        draw.text((53, y + 15), title, TEXT, font=middle)
        for x, prefix in zip(lefts, ("R04", "R05"), strict=True):
            with Image.open(VIEW / f"{prefix}_{key}.png") as src:
                ratio = cells / src.width
                out.paste(src.convert("RGB").resize((cells, round(src.height * ratio)), Image.Resampling.LANCZOS),
                          (x, y + 55))
        draw.text((54, y + 529), note, NOTE, font=small)
    out.save(VIEW / "中轴同机位前后对照.png", optimize=True)


def profile():
    data = read(ROOT / "中轴接地与通行记录.json")
    audit = read(ROOT / "全校园R05保存版复核.json")
    cfg = read(ROOT / "中轴参数.json")
    rows = {d["district"]: d for d in data["sections"]}
    font = FontProperties(fname=str(FONT))
    fig, ax = plt.subplots(2, 1, figsize=(11.1, 9.0), gridspec_kw={"height_ratios": [1.32, 1.]})
    fig.set_facecolor(PAPER)
    west = rows["west_north"]["cuts"]
    old = np.array([q[1][2] for q in west])
    saved = np.array(audit["districts"]["west_north"]["readback_stations"])
    use = (old[:, 2] >= 392.) & (old[:, 2] <= 514.)
    a = ax[0]
    a.set_title("伍沾德堂至北湖西道 · 沿路中线", fontproperties=font, loc="left", fontsize=15, pad=14)
    a.plot(old[use, 2], old[use, 3], color="#a34c3d", lw=1.6, ls="--", label="R04 嵌入的路面")
    a.plot(old[use, 2], old[use, 4], color="#bb8651", lw=1.5, label="R04 含楼库可见上表面")
    a.plot(old[use, 2], saved[use, 3], color="#2b6660", lw=2.7, label="R05 保存地面网格")
    a.axvspan(427.5, 432.3, alpha=.12, color="#a34c3d")
    a.set_xlabel("项目局部北向 Y（m）", fontproperties=font)
    a.legend(loc="upper right", prop=font, frameon=False)
    east = rows["east_teaching"]["cuts"]
    h = np.array([q[1] for q in east])
    saved = np.array(audit["districts"]["east_teaching"]["readback_stations"])
    focus = int(np.argmin(abs(h[:, 2, 2] - 270.95)))
    b = ax[1]
    b.set_title(f"一教西侧景观道 · Y = {h[focus, 2, 2]:.2f} m 横断面", fontproperties=font,
                loc="left", fontsize=15, pad=14)
    b.plot(h[focus, :, 0], h[focus, :, 3], "o--", lw=1.65, color="#a34c3d", label="R04")
    b.plot(h[focus, :, 0], saved[focus, 1:], "o-", lw=2.65, color="#2b6660", label="R05 保存地面网格")
    b.set_xlim(-cfg["display_width_m"] / 2., cfg["display_width_m"] / 2.)
    b.set_xlabel("距中线横向偏移（m）", fontproperties=font)
    b.legend(loc="best", prop=font, frameon=False)
    for axes in ax:
        axes.set_facecolor("#faf8f2")
        axes.grid(color="#7b867d", alpha=.19, lw=.6)
        axes.set_ylabel("显示高程（m）", fontproperties=font)
        for spine in axes.spines.values():
            spine.set_color("#a3aa9c")
    fig.tight_layout(pad=2.3)
    fig.savefig(VIEW / "中轴纵横断面.png", dpi=145, facecolor=fig.get_facecolor())
    plt.close(fig)


def mosaic():
    out = Image.new("RGB", (2700, 2070), "#e2e5dd")
    for i in range(3):
        for j in range(4):
            with Image.open(VIEW / f"北向分块_{i}_{j}.png") as img:
                out.paste(img, (j * 675, i * 690))
    out.save(VIEW / "R05全校北向总览.png", optimize=True)


def main():
    sheet()
    profile()
    mosaic()
    render = read(VIEW / "R05预览_all.json")
    files = ("中轴同机位前后对照", "中轴纵横断面", "R05全校北向总览")
    (VIEW / "图组索引.json").write_text(json.dumps({
        "blend_sha256": render["blend_sha256"],
        "images": {name: {"sha256": digest(VIEW / f"{name}.png")} for name in files},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
