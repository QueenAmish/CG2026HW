"""Collect the three static same-camera checks and record visible green coverage."""

from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
STILLS = HERE / '岸线同机位R3'
FONT = 'C:/Windows/Fonts/msyh.ttc'
FONTS = {s: ImageFont.truetype(FONT, s) for s in (21, 23, 30, 39)}
ROIS = {'R03': (.0, .36, 1., .60), 'E07': (.0, .18, .75, .46), 'T01': (.0, .0, .44, .23)}
CAPTIONS = {'R03': 'R03 石栏方位推定',
            'E07': 'E07 对岸与旧球场边缘',
            'T01': 'T01 东南林下与北岸'}


def checked(case):
    report = json.loads((STILLS / f'{case}.json').read_text(encoding='utf-8'))
    result, cover = [], []
    for flag in ('改前', '改后'):
        evidence = report['images'][flag]
        path = STILLS / evidence['file']
        with path.open('rb') as handle:
            if hashlib.file_digest(handle, 'sha256').hexdigest() != evidence['sha256']:
                raise ValueError(path)
        object_image = Image.open(path).convert('RGB')
        frame = np.asarray(object_image).astype('float32')
        h, w = frame.shape[:2]
        x0, y0, x1, y1 = ROIS[case]
        patch = frame[round(y0*h):round(y1*h), round(x0*w):round(x1*w)]
        red, green, blue = np.moveaxis(patch, 2, 0)
        foliage = (green >= red + 2) & (green >= blue + 3) & (green <= 204)
        cover.append(float(np.mean(foliage)))
        result.append(object_image)
    return result, cover


def main():
    photo, quality = {}, {}
    for key in CAPTIONS:
        photo[key], cover = checked(key)
        quality[key] = {'fraction_green_roi_before': cover[0], 'fraction_green_roi_after': cover[1], 'roi': ROIS[key]}

    back = '#f2f0e8'
    main = '#1e2e27'
    second = '#4b5b54'
    sheet = Image.new('RGB', (1552, 1080), back)
    draw = ImageDraw.Draw(sheet)
    draw.text((36, 23), '园东湖岸树群同机位核验', font=FONTS[39], fill=main)
    draw.text((38, 86), '同一签版园东湖底库、相机与光照。右列显示新增乔木、棕榈和大灌。', font=FONTS[23], fill=second)

    left = 36
    draw.text((left, 141), CAPTIONS['R03'], font=FONTS[30], fill=main)
    for index, image in enumerate(photo['R03']):
        x = left + index * 305
        draw.text((x, 192), ('现有树群', '增补树群')[index], font=FONTS[21], fill=second)
        sheet.paste(image.resize((289, 514), Image.Resampling.LANCZOS), (x, 222))
    draw.text((left, 763), '原片可见的左岸羽叶、远岸乔灌和两端近冠。', font=FONTS[23], fill=main)
    draw.text((left, 811), '石栏构造来自 R03，单株的具体位置为推定。', font=FONTS[21], fill=second)

    first = 669
    for n, key in enumerate(('E07', 'T01')):
        y = 142 + n * 510
        draw.text((first, y), CAPTIONS[key], font=FONTS[30], fill=main)
        for index, image in enumerate(photo[key]):
            x = first + index * 428
            draw.text((x, y + 52), ('现有树群', '增补树群')[index], font=FONTS[21], fill=second)
            sheet.paste(image.resize((412, 258), Image.Resampling.LANCZOS), (x, y + 89))
        actual = ('保留球场与通路，西岸从疏树行过渡到有起伏的林缘。' if key == 'E07'
                  else '保留主水面对曲廊的视线，远岸冠层及倒影更连续。')
        draw.text((first, y + 379), actual, font=FONTS[21], fill=second)
    sheet.save(HERE / '园东湖岸上木同机位.png', optimize=True)
    (HERE / '园东湖影像复验.json').write_text(json.dumps({'record': quality,
        'meaning': 'RGB green pixel selection compares visual gaps within a fixed crop. It is not a measured canopy-cover percentage.'},
        ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
