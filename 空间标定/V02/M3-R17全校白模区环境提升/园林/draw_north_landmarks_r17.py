"""Publish an original V01 plan of the registered northern shoreline and palm rows."""

from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, Patch
import numpy as np
from shapely.geometry import shape

from layout_r17 import HERE, R09, load


OUT = HERE / '北湖标志群落'
BG = '#f3ecdf'
INK = '#243d36'


def fill(ax, poly, color, stroke, *, alpha=1., width=.75):
    if poly.is_empty:
        return
    if poly.geom_type == 'Polygon':
        x, y = poly.exterior.xy
        ax.fill(x, y, facecolor=color, edgecolor=stroke, linewidth=width, alpha=alpha)
    else:
        for piece in poly.geoms:
            fill(ax, piece, color, stroke, alpha=alpha, width=width)


def main():
    chin = Path('C:/Windows/Fonts/msyh.ttc')
    if chin.is_file():
        font_manager.fontManager.addfont(chin)
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=chin).get_name()
    plt.rcParams['axes.unicode_minus'] = False
    plan = load(OUT / '北湖树位与岸边低植依据.json')
    docs = load(OUT / 'F01轴线与学人馆预检.json')
    geo = {r['properties']['id']: shape(r['geometry']) for r in load(OUT / '北湖标志种植排让.geojson')['features']}
    archive = load(R09 / '冻结空间索引.json')
    building = next(r for r in archive['mass_outlines'] if r['part_id'].endswith('000049'))
    figure, ax = plt.subplots(figsize=(13.8, 9.5), dpi=155)
    figure.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    figure.subplots_adjust(left=.080, right=.72, bottom=.11, top=.85)
    figure.text(.078, .938, '北湖棕榈双列与牌坊视窗', fontsize=24, weight='bold', color=INK)
    figure.text(.080, .887, '南校园  ·  校方 F01 同向配准  ·  V01 世界米制', color='#5a6958', fontsize=12)
    fill(ax, geo['R15.2_dry_edge'], '#d1c3a4', '#a58d65')
    fill(ax, geo['R15.2_wet_edge'], '#94bfc4', '#497985')
    fill(ax, shape(building['shape']), '#d9a28a', '#8d5343', alpha=.8)
    ax.text(111., 560., '学人馆', va='center', ha='center', fontsize=12, color='#7b4e44', rotation=-11)
    low = np.asarray([r['xy'] for r in plan['ground_cover']])
    ax.scatter(low[:, 0], low[:, 1], s=.56, alpha=.19, c='#54764a', linewidths=0, zorder=2)
    keys = {'west_palms': '#12674f', 'east_palms': '#12674f', 'shore_low_palms': '#75a557',
            'north_lake_backing': '#717952', 'inner_east_gate': '#717952'}
    for row in plan['trees']:
        region = row['group']
        if region not in keys:
            continue
        x, y, z = row['source_root_m']
        shade = keys[region]
        if region in {'west_palms', 'east_palms'}:
            r = np.mean(row['radii_m'])
            ax.add_patch(Circle((x, y), r, color=shade, fill=False, alpha=.56, lw=.72))
            ax.plot(x, y, marker='o', color=shade, markersize=3.4)
        elif region == 'shore_low_palms':
            ax.plot(x, y, marker='^', color=shade, markersize=3., alpha=.93)
        else:
            ax.plot(x, y, marker='o', color=shade, markersize=3.8, alpha=.85)
    camera = plan['registrations']['gate_axis']
    eye, point = camera['eye_xyz'], camera['aim_xyz']
    ax.annotate('', xy=point[:2], xytext=eye[:2], arrowprops=dict(arrowstyle='-|>', color='#a5543c', lw=1.15))
    ax.plot(*eye[:2], 'D', color='#a5543c', markersize=5)
    ax.annotate('F01', eye[:2], xytext=(-23, -13), textcoords='offset points', color='#a5543c', fontsize=10.6)
    ax.axhline(640, color='#928873', linestyle='--', lw=.65)
    ax.text(197, 642, '北端分工界线', fontsize=8.4, color='#756d57')
    ax.set(xlim=(100., 274.), ylim=(471., 649.), xlabel='东向 X（m）', ylabel='北向 Y（m）', aspect='equal')
    ax.set_xticks(np.arange(100., 271., 25.))
    ax.set_yticks(np.arange(480., 649., 20.))
    ax.tick_params(length=2, colors='#657563', labelsize=8.8)
    ax.grid(alpha=.17, lw=.55)
    for spine in ax.spines.values():
        spine.set_visible(False)
    figure.text(.745, .821, '双岸恢复控制', fontsize=15, weight='bold', color=INK)
    lines = [
        ('西岸 13 株，东岸 12 株', '高干大王椰形羽冠按原列'),
        ('67 株岸下矮冠', '用 R16.2 保存点重落'),
        ('7,265 个旧低植点', '依据干岸、石边与新坡带筛选'),
        ('512 个岸站', '恢复水域约 4,847 m²'),
        ('F01 中线与学人馆', f'预检冠缘最小净距 {docs["canopy_axis_minimum_clear_m"]:.1f} m'),
    ]
    for i, (title, sub) in enumerate(lines):
        y = .766 - i * .091
        figure.text(.745, y, title, fontsize=10.9, color=INK)
        figure.text(.745, y - .026, sub, fontsize=9.0, color='#526753')
    figure.legend(handles=[Patch(facecolor='#94bfc4', edgecolor='#497985', label='复原水面'),
                           Patch(facecolor='#d9a28a', edgecolor='#8d5343', label='学人馆')],
                  loc='lower left', bbox_to_anchor=(.737, .180), frameon=False, fontsize=9., labelcolor=INK)
    figure.text(.079, .035, '基于保存的旧树位和新岸目标范围。树脚与反射在北湖保存件中复查。', fontsize=10.0, color='#5a6958')
    figure.savefig(OUT / '北湖双列与F01预检.png', facecolor=BG)
    plt.close(figure)


if __name__ == '__main__':
    main()
