"""Produce metrically labelled footprint and earthwork audit figures."""

import json
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


HERE=Path(__file__).resolve().parent
VIS=HERE/'visual'
PAPER='#f8f7ed'
INK='#204343'
muted='#647271'
green='#38795f'


def read(name):
    return json.loads((HERE/name).read_text(encoding='utf-8'))


def setup():
    choices=[Path('C:/Windows/Fonts/msyh.ttc'),Path('C:/Windows/Fonts/simhei.ttf')]
    for font in choices:
        if font.exists():
            font_manager.fontManager.addfont(str(font))
            plt.rcParams['font.sans-serif']=[font_manager.FontProperties(fname=str(font)).get_name(),'DejaVu Sans']
            break
    plt.rcParams.update({'axes.unicode_minus':False,'font.size':10,'axes.labelcolor':INK,'xtick.color':muted,
                         'ytick.color':muted,'axes.edgecolor':'#bec9bd','text.color':INK})


def footprint(model):
    selected=model['selected_geometry']
    base=model['basis']
    o=np.asarray(base['origin_xy']);u=np.asarray(base['local_east']);v=np.asarray(base['local_north'])
    def local(poly):
        q=np.asarray(poly)-o
        return np.column_stack((q@u,q@v))
    fig,ax=plt.subplots(figsize=(12,6.8),dpi=170)
    fig.patch.set_facecolor(PAPER);ax.set_facecolor(PAPER)
    fig.text(.064,.936,'马丁堂　|　冻结轮廓与新白模投影',fontsize=22,weight='bold')
    fig.text(.065,.885,'东北区334号 · 米制施工坐标 · 显示几何候选',fontsize=11.7,color=muted)
    fig.subplots_adjust(left=.09,right=.95,top=.81,bottom=.182)
    old=local(selected['frozen_plan_world']['coordinates'][0])
    roof=local(selected['roof_plan_world_xy'])
    wall=local(selected['wall_plan_world_xy'])
    site=local(selected['campus_terrain_replace_world_xy'])
    ax.plot(*site.T,color='#c1cdbe',lw=1,linestyle=':')
    ax.fill(*roof.T,color='#c9d9c4',alpha=.55)
    ax.plot(*roof.T,color='#558b68',lw=1.9)
    ax.plot(*wall.T,color='#17413d',lw=2.3)
    ax.plot(*old.T,color='#a26543',lw=1.6,dashes=(5,3))
    ax.text(-11,10.61,'显示墙身 50.68 × 16.14 m',fontsize=12,weight='bold')
    ax.text(13.5,9.28,'R001 约 997.616 m²',fontsize=10.5,color=muted)
    for check in model['site_contacts']:
        a,b=local([check['xyz'][:2]])[0]
        ax.plot(a,b,marker='o',mec='white',mew=.6,mfc='#8c663e',ms=6)
    for name,a,b in [('南门',0,-3.05),('西南侧门',-23.9,-3.25),('北门',0,22.35)]:
        ax.text(a-.35,b,name,fontsize=9.3,ha='center')
    ax.legend(handles=[Line2D([0],[0],color='#a26543',ls='--',label='冻结 R001'),
                        Line2D([0],[0],color='#17413d',lw=2,label='白模墙脚投影'),
                        Line2D([0],[0],color='#558b68',lw=2,label='盝顶檐界候选'),
                        Line2D([0],[0],color='#c1cdbe',ls=':',label='场地替换范围')],
              frameon=False,loc='upper center',ncol=4,bbox_to_anchor=(.53,-.11),fontsize=9.8)
    ax.set_aspect('equal','box');ax.grid(alpha=.15)
    ax.set_xlabel('建筑东轴 u（m）');ax.set_ylabel('建筑北轴 v（m）')
    fig.text(.065,.051,'有证据的历史长宽用于构造墙身。檐投影口径仍为建模假设。褐色点是保存后墙脚／入口支承回读点。',fontsize=9.6,color=muted)
    fig.savefig(VIS/'footprint_alignment.png',dpi=170,facecolor=PAPER)
    plt.close(fig)


