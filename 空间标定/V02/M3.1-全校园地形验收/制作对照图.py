"""Lay out unchanged PNG renders at the same resolution for visual inspection."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from 准备装配 import sha, write


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "预览"
MARGIN = 30
GAP = 20
BACKGROUND = "#F5F6F3"
INK = "#22332D"
SECONDARY = "#455A51"
FONT = Path("C:/Windows/Fonts/msyh.ttc")


def load(name):
    with Image.open(OUTPUT / f"{name}.png") as source:
        return source.convert("RGB")


def write_image(image, name, inputs, manifest):
    path = OUTPUT / f"{name}.png"
    image.save(path)
    manifest[name] = {"sha256": sha(path), "size": list(image.size), "inputs": inputs}


def spread(name, title, description, rows, manifest):
    images = [(load(left), load(right), label) for left, right, label in rows]
    if any(left.size != right.size for left, right, _ in images):
        raise ValueError("前后机位的像素尺寸不同")
    width = images[0][0].width
    height = 172 + sum(left.height + 53 for left, _, _ in images)
    board = Image.new("RGB", (2 * (width + MARGIN) + GAP, height), BACKGROUND)
    draw = ImageDraw.Draw(board)
    title_font = ImageFont.truetype(str(FONT), 38)
    label_font = ImageFont.truetype(str(FONT), 26)
    small_font = ImageFont.truetype(str(FONT), 23)
    draw.text((MARGIN, 22), title, font=title_font, fill=INK)
    draw.text((MARGIN, 78), description, font=small_font, fill=SECONDARY)
    right_x = MARGIN + width + GAP
    draw.text((MARGIN, 122), "R06  基线", font=label_font, fill=INK)
    draw.text((right_x, 122), "R08  地形接合", font=label_font, fill=INK)
    top = 165
    for left, right, label in images:
        board.paste(left, (MARGIN, top))
        board.paste(right, (right_x, top))
        draw.text((MARGIN, top + left.height + 9), label, font=small_font, fill=SECONDARY)
        top += left.height + 53
    names = [item for left, right, _ in rows for item in (left, right)]
    write_image(board, name, names, manifest)


def mosaic(manifest):
    names = [f"北向分块_{i}_{j}" for i in range(3) for j in range(4)]
    board = Image.new("RGB", (2700, 2070))
    for i, name in enumerate(names):
        image = load(name)
        if image.size != (675, 690):
            raise ValueError(f"全校正射瓦片尺寸不正确 {name}")
        board.paste(image, (i % 4 * 675, i // 4 * 690))
    write_image(board, "全校正射_R08", names, manifest)


def main():
    manifest = {}
    spread("图书馆草坡对照", "南校园图书馆西门与两侧草坡",
           "前后采用同一机位与保存网格，停用植被以看清路缘和坡脚。",
           [("R06_图书馆西门", "R08_图书馆西门", "门轴附近眼高视图，可核对双跑台阶、进馆砖道和两侧草坡。"),
            ("R06_图书馆场地", "R08_图书馆场地", "场地斜俯视图，可核对草坡沿柱廊展开及坡脚与横向校道衔接。")], manifest)
    spread("学人馆白斑对照", "学人馆场地白斑复核",
           "两张图采用相同的北向正射机位、相同比例和同一白模建筑。",
           [("R06_学人馆正射", "R08_学人馆正射", "沿楼周边的重复显示地面已合入连续地表，东侧方形进馆铺面继续可见。")], manifest)
    spread("园东路面层对照", "园东路穿过球场边缘的沥青连续性",
           "前后沿用同一高程与道路走向，以正射图和眼高图复验。",
           [("R06_园东路正射", "R08_园东路正射", "球场覆盖范围从车道上扣除，灰色沥青在两个既有路段之间连续。"),
            ("R06_园东路眼高", "R08_园东路眼高", "两侧道路接续采用原地表标高，支路在与原路相交处保留。")], manifest)
    mosaic(manifest)
    write(OUTPUT / "R08图组索引.json", {"images": manifest})


if __name__ == "__main__":
    main()
