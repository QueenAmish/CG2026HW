from pathlib import Path
import gzip
import json
import os

ROOT = Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR'] = str(ROOT/'evidence_local'/'matplotlib_cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Polygon as Patch
import matplotlib.tri as tri
import numpy as np
from shapely.geometry import Polygon

BLUE='#284f70'
FAINT='#d9e6ee'
ORANGE='#a65431'
GREEN='#396b54'
GRAY='#52616d'
PAPER='#fbfbfa'
LEVELS=[0.0,3.4,6.3,9.2,12.1,15.0,17.9,20.8,23.671,26.6,29.5,32.4]
ROOF=35.3
SOUTH_W=(4.22,12.64,21.06)
NORTH_W=(8.43,16.84)
EAST_BAYS=(30.08,38.49)


def rect(ax,cx,cy,w,h,face='none',line=BLUE,width=.95,style='-'):
    ax.add_patch(Rectangle((cx-w/2,cy-h/2),w,h,facecolor=face,edgecolor=line,linewidth=width,linestyle=style,zorder=3))


def envelope():
    site=json.loads((ROOT/'预审同坐标数据.json').read_text(encoding='utf-8'))
    world=np.array(site['paper_outline_xy'])
    p=Polygon(world)
    mrr=np.array(p.minimum_rotated_rectangle.exterior.coords)
    edges=np.diff(mrr,axis=0)
    east=edges[np.argmax(np.linalg.norm(edges,axis=1))]
    east*=np.sign(east[0])/np.linalg.norm(east)
    north=np.array([-east[1],east[0]])
    origin=world[np.argmin(world@east+0.8*(world@north))]
    loc=(world-origin)@np.stack((east,north)).T
    return origin,east,north,loc


def elevation(ax,title,bays,whole_side=True,mirror=False):
    ax.set_facecolor(PAPER)
    ax.grid(color='#e7edf2',lw=.7,zorder=0)
    height=ROOF+0.95
    width=44.5 if whole_side else 20.1
    lim=(-3.3,width+2.9)
    ax.set(xlim=lim,ylim=(-1.1,41.2),xlabel='立面水平距离 / m',ylabel='相对首层 / m',aspect='equal')
    ax.set_title(title,loc='left',color=BLUE,fontweight='bold',fontsize=14)
    ax.plot([0,0,width,width],[0,height,height,0],color=BLUE,lw=1.4)
    ax.plot([-2.5,width+2.5],[-.6,-.6],color=GREEN,lw=1.1)
    for i,z in enumerate([*LEVELS,ROOF]):
        ax.plot([0,width],[z,z],color='#a1b3c2',lw=.65)
        if i in (0,1,4,7,10,11,12):
            ax.text(width+0.3,z+0.05,('屋面' if i==12 else f'{i+1}F'),fontsize=7,va='center',color=BLUE)
    if whole_side:
        for c in bays:
            for z in LEVELS[1:]:
                rect(ax,c,z+0.54,6.6,1.05,FAINT,BLUE,.75)
                for xx in (c-2.05,c+2.05):
                    rect(ax,xx,z+1.61,2.1,1.45,'none',ORANGE,.6)
        shafts=(23.8,35.6) if not mirror else (10,20.5)
        for i, u in enumerate(shafts):
            rect(ax,u,ROOF+(2.4 if i==0 else 1.75),5.1,2.9 if i==0 else 1.6,'none',BLUE,1)
        if not mirror:
            for x in (7,15.5,21):
                rect(ax,x,1.32,2.33,1.6,'none',BLUE,.8)
            ax.plot([25,25,29,29],[-.6,.5,.5,-.6],lw=1.3,ls='--',color=ORANGE)
            ax.text(27,3.9,'南侧候选主门',ha='center',color=ORANGE,fontsize=8)
        else:
            ax.plot([14,14,16,16],[-.6,.3,.3,-.6],lw=1.1,ls='--',color=ORANGE)
    else:
        columns=(12.3,8.7) if not mirror else (13.6,5.2)
        for z in LEVELS[1:]:
            rect(ax,columns[0],z+1.38,0.76,1.14,'none',ORANGE,.65)
            rect(ax,columns[1],z+1.42,3.05,2.04,FAINT,ORANGE if mirror else BLUE,.7)
        for v in ((6.9,14.2) if not mirror else (7.5,19.2)):
            ax.plot([v,v],[0,height],color=BLUE,lw=1.15)
        rect(ax,10.4,ROOF+2.55,6,3.2,'none',BLUE,.95)
        ax.plot([2.8,2.8,16.1,16.1],[0,3.4,3.4,0],color='#8ea0ae',lw=.85,ls='--')