def section_paths(data):
    fig,axes=plt.subplots(1,3,figsize=(15,5.7),sharey=True,dpi=145)
    fig.patch.set_facecolor(PAPER)
    fig.text(.061,.915,'马丁堂　|　入口接地剖面',fontsize=22,weight='bold')
    fig.text(.061,.855,'剖面来自冻结三角场地与修订后的显示面。正距沿各入口向外。',fontsize=11.5,color=muted)
    fig.subplots_adjust(left=.066,right=.965,bottom=.185,top=.735,wspace=.13)
    for ax,row,title in zip(axes,data['cross_section_positions'],('南面主阶','北面后阶','西南小门'),strict=True):
        ax.set_facecolor(PAPER)
        x=np.array([p['distance_from_toe_m'] for p in row['section']]); old=np.array([p['original_display_z_m'] for p in row['section']])
        z=np.array([p['proposed_display_z_m'] for p in row['section']]); toe=row['toe_z_m'];floor=row['thresh_z_m']
        stair_rise=(floor-toe)/row['rises']
        run = row['tread_run_m']
        # In the figure the void below the photographed stair is filled by its stone riser stack.
        stair_x=[0.];stair_z=[toe]
        for i in range(1,row['rises']+1):
            t=-i*run;h=toe+(i-1)*stair_rise
            stair_x.extend((t,t));stair_z.extend((h,h+stair_rise))
        stair_x.append(stair_x[-1]-.32);stair_z.append(floor)
        ax.plot(x,old,ls='--',lw=1.6,color='#a26d51',label='既有地形显示面')
        ax.plot(x,z,lw=2.1,color=green,label='修订地形显示面')
        ax.plot(stair_x,stair_z,lw=2.45,color=INK,label='实体踏面')
        if title=='西南小门':
            ax.plot((0,1.57),(toe,toe),lw=2.5,color=INK)
            ax.text(1.08,toe+.105,'石质平台',ha='center',fontsize=8.6)
        else:
            ax.fill_between(x,old,z,where=z>old,color='#91b69a',alpha=.26)
            ax.fill_between(x,old,z,where=z<old,color='#cf975c',alpha=.20)
        if title=='北面后阶':
            lock=data['north_fade_ends_before_road_center']-row['toe_local_v_m']
            ax.axvspan(lock,6.6,color='#d2ddd5',alpha=.28)
            ax.axvline(lock,color=muted,linestyle=':',linewidth=1.1)
            ax.text(lock+.134,18.79,'既有北高侧显示面',fontsize=8.6,color=muted)
        ax.set_ylim(18.65,21.74);ax.set_xlim(-2.52,6.6);ax.grid(alpha=.2)
        ax.set_title(title,fontsize=12.2,weight='bold');ax.set_xlabel('沿阶脚向外距离（m）')
    axes[0].set_ylabel('显示高程（m）')
    fig.legend(*axes[0].get_legend_handles_labels(),ncol=3,frameon=False,loc='lower center',bbox_to_anchor=(.51,.060))
    fig.text(.064,.034,f"场地显示层挖方 {data['volume_cut_m3']:.2f} m³、填方 {data['volume_fill_m3']:.2f} m³。西南平台为单独支承实体，计量口径见 JSON。",fontsize=9.8,color=muted)
    fig.savefig(VIS/'entrance_sections.png',dpi=145,facecolor=PAPER)
    plt.close(fig)


