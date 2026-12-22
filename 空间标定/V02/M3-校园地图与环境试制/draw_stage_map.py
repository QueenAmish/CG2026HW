"""Make a legible coverage and pilot-route chart from the same assembled IDs."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, box, shape

from compose_terrain import HERE, PROJECT, curve_parts, load


COLORS = {"bg": "#f6f4ee", "ground": "#ebece0", "plant": "#d8dfcb", "water": "#9dbfc9", "road": "#fcfbf7",
          "body": "#baafa1", "detail": "#17605f", "outline": "#a5ad9d", "pilot": "#a85326", "ink": "#173536"}


def polygons(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "Polygon":
        yield geometry
    else:
        for child in getattr(geometry, "geoms", ()):
            yield from polygons(child)


def draw_map(root, project):
    fonts = Path("C:/Windows/Fonts")
    font = lambda size: ImageFont.truetype(str(fonts / "msyh.ttc"), size)
    bold = lambda size: ImageFont.truetype(str(fonts / "msyhbd.ttc"), size)
    image = Image.new("RGB", (1920, 1230), COLORS["bg"])
    pencil = ImageDraw.Draw(image)
    title = "中山大学南校园 · 白模与校园体量"
    pencil.text((57, 33), title, font=bold(52), fill=COLORS["ink"])
    ledger = load(root / "地图输入清单.json")
    pilot = load(root / "环境样段.json")
    asset_ids = {row["part_id"] for row in ledger["detailed"]}
    massing = load(project / "空间标定/V02/M2-全校园体量/校内空间数据.json")
    shore = shape(massing["terrain_clip_local_xy"])
    footprints = [(shape(row["shape"]), row["part_id"]) for row in massing["mass_outlines"]]
    water = [shape(row["geometry_local"]) for row in massing["water"]]
    open_space = [shape(row["geometry_local"]) for row in massing["open_areas"]]
    roads = [shape(row["geometry_local"]) for row in massing["roads"] if row["osm_id"] != "way/262345156"]
    route = LineString([item["foot_xyz_m"][:2] for item in pilot["stations"]])

    def map_panel(frame, geo, labels, zoom=False):
        px0, py0, px1, py1 = frame
        x0, y0, x1, y1 = geo.bounds
        scale = min((px1 - px0) / (x1 - x0), (py1 - py0) / (y1 - y0))
        width, height = (x1 - x0) * scale, (y1 - y0) * scale
        xorg, yorg = (px0 + px1 - width) / 2, (py0 + py1 + height) / 2

        def uv(xy):
            return xorg + (xy[0] - x0) * scale, yorg - (xy[1] - y0) * scale

        def shape_fill(geom, color, edge=None, line_width=1):
            for part in polygons(geom.intersection(geo)):
                coords = [uv(xy) for xy in part.exterior.coords]
                pencil.polygon(coords, fill=color)
                if edge:
                    pencil.line(coords, fill=edge, width=line_width)
                for hole in part.interiors:
                    pencil.polygon([uv(xy) for xy in hole.coords], fill=COLORS["ground"])

        shape_fill(shore, COLORS["ground"], COLORS["outline"], 2)
        for datum in open_space:
            shape_fill(datum, COLORS["plant"])
        for datum in roads:
            for fragment in curve_parts(datum.intersection(geo)):
                pencil.line([uv(xy) for xy in fragment.coords], fill=COLORS["road"], width=8 if zoom else 3)
        for datum in water:
            shape_fill(datum, COLORS["water"], "#82a8b4")
        for datum, identity in footprints:
            shape_fill(datum, COLORS["detail"] if identity in asset_ids else COLORS["body"], "#727e74", 1)
            if identity[-6:] in labels:
                spot = datum.representative_point()
                x, y = uv((spot.x, spot.y))
                text, dx, dy = labels[identity[-6:]]
                pencil.text((x + dx, y + dy), text, font=font(18), fill=COLORS["ink"], stroke_width=3,
                            stroke_fill=COLORS["bg"])
        for fragment in curve_parts(route.intersection(geo)):
            way = [uv(xy) for xy in fragment.coords]
            pencil.line(way, fill="#fbf9ef", width=10 if zoom else 7)
            pencil.line(way, fill=COLORS["pilot"], width=6 if zoom else 4)
            for a in (way[0], way[-1]):
                pencil.ellipse((a[0]-4,a[1]-4,a[0]+4,a[1]+4), fill=COLORS["pilot"])
        if zoom:
            for xy, text, offset in [((531.0,-96.0), "园东湖", (0,0)), ((622,-13), "亲新广场", (11,18)),
                                     ((601,-53), "园东路", (22,0)), ((588.6,-102), "沿湖铺面", (18,3))]:
                x, y = uv(xy)
                pencil.text((x + offset[0], y + offset[1]), text, font=font(18), fill=COLORS["ink"],
                            stroke_width=3, stroke_fill=COLORS["bg"])
        else:
            center = route.centroid
            x, y = uv((center.x, center.y))
            pencil.ellipse((x-15,y-15,x+15,y+15), outline=COLORS["pilot"], width=2)
        bar = 20 if zoom else 100
        x, y = px0 + 16, py1 - 10
        pencil.line((x,y,x+bar*scale,y), fill=COLORS["ink"], width=4)
        pencil.text((x,y+10),f"{bar} m",font=font(16),fill=COLORS["ink"])
        x, y = px1 - 24, py0 + 17
        pencil.line((x,y+32,x,y),fill=COLORS["ink"],width=3)
        pencil.polygon([(x,y-6),(x-7,y+7),(x+7,y+7)],fill=COLORS["ink"])
        pencil.text((x-8,y+35),"北",font=font(17),fill=COLORS["ink"])

    pencil.text((60, 113), f"高精度外观  {len(asset_ids)}　　体量  {len(ledger['massing_only_ids'])}　　V01 米制坐标",
                font=font(28), fill="#465d5a")
    main_bounds = box(*shore.bounds)
    left_labels = {"000288": ("南校园图书馆", -53, -22), "000003": ("格兰堂", -54, 18),
                   "000129": ("怀士堂", 11, 38), "000291": ("第一教学楼", -89, 0),
                   "000296": ("逸夫文化艺术中心", -120, 4), "000277": ("新体育馆", -50, -27),
                   "000278": ("松涛园", -39, 15), "000136": ("永芳堂", -32, -28)}
    map_panel((52, 199, 1184, 1110), main_bounds, left_labels)

    pencil.line((1196, 198, 1196, 1112), fill="#d4d8ce", width=2)
    pencil.text((1220, 207), "园东湖—亲新广场", font=bold(37), fill=COLORS["ink"])
    pencil.text((1223, 264), f"环境试制路线  {pilot['route_length_m']:.0f} m", font=font(25), fill=COLORS["ink"])
    map_panel((1220, 325, 1868, 939), box(489,-125,662,28),
              {"000295": ("熊德龙学生活动中心", -86, -7), "000064": ("116 栋宿舍", -39, -29)}, zoom=True)

    for index, (color, legend) in enumerate(((COLORS["detail"], "现有高精度白模"), (COLORS["body"], "校园体量"),
                                               (COLORS["pilot"], "步行样段"), (COLORS["water"], "现有水体"))):
        x, y = 1225 + 295 * (index % 2), 1024 + 42 * (index // 2)
        pencil.rounded_rectangle((x,y,x+30,y+20),radius=4,fill=color)
        pencil.text((x+42,y-5),legend,font=font(22),fill=COLORS["ink"])
    pencil.line((57,1157,1863,1157),fill="#d4d8ce",width=2)
    pencil.text((58,1176), "校园轮廓、道路和水体含 © OpenStreetMap contributors。在用细模按建筑部件 ID 对应。",
                font=font(19),fill="#425956")
    output=root / "预览"
    output.mkdir(exist_ok=True)
    image.save(output / "全校与样段索引.png")


def stitch_render(root):
    output = root / "预览"
    details = load(root / "地图输入清单.json")["detailed"]
    data = load(output / "分区出图-mosaic.json")
    represented = {part for view in data["maps"].values() for part in view["loaded_building_parts"]}
    if represented != {item["part_id"] for item in details}:
        raise ValueError("正射总览分区无法覆盖校园全部白模")
    result = Image.new("RGB", (1760, 1392))
    for row in range(3):
        for col in range(4):
            name = f"ortho_{row}_{col}"
            path = output / (name + ".png")
            with path.open("rb") as file:
                checksum = file_digest(file, "sha256").hexdigest()
            if checksum != data["maps"][name]["sha256"]:
                raise ValueError(f"分区图指纹不符 {name}")
            with Image.open(path) as tile:
                if tile.size != (440, 464):
                    raise ValueError(f"分区图尺寸不符 {name}")
                result.paste(tile.convert("RGB"), (440 * col, 464 * row))
    path = output / "全校三维正射.png"
    result.save(path)
    with path.open("rb") as file:
        sha = file_digest(file, "sha256").hexdigest()
    (output / "全校正射核验.json").write_text(json.dumps({"sha256": sha, "verified_tiles": 12,
        "detailed_parts_represented": len(represented), "world_bounds_m": [-880, -696, 880, 696],
        "metres_per_pixel": 1, "map_sha256": data["map_sha256"]}, ensure_ascii=False, indent=2) + "\n", "utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--root", type=Path, default=HERE)
    parser.add_argument("--assemble-mosaic", action="store_true")
    args = parser.parse_args()
    if args.assemble_mosaic:
        stitch_render(args.root)
    else:
        draw_map(args.root, args.project)
