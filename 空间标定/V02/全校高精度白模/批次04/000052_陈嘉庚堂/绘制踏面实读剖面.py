"""Plot the two physically sampled entry flights against the sealed terrain."""
from pathlib import Path
import gzip
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.tri import LinearTriInterpolator,Triangulation
from matplotlib import font_manager

from cjk_dimensions import DIR, HALF_LENGTH, L1, to_world


def main():
    font_file='C:/Windows/Fonts/msyh.ttc'
    font_manager.fontManager.addfont(font_file)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=font_file).get_name()
    plt.rcParams['axes.unicode_minus']=False
    with gzip.open(DIR/'terrain_input.json.gz','rt',encoding='utf-8') as f:
        terr=json.load(f)
    nodes=np.array(terr['vertices'])
    surface=LinearTriInterpolator(Triangulation(nodes[:,0],nodes[:,1],triangles=np.array(terr['faces'])),nodes[:,2])
    a=json.loads((DIR/'保存实读与空间复核.json').read_text(encoding='utf-8'))
    fig,axes=plt.subplots(2,1,figsize=(12,7.2),layout='constrained')
    fig.suptitle('陈嘉庚堂 · 西侧两路入堂的保存版踏面实读',fontsize=18,fontweight='bold')
    for ax,row in zip(axes,a['entry_profiles_from_saved_mesh'],strict=True):
        xs=[p['u_m'] for p in row['points']]
        v=row['points'][0]['v_m']
        xy=np.array([to_world(x,v) for x in xs])
        truth=surface(xy[:,0],xy[:,1])
        ax.plot(xs,truth,c='#9b7954',lw=1.5,ls='--',label='冻结参考地形')
        ax.step(xs,[p['actual_support_z_m'] for p in row['points']],where='mid',c='#435f6b',lw=1.65,label='保存网格支承面')
        ax.plot([-10.42,-HALF_LENGTH],[L1,L1],c='#6c5485',lw=2.0,label='登阶后转向中央的同高前台')
        ax.axvline(-HALF_LENGTH,c='#899195',lw=1,ls=':')
        ax.set(ylim=(18.02,19.66),xlim=(min(xs)-.18,-8.85),ylabel='场景 Z  /  m',
               title='北侧入堂阶' if row['lane']=='north' else '南侧入堂阶')
        ax.grid(alpha=.18)
        ax.legend(loc='upper left',frameon=False,fontsize=9)
    axes[-1].set_xlabel('建筑局部 u / m（西 → 东，垂直转入主门的步行接合已实读）')
    fig.savefig(DIR/'visual'/'入口踏面实读剖面.png',dpi=155,facecolor='#fafaf8',bbox_inches='tight')
    plt.close(fig)


if __name__=='__main__':
    main()
