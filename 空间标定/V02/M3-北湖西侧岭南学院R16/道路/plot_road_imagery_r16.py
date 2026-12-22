"""Register the existing Esri tiles to V01 and plot road evidence at true model XY."""

from pathlib import Path

from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.transforms import Affine2D
import numpy as np
from PIL import Image
from pyproj import Transformer
from shapely.geometry import shape

from survey_r16 import FROZEN, HERE, ORIGIN, REGION, digest, read, write

FONT = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
TILES = HERE.parent / "工作/航片取证"
PREVIEW = HERE / "取证暂存"
LEVEL = 19
PIX = 2 * np.pi * 6378137 / (256 * 2**LEVEL)
PINS = {
    "北": ((120.675629, 487.434479), (127, 493)),
    "南": ((93.071, 336.546), (96, 342)),
    "伍沾德堂南口": ((94, 448.5), (74, 436)),
    "丰盛堂东侧": ((47, 434), (30, 449)),
    "伍舜德图书馆": ((66.6, 370), (62, 362)),
    "岭南堂": ((128.6, 400), (138, 398)),
}


def registered_tiles():
    rows = []
    for entry in sorted(TILES.glob("影像_*.jpg")):
        north, east = map(int, entry.stem.split("_")[1:])
        rows.append((entry, north, east))
    if len(rows) < 6:
        raise ValueError("R16 共享航片不足。")
    n0=min(n for _,n,_ in rows)
    e0=min(e for _,_,e in rows)
    mosaic=Image.new("RGB",(256*(max(e for _,_,e in rows)-e0+1),256*(max(n for _,n,_ in rows)-n0+1)))
    for path,n,e in rows:
        with Image.open(path) as im:
            if im.size!=(256,256):
                raise ValueError(f"航片瓦片尺寸不符 {path}")
            mosaic.paste(im,((e-e0)*256,(n-n0)*256))
    mercator_origin = (256*e0*PIX - np.pi*6378137, np.pi*6378137 - 256*n0*PIX)
    tx=Transformer.from_crs(3857,32649,always_xy=True)

    def xy(dx,dy):
        return np.array(tx.transform(mercator_origin[0]+dx*PIX,mercator_origin[1]-dy*PIX)) - ORIGIN

    w,h=mosaic.size
    p0=xy(0,0)
    dx=(xy(w,0)-p0)/w
    dy=(xy(0,h)-p0)/h
    error=float(np.linalg.norm(xy(w,h)-p0-w*dx-h*dy))
    to_local=Affine2D.from_values(dx[0],dx[1],dy[0],dy[1],p0[0],p0[1])
    return mosaic,to_local,{"provider":"Esri World Imagery","tile_zoom":LEVEL,"3857_top_left_m":mercator_origin,
                            "3857_metres_per_px":PIX,"V01_origin_E_N_m":ORIGIN,"V01_upper_left_px_edge_m":p0.tolist(),
                            "V01_local_dX_per_px_m":dx.tolist(),"V01_local_dY_per_px_m":dy.tolist(),
                            "affine_opposite_corner_error_m":error,"rows":[{"file":f.name,"x":e,"y":n,
                            "sha256":digest(f)} for f,n,e in rows]}


def draw(ax,mosaic,affine,overlay):
    w,h=mosaic.size
    ax.imshow(mosaic,extent=(0,w,h,0),transform=affine+ax.transData,interpolation="none")
    ax.set(xlim=(-46,158),ylim=(333,512),aspect="equal",xlabel="V01 X (m)",ylabel="V01 Y (m)")
    ax.tick_params(labelsize=8)
    if not overlay:
        return
    r=read(FROZEN)
    ring=np.array(REGION.exterior.coords)
    ax.plot(*ring.T,color="#f7e282",lw=.9,ls="--",alpha=.8)
    for row in r["mass_outlines"]:
        g=shape(row["shape"])
        if not g.intersects(REGION):
            continue
        for p in (g.geoms if g.geom_type=="MultiPolygon" else (g,)):
            ax.plot(*np.asarray(p.exterior.coords).T,color="#ace2b0",lw=.72)
    d=read(HERE/"道路原地表与冻结路网断面.json")
    for row in d["inventory"]:
        g=shape(row["geometry_local"])
        main=row["osm_id"] in {"way/300949482","way/1554389150"}
        motor=row["tags"].get("highway") == "service" and not main
        ax.plot(*np.asarray(g.coords).T,color="#73ccef" if main else "#f3a695" if motor else "#fff1ad",
                lw=.95,ls="-" if main else "--",alpha=.94)
    for name, (anchor, label) in PINS.items():
        ax.scatter(*anchor,s=13,c="#fff3a1",ec="#4d4227",lw=.4,zorder=8)
        ax.annotate(name,anchor,xytext=label,color="#fdfbed",fontproperties=FONT,fontsize=8,
                    arrowprops={"arrowstyle":"-","color":"#fff3a1","lw":.5},
                    bbox={"facecolor":"#202521","edgecolor":"none","alpha":.65,"pad":1.4})


