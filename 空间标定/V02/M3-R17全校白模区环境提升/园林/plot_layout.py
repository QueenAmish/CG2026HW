"""Plot the editable R17 layout and derived fields without workstation photographs."""

from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import PathPatch, Patch
from matplotlib.path import Path as PlotPath
import numpy as np
from shapely.geometry import shape

from layout_r17 import HERE, load


PALETTE = {
    'library_axis': '#5d89a8', 'heritage_axis': '#b58a63', 'east_lake_hill': '#6d8e79',
    'east_residences': '#9c8eab', 'west_courts': '#b1a377', 'west_lake_gate': '#869c9b',
    'southern_academic': '#bb9b7d', 'north_lakes': '#8c9c83',
}
BASE = '#f7f2e7'
TEXT = '#203c35'


def polygon_patch(ax, g, **style):
    if g.is_empty:
        return
    if g.geom_type != 'Polygon':
        for p in g.geoms:
            polygon_patch(ax, p, **style)
        return
    rings = [np.asarray(r.coords) for r in (g.exterior, *g.interiors)]
    codes = [np.asarray([PlotPath.MOVETO] + [PlotPath.LINETO] * (len(r) - 2) + [PlotPath.CLOSEPOLY]) for r in rings]
    ax.add_patch(PathPatch(PlotPath(np.concatenate(rings), np.concatenate(codes)), **style))


