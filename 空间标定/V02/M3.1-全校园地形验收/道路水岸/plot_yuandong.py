"""Draw the same-coordinate plans and a representative grade cross-section."""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.font_manager import fontManager, FontProperties
import numpy as np
from shapely.geometry import shape

from survey import ENTRIES, FROZEN, HERE, TIN, MeshProbe, line_parts, polygon_parts, read


INK = "#263536"
MUTED = "#536667"
DARK = "#33585a"
PAPER = "#f3f3ec"


def find_font():
    for path in (Path("C:/Windows/Fonts/msyh.ttc"),Path("C:/Windows/Fonts/simhei.ttf")):
        if path.exists():
            fontManager.addfont(path)
            return FontProperties(fname=path).get_name()
    return "sans-serif"


def display_color(material):
    if "hex" in material:
        return material["hex"]
    rgb = np.asarray(material["rgba_linear"][:3])
    srgb = np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1./2.4)-.055)
    return mpl.colors.to_hex(np.clip(srgb,0.,1.))


def main():
    mpl.rcParams.update({"font.family":find_font(),"axes.unicode_minus":False,"text.color":INK,
                         "axes.labelcolor":MUTED,"xtick.color":MUTED,"ytick.color":MUTED,
                         "axes.facecolor":PAPER,"figure.facecolor":PAPER})
    patch = read(HERE/"道路水岸措施.json.gz")["patches"][0]
    frozen = read(FROZEN)
    line = shape(next(r["geometry_local"] for r in frozen["roads"] if r["osm_id"]==patch["source_road_id"]))
    start = np.array(line.interpolate(20.).coords[0])
    vector = np.array(line.interpolate(100.).coords[0])-start
    tangent = vector/np.linalg.norm(vector)
    normal = np.array([-tangent[1],tangent[0]])
    transform = np.column_stack([tangent,normal])
    with np.load(TIN) as data:
        original = data["vertices"]
        old = data["faces"]
    terrain_local = (original[old[:,:3],:2]-start) @ transform
    candidate = ((terrain_local.max(axis=1)>=[-2.,-10.]).all(axis=1)&
                 (terrain_local.min(axis=1)<=[82.,10.]).all(axis=1))
    old_color = np.array([display_color(r) for r in read(ENTRIES)["palette"]])
    patch_color = np.array([display_color(r) for r in patch["palette"]])
    new_faces = np.array(patch["faces"],dtype=int)
    new_verts = np.array(patch["vertices"],dtype=float)
    new_plans = (new_verts[new_faces[:,:3],:2]-start) @ transform
    frozen_extent = shape(frozen["terrain_clip_local_xy"])
    fig = plt.figure(figsize=(13.6,8.1),layout=None)
    fig.text(.055,.92,"园东路沥青面层续接",fontsize=27,weight="bold")
    fig.text(.055,.877,"同一坐标与尺度  ·  既有显示路幅 5.00 m  ·  277.01 m² 原球场面层恢复为沥青",
             color=MUTED,fontsize=12)
    spots = ([.072,.592,.692,.235],[.072,.308,.692,.235])
    region = shape(patch["domain"])
    for i,(rect,title) in enumerate(zip(spots,("R06 保存地表","M3.1 园东路显示补片"),strict=True)):
        ax = fig.add_axes(rect)
        ax.add_collection(PolyCollection(terrain_local[candidate]+[20,0],facecolors=old_color[old[candidate,3]],
                                         linewidths=0,antialiased=False))
        if i:
            ax.add_collection(PolyCollection(new_plans+[20,0],facecolors=patch_color[new_faces[:,3]],
                                             linewidths=0,antialiased=False))
        outline = (np.asarray(region.exterior.coords)-start) @ transform + [20,0]
        ax.plot(outline[:,0],outline[:,1],color="#edf0e5" if i else "#495f59",linestyle=(0,(3,2)),linewidth=.9)
        ax.axvline(60.,color="#faf5db",linewidth=1.,alpha=.9)
        ax.text(60.6,6.5,"A–A",color=INK,weight="bold",fontsize=9,
                bbox={"facecolor":PAPER,"edgecolor":"none","pad":2,"alpha":.93})
        ax.set(xlim=(20.,100.),ylim=(-8.,8.),yticks=[-5,0,5],ylabel="距中心线 / m")
        ax.set_title(title,loc="left",fontsize=12,pad=7.,weight="bold",color=INK)
        ax.set_xticks(np.arange(20,101,10))
        if not i:
            ax.set_xticklabels([])
        else:
            ax.set_xlabel("冻结园东路中心线桩距 / m",labelpad=4)
        for side in ax.spines.values():
            side.set_color("#bec3b8")
        ax.tick_params(length=3,width=.7,labelsize=9)

    inset=fig.add_axes([.80,.58,.166,.255])
    for polygon in polygon_parts(frozen_extent):
        xy=np.asarray(polygon.exterior.coords)
        inset.fill(*xy.T,fc="#e0e5d8",ec="#92a497",lw=.7)
    road_lines = [np.asarray(p.coords) for k in frozen["roads"] for p in line_parts(shape(k["geometry_local"]))]
    inset.add_collection(LineCollection(road_lines,linewidths=.31,colors="#a6b4a5",alpha=.9))
    x,y=(np.asarray(region.exterior.coords)).mean(axis=0)
    inset.scatter(x,y,s=28,color="#b76944",zorder=3,edgecolors=PAPER,linewidths=.55)
    inset.text(.03,.96,"南校园",va="top",transform=inset.transAxes,fontsize=10,weight="bold")
    inset.annotate("北",xy=(.93,.96),xytext=(.93,.80),xycoords="axes fraction",ha="center",va="center",
                   fontsize=8,arrowprops={"arrowstyle":"-|>","color":INK,"lw":.65})
    a,b,c,d=frozen_extent.bounds
    inset.set(xlim=(a-65,c+65),ylim=(b-65,d+65),aspect="equal")
    inset.set_axis_off()

    loc = np.array(line.interpolate(60.).coords[0])
    span = np.linspace(-5,5,241)
    xy = loc + span[:,None]*normal
    old_surface = MeshProbe(original,old[candidate]).top(xy)
    new_height = MeshProbe(new_verts,new_faces).top(xy)
    old_support = np.isfinite(old_surface)
    new_support = np.isfinite(new_height)
    edge_hit = np.isclose(np.abs(span),2.5,atol=1.e-5)
    if not (old_support|edge_hit).all() or not new_support[np.abs(span)<2.49].all():
        raise ValueError("园东路代表断面存在支承缺失")
    ax=fig.add_axes([.072,.066,.692,.143])
    ax.axvspan(-2.5,2.5,color="#d9dfd7",alpha=.8)
    ax.plot(span[old_support],old_surface[old_support],color="#8b6d51",linewidth=2.4,label="R06 高程")
    ax.plot(span[new_support],new_height[new_support],color=DARK,linewidth=1.4,linestyle=(0,(5,2.5)),
            label="M3.1 高程")
    ax.set(xlim=(-5,5),ylabel="显示高程 / m",xlabel="距中心线 / m")
    ax.set_title("A–A 横断面  ·  继承 R06 高程",loc="left",fontsize=12,pad=7,weight="bold",color=INK)
    ax.grid(axis="y",color="#d9ddd3",linewidth=.6)
    ax.tick_params(length=3,width=.7,labelsize=9)
    for side in ax.spines.values():
        side.set_color("#bec3b8")

    swatches=((128,"沥青"),(73,"原球场材料"),(127,"相接混凝土"),(0,"背景地表"))
    legend=fig.add_axes([.81,.326,.15,.17]); legend.set_axis_off()
    for i,(j,label) in enumerate(swatches):
        legend.add_patch(plt.Rectangle((0.,.86-i*.22),.14,.11,facecolor=old_color[j],edgecolor="none"))
        legend.text(.20,.92-i*.22,label,va="center",color=MUTED,fontsize=10)
    ax.legend(loc="center left",bbox_to_anchor=(1.04,.45),frameon=False,fontsize=10)
    fig.savefig(HERE/"园东路同坐标俯视与剖面.png",dpi=165)


if __name__ == "__main__":
    main()