def main():
    mosaic, transform, meta=registered_tiles()
    fig,axes=plt.subplots(1,2,figsize=(13.5,6))
    for ax,overlay in zip(axes,(False,True),strict=True):
        draw(ax,mosaic,transform,overlay)
    for ax,title in zip(axes,("同址正射影像","坐标标定叠图 · 冻结中线与候选范围"),strict=True):
        ax.set_title(title,fontproperties=FONT,fontsize=12)
    fig.tight_layout()
    fig.savefig(PREVIEW/"R16北湖西侧航片叠图.png",dpi=170)
    plt.close(fig)
    # Two zooms share the physically registered tile transformation.
    fig,axes=plt.subplots(1,2,figsize=(13,7))
    for ax,(x0,x1,y0,y1),title in zip(axes,[(-43,112,376,462),(86,156,345,508)],("西侧四馆之间","中轴与北湖西侧"),strict=True):
        draw(ax,mosaic,transform,False)
        ax.set(xlim=(x0,x1),ylim=(y0,y1))
        ax.set_title(title,fontproperties=FONT,fontsize=11)
        ax.grid(color="white",alpha=.19,lw=.5)
    fig.tight_layout()
    fig.savefig(PREVIEW/"R16航片道路局部近核.png",dpi=155)
    plt.close(fig)
    write(PREVIEW/"R16航片像素对应.json",meta)


def review_figure():
    d=read(HERE/"道路原地表与冻结路网断面.json")
    checks=read(HERE/"道路实体装配与控制.json")["review_controls"]
    north=read(HERE/"R15学人馆承托与北湖西岸连续性.json")
    old=read(HERE/"R15保存地表排除域.geojson")["features"][-1]
    patches=read(HERE/"R16道路独占补片.geojson")["features"]
    fig,axes=plt.subplots(1,2,figsize=(13,6.9),gridspec_kw={"width_ratios":[1.12,1.]})
    ax=axes[0]
    rx,ry=REGION.exterior.xy
    ax.plot(rx,ry,color="#3a474d",lw=.9,ls="--",label="R16 样板边界")
    g=shape(old["geometry"])
    for i,p in enumerate(g.geoms if g.geom_type=="MultiPolygon" else (g,)):
        ax.fill(*p.exterior.xy,color="#d3dce4",label="锁定 R15 实际地表" if i==0 else None,zorder=1)
    for row in read(FROZEN)["mass_outlines"]:
        g=shape(row["shape"])
        if not g.intersects(REGION):
            continue
        shapes=g.geoms if g.geom_type=="MultiPolygon" else (g,)
        for p in shapes:
            ax.fill(*p.exterior.xy,color="#ece8e1",ec="#a59b8e",lw=.65,zorder=2)
        if g.intersection(REGION).area>150.:
            ax.text(*g.centroid.coords[0],row["name"],ha="center",va="center",fontproperties=FONT,fontsize=8,zorder=4)
    roles=set()
    for r in d["inventory"]:
        geometry=shape(r["geometry_local"])
        axis=r["osm_id"] in {"way/300949482","way/1554389150"}
        motor=r["tags"].get("highway")=="service" and not axis
        label="中轴及北湖石铺" if axis else "服务支路" if motor else "支步线与独立阶带"
        ax.plot(*geometry.xy,lw=1.5 if axis else .95,color="#2b6883" if axis else "#a17752" if motor else "#6a8265",
                ls="-" if axis else ":" if r["tags"].get("highway")=="steps" else "--",
                label=label if label not in roles else None,zorder=3)
        roles.add(label)
    for i,r in enumerate(patches):
        p=shape(r["geometry"]).centroid
        ax.scatter(*p.coords[0],s=35,c="#c74d41",ec="white",lw=.6,label="三处同高补面" if i==0 else None,zorder=5)
    north_xy=(120.67562914511655,487.4344794661738)
    south_xy=checks["south_boundary"]["exact_world_xy_m"]
    ax.scatter(*zip(north_xy,south_xy,strict=True),s=23,marker="D",c="#24475f",zorder=5)
    ax.annotate("与 R15 原面接入",north_xy,xytext=(87,501),fontproperties=FONT,fontsize=8,
                arrowprops={"arrowstyle":"-","color":"#24475f","lw":.6})
    ax.annotate("原路续南",south_xy,xytext=(62,341),fontproperties=FONT,fontsize=8,
                arrowprops={"arrowstyle":"-","color":"#24475f","lw":.6})
    ax.set(xlim=(-50,163),ylim=(328,516),aspect="equal",xlabel="V01 X (m)",ylabel="V01 Y (m)")
    ax.set_title("场地分界与原路",fontproperties=FONT,fontsize=12)
    ax.legend(loc="lower left",prop=FONT.copy(),fontsize=7,framealpha=.9,labelspacing=.28)
    axis=axes[1]
    row=next(r for r in d["inventory"] if r["id"]=="way/1554389150/1")
    src=np.asarray([[v[2],v[3]] for v in row["stations"]])
    prior=np.asarray([[v[2],v[3][0]] for v in north["stations"] if v[2]<507.])
    axis.plot(*src.T,color="#31718d",lw=1.8,label="R09 原地表")
    axis.plot(*prior.T,color="#bd6252",lw=1.2,ls="--",label="R15 原地表与学人馆支承")
    axis.axvline(496.91,color="#7b8182",lw=.8,ls=":")
    axis.annotate("学人馆旧接边",(496.91,5.76),xytext=(497.6,6.05),fontproperties=FONT,fontsize=8,
                  arrowprops={"arrowstyle":"-","color":"#596266","lw":.7})
    axis.set(xlim=(487.4,507.),ylim=(4.99,6.56),xlabel="V01 Y (m)",ylabel="Z (m)")
    axis.set_title("北湖西支保存纵剖",fontproperties=FONT,fontsize=12)
    axis.grid(color="#a7afb2",lw=.5,alpha=.4)
    axis.legend(loc="upper right",prop=FONT.copy(),fontsize=8)
    fig.tight_layout()
    fig.savefig(HERE/"道路归属与北接头复核.png",dpi=155)
    plt.close(fig)


if __name__=="__main__":
    main()
    review_figure()
