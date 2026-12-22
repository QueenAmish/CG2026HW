"""Plot the marked and projected positions, without reusing the private archive photo."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
from position import *
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
def run():
    c=load('校史复拍相机.json')
    offset=np.array(c['archive_bounds_px'][:2])
    a=np.asarray(c['observed'])-offset;b=np.asarray(c['estimated'])-offset
    e=np.linalg.norm(a-b,axis=1)
    labels=['近端墙脚','近端南檐','远端南檐','远端墙脚','近烟帽','远烟帽','一层侧窗','二层侧窗','西翼近脚','西翼远脚',
        '西翼山尖','西翼近檐','西翼远檐','西翼檐端','西翼山窗','西翼南窗一','西翼南窗二','灶烟帽','回翼端窗']
    ink='#23454a';light='#637477';paper='#f8f7f2';source='#9c4823';model='#167065';arrow='#aa9d81'
    plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'text.color':ink,'axes.unicode_minus':False})
    fig=plt.figure(figsize=(14.25,8.75),dpi=139,facecolor=paper)
    fig.text(.055,.916,'校史照片复拍    /    19 处对位',weight='bold',size=21)
    fig.text(.055,.869,'版心 542 × 374 像素    ·    相机从西南望向东北    ·    图上坐标从版心左上起算',size=11,color=light)
    ax=fig.add_axes((.056,.173,.58,.625))
    ax.set_aspect('equal');ax.set(xlim=(0,542),ylim=(374,0));ax.grid(color='#dedfd8',lw=.58)
    ax.xaxis.set_ticks([0,100,200,300,400,500]);ax.yaxis.set_ticks([0,100,200,300,374])
    for sp in ax.spines.values():sp.set_color('#d8d7ca')
    for chain in [[0,1,2,3],[1,4,5],[4,5,2],[8,11,10,12,9],[11,13],[6,7],[15,16]]:
        ax.plot(*a[chain].T,color=source,alpha=.32,lw=1.1,ls='--')
        ax.plot(*b[chain].T,color=model,alpha=.3,lw=1.1)
    for j,(s,t)in enumerate(zip(a,b)):
        ax.plot(*np.stack([s,t]).T,lw=1.35,c=arrow)
        label=('%02d'%(j+1));shift={
            0:(7,2),1:(8,9),2:(4,-11),3:(-7,-15),4:(5,-15),5:(1,-15),6:(7,-9),7:(7,8),
            8:(3,14),9:(-18,10),10:(-8,-14),11:(4,14),12:(-18,-5),13:(-13,13),14:(-13,13),
            15:(-6,15),16:(-4,15),17:(-13,-12),18:(-11,14)}[j]
        ax.text(*(s+shift),label,size=9,weight='bold')
    ax.scatter(*a.T,s=49,edgecolor=source,fc='white',lw=1.7,zorder=4)
    ax.scatter(*b.T,s=40,edgecolor='white',fc=model,lw=.8,zorder=5)
    ax.legend([Line2D([0],[0],marker='o',color=source,ls='--',markerfacecolor='white'),
        Line2D([0],[0],marker='o',color=model,ls='-')],['校史版心读点','R2.1 模型投影'],loc='upper left',frameon=False,ncol=2)
    ax.set_xlabel('横向像素');ax.set_ylabel('纵向像素')
    fig.text(.055,.065,'细线仅示意对应点的相对关系。横向移轴达到拟合上限，机位和尺度仍属单照推定。',color=light)
    a2=fig.add_axes((.759,.156,.179,.62))
    a2.barh(np.arange(len(e)),e,color=[source if x>=23 else model for x in e],height=.53)
    a2.set_yticks(np.arange(len(e)),[f'{j+1:02d}    '+lab for j,lab in enumerate(labels)],size=9.4)
    a2.set_ylim(len(e)-.4,-.7);a2.set_xlim(0,33);a2.tick_params(length=0,colors=ink)
    for j,h in enumerate(e):a2.text(h+.54,j,f'{h:.1f}',ha='left',va='center',size=9.0)
    a2.set_xticks([]);a2.set_facecolor('none')
    for sp in a2.spines.values():sp.set_visible(False)
    fig.text(.674,.838,'照片与模型的偏差',weight='bold',size=14)
    fig.text(.674,.797,f'平均 {e.mean():.2f} 像素    ·    最大 {e.max():.2f} 像素',size=10.5,color=light)
    fig.text(.674,.095,'主要偏差见近侧窗、檐口和灶烟帽。',size=10.5,color=light)
    fig.savefig(HERE/'校史机位投影偏差.png')
if __name__=='__main__':run()
