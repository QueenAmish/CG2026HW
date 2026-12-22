"""Lay out six same-camera saved-model images into one shareable comparison."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def board(before, after, output):
    views = (("cabin_west.png", "西梯轿厢"),
             ("cabin_east.png", "东梯轿厢"),
             ("cabin_west_control.png", "西梯控制件近景"))
    width, height = 1460, 1960
    image = Image.new("RGB", (width, height), (237, 238, 233))
    draw = ImageDraw.Draw(image)
    font_path = "C:/Windows/Fonts/msyh.ttc"
    title = ImageFont.truetype(font_path, 39)
    label = ImageFont.truetype(font_path, 24)
    detail = ImageFont.truetype(font_path, 20)
    draw.text((34, 22), "168 栋｜东、西轿厢同机位", font=title, fill=(37, 42, 41))
    draw.text((36, 87), "上一轮保存件", font=label, fill=(54, 61, 58))
    draw.text((750, 87), "2026 更换方案候选", font=label, fill=(54, 61, 58))
    for i, (key, name) in enumerate(views):
        top = 125 + i * 610
        for folder, left in ((before, 34), (after, 750)):
            with Image.open(folder / key) as drawing:
                image.paste(ImageOps.contain(drawing.convert("RGB"), (676, 545),
                                             Image.Resampling.LANCZOS), (left, top))
        draw.text((36, top + 553), name, font=detail, fill=(63, 68, 66))
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, quality=88, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    board(args.before, args.after, args.output)

