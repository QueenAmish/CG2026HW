"""Draw the same world-coordinate sections and plans from the verified splice."""

import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
import numpy as np
import shapely

from plan_song_doors17 import HERE, ROOT, R162, canonical, geometry_cases, read, Mesh


VIEWS = {
    '278_south': ('松涛园南阶西段', ((383.9, 297.8), (383.9, 305.4))),
    '277_east': ('新体育馆东坡道', ((476.1, 446.825), (466.25, 447.545))),
    '277_west': ('新体育馆西侧运动员短阶', ((373.75, 455.92), (377.85, 455.62))),
    '274_south': ('同舟轩南廊东端', ((355.55, 369.12), (352.22, 370.25))),
}
INK, PAPER, MUTED = '#182f37', '#f8f6f0', '#52676a'
BEFORE, AFTER, TREAD = '#b6654a', '#16756e', '#26323a'


def inputs():
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=str(font)).get_name()
    plt.rcParams['axes.unicode_minus'] = False
    capture = read(HERE / '实际接地及门阶抽取.json')
    index = {'tokens': {r['object']: r['token'] for r in capture['objects']}}
    for code in ('000274', '000277', '000278'):
        with gzip.open(ROOT / '装配/构件定位' / (code + '.json.gz'), 'rt', encoding='utf-8') as f:
            index[code] = json.load(f)['parts']['R17_Out_' + code]
    with (np.load(HERE / '实际接地及门阶抽取.npz') as archive, np.load(R162 / '场地.npz') as older,
          np.load(HERE / '门阶接合候选.npz') as splice):
        cases = geometry_cases(archive, index, older)
        pieces = []
        for token, prefix in (('m000', 'entrances'), ('m001', 'west_road_edge')):
            replaced_keys = {x.tobytes() for x in splice[prefix + '_keys']}
            kept = np.asarray([x.tobytes() not in replaced_keys for x in canonical(archive[token])])
            pieces.extend((archive[token][kept], splice[prefix + '_faces']))
        new_floor = Mesh(np.concatenate(pieces))
    return cases, new_floor


def layout(title, subtitle):
    fig, panels = plt.subplots(2, 2, figsize=(13.1, 8.8), facecolor=PAPER)
    fig.subplots_adjust(left=.090, right=.94, top=.833, bottom=.125, hspace=.53, wspace=.27)
    fig.text(.09, .932, title, fontsize=27, color=INK, weight='bold')
    fig.text(.09, .891, subtitle, fontsize=10.8, color=MUTED)
    for ax in panels.ravel():
        ax.set_facecolor(PAPER)
        ax.spines[['top', 'right']].set_visible(False)
        ax.spines[['left', 'bottom']].set_color('#a1aba7')
        ax.tick_params(colors=MUTED, labelsize=9, length=3, pad=5)
        ax.grid(alpha=.30, color='#b8c2b9', linestyle='--', lw=.62)
    return fig, panels.ravel()


def sections(cases, new_floor):
    fig, axes = layout('出入口与公共地表的同剖面对照', 'V01 世界坐标取样 · 松涛园西侧图为横坡，中央南门步行线由原地表连续承托')
    for ax, (key, (name, (begin, end))) in zip(axes, VIEWS.items()):
        begin, end = np.asarray(begin), np.asarray(end)
        f = np.linspace(0., 1., 750)
        xy = begin[None, :] + f[:, None] * (end - begin)[None, :]
        distance = f * np.linalg.norm(end - begin)
        now, seen = new_floor.sample(xy)
        src, available = cases[key]['base'].sample(xy)
        walk, has_step = cases[key]['tread'].sample(xy)
        now[seen < 0] = np.nan
        src[available < 0] = np.nan
        walk[has_step < 0] = np.nan
        ax.fill_between(distance, now, src, where=src > now, interpolate=True, color='#d5a18d', alpha=.31)
        ax.plot(distance, src, color=BEFORE, lw=1.65, dashes=(4., 2.5))
        ax.plot(distance, now, color=AFTER, lw=2.15)
        ax.plot(distance, walk, color=TREAD, lw=2.5, solid_capstyle='round')
        distinct = np.concatenate((now[np.isfinite(now)], src[np.isfinite(src)], walk[np.isfinite(walk)]))
        spread = np.ptp(distinct)
        ax.set_ylim(distinct.min() - max(.032, spread * .11), distinct.max() + max(.042, spread * .13))
        ax.set_xlim(0, distance[-1])
        ax.set_title(name, loc='left', color=INK, pad=9, fontsize=13.6)
        ax.set_xlabel('剖面里程（m）', color=MUTED, fontsize=9.5)
        ax.set_ylabel('显示标高（m）', color=MUTED, fontsize=9.5)
    keys = [Line2D([0], [0], color=BEFORE, lw=1.7, dashes=(4., 2.5), label='原公共地表'),
            Line2D([0], [0], color=AFTER, lw=2.1, label='局部接合后地表'),
            Line2D([0], [0], color=TREAD, lw=2.5, label='保留的建筑踏面')]
    fig.legend(handles=keys, loc='lower center', bbox_to_anchor=(.5,.035), frameon=False,
               ncol=3, columnspacing=3.3, fontsize=10, labelcolor=INK)
    fig.savefig(HERE / '四处门阶同剖面.png', dpi=126, facecolor=PAPER)
    plt.close(fig)