def main():
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        font_manager.fontManager.addfont(font)
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams['axes.unicode_minus'] = False
    folder = HERE / '布局草案'
    config = load(HERE / 'layout_controls.json')
    result = load(folder / 'layout_readback.json')
    rows = load(folder / 'tree_candidates.json')['proposed']
    data = load(folder / 'layout_masks.geojson')['features']
    masks = {f['properties']['id']: shape(f['geometry']) for f in data}
    with np.load(folder / 'layout_fields.npz') as fields:
        shade = fields['shade'] / 255
        lands = fields['area']
        x0, y1 = fields['upper_left_xy_m']
        step = fields['pixel_m']
    x1, y0 = x0 + shade.shape[1] * step, y1 - shade.shape[0] * step
    shade = np.ma.masked_where(~lands, shade)
    ramp = LinearSegmentedColormap.from_list('wood', ['#faf4e7', '#e6e8cd', '#8fae90', '#507a67', '#335f54'])

    fig, ax = plt.subplots(figsize=(15.6, 11.2), dpi=155)
    fig.patch.set_facecolor(BASE)
    ax.set_facecolor(BASE)
    fig.subplots_adjust(left=.061, right=.757, bottom=.105, top=.86)
    fig.text(.063, .941, '中山大学南校园 R17 园林布局', fontsize=26, color=TEXT, weight='bold')
    fig.text(.065, .896, '同坐标资料图    ·    R09 的 98 栋高精度白模周边与公共场地', fontsize=11.5, color='#4d6258')
    ax.imshow(shade, cmap=ramp, extent=(x0, x1, y0, y1), vmin=0, vmax=1, interpolation='nearest', zorder=1)
    for region, color in PALETTE.items():
        polygon_patch(ax, masks[region], facecolor='none', edgecolor=color, lw=.75, alpha=.85, zorder=2)
    polygon_patch(ax, masks['protected_lawn'], facecolor='#dbebad', edgecolor='#8f9c57', lw=.55, zorder=3)
    polygon_patch(ax, masks['sports_or_plaza'], facecolor='#ece2ca', edgecolor='#bfb293', lw=.42, zorder=3)
    polygon_patch(ax, masks['water'], facecolor='#9bc9c6', edgecolor='#4f8c91', lw=.55, zorder=4)
    polygon_patch(ax, masks['nominal_road_context'], facecolor='#d6c5a8', alpha=.96, zorder=4)
    polygon_patch(ax, masks['route_and_entry'], facecolor='#b58051', edgecolor='#a26b41', lw=.32, zorder=5)
    polygon_patch(ax, masks['building_footprints'], facecolor='#ddd6c7', edgecolor='#a59d8d', lw=.29, zorder=6)
    for f in data:
        props = f['properties']
        if props['kind'] == 'r09_detailed_building':
            polygon_patch(ax, masks[props['id']], facecolor=PALETTE[props['district']], edgecolor='#675b51', lw=.36, zorder=7)
    for layer in ('near', 'hero'):
        selected = [row for row in rows if row['visual_band'] == layer]
        if not selected:
            continue
        xy = np.asarray([r['xy_z_m'][:2] for r in selected])
        color = '#ae4d37' if layer == 'hero' else '#255b44'
        size = 23 if layer == 'hero' else 4.6
        ax.scatter(*xy.T, s=size, marker='D' if layer == 'hero' else 'o', facecolors=color,
                   edgecolors=BASE, linewidths=.25, zorder=8, alpha=.96)
    polygon_patch(ax, masks['campus'], facecolor='none', edgecolor='#8a8f76', lw=.85, zorder=9)
    ax.set(xlim=(-875, 865), ylim=(-665, 675), aspect='equal', xlabel='V01 东向 X（m）', ylabel='V01 北向 Y（m）')
    ax.tick_params(colors='#6b7865', labelsize=8.8, length=2)
    for a in ax.spines.values():
        a.set_visible(False)
    ax.set_xticks(np.arange(-800, 801, 200))
    ax.set_yticks(np.arange(-600, 601, 200))
    ax.grid(alpha=.13, lw=.50, zorder=0)
    ax.annotate('北', xy=(-795, 583), xytext=(-795, 495), ha='center', fontsize=10, color=TEXT,
                arrowprops=dict(arrowstyle='-|>', color=TEXT, linewidth=1.15))
    ax.plot([-796, -696, -596], [-587, -587, -587], marker='|', linewidth=1.25, color=TEXT)
    ax.text(-696, -620, '200 m', ha='center', color=TEXT, fontsize=9)

    fig.text(.785, .843, '片区与白模栋数', weight='bold', fontsize=14, color=TEXT)
    for i, key in enumerate(config['focus_order']):
        y = .802 - i * .045
        fig.text(.785, y, '■', color=PALETTE[key], fontsize=12)
        fig.text(.806, y, config['regions'][key]['name'], fontsize=10.0, color=TEXT)
        fig.text(.961, y, str(result['regions'][key]['buildings']), ha='right', fontsize=10.2, color='#526151')
    legends = [Patch(facecolor='#dbebad', edgecolor='#8f9c57', label='保留草坪心'),
               Patch(facecolor='#8fae90', edgecolor='none', label='冠荫推定强度'),
               Patch(facecolor='#9bc9c6', edgecolor='#4f8c91', label='水面'),
               Patch(facecolor='#d6c5a8', edgecolor='none', label='路带位置参考'),
               Patch(facecolor='#b58051', edgecolor='none', label='R09 步行与入口检查带'),
               Line2D([], [], marker='o', linestyle='none', color='#255b44', markersize=4, label='近景候选根点'),
               Line2D([], [], marker='D', linestyle='none', color='#ae4d37', markersize=5, label='照片定向的候选根点')]
    fig.legend(handles=legends, loc='upper left', bbox_to_anchor=(.780, .427), frameon=False,
               labelcolor=TEXT, fontsize=9.0, borderaxespad=.0, labelspacing=.76)
    fig.text(.785, .183, f'树位候选 {result["tree_candidates"]:,}\n内含 {result["visual_bands"].get("hero", 0)} 处照片可定位候选',
             fontsize=10.3, color='#526151', linespacing=1.65)
    fig.text(.065, .033, '布置草案 · 树位与冠形为推定。草坪、地面交界和根脚以最终保存网格和实景对读复核。',
             fontsize=10.2, color='#526151')
    fig.savefig(folder / '全校园林布局.png', dpi=155, facecolor=BASE)
    plt.close(fig)


if __name__ == '__main__':
    main()
