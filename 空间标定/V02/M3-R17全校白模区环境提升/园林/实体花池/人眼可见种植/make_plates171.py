"""Build the four matched entry comparisons and the complete per-bed image sheet."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
SOURCE = HERE / '同机位与逐池'
PARTS = (('000289', '二教'), ('000051', '荣光堂'), ('000287', '善思堂'), ('000292', '三教'))
KEYS = {'000289': 'N14', '000051': '拱窗下砖槽', '000287': '回廊内侧种植岛', '000292': '第三教学楼北侧花池'}


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', size)


def image_at(page, path, location, size):
    with Image.open(path) as file:
        picture = file.convert('RGB').resize(size, Image.Resampling.LANCZOS)
    page.paste(picture, location)


def green_area(path, bounds):
    with Image.open(path) as file:
        image = file.convert('RGB')
        coords = [round(a * b) for a, b in zip(bounds, (image.width, image.height, image.width, image.height))]
        colour = np.asarray(image.crop(coords), dtype=float) / 255.
    r, g, b = colour.transpose(2, 0, 1)
    return int(((g - r > .013) & (g - b > .022)).sum())


def main():
    base = json.loads((HERE.parent / '实体花池种植定位.json').read_text(encoding='utf-8'))
    front = Image.new('RGB', (1440, 100 + 485 * len(PARTS)), '#f2f4ef')
    label = ImageDraw.Draw(front)
    label.text((20, 14), '南校园 R17.1 花池 · 入口同机位', font=font(30), fill='#253128')
    label.text((20, 66), '原贴地叶层', font=font(19), fill='#3b5140')
    label.text((725, 66), '加入成株', font=font(19), fill='#3b5140')
    n14 = None
    for idx, (code, building) in enumerate(PARTS):
        y = 99 + idx * 485
        key = KEYS[code]
        label.text((20, y), f'{building}   {key}', font=font(22), fill='#28372c')
        old_path = SOURCE / code / f'{key}_旧叶层.png'
        through = SOURCE / code / f'{key}_成株.png'
        image_at(front, old_path, (20, y + 34), (690, 431))
        image_at(front, through, (725, y + 34), (690, 431))
        if code == '000289':
            bounds = (.218, .437, .439, .582)
            n14 = {'view': key, 'display_roi_normalized': bounds,
                   'old_green_pixels': green_area(old_path, bounds), 'new_green_pixels': green_area(through, bounds)}
    front.save(HERE / '四处花池入口同机位.png', optimize=True)
    collection = Image.new('RGB', (1440, 85 + 260 * 4), '#f2f4ef')
    labels = ImageDraw.Draw(collection)
    labels.text((20, 14), '成株叶层 · 16 池逐池回看', font=font(31), fill='#253128')
    names = dict(PARTS)
    for i, row in enumerate(base['beds']):
        x = 20 + 356 * (i % 4)
        y = 80 + 260 * (i // 4)
        slot = row['id'].rsplit('/', 1)[1]
        name = names[row['part']]
        labels.text((x, y), f'{name} {slot}', font=font(18), fill='#263429')
        image_at(collection, SOURCE / row['part'] / f'逐池_{slot}_成株.png', (x, y+24), (339, 230))
    collection.save(HERE / '16池成株逐池复核.png', optimize=True)
    (HERE / 'N14成株可见像素.json').write_text(json.dumps(n14, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