def base_plan(ax,loc,heading):
    ax.set_facecolor(PAPER)
    ax.set(xlim=(-4,46),ylim=(-5.4,22),aspect='equal',xlabel='平行建筑长轴 / m',ylabel='建筑横向 / m')
    ax.set_title(heading,loc='left',fontweight='bold',color=BLUE,fontsize=14)
    ax.add_patch(Patch(loc,facecolor='#eef3f6',edgecolor=BLUE,lw=1.3,zorder=2))
    ax.grid(color='#e9edf1',lw=.6,zorder=0)
    ax.annotate('北',xy=(44.27,20.2),xytext=(44.7,17.9),arrowprops={'arrowstyle':'->','color':BLUE},color=BLUE,ha='center',fontsize=8)


def core(ax,western=True):
    for v in (7.78,10.17):
        rect(ax,23.7,v,1.85,1.76,'#e0e8ee',BLUE,.95)
        ax.plot([22.9,24.5],[v-.7,v+.7],color=BLUE,lw=.55,zorder=4)
        ax.plot([22.9,24.5],[v+.7,v-.7],color=BLUE,lw=.55,zorder=4)
    rect(ax,27.2,12.7,2.8,4.25,'#e0e8ee',BLUE,.95)
    ax.text(27.2,12.7,'楼梯',ha='center',va='center',fontsize=7,color=BLUE,zorder=5)
    if western:
        rect(ax,.05,8.8,3.0,3.8,'white',ORANGE,.9,'--')
        ax.text(.05,8.8,'西端梯间\n待核',ha='center',va='center',fontsize=7,color=ORANGE,zorder=5)


def rooms(ax):
    for values, v, span in ((SOUTH_W,2.28,4.45),(NORTH_W,9.45,4.1),(EAST_BAYS,15.88,4.65),(EAST_BAYS,8.32,3.85)):
        for end in values:
            for c in (end-2.07,end+2.07):
                rect(ax,c,v,3.79,span,'#f5f8fa',ORANGE,.7,'--')
                for dx in (-1.02,0.98):
                    rect(ax,c+dx,v-.66,.79,1.57,'#e5e9ec',BLUE,.65)
                ax.scatter([c-.92,c+.9],[v+1.04,v+1.04],s=10,color=BLUE,zorder=4)
    ax.plot([1.5,20.2,27.4,28.1,41.5],[5.9,5.9,5.9,11.95,11.95],color=GREEN,lw=2.2,zorder=5)


