"""Register existing workstation-only imagery for evidence review. No network access."""

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform_bounds
from shapely.geometry import shape


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / 'M3-核心区步行接合R09'
ORIGIN = (734809.8384190148, 2556389.1946327644)
MERCATOR_HALF = 20037508.342789244


def inventory(root):
    rows = {}
    sources = sorted(root.rglob('影像_*.jpg')) + sorted(root.rglob('esri-*.jpg'))
    for path in sources:
        if path.name.startswith('影像_'):
            match = re.fullmatch(r'影像_(\d+)_(\d+)\.jpg', path.name)
            if not match or not any('航片取证' in p or '滨江取证' in p or p == '影像' for p in path.parts):
                continue
            y, x = map(int, match.groups())
            z = 19
        else:
            match = re.fullmatch(r'esri-(18|19|20)-(\d+)-(\d+)\.jpg', path.name)
            if not match:
                continue
            z, a, b = map(int, match.groups())
            x, y = max(a, b), min(a, b)
        rows.setdefault((z, x, y), path)
    return rows


def tile_bounds(z, x, y):
    side = 2 * MERCATOR_HALF / (1 << z)
    return (x * side - MERCATOR_HALF, MERCATOR_HALF - (y + 1) * side,
            (x + 1) * side - MERCATOR_HALF, MERCATOR_HALF - y * side)


def plot(bounds, pitch, output):
    x0, y0, x1, y1 = bounds
    width = int(np.ceil((x1 - x0) / pitch))
    height = int(np.ceil((y1 - y0) / pitch))
    e0, n0, e1, n1 = [a + o for a, o in zip(bounds, ORIGIN * 2)]
    warp = from_bounds(e0, n0, e1, n1, width, height)
    mosaic = np.zeros((4, height, width), np.uint8)
    tiles = []
    missing_tiles = []
    covered = np.zeros((height, width), bool)
    for (z, x, y), path in sorted(inventory(V02).items()):
        box = tile_bounds(z, x, y)
        l, s, r, n = transform_bounds('EPSG:3857', 'EPSG:32649', *box)
        if l > e1 or r < e0 or s > n1 or n < n0:
            continue
        with Image.open(path) as src:
            channels = np.asarray(src.convert('RGBA')).transpose(2, 0, 1)
        tile_id = dict(z=z, x=x, y=y, input=path.relative_to(V02).as_posix())
        with path.open('rb') as stream:
            tile_id['sha256'] = hashlib.file_digest(stream, 'sha256').hexdigest()
        if np.mean(np.all(channels[:3] == 204, axis=0)) > 0.88:
            missing_tiles.append(tile_id)
            continue
        tile = np.zeros_like(mosaic)
        reproject(channels, tile, src_crs='EPSG:3857',
                  src_transform=from_bounds(*box, channels.shape[2], channels.shape[1]),
                  dst_crs='EPSG:32649', dst_transform=warp, dst_alpha=4,
                  resampling=Resampling.bilinear)
        valid = tile[3] > 0
        mosaic[:, valid] = tile[:, valid]
        covered |= valid
        tiles.append(tile_id)

    output.mkdir(parents=True, exist_ok=True)
    registered = Image.fromarray(mosaic.transpose(1, 2, 0)).convert('RGBA')
    registered.save(output / '正射_工作站.png')
    base = Image.new('RGBA', registered.size, (236, 232, 222, 255))
    base.alpha_composite(registered)
    strokes = Image.new('RGBA', registered.size)
    artist = ImageDraw.Draw(strokes)

    def pixels(coords):
        return [((x - x0) * width / (x1 - x0), (y1 - y) * height / (y1 - y0))
                for x, y in coords]

    def outline(g, color, line_width=1):
        if g.geom_type == 'Polygon':
            artist.line(pixels(g.exterior.coords), fill=color, width=line_width)
        elif g.geom_type == 'LineString':
            artist.line(pixels(g.coords), fill=color, width=line_width)
        else:
            for part in g.geoms:
                outline(part, color, line_width)

    def load(name):
        return json.loads((R09 / name).read_text(encoding='utf-8-sig'))

    index = load('冻结空间索引.json')
    ids = {b['part_id'] for b in load('建筑装配清单.json')['detailed']}
    for item in index['roads']:
        outline(shape(item['geometry_local']), (235, 215, 150, 145))
    for item in index['open_areas']:
        outline(shape(item['geometry_local']), (184, 229, 134, 170))
    for item in index['water']:
        outline(shape(item['geometry_local']), (100, 225, 250, 225), 2)
    for item in index['mass_outlines']:
        polygon = shape(item['shape'])
        if item['part_id'] in ids:
            outline(polygon, (255, 204, 168, 230), 2)
            if polygon.area > 150:
                p = polygon.centroid
                artist.text(pixels([(p.x, p.y)])[0], item['part_id'][-3:], anchor='mm',
                            fill='white', stroke_width=1, stroke_fill=(35, 41, 39, 205))
        else:
            outline(polygon, (215, 211, 196, 115))
    for x in range(int(np.ceil(x0 / 100)) * 100, int(x1), 100):
        artist.line(pixels([(x, y0), (x, y1)]), fill=(255, 255, 255, 58))
        artist.text(pixels([(x, y1 - 9)])[0], str(x), anchor='mt', fill=(240, 240, 240, 255),
                    stroke_width=1, stroke_fill=(28, 45, 42, 215))
    for y in range(int(np.ceil(y0 / 100)) * 100, int(y1), 100):
        artist.line(pixels([(x0, y), (x1, y)]), fill=(255, 255, 255, 58))
        artist.text(pixels([(x0 + 8, y)])[0], str(y), anchor='lm', fill=(240, 240, 240, 255),
                    stroke_width=1, stroke_fill=(28, 45, 42, 215))
    base.alpha_composite(strokes)
    base.convert('RGB').save(output / '正射与白模_工作站.jpg', quality=91)
    (output / '正射拼接索引.json').write_text(json.dumps(dict(
        source='Esri World Imagery', capture_dates=None, distribution='workstation',
        bounds_local_xy_m=bounds, crs='EPSG:32649', pixel_size_xy_m=[warp.a, -warp.e],
        tile_count=len(tiles), area_covered_fraction=round(float(covered.mean()), 5),
        tiles=tiles, unavailable_placeholders=missing_tiles
    ), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--bounds', type=float, nargs=4, default=(-845, -650, 845, 650))
    cli.add_argument('--pixel', type=float, default=1.0)
    cli.add_argument('--output', type=Path, default=HERE / '本机正射取证')
    args = cli.parse_args()
    plot(args.bounds, args.pixel, args.output)


if __name__ == '__main__':
    main()
