"""Assemble matched stills and report image statistics in fixed review windows."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
FIRST = HERE / '同机位'
FINAL = HERE / '定稿同机位'
VIEWS = {
    'E07': ('园东湖东南岸', (.297, .244, .763, .419)),
    'E04': ('园东湖临水邻视角', (.336, .198, .852, .394)),
    'H06': ('黑石屋西侧', (.016, .014, .967, .465)),
    'H06_根颈': ('黑石屋老榕根颈', (.139, .264, .826, .929)),
    'C01': ('政管学院南庭', (.026, .016, .974, .523)),
    'C01_枝下': ('政管学院南庭 · 侧向阴天', (.031, .013, .97, .668)),
    'W01': ('西区餐厅南庭', (.03, .003, .966, .418)),
}


def image_stats(path, fraction):
    with Image.open(path) as source:
        w, h = source.size
        x0, y0, x1, y1 = fraction
        region = source.convert('RGB').crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
        rgb = np.asarray(region, dtype=float) / 255.
    luma = rgb @ np.array([.2126, .7152, .0722])
    r, g, b = rgb.transpose((2, 0, 1))
    green = (g - r > .012) & (g - b > .026)
    return {'roi_px': [round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)],
            'very_dark_percent': round(100 * np.mean(luma < .045), 2),
            'green_difference_percent': round(100 * np.mean(green), 2),
            'luma_p15_p50_p85_display': [round(float(q), 3) for q in np.quantile(luma, (.15, .5, .85))]}


def set_font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', size)


def main():
    included = [key for key in VIEWS if (FINAL / (key + '.json')).is_file() and
                (FINAL / (key + '_改前.png')).is_file() and (FINAL / (key + '_改后.png')).is_file()]
    width, gutter, row_h, header = 1320, 20, 425, 116
    board = Image.new('RGB', (width, header + row_h * len(included) + gutter), '#edf0ed')
    paint = ImageDraw.Draw(board)
    paint.text((gutter, 14), '南校园 R17.1 乔木同机位复核', font=set_font(30), fill='#202823')
    paint.text((gutter, 66), '原场景', font=set_font(21), fill='#38473b')
    paint.text((width // 2 + 4, 66), '乔木精修', font=set_font(21), fill='#38473b')
    notes = {}
    for at, key in enumerate(included):
        label, check = VIEWS[key]
        y = header + at * row_h
        paint.text((gutter, y), f'{key}   {label}', font=set_font(20), fill='#25362a')
        record = json.loads((FINAL / (key + '.json')).read_text(encoding='utf-8'))
        files = {'改前': FINAL / (key + '_改前.png'), '改后': FINAL / (key + '_改后.png')}
        first_alt = FIRST / (key + '_改后.png')
        values = {name: image_stats(path, check) for name, path in files.items()}
        if first_alt.is_file():
            values['首轮'] = image_stats(first_alt, check)
        notes[key] = {'images_sha256': record['frames'], 'window_kind': 'display-space comparison window',
                      'measurements': values, 'source_sha256': record['source_sha256']}
        for i, path in enumerate(files.values()):
            with Image.open(path) as source:
                tile = source.convert('RGB').resize((630, 394), Image.Resampling.LANCZOS)
            board.paste(tile, (gutter + (640 if i else 0), y + 27))
    if included:
        board.save(HERE / '乔木定稿同机位对照.png', optimize=True)
        (HERE / '同机位影像统计.json').write_text(json.dumps(notes, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
