"""Build visual comparisons and track plots from the saved R09 readback."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.patches import Polygon
import numpy as np
from shapely.geometry import shape

from 准备基线 import ROOT, read, sha, write


OUTPUT = ROOT / "预览"
FONT = Path("C:/Windows/Fonts/msyh.ttc")
BACKGROUND = "#F5F6F3"
INK = "#263832"
BLUE = "#28627A"
RUST = "#9D4A2C"


def spread(images, height, title, subtitle, rows):
    width = images[rows[0][0]]["size"][0]
    gutter = 20
    canvas = Image.new("RGB", (2 * width + 2 * 22 + gutter, height), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    right = 22 + width + gutter
    large, small = ImageFont.truetype(str(FONT), 35), ImageFont.truetype(str(FONT), 22)
    draw.text((22,17),title,fill=INK,font=large)
    draw.text((22,70),subtitle,fill=INK,font=small)
    draw.text((22,112),"R08  基线",fill=INK,font=small)
    draw.text((right,112),"R09  接合",fill=INK,font=small)
    inputs = []
    y = 148
    for left_name, right_name, caption in rows:
        for x, name in ((22,left_name),(right,right_name)):
            path = OUTPUT / f"{name}.png"
            if sha(path) != images[name]["sha256"]:
                raise ValueError(f"原始比较帧指纹不符 {name}")
            with Image.open(path) as image:
                canvas.paste(image,(x,y))
            inputs.append(name)
        y += images[left_name]["size"][1]
        draw.text((22,y+11),caption,fill=INK,font=small)
        y += 51
    return canvas, inputs


def polygons(geometry):
    if geometry.geom_type == "Polygon":
        yield geometry
    else:
        for item in getattr(geometry,"geoms",()):
            yield from polygons(item)


def map_tracks(audit):
    geography = read(ROOT / "冻结空间索引.json")
    figure, ax = plt.subplots(figsize=(12.5,12.5),layout="constrained")
    figure.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)
    for poly in polygons(shape(geography["terrain_clip_local_xy"])):
        ax.add_patch(Polygon(poly.exterior.coords,facecolor="#EBEEE8",edgecolor="#929B91",lw=.85))
    detailed = {p["part_id"] for p in read(ROOT / "建筑装配清单.json")["detailed"]}
    for row in geography["mass_outlines"]:
        for poly in polygons(shape(row["shape"])):
            ax.add_patch(Polygon(poly.exterior.coords,facecolor="#A2ADA6" if row["part_id"] in detailed else "#D6DCD4",
                                 edgecolor="none",alpha=.93))
            for hole in poly.interiors:
                ax.add_patch(Polygon(hole.coords,facecolor="#EBEEE8",edgecolor="none"))
    for row in geography["water"]:
        for poly in polygons(shape(row["geometry_local"])):
            ax.add_patch(Polygon(poly.exterior.coords,facecolor="#B9DADC",edgecolor="none"))
    for row in geography["roads"]:
        geom = shape(row["geometry_local"])
        for line in getattr(geom,"geoms",(geom,)):
            if line.geom_type=="LineString":
                ax.plot(*line.xy,color="#ABB3AB",lw=.56,alpha=.75)
    text_positions = {"axis_west":(-50,420),"library_west":(255,105),"lqt_east":(-90,-160),"life_east":(-34,-580),
                      "life_north":(-266,-471),"teaching_east":(241,266),"philosophy":(225,-305)}
    labels = {"axis_west":"中轴西道至北湖","library_west":"图书馆西门","lqt_east":"梁銶琚堂东门",
              "life_east":"生命科学楼东侧","life_north":"生命科学楼北侧","teaching_east":"一教东门","philosophy":"哲学楼入口"}
    for route in audit["routes"]:
        points = np.asarray([p["xy"] for p in route["samples"]])
        color = BLUE if route["id"] in {"axis_west","library_west"} else RUST
        ax.plot(*points.T,color=color,lw=2.7,solid_capstyle="round")
        target = points[len(points)//2]
        ax.scatter(*target,s=10,color=color,zorder=5)
        ax.annotate(labels[route["id"]],target,text_positions[route["id"]],fontsize=10.5,color=INK,
                    arrowprops={"arrowstyle":"-","color":color,"alpha":.84},
                    bbox={"boxstyle":"round,pad=.24","fc":BACKGROUND,"ec":"none","alpha":.92})
    mainline = read(ROOT / "中轴主线保存版复核.json")
    for section in mainline["sections"]:
        points = np.asarray([p["xy"] for p in section["samples"]])
        color = "#0D644C" if section["chain"] == "main" else "#7A488E"
        ax.plot(*points.T,color=color,lw=3.5,solid_capstyle="round")
    ax.annotate("图书馆西门大厅至一教 201", (111,177),(-174,212),fontsize=11,color="#0D644C",
                arrowprops={"arrowstyle":"->","color":"#0D644C"},bbox={"facecolor":BACKGROUND,"edgecolor":"none"})
    ax.set(xlim=(-420,570),ylim=(-645,581),aspect="equal",xlabel="局部东向坐标（m）",ylabel="局部北向坐标（m）")
    ax.set_title("R09 核心区步行复验位置",loc="left",fontsize=18,color=INK)
    ax.annotate("北",(516,544),(516,501),ha="center",color=INK,
                arrowprops={"arrowstyle":"-|>","color":INK,"lw":1.2})
    ax.spines[["top","right"]].set_visible(False)
    figure.savefig(OUTPUT / "核心区步行验收索引.png",dpi=150)
    plt.close(figure)


def profiles(audit):
    fig, axes = plt.subplots(4,2,figsize=(13,12),layout="constrained")
    fig.patch.set_facecolor(BACKGROUND)
    for ax, path in zip(axes.flat,audit["routes"]):
        distance = [row["station_m"] for row in path["samples"]]
        before = [row["prior_guide_z"] for row in path["samples"]]
        surface = [row["visible_feet_z"][1] for row in path["samples"]]
        ax.plot(distance,before,color="#A7AFB0",lw=1.,label="路线原参考标高")
        ax.plot(distance,surface,color=BLUE,lw=1.8,label="R09 行走面回读")
        for flag in path["flags"]:
            ax.axvline(flag["station_m"],lw=.8,color=RUST,alpha=.3)
        ax.set(title=path["title"],xlabel="沿程距离（m）",ylabel="项目显示 Z（m）")
        ax.grid(axis="y",color="#E7EBE7",lw=.7)
        ax.spines[["top","right"]].set_visible(False)
    axes.flat[-1].axis("off")
    axes.flat[-1].text(.08,.6,"沿程用实际保存网格回读。\n保留的台阶可在曲线上逐级辨认。\n显示高程沿用 EGM2008 项目基准。",fontsize=12,color=INK,transform=axes.flat[-1].transAxes,linespacing=1.8)
    axes.flat[0].legend(loc="upper right",frameon=False,fontsize=8)
    fig.suptitle("R09 校道和建筑入口行走面剖面",fontsize=17,color=INK)
    fig.savefig(OUTPUT / "步行纵断面.png",dpi=145)
    plt.close(fig)


def main():
    font_manager.fontManager.addfont(str(FONT))
    plt.rcParams.update({"font.family":font_manager.FontProperties(fname=FONT).get_name(),"axes.unicode_minus":False})
    audit = read(ROOT / "R09保存版复核.json")
    if not audit["passed"]:
        raise ValueError("仅在最终场景回读通过后制图")
    old = read(OUTPUT / "R08对照预览.json")
    new = read(OUTPUT / "R09对照预览.json")
    if new["blend_sha256"] != audit["blend_sha256"]:
        raise ValueError("同机位 R09 图与经验证保存版不同")
    images = {**old["images"], **new["images"]}
    compare = {
        "梁銶琚堂东门前后对照": ("梁銶琚堂东门铺地与台阶", "同机位斜俯及眼高视图。范围保持原有石铺装和台阶。",
                              [("梁銶琚堂铺地斜俯","草地曾切入成片铺石。R09 恢复原铺石轮廓及其承托。"),
                               ("梁銶琚堂东门","由校道看东门，宽阶、柱廊与门前铺地连续可辨。")]),
        "一教东门接合复核": ("第一教学楼东门与相邻建筑", "两版均用完整场景中的建筑和地面，在同一投影下对照。",
                          [("第一教学楼东门","沿原光轴后移 65 m，邻楼保持完整。"),
                           ("一教东门眼高","从进门步行线上看踏步、平台和门厅。"),
                           ("一教东门顶视","核对原试显薄面的位置及铺地边缘。")]),
        "核心区入口前后对照": ("生命科学楼、第一教学楼与哲学楼入口", "全部视图由 R08 与 R09 保存网格以相同机位重出。",
                             [("生命科学楼东侧引道","沿原引道与门廊台阶调整脚下的连续地表。"),
                              ("生命科学楼北侧引道","保留北门既有石阶和栏杆。"),
                              ("第一教学楼东门","裁接侵入进门范围的相邻试显场地面。"),
                              ("哲学楼入口","保留原引道、石板和可辨分缝。")]),
    }
    manifest = {}
    for name, (title, subtitle, pairs) in compare.items():
        rows = [(f"R08_{key}",f"R09_{key}",caption) for key,caption in pairs]
        canvas, inputs = spread(images, 148+len(rows)*806, title, subtitle, rows)
        path = OUTPUT / f"{name}.png"
        canvas.save(path)
        manifest[name] = {"sha256":sha(path),"images":inputs}
    map_tracks(audit)
    profiles(audit)
    for name in ("核心区步行验收索引","步行纵断面"):
        manifest[name] = {"sha256": sha(OUTPUT / f"{name}.png"), "audit_sha256": sha(ROOT / "R09保存版复核.json")}
    view_data = read(OUTPUT / "R09主线预览.json")
    keys = ["图书馆西门大厅","图书馆西侧台阶","逸仙路东侧","一教西门","一教西廊","一教201教室"]
    board = Image.new("RGB",(2220,2246),BACKGROUND)
    draw = ImageDraw.Draw(board)
    draw.text((20,18),"图书馆西门大厅至第一教学楼 201 教室",font=ImageFont.truetype(str(FONT),34),fill=INK)
    names = []
    for i, key in enumerate(keys):
        name = "R09主线_" + key
        shot = view_data["images"][name]
        x, y = 20+(i%2)*1100, 85 + (i//2)*720
        with Image.open(OUTPUT / f"{name}.png") as frame:
            board.paste(frame,(x,y))
        draw.text((x,y+681),f"{key}    第 {shot['frame']} 帧",fill=INK,font=ImageFont.truetype(str(FONT),21))
        names.append(name)
    board.save(OUTPUT / "中轴主线导览.png")
    manifest["中轴主线导览"] = {"sha256":sha(OUTPUT / "中轴主线导览.png"),"images":names}
    write(OUTPUT / "R09图组索引.json", {"blend_sha256": audit["blend_sha256"], "images": manifest})


if __name__ == "__main__":
    main()
