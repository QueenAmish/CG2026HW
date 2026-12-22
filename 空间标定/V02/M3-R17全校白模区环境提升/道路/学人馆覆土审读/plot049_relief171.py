"""Make same-coordinate sections and plan from the exact audited 049 mesh samples."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
import numpy as np

from audit049_relief171 import APPROACH, HERE, audit, inside, read


F=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
RAW='#b45c40'
NEW='#347865'
BEAM='#8997a2'
SITE='#e2d8b8'
PALE='#f7f5ee'


def plotted(axis,geom,color,alpha,label=None):
    polygons=[geom] if geom.geom_type=='Polygon' else geom.geoms
    for p in polygons:
        if p.geom_type!='Polygon':
            continue
        boundary=np.asarray(p.exterior.coords)
        axis.fill(boundary[:,0],boundary[:,1],facecolor=color,edgecolor=color,linewidth=.8,alpha=alpha,label=label)
        for hole in p.interiors:
            q=np.asarray(hole.coords)
            axis.fill(q[:,0],q[:,1],color=PALE)
        label=None


def main():
    valid, before, after, bas, floor, change=audit(section_data=True)
    assert valid['passed']
    fig=plt.figure(figsize=(12.6,9),layout='constrained',facecolor=PALE)
    grid=fig.add_gridspec(3,2,width_ratios=[.84,1.2])
    top=fig.add_subplot(grid[:,0])
    top.set_facecolor(PALE)
    top.set_title('平面叠合 · V01 世界米制',fontproperties=F,loc='left',fontsize=15)
    plotted(top,bas,BEAM,.58)
    plotted(top,change,RAW,.44)
    plotted(top,APPROACH,NEW,.72)
    from shapely.geometry import shape
    geoms=read(HERE/'学人馆可动与保留范围.geojson')['features']
    for feature in geoms:
        name=feature['properties']['name']
        if (name.startswith('CAMPUS/PAVE/way/1554389150') or name=='R17/NORTH/JOIN/049'):
            plotted(top,shape(feature['geometry']),SITE,.87)
    for y in (540.6,574.4,608.1):
        top.plot([83,149],[y,y],ls='--',color='#6c736c',lw=.5)
    top.text(139.,579.4,'北湖西道',fontproperties=F,fontsize=9,rotation=80.)
    top.text(129.1,570.1,'东门石坪',fontproperties=F,fontsize=9,rotation=81.,color=NEW)
    top.set_xlim(80,150);top.set_ylim(505,635);top.set_aspect('equal')
    top.set_xlabel('X（m）',fontproperties=F);top.set_ylabel('Y（m）',fontproperties=F)
    top.grid(alpha=.15)
    legend=[Patch(facecolor=RAW,alpha=.55,label='拟退让的室内公共地表'),
            Patch(facecolor=NEW,alpha=.66,label='受保护原东门铺面'),
            Patch(facecolor=SITE,alpha=.85,label='沿湖西道与门前连接')]
    top.legend(handles=legend,prop=F,fontsize=9,frameon=False,loc='lower right')
    for j,(y,note) in enumerate(((540.6,'南段首层与地库'),(574.4,'主门与沿湖西道'),(608.1,'北阶梯井附近'))):
        axis=fig.add_subplot(grid[j,1])
        xs=np.linspace(82.,148.,2201)
        xy=np.c_[xs,np.full(len(xs),y)]
        z0,z1=before.sample(xy),after.sample(xy)
        exists=np.isfinite(z0)&np.isfinite(z1)
        z0[~exists]=np.nan;z1[~exists]=np.nan
        z_b=inside(bas,xy);z_l=inside(floor,xy)
        removed=exists&(z0>z1+.014)
        axis.plot(xs,z0,color=RAW,lw=1.5,ls='--')
        axis.plot(xs,z1,color=NEW,lw=1.7)
        axis.fill_between(xs,z0,z1,where=removed,color=RAW,alpha=.16)
        axis.fill_between(xs,.394,.62,where=z_b,color=BEAM,alpha=.59)
        axis.fill_between(xs,3.914,4.14,where=z_l,color=BEAM,alpha=.59)
        axis.set_xlim(82,148);axis.set_ylim(.05,5.8)
        axis.set_title(f'{note} · Y={y:.2f} m',fontproperties=F,loc='left',fontsize=13)
        axis.set_xlabel('X（m）',fontproperties=F);axis.set_ylabel('显示高程（m）',fontproperties=F)
        axis.grid(axis='y',alpha=.24)
        axis.spines[['top','right']].set_visible(False)
    fig.suptitle('学人馆室内退让与北湖现有地面核验',fontproperties=F,fontsize=22)
    fig.savefig(HERE/'学人馆覆土对照与剖面.png',dpi=150,facecolor=fig.get_facecolor())


if __name__=='__main__':
    main()
