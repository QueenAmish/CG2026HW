"""Draw the 427 prebuild evidence and circulation sketches. This script creates no geometry."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
from matplotlib.font_manager import FontProperties, fontManager
import numpy as np

from design_427 import create_data, local_to_world, ground_function


HERE = Path(__file__).resolve().parent
DATA = create_data()
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"
fontManager.addfont(FONT_PATH)
plt.rcParams.update({"font.family": FontProperties(fname=FONT_PATH).get_name(), "axes.unicode_minus": False, "font.size": 9.5})

INK = "#172633"
BLUE = "#215670"
WATER = "#dbe9ee"
TEAL = "#117d77"
GOLD = "#96601e"
AMBER = "#efdfc9"
WHITE = "#fffdf8"
GRAY = "#637584"
FAINT = "#eff1ec"
STAIR = "#365d91"
PINK = "#d38a79"
WALL = "#253a48"

ROOM_FILL = {
    "instrument": "#d9e5ed", "prep": "#e8e9cf", "lab": "#dcebd8", "entry": "#daeae9",
    "office": "#efeadf", "store": "#efddc6", "sanitary": "#e3e8ed", "meeting": "#ecdccf",
    "study": "#eaded5", "plant": "#ead6c7", "circulation": "#edf3f9",
}
SOURCE_SCHEME = (
    "实线及深色填充标可定位的图示关系。虚线或浅色填充标推定。图中均为开工草图。"
)


def page(title, detail, size):
    fig = plt.figure(figsize=size, facecolor=WHITE)
    fig.text(.055, .956, title, color=INK, fontsize=20, weight="bold", va="top")
    fig.text(.055, .913, detail, color=GRAY, fontsize=10, va="top")
    return fig


def finish(fig, file, footer):
    fig.text(.055, .029, footer, color=GRAY, fontsize=9, va="bottom")
    fig.savefig(HERE / file, dpi=148, facecolor=fig.get_facecolor())
    plt.close(fig)


def polygon(ax, vertices, face, edge, **kwargs):
    patch = Polygon(vertices, closed=True, facecolor=face, edgecolor=edge, **kwargs)
    ax.add_patch(patch)
    return patch


def rectangle(ax, x0, z0, x1, z1, fill, edge, **kwargs):
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, facecolor=fill, edgecolor=edge, **kwargs))


def plot_world(ax, uv, **kwargs):
    coords = np.array([local_to_world(p) for p in uv])
    ax.plot(coords[:, 0], coords[:, 1], **kwargs)


def north_arrow(ax, x, y, length=7.0):
    ax.annotate("北", (x, y + length), (x, y), color=INK, fontsize=10, ha="center",
                arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.2, "shrinkA": 5, "shrinkB": 0})


def metric_line(ax, x, y, step=10):
    ax.plot([x, x + step], [y, y], color=INK, lw=1.5)
    for dx in (0, step / 2, step):
        ax.plot([x + dx, x + dx], [y - .55, y + .55], color=INK, lw=1.2)
    ax.text(x + step / 2, y + 1, f"{step:g} m", ha="center", va="bottom", fontsize=8, color=INK)


def site_sheet():
    fig = page("427 曾宪梓堂北院  ·  同坐标轮廓与屋面",
               "冻结主矩形与规划图外凸在同一米制坐标叠合，庭院从西侧校道横接北院正门。", (13.8, 8.4))
    ax = fig.add_axes((.08, .112, .61, .75))
    ax.set_aspect("equal")
    ax.set_xlim(-271, -105)
    ax.set_ylim(-521, -381)
    ax.set_xticks(np.arange(-270, -104, 20))
    ax.set_yticks(np.arange(-520, -380, 20))
    ax.tick_params(colors=GRAY, length=3)
    ax.set_xlabel("X 向东 / m", color=INK)
    ax.set_ylabel("Y 向北 / m", color=INK)
    ax.grid(color="#eaece8", lw=.7)

    for row in DATA["nearby_buildings"]:
        if row["frozen_separation_m"] > 145:
            continue
        world = [local_to_world(p) for p in row["uv"]]
        polygon(ax, world, FAINT, GRAY, linewidth=1, zorder=2)
        if any(ax.get_xlim()[0] < x < ax.get_xlim()[1] and ax.get_ylim()[0] < y < ax.get_ylim()[1] for x, y in world):
            x = min(np.mean([i[0] for i in world]), ax.get_xlim()[1] - 8)
            y = max(np.mean([i[1] for i in world]), ax.get_ylim()[0] + 4)
            ax.text(x, y, row["name"].replace("生命科学楼1号楼", "生科楼1号楼"), ha="center", va="center", color=GRAY,
                    fontsize=8, zorder=3, clip_on=True)

    for row in DATA["nearby_roads"]:
        plot_world(ax, row["uv"], color="#9babaf", lw=1.1, zorder=1)
    for name in ("west_projection", "east_projection"):
        polygon(ax, DATA["outlines"][name]["world_xy_m"], AMBER, GOLD, linewidth=1.1, linestyle=(0, (3, 2)), zorder=4)
    polygon(ax, DATA["outlines"]["primary"]["world_xy_m"], WATER, BLUE, linewidth=1.4, zorder=5)
    polygon(ax, DATA["outlines"]["south_porch"]["world_xy_m"], "#b7d5d8", TEAL, linewidth=1.1, zorder=6)
    polygon(ax, DATA["frozen_outline_world_xy_m"], "none", INK, linewidth=1.3, linestyle=(0, (4, 2)), zorder=7)
    for roof in DATA["roof_zones"][1:]:
        (u1, v1), (u2, v2) = roof["local_uv_m"]
        polygon(ax, [local_to_world(i) for i in [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]],
                "none", BLUE, linewidth=.9, linestyle=(0, (1.4, 2)), zorder=6)
    polygon(ax, DATA["outlines"]["L6_setback"]["world_xy_m"], "#e1cdaa", GOLD, linewidth=1, linestyle=(0, (3, 2)), zorder=7)

    x, y = local_to_world((22.9, 9.0))
    ax.text(x, y - 1, "427", fontsize=12, weight="bold", ha="center", va="center", zorder=8, color=INK)
    plot_world(ax, [[-25.0, -31.0], [-24, -17.7], [22.9, -17.7], [22.9, -8.0], [22.9, -3.72]],
               color=TEAL, lw=1.6, zorder=7)
    plot_world(ax, [[1.0, -17.7], [45.0, -17.7]], color=GOLD, ls="--", lw=1.1, zorder=8)
    for uv, title, dx, dy in (([22.9, -3.72], "南向入口", 5.4, 4.5), ([22.9, -17.7], "庭院分界", -8.0, -9.0),
                               ([-24, -17.7], "西侧校道", 1.0, -9.5)):
        target = np.asarray(local_to_world(uv))
        ax.annotate(title, target, target+[dx, dy], color=INK, fontsize=8.4, zorder=9,
                    arrowprops={"arrowstyle": "-", "color": GRAY, "lw": .65})
    north_arrow(ax, -116.7, -403.5)
    metric_line(ax, -267, -515, 20.0)

    right = fig.add_axes((.715, .155, .25, .70))
    right.axis("off")
    right.text(0, 1, "屋面分段及图源", weight="bold", fontsize=13, color=INK)
    notes = [
        ("主矩形", "冻结854.624 m²。候选墙线沿冻结长边定向，主长51.33 m。"),
        ("端部附体", "两端多边形来自2019／2022规资底图，位置只作相对配准，高度待核。"),
        ("屋面平台", "航拍和正射可见矮边圈、主平顶台、中央灰白抬升组和西端盖板。"),
        ("第六层退台", "候选屋顶层收进南北侧并靠中间，梯口接五层，不改变五层主檐。"),
        ("交接范围", "北院按庭院近中线接回冻结面。两院可沿广场连通。"),
    ]
    for k, (title, detail) in enumerate(notes):
        y = .9 - k*.142
        right.text(0, y, title, color=BLUE, fontsize=9.5, weight="bold", va="top")
        right.text(0, y-.037, detail[:21] + "\n" + detail[21:], color=INK, fontsize=9, va="top", linespacing=1.55)
    right.legend(handles=[
        Line2D([0], [0], color=INK, ls="--", lw=1.3, label="冻结矩形"),
        Line2D([0], [0], color=GOLD, ls="--", lw=1.3, label="候选多边界"),
        Line2D([0], [0], color=TEAL, lw=1.6, label="庭院通行线")],
        loc="lower left", bbox_to_anchor=(0, -.03), frameon=False, fontsize=8.3)
    finish(fig, "01_同坐标轮廓与屋面.png", "V01 米制世界坐标。沿建筑局部 v = −17.7 m 的分界仅用于两块场地显示接合。")


def opening(ax, x, floor, width, height=1.6, state="observed"):
    edge = BLUE if state == "observed" else GRAY
    fill = "#8daaba" if state == "observed" else "#bdcdd0"
    y = floor + .78
    rectangle(ax, x-width/2, y-.11, x+width/2, y+height+.10, "none", edge, linewidth=.65)
    rectangle(ax, x-width/2+.09, y, x+width/2-.09, y+height, fill, edge, linewidth=.36)
    if width > 1.8:
        for centre in (x-width/6, x+width/6):
            ax.plot([centre, centre], [y, y+height], color=WHITE, lw=.55)
    ax.plot([x-width/2-.08, x+width/2+.08], [y-.13, y-.13], color=edge, lw=.65)


def roof_edges(ax, min_value, max_value, z):
    ax.plot([min_value-.9,min_value-.62,min_value+1.4,max_value-1.4,max_value+.62,max_value+.9],
            [z+.15,z-.16,z+.22,z+.22,z-.16,z+.15], color=BLUE, lw=1.5)
    ax.plot([min_value-.86,max_value+.86], [z-.22,z-.22], color=BLUE, lw=.8)


def facade_sheet():
    fig = page("427 曾宪梓堂北院  ·  四向窗列和屋檐",
               "沿本栋边轴展开。入口在南偏西长面，东山墙朝415，北向为园南路与林地。",
               (13.8, 9.0))
    axs = [fig.add_axes((.075, .52, .56, .345)), fig.add_axes((.685, .52, .275, .345)),
           fig.add_axes((.075, .11, .56, .345)), fig.add_axes((.685, .11, .275, .345))]
    levels = [x["floor_z_m"] for x in DATA["levels"]]
    for i, (side, ax) in enumerate(zip(("south", "east", "north", "west"), axs)):
        long = side in {"south", "north"}
        axis_range = (-11.7, 62.7) if long else (-2.0, 25.3)
        ax.set_xlim(*axis_range)
        ax.set_ylim(12.0, 35.65)
        ax.set_title({
            "south": "南 · 面向425和广场",
            "east": "东 · 窄窗竖向集中",
            "north": "北 · 端部多边形附体及中段",
            "west": "西 · 接西侧校道",
        }[side], color=INK, fontsize=10.6, weight="bold", loc="left")
        ax.grid(axis="y", color="#e3e7e4", lw=.65)
        ax.set_yticks(levels)
        ax.set_yticklabels([f"L{i + 1}" for i in range(6)], color=GRAY, fontsize=8.3)
        ax.tick_params(axis="x", colors=GRAY, labelsize=8)
        ax.set_xlabel("沿长边 / m" if long else "沿侧边 / m", color=GRAY, fontsize=8)
        width = 51.33 if long else 16.65
        rectangle(ax, 0, 13.18, width, 31.55, "#e9ede8", WALL, linewidth=1.0)
        if side in {"east", "west"}:
            rectangle(ax, 10.0, 14.95, 24.07, 21.48, AMBER, GOLD, linewidth=1.0, linestyle="--")
        if side == "north":
            rectangle(ax, -10.25, 14.12, 3.73, 21.48, AMBER, GOLD, linewidth=1.0, linestyle="--")
            rectangle(ax, 47.10, 14.76, 61.55, 21.48, AMBER, GOLD, linewidth=1.0, linestyle="--")
        roof_edges(ax, 0, width, 31.62)
        if long:
            rectangle(ax, 19.65, 31.75, 36.75, 34.42, AMBER, GOLD, linewidth=.84, linestyle="--")
        else:
            rectangle(ax, 4.0, 31.75, 12.9, 34.42, AMBER, GOLD, linewidth=.84, linestyle="--")
        bands = DATA["elevation_bays"][side]["centres_m"]
        for row_no, floor in enumerate(levels[:5]):
            for j, band in enumerate(bands):
                if side == "south" and row_no == 0 and 15.3 < band < 30.5:
                    continue
                if side == "south":
                    size, state = (3.1, "observed") if band < 24 else (3.1, "inferred")
                elif side == "east":
                    if row_no == 0:
                        continue
                    size, state = (1.62, "observed")
                elif side == "west":
                    size, state = (.95 if j else 1.3, "inferred")
                    if row_no == 0:
                        continue
                else:
                    size, state = (2.55, "inferred")
                opening(ax, band, floor, size, 1.55 if long else 1.0, state)
        if side == "south":
            for column in [4.2, 8.35, 12.55, 16.7, 20.55, 26.2, 30.3, 34.55, 38.8, 43.05, 47.3]:
                span = .30 if column not in (20.55, 26.2) else .56
                rectangle(ax, column-span/2, levels[0], column+span/2, 31.48,
                          "#cab9a9" if span > .4 else "#b48c78", "#967368", linewidth=.45)
            for door_x in (18.75, 27.1):
                rectangle(ax, door_x-1.1, levels[0], door_x+1.1, levels[0]+2.7, "#7ca0a9", BLUE, linewidth=.65)
            for x in DATA["south_entry"]["canopy_support_u_m"]:
                rectangle(ax, x-.24, levels[0], x+.24, 17.65, "#c5c3b4", GRAY, linewidth=.55)
            rectangle(ax, 15.3, 17.65, 30.5, 18.45, "#d7cabc", BLUE, linewidth=.85)
            rectangle(ax, 20.20, 17.88, 25.75, 18.40, WHITE, GRAY, linewidth=.5)
            ax.text(22.975, 18.13, "生命科學學院", ha="center", va="center", fontsize=4.1, color=INK)
            rectangle(ax, 20.5, 19.34, 26.2, 20.15, "#54708b", BLUE, linewidth=.55)
            ax.text(23.35, 19.72, "曾憲梓堂", ha="center", va="center", fontsize=4.5, color=WHITE)
            for step in range(10):
                z = 13.25 + .155*(step+1)
                inset = step*.038
                ax.plot([13.9+inset,31.9-inset], [z,z], color=BLUE, lw=.48)
        if side in {"north", "east", "west"}:
            ax.text(axis_range[0]+.85, 12.4, "小窗落位、附体高度待核" if side != "east" else "东山墙高位读自2024航拍",
                    fontsize=7.3, color=GRAY, va="bottom")
    finish(fig, "02_四向窗列与屋檐.png", SOURCE_SCHEME + " 附体高度和第六层轮廓为候选。")


def plan_sheet():
    fig = page("427 曾宪梓堂北院  ·  分层通行与主要房间",
               "平面向右为东南长轴，向上为北。门洞、楼梯、设备与家具须随建筑在 Blender 内落位。",
               (15.5, 10.2))
    for k in range(6):
        col, row = k%2, k//2
        ax = fig.add_axes((.062+col*.477, .641-row*.265, .405, .195))
        ax.set_aspect("equal")
        ax.set_xlim(-.5, 52.0)
        ax.set_ylim(-4.7 if k == 0 else -.4, 17.3)
        ax.axis("off")
        lv = f"L{k+1}"
        z = DATA["levels"][k]["floor_z_m"]
        ax.text(0, ax.get_ylim()[1]+1.7, f"{lv}   ·   Z {z:.2f} m", fontsize=12, weight="bold", color=INK, clip_on=False)
        if k < 5:
            rectangle(ax, 0, 0, 51.33, 16.65, WHITE, WALL, linewidth=1.25)
            rectangle(ax, .4, 7.2, 50.93, 9.7, "#e6f0ef", "none")
            ax.plot([1.65, 49.85], [8.45, 8.45], color=TEAL, lw=1.8)
            for tag, anchor in (("西楼梯", (.45,9.7,8.05,16.15)), ("东楼梯", (43.35,9.7,50.85,16.15))):
                a,b,c,d = anchor
                rectangle(ax, a,b,c,d, "#d9e4ef", STAIR, linewidth=.75)
                for x in np.linspace(a+.55,c-.55,9):
                    ax.plot([x,x],[b+.5,d-.5], lw=.34, color=STAIR)
                ax.text((a+c)/2,(b+d)/2,tag,ha="center",va="center",fontsize=7.3,color=INK,
                        bbox={"facecolor": WHITE, "edgecolor": "none", "alpha": .88, "pad": 1.2})
            rectangle(ax, 20.58, 11.15, 22.95, 13.85, "#d6dde4", BLUE, linewidth=.67)
            ax.text(21.76, 12.48, "梯", ha="center", va="center", fontsize=6, color=INK)
            if k == 0:
                rectangle(ax, 15.3, -3.7, 30.5, 0.0, "#dce9e7", TEAL, linewidth=.8)
                ax.plot([22.9,22.9,19.2,19.2],[ -4.45,-2.15,-2.15,8.45], color=TEAL, lw=1.6, zorder=8)
                ax.annotate("广场", (22.9,-4.65), (30.3,-4.4), fontsize=7.3, color=TEAL,
                            arrowprops={"arrowstyle":"-", "color":TEAL, "lw":.62}, va="center")
        else:
            polygon(ax, DATA["outlines"]["primary"]["local_uv_m"], FAINT, "#c4cfce", linewidth=.9, linestyle="--")
            polygon(ax, DATA["outlines"]["L6_setback"]["local_uv_m"], WHITE, GOLD, linewidth=1.2, linestyle="--")
            ax.plot([21.25,35.9],[8.45,8.45], color=TEAL, lw=1.65)
            ax.text(1.6,14.2,"五层屋面投影", fontsize=8.2, color=GRAY)
        for room in DATA["room_plans"][lv]:
            a,b,c,d = room["uv_bounds_m"]
            if room["use"] == "circulation":
                continue
            edge = BLUE if room["state"] == "documented" else GRAY
            rectangle(ax,a,b,c,d,ROOM_FILL[room["use"]],edge,linewidth=1.0 if room["state"]=="documented" else .6)
            mx, my = (a+c)/2, (b+d)/2
            label = room["name"]
            if len(label) > 5 and c-a < 7.5:
                label = label[:4] + "\n" + label[4:]
            ax.text(mx,my,label,ha="center",va="center",fontsize=6.65,color=INK,linespacing=1.06)
            door = room["door_uv"]
            if door:
                ox,oy = door
                ax.plot([ox-.62,ox+.62],[oy,oy],color=WHITE,lw=2.0,solid_capstyle="butt")
                ax.plot([ox-.37,ox+.37],[oy,oy],color=TEAL,lw=.7)
        if k >= 4:
            rectangle(ax, 23.3, 10.15, 28.0, 14.0, "#d9e4ef", STAIR, linewidth=.8)
            ax.text(25.65,12.1,"屋面梯",ha="center",va="center",fontsize=7.2,color=INK)
            ax.plot([25.65,25.65],[8.45,10.15],color=TEAL,lw=1.1)
        if k < 2:
            ax.text(0,-2.5 if k else -4.15,"北侧两端附体的连接与房间用途待核",fontsize=6.6,color=GRAY)
    fig.text(.06,.060,"粗深边房间有公开用途依据。平面落位、门洞和布置按推定记录。绿色线连接门厅、两端楼梯和屋面梯，在各层接入走廊。",color=INK,fontsize=9.3)
    finish(fig, "03_分层通行与房间.png", "客梯仅按已记载的五站建模。模型候选将其分配给L1–L5，L6经独立楼梯进入。")


def section_sheet():
    fig = page("427 曾宪梓堂北院  ·  南庭入口及屋面剖面",
               "沿入口中轴 u = 22.9 m 观察。南庭台阶、校道接边、首层至两段屋顶逐项控制。", (13.8, 7.35))
    ax = fig.add_axes((.075,.18,.64,.69))
    ax.set_xlim(-21.5,31.5)
    ax.set_ylim(11.7,35.5)
    ax.set_xticks([-17.7,-12,-8,-3.7,0,5,10,16.65,22,30])
    ax.set_xlabel("局部 v / m，自庭院向北为正", color=INK)
    ax.set_ylabel("项目显示高程 / m", color=INK)
    ax.grid(color="#e8ece8",lw=.68)
    old_v = [row["v_m"] for row in DATA["section"]]
    old_z = [row["frozen_z_m"] for row in DATA["section"]]
    ax.fill_between(old_v,old_z,11.7,color="#f0ece2")
    ax.plot(old_v,old_z,color=GRAY,ls="--",lw=1.25,label="冻结地形")
    ground=ground_function()
    approach=[(-17.7,ground(22.9,-17.7)),(-12.4,13.04),(-8.0,13.25),(-7.3,13.25)]
    candidates=[approach[-1]]
    for step in range(10):
        x=-7.3+step*.36
        z=13.25+step*.155
        candidates.extend(((x,z),(x,z+.155),(x+.36,z+.155)))
    route = approach+candidates+[(-3.7,14.8),(0.0,14.8),(8.45,14.8)]
    ax.plot([x for x,z in route],[z for x,z in route],color=TEAL,lw=1.55,zorder=7,label="候选通行踏面")
    ax.axvline(-17.7,color=GOLD,ls=(0,(4,3)),lw=.8)
    ax.annotate("庭院分界接原地面",(-17.7,ground(22.9,-17.7)),(-19.8,17.3),color=GOLD,
                arrowprops={"arrowstyle":"-","color":GOLD,"lw":.75},fontsize=8)
    ax.annotate("外部十级踏步",(-6.5,13.56),(-13.3,18.8),color=TEAL,
                arrowprops={"arrowstyle":"-","color":TEAL,"lw":.75},fontsize=8)
    for i, lv in enumerate(DATA["levels"][:5]):
        z=lv["floor_z_m"]
        rectangle(ax,0,z-.22,16.65,z,"#aec5c8",BLUE,linewidth=.8)
        ax.text(17.25,z, f"L{i+1}  {z:.2f}", ha="left", va="center", color=INK, fontsize=8.2)
    rectangle(ax,0,13.26,.34,31.55,WATER,WALL,linewidth=.8)
    rectangle(ax,16.31,14.62,16.65,31.55,WATER,WALL,linewidth=.8)
    rectangle(ax,-3.7,17.67,.28,18.45,"#d9c9b4",BLUE,linewidth=.8)
    rectangle(ax,-1.05,14.8,-.6,17.67,"#ded9c9",GRAY,linewidth=.68)
    rectangle(ax,-.88,31.31,17.55,31.72,"#aec5c8",BLUE,linewidth=.79)
    rectangle(ax,3.15,31.55,14.45,34.42,AMBER,GOLD,linewidth=.85,linestyle="--")
    ax.text(8.8,33.1,"L6退进房间候选",ha="center", va="center",color=GOLD,fontsize=8.3)
    ax.annotate("宽平雨篷",(-2.0,18.48),(-9.9,22.0),color=BLUE,
                arrowprops={"arrowstyle":"-","color":BLUE,"lw":.75},fontsize=8)
    ax.axhline(DATA["frozen_roof_z_m"], color=GRAY, linestyle=(0,(1,2)), lw=.8)
    ax.text(-19.8, DATA["frozen_roof_z_m"]+.26, f"冻结预览顶 Z {DATA['frozen_roof_z_m']:.2f} m", color=GRAY, fontsize=8)
    ax.legend(loc="upper left",frameon=False,fontsize=8.2)
    right = fig.add_axes((.754,.215,.218,.64))
    right.axis("off")
    right.text(0,1,"入口与接边控制", fontsize=13, weight="bold", color=INK)
    for k,(lead,sub) in enumerate([
        ("首层完成面 Z 14.80 m","候选踏步高0.155 m，共10级。"),
        ("楼梯下口 Z 13.25 m","冻结轴线 Z 13.15 m。局部找坡。"),
        ("中线 Z 12.62 m","北院补片沿 v = −17.7 m 接回原面。"),
        ("北墙接地","地形继续向北抬升，东端附体外侧采取耐接地勒脚。"),
        ("尺寸状态","各项楼面和节点高度为工程显示推定，地形值取冻结网格。"),
    ]):
        y=.88-k*.176
        right.text(0,y,lead,color=BLUE,fontsize=9.2,weight="bold",va="top")
        right.text(0,y-.055,sub if len(sub)<=21 else (sub[:21]+"\n"+sub[21:]),color=INK,fontsize=8.3,va="top",linespacing=1.5)
    finish(fig, "04_入口和冻结地形剖面.png", "最终以保存网格踏步、净空、墙脚和两院独立加载后的实际支承复验。")


if __name__ == "__main__":
    site_sheet()
    facade_sheet()
    plan_sheet()
    section_sheet()