def north_lane(data):
    spec=data['north_recess_lateral_walk']
    axis=data['frozen_north_road_axis']
    fig,ax=plt.subplots(figsize=(12.1,5.7),dpi=155)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    fig.text(.075,.931,'马丁堂　|　北门后阶的西向联系',fontsize=21,weight='bold')
    fig.text(.075,.856,'沿更新后的侧向小步道，用三角网回读从阶脚到既有场地的高程。',fontsize=11.5,color=muted)
    fig.subplots_adjust(left=.089,right=.95,top=.76,bottom=.253)
    x=np.asarray([r['local_x_m'] for r in spec['section']])
    old=np.asarray([r['frozen_z_m'] for r in spec['section']])
    now=np.asarray([r['adjusted_z_m'] for r in spec['section']])
    ax.plot(x,old,ls='--',lw=1.9,color='#a26d51',label='既有地形显示面')
    ax.plot(x,now,lw=2.6,color=green,label='西向小径实际三角面')
    ax.fill_between(x,old,now,where=now<=old,color='#cf975c',alpha=.23)
    spots=np.asarray(spec['station_pts_xyz_m'])
    ax.scatter(spots[:,0],spots[:,2],s=10,c=INK,label='模型路线站点',zorder=4)
    ax.text(spec['section'][-1]['local_x_m']-.2,now[-1]+.051,'至北后阶脚',ha='right',color=INK)
    ax.set_ylabel('显示高程（m）');ax.set_xlabel('建筑东轴 u（m）')
    ax.set_xlim(-9.238,.37);ax.grid(alpha=.18)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.19),frameon=False,ncol=3)
    delta=axis['max_delta_m'] or 0.
    fig.text(.075,.066,f"既有北道中心线上采样 {axis['sample_count']} 点，显示高程最大改变量 {delta:.3f} m。坡脚和小径属于地形显示推定。",fontsize=10,color=muted)
    fig.savefig(VIS/'north_contact_profile.png',dpi=155,facecolor=PAPER)
    plt.close(fig)


def south_threshold(spec, audit):
    fig,ax=plt.subplots(figsize=(10.3,5.1),dpi=155)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    fig.text(.085,.932,'马丁堂　|　南主门踏台与楼面的对接',fontsize=20,weight='bold')
    fig.text(.085,.857,'从保存后的 Blender 网格分别回读门前、门槛和门后，检查交界两侧是否各有唯一承托面。',fontsize=10.8,color=muted)
    fig.subplots_adjust(left=.105,right=.95,top=.76,bottom=.203)
    a,b=spec['longitudinal_bounds_local_m']
    regions=[('landing','外踏台',a-.49,a,'#b9cdb7'),('threshold','齐平石门槛',a,b,'#dcccaa'),
             ('foyer_floor','门厅楼面',b,b+.55,'#bfd2cf')]
    half=spec['door_width_m']/2
    for key,label,left,right,color in regions:
        ax.fill_between((left,right),-half,half,facecolor=color,alpha=.76)
        ax.text((left+right)/2,half+.10,label,ha='center',fontsize=10.5)
        samples=[row for row in audit['samples'] if row['zone']==key]
        x,y=np.asarray([row['local_xy_m'] for row in samples]).T
        ax.scatter(y,x,c=INK,s=10,zorder=3)
    for v in (a,b):
        ax.axvline(v,color=muted,linewidth=.95,linestyle=':')
    ax.set_ylim(-half-.085,half+.40)
    ax.set_xlim(regions[0][2],regions[-1][3])
    ax.set_xlabel('总图建筑北轴 v（m）');ax.set_ylabel('总图建筑东轴 u（m）')
    ax.grid(axis='y',alpha=.14)
    fig.text(.085,.056,f"共 {audit['sample_count']} 点，目标显示高程 {spec['floor_z_m']:.2f} m，实际最大偏差 {audit['maximum_surface_delta_m']*1000:.4f} mm。接缝构造为白模推定。",fontsize=10,color=muted)
    fig.savefig(VIS/'south_threshold_checks.png',dpi=155,facecolor=PAPER)
    plt.close(fig)


if __name__=='__main__':
    VIS.mkdir(exist_ok=True)
    setup()
    model=read('model.json')
    footprint(model)
    site=read('入口接地与数量.json')
    section_paths(site)
    north_lane(site)
    south_threshold(model['selected_geometry']['south_main_threshold'],read('自检细查.json')['south_threshold'])
