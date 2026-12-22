"""Draw measured comparison sheets from the archived TIN and local patch."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon as PlotPolygon
import matplotlib.tri as mtri
import numpy as np
from shapely.geometry import box, shape

from fit_library import (APRON_UV, FEATURE_ID, HERE, R05, R06, R07, STEPS_UV,
                         W, CampusTIN, Terrain, load, one_record, uv, world)


GRAY = "#85857d"
GREEN = "#425d43"
GOLD = "#a87954"
STROKE = "#2f3931"


def set_fonts():
    p=Path("C:/Windows/Fonts/msyh.ttc")
    if p.is_file():
        fm.fontManager.addfont(p)
        plt.rcParams["font.family"]=fm.FontProperties(fname=p).get_name()
    plt.rcParams.update({"font.size":9,"axes.unicode_minus":False})


def sections():
    data=load(HERE/"图书馆挖填与断面.json")["sections"]
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    keys=("W","X","S","N")
    for k,ax in zip(keys,axes.flat,strict=True):
        row=data[k]
        points=row["points"]
        distance=np.array([p["station_m"] for p in points])+row["from_uv"][k=="X"]
        old=[p["old_z_m"] if p["old_z_m"] is not None else np.nan for p in points]
        new=[p["grade_z_m"] if p["grade_z_m"] is not None else np.nan for p in points]
        walk=[p["visible_z_m"] if p["grade_z_m"] is not None and
              p["visible_z_m"]-p["grade_z_m"]>.002 else np.nan for p in points]
        ax.plot(distance,old,color=GRAY,ls=(0,(4,3)),lw=1.6)
        ax.fill_between(distance,old,new,where=np.array(new)>old,color="#c3d4bb",alpha=.7)
        ax.fill_between(distance,old,new,where=np.array(new)<old,color="#dec1a9",alpha=.7)
        ax.plot(distance,new,color=GREEN,lw=2.1)
        ax.plot(distance,walk,color=GOLD,lw=1.9)
        ax.set_title(row["label"],loc="left",fontweight="bold",color=STROKE)
        ax.set_xlabel("建筑局部坐标 V（m）" if k=="X" else "建筑局部坐标 U（m）")
        ax.set_ylabel("显示标高（m）")
        ax.set_ylim(20.35,25.95)
        ax.grid(lw=.35,alpha=.38)
        ax.spines[["top","right"]].set_visible(False)
    handles=[Line2D([0],[0],color=GRAY,ls="--",label="R06 连续地表"),
             Line2D([0],[0],color=GREEN,label="M3.1 连续地表"),
             Line2D([0],[0],color=GOLD,label="保存石阶及铺面")]
    fig.legend(handles=handles,loc="outside lower center",ncol=3,frameon=False)
    fig.suptitle("南校园图书馆西入口  |  同坐标断面",fontsize=17,fontweight="bold",color=STROKE)
    fig.savefig(HERE/"图书馆西入口同坐标剖面.png",dpi=176,facecolor="white")
    plt.close(fig)


def outline(ax, poly, **kwargs):
    if poly.is_empty:
        return
    if poly.geom_type=="Polygon":
        ax.add_patch(PlotPolygon(np.asarray(poly.exterior.coords),closed=True,**kwargs))
    else:
        for part in poly.geoms:
            outline(ax,part,**kwargs)


def draw_triangles(ax, terrain, material_map, zorder):
    loc=uv(terrain.vertices[:,:2])
    tris=loc[terrain.faces[:,:3]]
    colors=[material_map.get(terrain.palette[c]["name"],"#d9ddcf")
            for c in terrain.faces[:,3]]
    ax.add_collection(PolyCollection(tris,facecolors=colors,edgecolors="face",
                                     linewidths=.2,zorder=zorder))
    plot=mtri.Triangulation(loc[:,0],loc[:,1],terrain.faces[:,:3])
    z=terrain.vertices[:,2]
    lines=ax.tricontour(plot,z,levels=np.arange(20.75,25.51,.5),linewidths=.48,
                        colors="#879180",alpha=.77,zorder=zorder+1)
    ax.clabel(lines,fmt="%.1f",inline=True,fontsize=6.8,zorder=zorder+2)


def plan():
    patch=load(HERE/"图书馆补片.json.gz")
    base=load(R06/"入口装配数据.json.gz")["palette"]
    raw=np.load(R06/"精修后连续地表.npz")
    tin=CampusTIN(dict(vertices=raw["vertices"],faces=raw["faces"],materials=base))
    mask=world(box(-71,-9,5,47)).buffer(1)
    old=tin.surface(mask)
    new=Terrain(patch["vertices"],patch["faces"],patch["palette"])
    opening=load(R05/"中轴精修装配数据.json.gz")
    old_road=next(o for o in opening["new_objects"] if o["id"]==FEATURE_ID)
    follow=patch["environment_actions"][0]
    support=load(R07/"R06场地保存网格.json.gz")["selected_supports"]
    space=load(R05/"冻结空间索引.json")["mass_outlines"]
    footprint=next(x["shape"] for x in space if x["part_id"]==patch["part_id"])
    footprint=shape(footprint)
    footprint=np.array(footprint.exterior.coords)
    palette={"背景地表":"#cad5be","335 · Grade":"#aebbad","草坪和绿地":"#bbc7ab",
             "步行与场地":"#d7cdb9","文献支持 · R05 景观道缝底":"#c0b2a0","R05 · 湖前草坡":"#c4cdb6"}
    fig,axs=plt.subplots(1,2,figsize=(12,6.35),layout="constrained",sharex=True,sharey=True)
    for ax,name,walk in zip(axs,("R06","M3.1"),(old_road,follow),strict=True):
        draw_triangles(ax,old,palette,1)
        if name=="M3.1":
            draw_triangles(ax,new,palette,4)
        pv=np.array(walk["vertices"])
        faces=np.array(walk["faces"])
        triangles=pv[faces[:,:3]]
        normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])[:,2]
        uvs=uv(triangles[:,:,:2])
        selector=(normals>5e-8)&(uvs[:,:,0].max(1)>-71)&(uvs[:,:,0].min(1)<5)&(
            uvs[:,:,1].max(1)>-9)&(uvs[:,:,1].min(1)<47)
        ax.add_collection(PolyCollection(uvs[selector],facecolors="#b5a194",edgecolors="none",zorder=12))
        ax.add_patch(PlotPolygon(uv(footprint),closed=True,facecolor="#9fa39b",
                                 edgecolor=STROKE,linewidth=.6,alpha=.98,zorder=13))
        for poly,color in [(APRON_UV,"#b3a795"),(STEPS_UV,"#92958a")]:
            outline(ax,poly,facecolor=color,edgecolor="#777a6b",linewidth=.6,zorder=13)
        stair=one_record(support,"W-STAIR")
        coords=uv(np.asarray(stair["vertices"])[:,:2])
        for a,b,hw in [(-12.49,-7.75,6.25),(-6.31,-1.25,5.64)]:
            for u in sorted(set(np.round(coords[(coords[:,0]>a)&(coords[:,0]<b),0],2))):
                ax.plot([u,u],[W-hw,W+hw],lw=.23,color="#e5e0d5",zorder=14)
        ring=np.array(shape(patch["domain"]).exterior.coords)
        ax.plot(*uv(ring).T,ls=(0,(5,4)),color=GREEN,lw=.8,alpha=.9,zorder=16)
        ax.set_title(name,loc="left",fontweight="bold",color=STROKE)
        ax.set_xlim(-70,4.6)
        ax.set_ylim(-6.5,45.5)
        ax.set_aspect("equal")
        ax.set_xlabel("建筑局部坐标 U（m）")
        ax.spines[["top","right"]].set_visible(False)
    axs[0].set_ylabel("建筑局部坐标 V（m）")
    fig.suptitle("南校园图书馆西入口  |  场地平面与等高线",fontsize=17,fontweight="bold",color=STROKE)
    fig.savefig(HERE/"图书馆西入口同坐标平面.png",dpi=190,facecolor="white")
    plt.close(fig)


if __name__=="__main__":
    set_fonts()
    sections()
    plan()
