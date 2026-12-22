"""Arrange paired renders for 389. The compared images come from the two Blender saves."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


CAPTIONS = {
    "courtyard_photo":("西广场两翼与屋顶层", "SSSE-2023 图1 · CCGP-389-PLANS-2026"),
    "courtyard_opposite":("内庭对向", "ZWC-389-COURT · CCGP-389-PLANS-2026"),
    "courtyard_portal":("西门洞与大堂", "SSSE-2023 图2、图3 · CCGP-389-PLANS-2026"),
    "roof":("正投影顶视", "ORTHO-289 · SATELLITE-389-2017 · AERIAL-389-2024"),
    "106_back_to_front":("106 后排到前台", "CCGP-389-PLANS-2026 · SYSU-2023 第04节"),
    "506_meeting":("506 会议室", "SSSE-506-2024 · ZWC-2026"),
    "courtyard_entry":("雨篷、玻璃门、台阶与坡道", "SYSU-2023 首图 · SSSE-2023 图2"),
    "interior":("106 阶梯讲学厅", "SYSU-2023 第04节 · SSSE-106-2025"),
    "102_classroom":("102 讲授课室", "SYSU-2023 第02节 · 第06节"),
    "213_seminar":("213 研讨课室", "SYSU-2023 第03节 · JWB-2026"),
    "305_drawing":("305 公共绘图室", "SYSU-2023 第05节"),
    "405_meeting":("405 会议室", "SSSE-405-2025 · ZWC-2026"),
}


def font(size):
    fonts=[Path("C:/Windows/Fonts/msyh.ttc"),Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")]
    return next((ImageFont.truetype(str(p),size) for p in fonts if p.exists()),ImageFont.load_default(size=size))


def make_sheets(source):
    for before in sorted((source/"before").glob("*.png")):
        name=before.stem
        after=source/"after"/before.name
        panes=[]
        for path in (before,after):
            with Image.open(path) as pic:
                tile=pic.convert("RGB")
                tile.thumbnail((1080,1035))
                panes.append(tile)
        assert panes[0].size==panes[1].size, (before,after)
        width,height=panes[0].size
        space=Image.new("RGB",(2*width+80,height+180),(236,238,239))
        d=ImageDraw.Draw(space)
        title, evidence=CAPTIONS[name]
        d.text((28,22),f"389 栋　{title}",font=font(31),fill=(42,48,50))
        for panel, x, label in zip(panes,[28,52+width],["退回版 R02", "重做版 R03"]):
            d.text((x,74),label,font=font(25),fill=(51,62,66))
            space.paste(panel,(x,113))
        d.text((28,height+130),f"同一机位、焦距与灰模灯光　　实景资料 {evidence}",font=font(22),fill=(51,64,69))
        space.save(source/f"{name}_compare.png",optimize=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison_directory",type=Path)
    make_sheets(parser.parse_args().comparison_directory)
