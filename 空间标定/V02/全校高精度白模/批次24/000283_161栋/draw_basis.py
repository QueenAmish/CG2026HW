"""Draw the three independent outline traces and the dormitory circulation sketch."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon, Rectangle


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(root, output):
    basis = read(root / "骨架参数.json")
    campus = read(root / "campus_input.json")
    regular_font = Path("C:/Windows/Fonts/msyh.ttc")
    if regular_font.exists():
        font_manager.fontManager.addfont(regular_font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=regular_font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = 10

    sx, sy = basis["origin_xy_m"]
    th = math.radians(basis["axis_deg_east_to_north"])
    cs, sn = math.cos(th), math.sin(th)
    width, length = basis["width_m"], basis["length_m"]

    def world(u, v):
        return (sx + cs*u - sn*v, sy + sn*u + cs*v)

    def trace(axis, coords, **style):
        axis.plot(*zip(*coords), **style)

    def rect(axis, x0, y0, x1, y1, fill, edge, alpha=1):
        axis.add_patch(Rectangle((x0,y0), x1-x0, y1-y0, facecolor=fill,
                                 edgecolor=edge, linewidth=1.0, alpha=alpha))

    plan_west = complex(596.7729387683794, 411.9097440256737)
    plan_east = complex(685.3652788496111, 422.7667824230157)
    pixel_west, pixel_east = complex(676,-344), complex(1046,-299)

    def plan(pixel):
        x, y = pixel
        v = plan_west + (complex(x,-y)-pixel_west)*(plan_east-plan_west)/(pixel_east-pixel_west)
        return v.real, v.imag

    plan_outline_px = [(627,744),(846,722),(848,733),(952,723),(951,711),
                       (1126,695),(1118,616),(619,666),(627,744)]
    plan_outline = list(map(plan, plan_outline_px))
    plan_north_neighbour = list(map(plan, [(653,574),(1110,530),(1102,431),(643,474),(653,574)]))
    plan_south_road = list(map(plan, [(595,765),(748,753),(838,746),(925,739),
                                      (970,735),(1012,736),(1055,757),(1120,771)]))
    sat_south = [(591.45,315.03),(711.926,327.863)]
    sat_roof = [(590.493,323.49),(710.13,337.128),(708.236,352.678),
                (587.495,339.296),(590.493,323.49)]
    fig = plt.figure(figsize=(15.2,10.4), facecolor="#f7f8f7")
    ax = fig.add_axes((.07,.39,.58,.53))
    notes = fig.add_axes((.69,.40,.29,.50))
    floor = fig.add_axes((.07,.153,.87,.19))
    section = fig.add_axes((.07,.043,.87,.072))
    fig.text(.07,.963,"161 栋｜校图对位与单栋骨架",fontsize=24, color="#192d36", weight="bold")
    fig.text(.07,.934,"南校园东区公寓南栋　·　V01 项目坐标　·　批后总平、现状影像与候选白模比较",
             fontsize=11, color="#455865")
    ax.set_facecolor("#fcfdfc")
    ax.set_xlim(568,724)
    ax.set_ylim(294,400)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("东 X (m)")
    ax.set_ylabel("北 Y (m)")
    ax.grid(alpha=.15)
    frozen = campus["frozen_plan"]["coordinates"][0]
    trace(ax, frozen, color="#7c3a7d", linestyle=":", linewidth=2.4,label="161 冻结外廓 R001")
    for neighbor in campus["nearby_buildings"]:
        if neighbor["part_id"].endswith("000282"):
            trace(ax, neighbor["shape"]["coordinates"][0], color="#999c9c",
                  linestyle=":", linewidth=1.6)
    trace(ax, plan_north_neighbour, color="#929e9f",linewidth=1.4,linestyle="--")
    ax.text(651,381,"162 北栋（规划示意）",color="#505b63",ha="center",va="center")
    trace(ax, plan_outline, color="#b87512", linestyle="--",linewidth=2,label="161 批后总平转换")
    trace(ax, plan_south_road, color="#a2a5a3",linestyle="--",linewidth=1.6)
    trace(ax, sat_roof, color="#3291a4", linestyle="-.", linewidth=1.4,label="现状屋面原始投影")
    trace(ax, sat_south, color="#00738d", linewidth=2.5,label="现状南面脚线选点",marker="x")
    entry = basis["entry"]
    a,b = entry["porch_span_x"]
    porch = [(a,0),(a,-entry["wall_projection_m"]),(b,-entry["wall_projection_m"]),(b,0)]
    block = [(0,0),*porch,(length,0),(length,width),(0,width),(0,0)]
    plan_pts=list(map(lambda pair:world(*pair),block))
    ax.add_patch(Polygon(plan_pts, closed=True, fc="#e5eddf",ec="none",alpha=.58))
    trace(ax, plan_pts, color="#316253",linewidth=2.05,label="采用显示候选墙脚")
    x = entry["glazed_door_center_x"]
    trace(ax, [world(x,-9.2),world(x,-2.45),world(x,9.6)], color="#293d48",linewidth=1.5)
    ax.annotate("南主入楼", xy=world(x,-3.6),xytext=world(x+22,-15.3),
                arrowprops={"arrowstyle":"->","color":"#293d48"},color="#293d48",fontsize=9)
    trace(ax, [world(.5,19.15),world(120.65,19.15)],color="#316253",linewidth=1.0,marker=None)
    ax.text(*world(45,23.9),"北骑楼、栋间通路",color="#316253",ha="center")
    for road in campus["nearby_roads"]:
        if road["osm_id"] == "way/301016542":
            trace(ax, road["geometry_local"]["coordinates"], color="#757e83",linewidth=1.4)
    ax.text(578,318,"园东路",ha="center",color="#5a6871",rotation=79)
    ax.annotate("N", (714,390),(714,379),ha="center",color="#293d48",
                arrowprops={"arrowstyle":"-|>","color":"#293d48"})
    trace(ax, [(694,298),(714,298)], color="#293d48",linewidth=2.0)
    ax.text(704,299.4,"20 m",ha="center",color="#293d48",fontsize=8)
    ax.legend(loc="upper left",ncol=2,fontsize=8,frameon=True)

    notes.axis("off")
    notes.text(0, .98, "外廓配准", fontsize=15, weight="bold", color="#192d36", va="top")
    lines = [
        "旧冻外廓约 93.1 × 11.5 m。",
        "总平以 173 主体南边拟合，约 120 × 19 m。",
        "影像南脚线独立读得约 121.2 m。",
        "候选采用该脚线及总平的 19.15 m 深度。",
        "采用轴角 6.08°，位置保守误差约 5 m。",
        "屋顶原影像线因斜视与墙脚错投。"
    ]
    notes.text(0,.875,"\n".join(lines),fontsize=10.3,linespacing=1.6,va="top",color="#273c44")
    notes.text(0,.55,"西、北面实景约束",fontsize=15,weight="bold",color="#192d36",va="top")
    notes.text(0,.455,"西端一列小窗及两道竖槽。\n北面首层骑楼券拱，上层成组双格阳台。\n中央通高窗带，东西平屋面各有机房。\n南面入口来自总平，阳台分段来自影像。\n东端窗列和底部近景按同栋构造推定。",
               fontsize=10.3,linespacing=1.6,va="top",color="#273c44")
    notes.text(0,.095,"校图、批后总平、Esri 和影像定位见 evidence.json。",fontsize=9,color="#556369")

    floor.axis("off")
    floor.set_xlim(-3,124)
    floor.set_ylim(-6,24)
    floor.set_aspect("equal",adjustable="box")
    floor.text(0,22,"典型住宿层与首层进入方向（北向上）",fontsize=12,weight="bold",color="#192d36")
    rect(floor,0,0,121.16,19.15,"#e5e8e4","#54695b")
    rect(floor,0,8.5,121.16,10.65,"#ffffff","#54695b")
    for wing in basis["wings_typical_bays"]:
        pitch=(wing["x1"]-wing["x0"])/wing["count"]
        for i in range(wing["count"]):
            x1=wing["x0"]+i*pitch
            rect(floor,x1,.35,x1+pitch,8.5,"#e9e1d3","#9b8a70")
            rect(floor,x1,10.65,x1+pitch,18.80,"#e9e1d3","#9b8a70")
    for x0,y0,x1,y1 in [(15.4,10.65,24.1,15.35),(61.3,4.0,70.6,8.5),(96.6,10.65,106.7,15.35)]:
        rect(floor,x0,y0,x1,y1,"#9ab3b6","#2f525b")
        floor.text((x0+x1)/2,(y0+y1)/2,"梯",ha="center",va="center",color="#1c3e45")
    rect(floor,59.1,10.65,72.5,15.3,"#bfcfbc","#456452")
    floor.text(65.8,13.0,"电梯与前厅",ha="center",va="center",color="#233f35",fontsize=8)
    floor.annotate("首层南向入口", (66.18,0),(66.18,-4.7),ha="center", va="top",
                   arrowprops={"arrowstyle":"->","color":"#293d48"},fontsize=8)
    floor.text(32,9.56,"西翼走廊",ha="center",va="center",fontsize=7)
    floor.text(86,9.56,"东翼走廊",ha="center",va="center",fontsize=7)

    section.axis("off")
    section.set_xlim(0,121)
    section.set_ylim(0,65)
    section.text(0,56,"纵向标高候选",fontsize=12,weight="bold",color="#192d36")
    trace(section,[(0,10.62),(121,10.62)],color="#50696d",linewidth=1.5)
    trace(section,[(0,53.22),(58.1,53.22),(58.1,56.32),(72.6,56.32),
                   (72.6,53.22),(121,53.22)],color="#50696d",linewidth=1.3)
    for level in range(12):
        z=14.82+3.2*level
        trace(section,[(0,z),(121,z)],color="#95a6a8",linewidth=.52)
    trace(section,[(0,12.05),(30,10.7),(65,10.22),(95,7.92),(121,7.68)],color="#b87512",linewidth=1.5)
    section.text(67,3.3,"室内由 +10.62 m 起；主体屋面 +53.22 m；中央屋面 +56.32 m，待实测",fontsize=8)
    fig.savefig(output, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "骨架同坐标叠图.png")
    opts = parser.parse_args()
    main(opts.root, opts.output)