def plans(cases, new_floor):
    fig, axes = layout('门阶修形的平面范围', '保留原建筑与路面材质 · 局部挖降以原地表减保存地表表示')
    cuts = None
    for ax, (key, (name, section)) in zip(axes, VIEWS.items()):
        row = cases[key]
        patch = row['outer']
        x0, y0, x1, y1 = patch.bounds
        x, y = np.meshgrid(np.linspace(x0-.4,x1+.4,155), np.linspace(y0-.4,y1+.4,116))
        xy = np.c_[x.ravel(), y.ravel()]
        z, matching = new_floor.sample(xy)
        prior, raw = row['base'].sample(xy)
        active = (matching >= 0) & (raw >= 0)
        depth = np.zeros(len(xy))
        depth[active] = prior[active] - z[active]
        depth = np.ma.masked_less_equal(depth.reshape(x.shape), .002)
        cuts = ax.contourf(x, y, depth, levels=(.002,.018,.035,.06,.10,.15,.24,.36,.51,.70), cmap='YlGnBu')
        for geometry, color, style, width in ((row['footprint'], TREAD, '-', 1.4), (patch, AFTER, '--', 1.23)):
            for p in shapely.get_parts(geometry):
                xline, yline = p.exterior.xy
                ax.plot(xline, yline, linestyle=style, color=color, lw=width)
        ray = np.asarray(section)
        ax.plot(ray[:, 0], ray[:, 1], color=BEFORE, lw=1.45, linestyle=':')
        ax.set_title(name, loc='left', color=INK, pad=9, fontsize=13.6)
        ax.set_xlim(x0 - .4, x1 + .4)
        ax.set_ylim(y0 - .4, y1 + .4)
        ax.set_aspect('equal', adjustable='box')
        ax.set_xlabel('东 X（m）', color=MUTED, fontsize=9.5)
        ax.set_ylabel('北 Y（m）', color=MUTED, fontsize=9.5)
    bar = fig.add_axes((.32, .068, .40, .016))
    fig.colorbar(cuts, cax=bar, orientation='horizontal', label='相对原地表的局部挖降（m）')
    fig.savefig(HERE / '门阶修形平面范围.png', dpi=126, facecolor=PAPER)
    plt.close(fig)


def same_views():
    folder = HERE / '同机位白模'
    labels = ('原地表', '局部接合完成')
    paths = [folder / f'{key}_{label}.png' for key in VIEWS for label in labels]
    if not all(path.is_file() for path in paths):
        return
    fig, axes = plt.subplots(4, 2, figsize=(12.4, 17.), facecolor=PAPER)
    fig.subplots_adjust(left=.07, right=.93, top=.873, bottom=.055, hspace=.27, wspace=.045)
    fig.text(.071, .956, '三栋出入口实网格同机位核对', color=INK, fontsize=27, weight='bold')
    fig.text(.071, .927, '保留建筑踏面、坡道及廊柱 · 仅公共地表的接触局部变化', color=MUTED, fontsize=11.)
    for j, label in enumerate(('原地表', '局部接合后')):
        fig.text(.07 + .442 * j, .902, label, color=INK, fontsize=11.8, weight='bold')
    for i, (key, (name, _)) in enumerate(VIEWS.items()):
        for j, label in enumerate(labels):
            ax = axes[i, j]
            ax.imshow(plt.imread(folder / f'{key}_{label}.png'))
            ax.axis('off')
            if j == 0:
                ax.set_title(name, loc='left', color=INK, fontsize=11.8, pad=8)
    fig.savefig(HERE / '四处门阶白模同机位.png', dpi=118, facecolor=PAPER)
    plt.close(fig)


if __name__ == '__main__':
    inputs_ = inputs()
    sections(*inputs_)
    plans(*inputs_)
    same_views()
