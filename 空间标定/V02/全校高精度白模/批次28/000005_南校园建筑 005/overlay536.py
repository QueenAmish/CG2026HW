import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon,Rectangle
from matplotlib.lines import Line2D
import numpy as np
from align536 import *
def plot():
    plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False,'text.color':'#203f42'})
    fig=plt.figure(figsize=(15.42,10.42),dpi=128,facecolor='#faf8f1')
    fig.text(.05,.929,'536    /    史达理堂的落位与交通',size=22,weight='bold')
    fig.text(.05,.894,'物理教学时期展示    ·    实墙 52.7 × 16.4 m    ·    原 52 号建筑    ·    V01 平移坐标，正北向上',size=11)
    ax=fig.add_axes([.052,.454,.67,.408]);ax.set_aspect('equal')
    ax.grid(True,lw=.55,color='#deded8');ax.set_axisbelow(True)
    def draw(arr,edge,face='none',ls='-',lw=1.6):
        ax.add_patch(Polygon(arr,closed=True,ec=edge,fc=face,lw=lw,ls=ls))
    base=load('contacts_R172.json')
    for path in C['nearby_roads']:
        pts=np.array(path['geometry_local']['coordinates'])
        ax.plot(*pts.T,color='#dcdcd4',lw=5,zorder=1)
    draw(BODY,'#1f6863','#dae8dd')
    draw(ROOF,'#288175',ls=':',lw=1.45)
    draw(C['frozen_plan']['coordinates'][0],'#4d70a1',ls='--')
    for k,v in control['red'].items():
        draw([a for a,b in v],'#aa6c50'if k=='56634'else'#ae9381',ls='-.',lw=1.1)
    for item in [base]+base['other_entrances']:
        draw(item['entry_outline'],'#914b31','#f5d3b5')
        pts=np.array([item['road'],*item['turns'],item['axis'],item['threshold']])
        ax.plot(*pts[:,:2].T,color='#ad562f',lw=1.8,marker='o',markevery=[0,-1],ms=4)
    ax.text(*xy(-.5,1.55),'536    /    陆达理堂',size=14,rotation=math.degrees(ALPHA),ha='center',weight='bold')
    ax.text(-39.2,64.6,'至 537',size=10);ax.text(5.1,61.4,'北庭主门')
    ax.text(32.7,44.33,'东门',size=10);ax.text(-30,55.8,'西门',size=10)
    ax.text(-14,31,'岭南路',rotation=-10.8);ax.text(40,46,'逸仙路',rotation=79)
    ax.set_xlim(-41,43);ax.set_ylim(26.8,66.8)
    ax.set_xlabel('东 X   /   m');ax.set_ylabel('北 Y   /   m')
    for sp in ax.spines.values():sp.set_color('#d4d6cd')
    fig.text(.744,.827,'轮廓与证据',size=15,weight='bold')
    for j,(label,col,ls)in enumerate([('冻结示意轮廓 1091.94 m²','#4d70a1','--'),('施工底图 56634 及两小块','#aa6c50','-.'),('选取的主楼基座 864.28 m²','#1f6863','-'),('主坡面外檐','#288175',':'),('三处门阶及实地接路','#ad562f','-')]):
        y=.789-j*.036;fig.add_artist(Line2D([.746,.791],[y,y],color=col,ls=ls,lw=2,transform=fig.transFigure))
        fig.text(.8,y-.006,label,fontsize=10)
    fig.text(.744,.519,'五点配准 RMS 约 1.84 m。\n保留冻结中心，取 CAD 南墙方向，\n尺寸用施工勘测。灰线为冻结路轴。\n西侧两小块及短接部的归属待核。',fontsize=10,linespacing=1.75)
    ax=fig.add_axes([.045,.096,.685,.303]);ax.set_aspect('equal');ax.axis('off')
    def box(a,b,c,d,label='',fill='#d5e6db',fs=9):
        ax.add_patch(Rectangle((a,c),b-a,d-c,fc=fill,ec='#315455',lw=1))
        if label:ax.text((a+b)*.5,(c+d)*.5,label,ha='center',va='center',size=fs)
    ax.set_xlim(-32,32);ax.set_ylim(-9.9,11.3)
    box(-X,X,-Y,Y,'','#f2e9d9')
    box(-X,-3.6,1.3,Y,'西侧教研及光电教学')
    box(3.6,X,1.3,Y,'东侧实验教学与准备')
    box(-X,-3.6,-Y,-1.65,'仪器室及演示空间')
    box(3.6,X,-Y,-1.65,'教学与会议空间')
    box(-3.6,3.6,-Y,-1.65,'','#efcda4')
    box(-3.6,3.6,1.8,Y,'','#efcda4')
    box(-3.11,3.11,Y,9.96,'北阶','#fff',8)
    box(-30.201,-X,-1.123,1.123,'西阶','#fff',8)
    box(X,29.486,-1.2,1.2,'东阶','#fff',8)
    for x,s in [(-2.38,'上'),(0,'下'),(2.38,'上')]:ax.text(x,4.82,s,ha='center',size=9)
    for x,up in [(-2.38,1),(0,-1),(2.38,1)]:
        ax.annotate('',(x,-4.59+1.61*up),(x,-4.59-1.61*up),arrowprops=dict(arrowstyle='-|>',color='#955032',lw=1.4))
    ax.text(0,-7.5,'南窗平台',size=8,ha='center')
    ax.text(0,.0,'东西长廊',ha='center',va='center',fontsize=10)
    fig.text(.054,.409,'入口与楼层关系    /    各翼功能为推定',fontsize=13,weight='bold')
    fig.text(.748,.383,'控制标高    /    m',size=13,weight='bold')
    for j,(n,h)in enumerate([('局部最高',TOP),('主脊',RIDGE),('阁层',ATT),('三层',F3),('二层',F2),('一层',FLOOR),('北门坪',NORTH),('半地下室',B1)]):
        y=.347-.032*j;fig.text(.752,y,n);fig.text(.89,y,f'{h:.3f}',ha='right',weight='bold')
    fig.text(.055,.045,'入口与标高依据 R17.1 活动三角面推定。北门内侧上行至一层、中间下行至半地下室。南侧中跑向上到窗前平台，再分成两跑折返。',size=10)
    fig.savefig(HERE/'同坐标叠图和骨架.png')
if __name__=='__main__':plot()
