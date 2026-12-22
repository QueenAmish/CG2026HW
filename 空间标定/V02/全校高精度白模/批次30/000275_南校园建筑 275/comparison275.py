"""Lay out the same-camera comparison, with the reference photograph only in private review."""

from PIL import Image, ImageDraw, ImageFont, ImageOps

from basis275 import HERE


SYSTEM_FONT = "C:/Windows/Fonts/Deng.ttf"
SYSTEM_BOLD = "C:/Windows/Fonts/Dengb.ttf"
PLAIN = "#293e47"
AUXILIARY = "#5f747b"
SCENE = HERE / "visual"
PRIVATE = HERE / "私有取证"


def font(size, bold=False):
    return ImageFont.truetype(SYSTEM_BOLD if bold else SYSTEM_FONT, size)


def side_by_side(left, right, heading, labels, note, output):
    width, height = 1708, 645
    card_w, card_h = 804, 453
    canvas = Image.new("RGB", (width, height), "#f3f5f4")
    d = ImageDraw.Draw(canvas)
    d.text((42, 28), heading, font=font(38, True), fill=PLAIN)
    for i, path in enumerate((left, right)):
        x = 42 + i * 818
        d.text((x, 86), labels[i], font=font(22, True), fill=AUXILIARY)
        image = ImageOps.fit(Image.open(path).convert("RGB"), (card_w, card_h), Image.Resampling.LANCZOS)
        canvas.paste(image, (x, 122))
    d.line((42, 599, 1666, 599), fill="#becac9", width=2)
    d.text((42, 610), note, font=font(21), fill=AUXILIARY)
    canvas.save(output, optimize=True)


def main():
    side_by_side(SCENE / "baseline.png", SCENE / "matched_white.png", "园东路 · 对街商铺同机位对照",
                 ("R18.8 保存体块", "B30-275-R01 两层商业白模"),
                 "同一 V01 世界坐标、同一相机与裁取地面。两层实景判读依据为 2019 照片和 2023 走拍。",
                 SCENE / "对街同机位对照.png")
    reference = HERE.parent / "000133_南校园建筑 133" / "私有取证" / "w23_night_460.50.jpg"
    model = SCENE / "scene_reference_dusk.png"
    if reference.is_file() and model.is_file():
        side_by_side(reference, model, "园东路 · 实景与新场景立面对照",
                     ("2023 走拍 07:40.5 · 私有取证", "保存模型 · 对街机位估计"),
                     "对齐晨光文具、蓝牌店面和中段楼梯。相机近似，街道使用截取的工程地面。",
                     PRIVATE / "地面原片与新模型对照.png")


if __name__ == "__main__":
    main()
