"""Derived imagery evidence and saved-before/saved-after V01 plan overlays."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
import numpy as np
from PIL import Image
from pyproj import Transformer
from shapely.geometry import shape


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def polygons(mask):
    geo=shape(mask)
    return list(geo.geoms) if geo.geom_type=="MultiPolygon" else [geo]


def rims(mask):
    for p in polygons(mask):
        yield p.exterior.coords[:]
        for hole in p.interiors:
            yield hole.coords[:]


def ortho_evidence(plan):
    geo=load(WORK/"航图像素对应.json")
    paper=np.asarray(Image.open(WORK/geo["image"]).convert("RGB"))
    to_raster=Transformer.from_crs(32649,3857,always_xy=True)
    origin=np.asarray(geo["v01_easting_northing_m"])
    left,top=geo["origin_3857"]
    z=geo["pixel_size_m"]

    def px(coords):
        a=np.asarray(coords)+origin
        x,y=to_raster.transform(a[:,0],a[:,1])
        return (x-left)/z, (top-y)/z

    fig,ax=plt.subplots(figsize=(10.4,6.2),layout="constrained")
    ax.imshow(paper)
    for line in rims(plan["hard_shape"]):
        ax.plot(*px(line),color="#ffd592",linewidth=1.8)
    for part in plan["grass_shapes"]:
        for line in rims(part):
            ax.fill(*px(line),facecolor="#67d59b",edgecolor="#dcfff3",alpha=.62,linewidth=1.4)
    track=[plan["road_interface"]["west_elbow_xy_m"],plan["road_interface"]["east_elbow_xy_m"]]
    ax.plot(*px(track),dashes=(4,3),linewidth=1.4,color="#d0edfe",marker="o",markersize=4)
    for name,xy in (("369 南阶脚",(417.7919,391.6108)),("359 北阶来向",(402.,374.3))):
        t,f=px([xy]); x,y=t[0],f[0]
        ax.plot(x,y,marker="+",color="#fff6eb",markersize=12,markeredgewidth=1.8)
        ax.text(x+7,y-11,name,color="#ffffff",fontproperties=FONT,fontsize=11,
                bbox={"facecolor":"#2c332b","edgecolor":"none","alpha":.72,"pad":2.})
    masks=(Patch(facecolor="#67d59b",label="实拍标定草床"),Patch(facecolor="none",edgecolor="#ffd592",label="拟校正硬铺边线"),
           Patch(facecolor="none",edgecolor="#d0edfe",linestyle="--",label="保留现有道路轴"))
    ax.legend(handles=masks,loc="upper left",prop=FONT,facecolor="#fffaf1",framealpha=.84)
    ax.set(xlim=(335,826),ylim=(362,124))
    ax.axis("off")
    ax.set_title("松涛园北广场与新体育馆南门 · Esri 存档影像定线",fontproperties=FONT,fontsize=14)
    fig.savefig(WORK/"影像证据与边线.png",dpi=165)
    plt.close(fig)


def overlays(plan):
    datasets=[WORK/"R10实际广场三角面.npz",WORK/"R11实际广场三角面.npz"]
    palette={0:"#cfddaa",13:"#c6d796",10:"#84ab69",14:"#d9d4c9",7:"#d4cbc5",8:"#d7c4b6",15:"#aa9f92",201:"#8d9296",2:"#898b8e",9:"#8d9296",204:"#c8b9a3"}
    tracks=[("359",(402.0,374.3)),("369",(417.792,391.611))]
    fig,axes=plt.subplots(1,2,figsize=(15.1,7.2),layout="constrained")
    for i,(p,ax) in enumerate(zip(datasets,axes,strict=True)):
        with np.load(p) as f:
            coords,faces,code=[f[k] for k in ("vertices","faces","codes")]
        ax.add_collection(PolyCollection(coords[faces,:2],facecolors=[palette.get(k,"#c7d3ac") for k in code],edgecolors="none",antialiased=False))
        for key,shape_ in plan["building_axes"].items():
            for line in rims(shape_):
                px,py=np.asarray(line).T
                ax.fill(px,py,facecolor="#eee8db",edgecolor="#999080",linewidth=1.0,alpha=.73,linestyle="--" if i==0 and key=="000277" else "-")
        for line in rims(plan["hard_shape"]):
            x,y=np.asarray(line).T
            ax.plot(x,y,color="#b5543b",linewidth=.9,dashes=(4,2))
        for green in plan["grass_shapes"]:
            for line in rims(green):
                x,y=np.asarray(line).T
                ax.plot(x,y,color="#47774a",linewidth=1.25)
        for name,(x,y) in tracks:
            ax.scatter(x,y,marker="+",s=48,color="#382f36",linewidth=1.2)
            ax.text(x+1.2,y+.8,name,color="#382f36",fontproperties=FONT,fontsize=8)
        ax.grid(color="#6f7664",alpha=.22,linewidth=.55)
        ax.set(xlim=(360,482),ylim=(355,421),aspect="equal",xlabel="V01 X / m",ylabel="V01 Y / m")
        ax.set_title(("R10 保存地表与 369 定位","R11 实际接合后地表与同坐标 369")[i],fontproperties=FONT,fontsize=12)
    axes[0].legend(handles=[Patch(facecolor="#d9d4c9",label="硬铺"),Patch(facecolor="#8d9296",label="道路"),
                            Patch(facecolor="#c6d796",label="原背景或近地草"),Patch(facecolor="none",edgecolor="#b5543b",linestyle="--",label="实景校正边线")],
                   loc="upper right",prop=FONT,framealpha=.92)
    fig.suptitle("松涛园北广场 · 保存前后同坐标叠图",fontproperties=FONT,fontsize=15)
    fig.savefig(HERE/"北广场前后叠图.png",dpi=170)
    plt.close(fig)


if __name__=="__main__":
    plan=load(HERE/"广场边线.json")
    ortho_evidence(plan)
    overlays(plan)
