"""Generate a distributable vector-derived plan and the matched 609 still sheet."""

import sys

sys.dont_write_bytecode = True

import matplotlib
matplotlib.use('Agg')
import matplotlib.font_manager as font_manager
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import shape

from w01_plan171 import CAMPUS, HERE, POLYGONS, REGISTRATION, Support, read


FONT = 'C:/Windows/Fonts/msyh.ttc'
FRAMES = HERE / '同向前后复验'


def paint_geom(ax, geometry, **kwargs):
    for fragment in (geometry.geoms if hasattr(geometry, 'geoms') else [geometry]):
        if fragment.geom_type == 'Polygon':
            ax.fill(*fragment.exterior.xy, **kwargs)
        elif fragment.geom_type == 'LineString':
            ax.plot(*fragment.xy, **kwargs)


def tracking_plan():
    font_manager.fontManager.addfont(FONT)
    prop = font_manager.FontProperties(fname=FONT)
    plt.rcParams['font.family'] = prop.get_name()
    plt.rcParams['axes.unicode_minus'] = False
    records = read(POLYGONS)['features']
    camera_info = read(REGISTRATION)
    growth = read(HERE / '餐厅林缘种植定位.json')
    additions = read(HERE / '609临湖两处阔叶冠定位.json')
    terrain = Support()
    fig, ax = plt.subplots(figsize=(10.4, 8.1), facecolor='#f3f4ef')
    ax.set_facecolor('#eeeee8')
    paint_geom(ax, terrain.projected('water'), color='#b6d6db', alpha=.93)
    paint_geom(ax, terrain.projected('hard'), color='#d9d5c6', alpha=.58)
    paint_geom(ax, shape(read(CAMPUS)['frozen_plan']), color='#787c76', alpha=.84)
    old_controls = {'photo_estimated_roof': ('#ca7753', .66), 'reference_overture': ('#ad7717', .19)}
    for entity in records:
        props = entity['properties']
        key = props['kind']
        if key == 'registered_road_axis':
            paint_geom(ax, shape(entity['geometry']), color='#647f94', linestyle='--', linewidth=1.7)
        elif key in old_controls:
            colour, darkness = old_controls[key]
            paint_geom(ax, shape(entity['geometry']), facecolor=colour, edgecolor=colour, alpha=darkness)
        elif key == 'existing_anchor_review' and props['role'] == 'tree_point_instances':
            x, y = props['xyz'][:2]
            ax.scatter(x, y, s=29, color='#9c4d30', marker='x', zorder=5)
    for plant in growth['planting']:
        x, y = plant['xyz'][:2]
        ax.scatter(x, y, s=17 if plant['id'].startswith('SHRUB') else 2.8, color='#326d4e', zorder=4)
    for row in additions['trees']:
        x, y = row['xyz_m'][:2]
        r = row['crown_radii_estimate_m'][0]
        ax.add_patch(plt.Circle((x, y), r, facecolor='#57824e', edgecolor='#3f693a', alpha=.33))
        ax.scatter(x, y, color='#305530', s=21, zorder=6)
    for name in ('W01', 'T02'):
        x, y = camera_info['original_views'][name]['eye'][:2]
        ax.scatter(x, y, s=30, color='#9c4d30', zorder=6)
        offset = (-3. if name == 'T02' else .7)
        ax.text(x + offset, y - 1.9, name, color='#6b371f', fontsize=10)
    for name, po in camera_info['photo_orientation_checks'].items():
        x, y = po['eye'][:2]
        a, b = po['aim'][:2]
        ax.annotate('', (x + (a - x) * .26, y + (b - y) * .26), (x, y),
                    arrowprops={'arrowstyle': '-|>', 'color': '#25445b', 'lw': 1.5})
        ax.scatter(x, y, s=38, color='#25445b', zorder=6)
        tx = x - 7.8 if name == 'W01路侧' else x + .78
        ax.text(tx, y - 1.8, name, color='#25445b', fontsize=10)
    ax.text(-418.7, -388.6, '609 康乐园餐厅', color='#f5f3e8', ha='center', fontsize=11)
    ax.annotate('北', xy=(-385.9, -367.), xytext=(-385.9, -374.), ha='center',
                arrowprops={'arrowstyle': '-|>', 'color': '#355b64'}, color='#355b64')
    ax.set(xlim=(-482, -383), ylim=(-449, -362), aspect='equal', xlabel='东 X / m', ylabel='北 Y / m')
    labels = [Line2D([0], [0], color='#647f94', linestyle='--', label='冻结园南路轴线'),
              Line2D([0], [0], color='#ca7753', linewidth=5, alpha=.68, label='照片粗描瓦屋'),
              Line2D([0], [0], color='#ad7717', linewidth=5, alpha=.34, label='Overture 待核线索'),
              Line2D([0], [0], color='#326d4e', marker='o', linestyle='None', label='新增林缘植物'),
              Line2D([0], [0], color='#25445b', marker='o', linestyle='None', label='已回读硬面机位')]
    ax.legend(handles=labels, loc='upper left', fontsize=9, framealpha=.9, ncol=2)
    fig.suptitle('609 康乐园餐厅的旧机位排查与林缘修订', fontsize=17, y=.963)
    fig.savefig(HERE / '609林缘米制核图.png', dpi=165, bbox_inches='tight', pad_inches=.30)
    plt.close(fig)


def gallery():
    pose_labels = [('W01路侧', '园南路侧 · 入口走向'), ('临湖同向', '园西湖石桥步面 · 近似实拍方向'),
                   ('根际近景', '东侧已定位树 · 根与落叶过渡')]
    font = lambda size: ImageFont.truetype(FONT, size)
    board = Image.new('RGB', (1440, 1545), '#edf1eb')
    text = ImageDraw.Draw(board)
    text.text((24, 16), '609 康乐园餐厅 · 同向复验', font=font(31), fill='#263327')
    text.text((24, 61), '联合景观沿用的草皮、树木与地表', font=font(18), fill='#4d5f4c')
    text.text((726, 61), '加入林缘灌层、两株阔叶与根际落叶', font=font(18), fill='#4d5f4c')
    for i, (key, label) in enumerate(pose_labels):
        y = 95 + 480 * i
        text.text((24, y), label, font=font(21), fill='#263327')
        for j, phase in enumerate(('改前', '改后')):
            with Image.open(FRAMES / f'{key}_{phase}.png') as source:
                picture = source.convert('RGB').resize((680, 425), Image.Resampling.LANCZOS)
            board.paste(picture, (24 + 701 * j, y + 34))
    board.save(HERE / '609林缘同向前后.png', optimize=True)


if __name__ == '__main__':
    tracking_plan()
    gallery()
