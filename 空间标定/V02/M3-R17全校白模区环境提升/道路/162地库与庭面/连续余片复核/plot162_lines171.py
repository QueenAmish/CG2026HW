"""Draw the measured 162 route profiles from the signed local section report."""

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

HERE = Path(__file__).resolve().parent
FONT = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
SOURCE = HERE / '162连续信号横纵复核.json'
OUTPUT = HERE / '162车槽南廊主梯实面剖面.png'
BLUE, GREEN, RED = '#225f90', '#517857', '#a65233'


def title(ax, value):
    ax.set_title(value, fontproperties=FONT, loc='left', color='#18271f', fontsize=13, pad=8)
    ax.spines[['top', 'right']].set_visible(False)
    ax.grid(alpha=.18)


def text(ax, x, y, value, **kwargs):
    return ax.text(x, y, value, fontproperties=FONT, **kwargs)


def plot():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    profiles = {row['section']: np.asarray(row['measurements'], dtype=float) for row in data['section_profiles_m']}
    fig, axs = plt.subplots(2, 2, figsize=(13.2, 7.4), layout='constrained')
    fig.suptitle('162 栋公共地表和实际通行面复核', fontproperties=FONT, fontsize=18, color='#18271f')
    ax = axs[0, 0]
    for side, curve, tag in (('EAST', '-', '东槽'), ('WEST', '--', '西槽')):
        row = profiles[side + ' centre']
        ax.plot(row[:, 1], row[:, 2], curve, color=BLUE, label=tag + '实坡')
        soil = np.fmax(np.fmax(row[:, 3], row[:, 4]), row[:, 5])
        ax.plot(row[:, 1], soil, curve, color=GREEN, label=tag + '上部公共面')
    ax.axvline(-12.15, color='#98a09a', linewidth=1.)
    text(ax, -17.6, 10.3, '南庭覆土段', color=GREEN, fontsize=9)
    ax.set(xlabel='v / m', ylabel='Z / m', xlim=(-19., 23.))
    ax.legend(loc='lower right', prop=FONT, ncol=2, fontsize=8, frameon=False)
    title(ax, '东、西车槽中线纵剖')

    ax = axs[0, 1]
    for v, color in ((1.3196, BLUE), (3.83, '#5b7199'), (5.4085, '#745695')):
        row = profiles[f'EAST transverse v={v}']
        ax.plot(row[:, 0] - 49.9, row[:, 2], color=color, label=f'v={v:.2f} m')
    ax.axvspan(-2.30, 2.30, color=BLUE, alpha=.06)
    text(ax, 0., 6.76, '抽检净宽 4.60 m  ·  坡面上未读到公共土面',
         color=BLUE, fontsize=10, ha='center')
    ax.legend(loc='lower right', frameon=False)
    ax.set(xlabel='u - 49.90 / m', ylabel='Z / m', xlim=(-2.52, 2.52), ylim=(5.99, 6.86))
    title(ax, '东车槽异常点附近横断面')

    ax = axs[1, 0]
    for key, curve in (('south arcade', '-'), ('south arcade west return', '--')):
        row = profiles[key][5::11]
        ax.plot(row[:, 0], row[:, 2], curve, color=BLUE)
        top = np.fmax(np.fmax(row[:, 3], row[:, 4]), row[:, 5])
        ax.plot(row[:, 0], top, curve, color=GREEN)
    ax.axhline(10.82, color=BLUE, linewidth=.8)
    text(ax, .05, .26, '在有公共面读数处，最高点仍低于廊板 24 mm',
         color=GREEN, fontsize=10, transform=ax.transAxes)
    ax.set(xlabel='u / m', ylabel='Z / m', ylim=(10.65, 10.85))
    title(ax, '南廊板和赴西梯的共用通行段')

    ax = axs[1, 1]
    row = profiles['B1 central stair'][5::11]
    step = np.r_[0., np.cumsum(np.linalg.norm(np.diff(row[:, :2], axis=0), axis=1))]
    ax.step(step, row[:, 2], where='post', color=BLUE)
    text(ax, .16, .86, '梯口及实踏面垂向未读到公共土面',
         color=BLUE, fontsize=10, transform=ax.transAxes)
    ax.set(xlabel='s / m', ylabel='Z / m')
    title(ax, '中央 B1 至 L1 原实体台阶')
    fig.savefig(OUTPUT, dpi=160, facecolor='white')


if __name__ == '__main__':
    plot()
