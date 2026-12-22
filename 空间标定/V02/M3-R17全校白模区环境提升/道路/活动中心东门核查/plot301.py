"""Draw longitudinal sections from the independently reopened mesh planes."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


HERE = Path(__file__).resolve().parent
SECTION = HERE / "工作/保存版实际剖线.json"
OUT = HERE / "东门保存版实际剖面.png"


def main():
    if Path("C:/Windows/Fonts/msyh.ttc").is_file():
        from matplotlib import font_manager
        font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
        plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    sections = json.loads(SECTION.read_text(encoding="utf8"))
    figure, panels = plt.subplots(2, 2, figsize=(12.2, 7.8), layout="constrained")
    for panel, s, label, limits in zip(panels.flat, ("10.7", "23.0", "14.74", "17.5"),
                                       ("北翼廊坪", "南翼廊坪", "原引坡北缘纵剖", "东门入口中线"),
                                       ((39.2, 42.1, 15.0, 15.92), (39.6, 42.6, 15.0, 15.92),
                                        (40.15, 59.1, 15.01, 15.76), (40.15, 59.1, 15.01, 15.76))):
        lines = {"原地表": [], "原廊板和门阶": [], "新增接地构件": []}
        for key, value in sections[s].items():
            if key.startswith("CAMPUS/TERRAIN/"):
                lines["原地表"].extend(value)
            elif key.startswith("R171/000295/"):
                lines["新增接地构件"].extend(value)
            else:
                lines["原廊板和门阶"].extend(value)
        for role, color, width in (("原地表", "#597355", 2.6), ("原廊板和门阶", "#273e58", 2.05),
                                   ("新增接地构件", "#bd662d", 2.35)):
            unique = set(tuple(sorted(tuple(point) for point in edge)) for edge in lines[role])
            panel.add_collection(LineCollection(list(unique), colors=[color], linewidths=width, label=role))
        panel.set(xlim=limits[:2], ylim=limits[2:], xlabel="局部向东坐标 u（m）", ylabel="V01 显示高程（m）",
                  title=f"{label}   s = {s} m")
        panel.spines[["top", "right"]].set_visible(False)
        panel.grid(color="#e0e3e2", linewidth=.65, alpha=.69)
    panels[0, 0].legend(loc="upper right", fontsize=9, frameon=False)
    figure.suptitle("熊德龙学生活动中心东门 · 保存网格截面", fontsize=18, color="#243b51")
    figure.savefig(OUT, dpi=145, facecolor="white")


if __name__ == "__main__":
    main()