def main():
    font='C:/Windows/Fonts/msyh.ttc'
    font_manager.fontManager.addfont(font)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams['axes.unicode_minus']=False
    origin,east,north,loc=envelope()
    fig,axes=plt.subplots(2,2,figsize=(15,14),layout='constrained')
    fig.suptitle('488 栋研究生宿舍   四向立面预审',fontsize=22,fontweight='bold',color=BLUE)
    elevation(axes[0,0],'南向  ·  1–13 轴',tuple(x+1.8 for x in SOUTH_W+EAST_BAYS))
    elevation(axes[0,1],'北向  ·  13–1 轴',tuple(42.7-x for x in NORTH_W+EAST_BAYS),mirror=True)
    elevation(axes[1,0],'西端  ·  L–A 轴',(),whole_side=False)
    elevation(axes[1,1],'东端  ·  A–L 轴',(),whole_side=False,mirror=True)
    fig.legend(handles=[Line2D([0],[0],color=BLUE,label='图纸与影像可核轮廓和群组'),Line2D([0],[0],color=ORANGE,label='待复核的开口、门位或局部尺寸'),Line2D([0],[0],color=GREEN,label='建筑图首层室外参照线')],loc='outside lower center',ncol=3,frameon=False)
    fig.savefig(ROOT/'预审_四向立面.png',dpi=150,facecolor=PAPER)
    plt.close(fig)

    fig,axes=plt.subplots(2,2,figsize=(15,9.7),layout='constrained')
    fig.suptitle('488 栋研究生宿舍   分层平面与通行预审',fontsize=22,fontweight='bold',color=BLUE)
    a,b,c,d=axes.flat
    for ax,label in zip(axes.flat,('首层  ·  门厅、配套和垂直交通','二层  ·  北西角局部变化','三至十二层  ·  双人房与折线走廊','屋面  ·  双列设备与局部构筑物')):
        base_plan(ax,loc,label)
    core(a)
    rect(a,20.2,2.65,10.4,5.2,'white',ORANGE,.9,'--'); a.text(20.2,2.65,'大厅与配套\n隔墙位置待核',ha='center',va='center',color=ORANGE,fontsize=8,zorder=4)
    a.plot([27,27,27,25.5,27],[ -4,-.87,2,6,11.8],color=GREEN,lw=2,zorder=6)
    a.text(27,-3.35,'南侧候选主入口',ha='center',fontsize=8,color=GREEN,zorder=7)
    a.annotate('北侧台阶需对照原状',xy=(24.1,18.8),xytext=(11.7,20.8),color=ORANGE,fontsize=8,arrowprops={'arrowstyle':'-','color':ORANGE})
    for ax in (b,c):
        rooms(ax); core(ax)
    rect(b,1.8,13.0,6.3,3.8,'none',BLUE,1); b.text(1.8,15.65,'二层北西附属局部',ha='center',va='center',fontsize=8,color=BLUE)
    for row in (7.65,10.28):
        for u in [*np.linspace(-.8,3.1,4),*np.linspace(11,19.4,8)]:
            rect(d,u,row,1.0,1.78,'#e2e6ea',BLUE,.6)
    core(d,western=False)
    for u,v,w,h in ((6.35,8.7,4.1,4.62),(35.8,15.55,4.3,4.55)):
        rect(d,u,v,w,h,'white',BLUE,.9)
    d.text(13.6,4.8,'屋面设备组\n离轴航片复核',ha='center',va='center',fontsize=8,color=BLUE)
    fig.legend(handles=[Line2D([0],[0],color=BLUE,label='图读线索与标注'),Line2D([0],[0],color=ORANGE,ls='--',label='待核隔墙与辅助通行'),Line2D([0],[0],color=GREEN,label='预审通行关系')],loc='outside lower center',ncol=3,frameon=False)
    fig.savefig(ROOT/'预审_分层平面与通行.png',dpi=150,facecolor=PAPER)
    plt.close(fig)

    with gzip.open(ROOT/'terrain_input.json.gz','rt',encoding='utf-8') as file:
        t=json.load(file)
    verts=np.array(t['vertices']); terrain=tri.Triangulation(verts[:,0],verts[:,1],np.array(t['faces'])); interp=tri.LinearTriInterpolator(terrain,verts[:,2]);
    pos=origin+27*east-0.94*north
    contact=float(interp(*pos)); data={'part_id':'SYSU-SC-DRAFT-PART-000137','axis_origin_v01_xy':list(origin),'axis_east_unit_xy':list(east),'axis_north_unit_xy':list(north),'relative_level_design_m':LEVELS,'roof_design_relative_m':ROOF,'roof_finish_alternate_note_m':35.25,'candidate_south_entry_model_uv':[27,-.94],'candidate_south_entry_world_xy':list(pos),'candidate_south_entry_v01_surface_z_m':contact,'entry_state':'inferred_pending_existing_door_by_CAD','post_elevation_outside_relative_m':-.6,'floor_layout_evidence_ids':['D137-CAD26','D137-FENCE26','D137-ROOM25']}
    (ROOT/'预审骨架参数.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')

if __name__=='__main__':
    main()

