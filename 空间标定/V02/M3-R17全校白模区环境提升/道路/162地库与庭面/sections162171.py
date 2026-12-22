"""Plot engineering sections from the independently read 162 mesh, in local metres."""

from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
import numpy as np
import shapely as sh

from plan_ground162171 import (B1, HERE, L1, L1_LIMIT, MOUTH_END, ROOF, SOIL, SPEC, Surface, UNDER_L1,
                               local, masks, mouth_profile, path, read_components)


FONT=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
INK='#303f43'
STROKE='#7a7064'
CUT='#b65736'
RETAIN='#477767'
STRUCT='#5b6971'
PATCH='#95ad9b'


def label(axis,text):
    axis.set_title(text,fontproperties=FONT,fontsize=13,loc='left',pad=10)


def chart(axis,xlabel='局部 v（m）'):
    axis.grid(alpha=.20,axis='y')
    axis.set_xlabel(xlabel,fontproperties=FONT,color=INK)
    axis.set_ylabel('显示高程（m）',fontproperties=FONT,color=INK)
    axis.tick_params(colors=INK,labelsize=9)
    axis.spines[['top','right']].set_visible(False)


def main():
    meta, npz, index=read_components()
    tris={key:local(npz[row['mesh_key']]) for (part,key),row in index.items() if part!='000283'}
    ground=Surface(tris[SOIL])
    body,roof,floor,stairs,channels=masks(tris)
    fig=plt.figure(figsize=(14,9.3),layout='constrained',facecolor='#f7f5ee')
    grid=fig.add_gridspec(3,2,height_ratios=[1.28,1.,1.])
    plan=fig.add_subplot(grid[0,:])
    shade=fig.add_subplot(grid[1,0])
    entry=fig.add_subplot(grid[1,1])
    axw=fig.add_subplot(grid[2,0])
    axe=fig.add_subplot(grid[2,1])
    fig.suptitle('162 宿舍地库与庭面｜局部实网格剖面',fontproperties=FONT,fontsize=23,color=INK)
    plan.set_facecolor('#f7f5ee')

    def paint(geom,color,linewidth=1.):
        polys=[geom] if geom.geom_type=='Polygon' else geom.geoms
        for polygon in polys:
            a=np.asarray(polygon.exterior.coords)
            plan.fill(a[:,0],a[:,1],color=color,alpha=.35,linewidth=linewidth,edgecolor=INK)
            for hole in polygon.interiors:
                b=np.asarray(hole.coords);plan.fill(b[:,0],b[:,1],color='#f7f5ee')

    paint(roof,PATCH)
    paint(body,'#c3c6c4')
    paint(stairs,CUT)
    for slot in channels.values():
        paint(slot,CUT)
    u,v=np.meshgrid(np.arange(-54.9,54.85,.45),np.arange(-12.,12.1,.44))
    xy=np.c_[u.ravel(),v.ravel()]
    z,_=ground.sample(xy)
    affected=(z>L1+.0295)&sh.intersects_xy(body,xy[:,0],xy[:,1])
    plan.scatter(xy[affected,0],xy[affected,1],s=.34,color=CUT,alpha=.62,label='首层原穿入')
    plan.plot([-54,54],[-12.27,-12.27],ls='--',color=RETAIN,lw=1.3)
    plan.text(1,-23.,'161–162 既有庭面与地库顶板覆土',fontproperties=FONT,fontsize=12,ha='center',color=RETAIN)
    plan.text(-48,20.,'西槽',fontproperties=FONT,fontsize=10,color=CUT)
    plan.text(42.,20.,'东槽',fontproperties=FONT,fontsize=10,color=CUT)
    plan.text(13,-2.,'中梯口',fontproperties=FONT,fontsize=10,color=INK)
    plan.scatter([0],[22.5],s=32,color=INK)
    plan.text(2.,23.,'北门步坡',fontproperties=FONT,fontsize=10,color=INK)
    plan.set_xlim(-62,62);plan.set_ylim(-48,29)
    plan.set_aspect('auto')
    plan.set_xlabel('162 局部 u（m）',fontproperties=FONT)
    plan.set_ylabel('162 局部 v（m）',fontproperties=FONT)
    plan.grid(lw=.4,alpha=.28)
    label(plan,'独立修订范围与原庭面')

    u=np.linspace(-51.,-9.,531)
    xy=np.c_[u,np.full_like(u,3.7)]
    ground_l1,_=ground.sample(xy)
    examined=ground_l1>L1_LIMIT
    shade.fill_between(u,L1,ground_l1,where=(ground_l1>L1),color=CUT,alpha=.26)
    shade.plot(u,ground_l1,color=CUT,lw=1.7)
    shade.plot(u,np.where(examined,np.nan,ground_l1),color=RETAIN,lw=2.1)
    shade.fill_between(u,UNDER_L1,L1,color=STRUCT,alpha=.24)
    shade.axhline(L1,color=STRUCT,lw=1.15)
    shade.set_ylim(10.28,11.12)
    label(shade,'首层室内横剖 · v = 3.70 m')
    chart(shade,'局部 u（m）')

    v=np.linspace(18.16,27.08,257)
    xy=np.c_[np.zeros_like(v),v]
    terrain,_=ground.sample(xy)
    original=Surface(tris['SITE-ENTRY-WALK'])
    floor,_=original.sample(xy)
    entry.plot(v,terrain,color=RETAIN,lw=2.)
    entry.fill_between(v,floor-.21,floor,color=STRUCT,alpha=.38)
    entry.fill_between(v,terrain,floor-.21,where=floor-.21>terrain,color=PATCH,alpha=.83)
    entry.plot(v,floor,color=STRUCT,lw=1.25)
    label(entry,'北步坡剖面 · 灰层为原板，绿带为新增承托')
    chart(entry)

    rail_evidence={}
    for side,axis,uc in zip(channels,(axw,axe),SPEC['north_ramp_u_m']):
        v=np.linspace(-19.20,25.5,500)
        xy=np.c_[np.full(len(v),uc),v]
        terrain,_=ground.sample(xy)
        drive=path(tris['B1-DRIVE-'+side])
        d,_=drive.sample(xy)
        cut=(v>=channels[side].bounds[1])&(v<22.80)
        after=np.where(cut,np.nan,terrain)
        lip=(v>=22.80)&(v<MOUTH_END)
        after[lip]=mouth_profile(xy[lip],uc,ground,float(drive.xyz[:,:,2].max()))
        d_plot=np.where(np.isfinite(d),d,np.nan)
        axis.fill_between(v,d_plot,terrain,where=cut&(terrain>d),color=CUT,alpha=.18)
        axis.plot(v,terrain,ls='--',color=CUT,lw=1.15)
        axis.plot(v,after,color=RETAIN,lw=2.05)
        axis.plot(v,d_plot,color=STRUCT,lw=1.65)
        above0=(v>=-12.15)&(v<=12.15)
        axis.fill_between(v,UNDER_L1,L1,where=above0,color=STRUCT,alpha=.37)
        axis.axvline(22.8,color=STROKE,ls=':',lw=.9)
        axis.set_ylim(4.1,11.65)
        label(axis,'西槽中心纵剖' if side=='WEST' else '东槽中心纵剖')
        chart(axis)
        centre=np.array([[uc,12.14],[uc,22.75], [uc,-19.1],[uc,-12.24]])
        h,_=drive.sample(centre)
        below_court=np.c_[np.full(112,uc),np.linspace(-19.19,-12.21,112)]
        archived_ground,_=ground.sample(below_court)
        archived_drive,_=drive.sample(below_court)
        rail_evidence[side]={'model_ceiling_m':UNDER_L1,'floor_below_north_wall_at_v12_14_m':float(h[0]),
                             'existing_gap_at_v12_14_m':float(UNDER_L1-h[0]), 'minimum_surface_above_original_covered_drive_m':
                             float(np.min(archived_ground-archived_drive))}
    legend=[Patch(facecolor=CUT,alpha=.55,label='原公共土进入的断面'),
            Patch(facecolor=RETAIN,alpha=.66,label='保留或接顺后的公共地表'),
            Patch(facecolor=STRUCT,alpha=.57,label='保存版板及车行坡道')]
    axe.legend(handles=legend,prop=FONT,fontsize=9,loc='lower right',frameon=False)
    fig.savefig(HERE/'162庭面与车槽剖面.png',dpi=155,facecolor=fig.get_facecolor())
    (HERE/'162车槽原净空核对.json').write_text(json.dumps({'checked_from_signed':meta['162_mesh_sha256'],
        'observation': 'Save-file geometry only. Unverified real ductwork, finish heights and clearance are not represented as survey.',
        'ramp_centerline':rail_evidence},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
