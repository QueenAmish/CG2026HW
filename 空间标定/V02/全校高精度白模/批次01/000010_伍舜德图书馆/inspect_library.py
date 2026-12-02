"""Plot the actual façade projection against R001 and the designed entry against terrain."""

import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from shapely.geometry import MultiPoint, shape

from build_library import HERE, Library, load, save


def read_gz(path):
    with gzip.open(path,"rt",encoding="utf-8") as stream:
        return json.load(stream)


def plot():
    font_path=Path("C:/Windows/Fonts/msyh.ttc")
    if font_path.exists():
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(font_path)).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    campus=load(HERE/"campus_input.json")
    old=shape(campus["frozen_plan"])
    data=read_gz(HERE/"geometry.json.gz")
    library=Library(campus,read_gz(HERE/"terrain_input.json.gz"))
    outer={"east/stone_shell/stucco","North/wall/stucco","South/wall/stucco","West/wall/stucco"}
    vertices={tuple(p[:2]) for mesh in data["meshes"] if mesh["id"] in outer for p in mesh["vertices"]}
    perimeter=MultiPoint(list(vertices)).convex_hull
    iou=perimeter.intersection(old).area/perimeter.union(old).area
    fig,axes=plt.subplots(1,2,figsize=(12.3,5.75),facecolor="#f8f7f2",gridspec_kw={"width_ratios":[1,1.17]})
    fig.subplots_adjust(left=.078,right=.969,top=.824,bottom=.18,wspace=.265)
    a,b=axes
    for ax in axes:
        ax.set_facecolor("#fbfaf6")
        ax.grid(color="#dad7cf",alpha=.63,linewidth=.58)
        ax.set_axisbelow(True)
    x,y=old.exterior.xy
    a.plot(x,y,color="#577479",linestyle="--",linewidth=2.4,label="冻结 R001",zorder=4)
    x,y=perimeter.exterior.xy
    a.fill(x,y,color="#d8e6e6",alpha=.7,label="外墙投影包络",zorder=2)
    a.plot(x,y,color="#b15536",linestyle="-",linewidth=1.05,zorder=3)
    center=library.world(library.width,library.entry_y,library.f1)
    a.scatter(center[0],center[1],s=26,color="#b15536",zorder=7)
    a.annotate("东入口",(center[0],center[1]),xytext=(center[0]+6,center[1]+7),fontsize=9,
               arrowprops={"arrowstyle":"-","color":"#78503f"})
    a.set_xlabel("东向 X（m）")
    a.set_ylabel("北向 Y（m）")
    a.set_aspect("equal")
    a.legend(loc="upper left",frameon=False,fontsize=9)
    a.set_title("平面对照",loc="left",fontsize=13,color="#2a4848")
    w,yc=library.width,library.entry_y
    xx=np.linspace(w-2.95,w+8.7,170)
    gh=[library.field.z_mapping((x,yc))[0] for x in xx]
    b.plot(xx-w,gh,color="#788076",ls="--",lw=2,label="冻结显示地形截线")
    steps=[(library.step_outer_x-w,library.entry_grade)]
    stride=(library.step_outer_x-w-.84)/9
    for i in range(9):
        x1=library.step_outer_x-i*stride
        x0=x1-stride
        ht=library.entry_grade+(i+1)*.17
        steps.extend(((x1-w,ht),(x0-w,ht)))
    steps.extend(((.84,library.f1),(.0,library.f1),(-2.6,library.f1)))
    b.plot(*zip(*steps),color="#2c7774",linewidth=2.45,label="实体台阶、平台与楼面")
    b.axvline(0,color="#ac6b4c",lw=1.15,ls=":")
    b.scatter([0],[library.f1],color="#ac6b4c",s=22,zorder=8)
    b.set_xlabel("由东外墙向外（m）")
    b.set_ylabel("场景显示高程（m）")
    b.legend(loc="upper right",frameon=False,fontsize=9)
    b.set_title("入口轴向剖面",loc="left",fontsize=13,color="#2a4848")
    fig.text(.077,.922,"伍舜德图书馆 · 轮廓和广阶的几何复核",fontsize=22,weight="bold",color="#283839")
    fig.text(.079,.875,f"墙体包络与 R001 交并比 {iou:.4f}。楼面和入口均采用米制显示坐标。",fontsize=10.5,color="#5b6461")
    fig.text(.079,.071,"外场沿用冻结显示地形。入口台阶按照片和地势拟合，标高为本版白模试显。",fontsize=10,color="#595f58")
    fig.savefig(HERE/"平面与入口剖面.png",dpi=175)
    plt.close(fig)
    save(HERE/"几何对照.json",{"actual_wall_envelope_iou_R001":iou,"outline_area_m2":perimeter.area,
                             "R001_area_m2":old.area,"model_floor_area_m2":data["model"]["total_display_floor_area_m2"],
                             "approx_historic_building_area_m2":5000,"outside_surface_cut_fill_display_m3":0,
                             "entry_threshold_display_z_m":library.f1,"entry_tread_rise_design_m":.17})


if __name__=="__main__":
    plot()
