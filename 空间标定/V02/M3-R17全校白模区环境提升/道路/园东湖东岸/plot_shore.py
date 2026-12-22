"""Draw the real source and authored wet-to-dry profiles at two representative sites."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

from east_common import CLIP, HERE, WATER_Z, read, write


def draw_profile(ax,data,station,title):
    working=min(data["old"],key=lambda r:abs(r["station_m"]-station))
    xyz=np.asarray(working["top"],dtype=float)
    edge=xyz[2,:2]
    normal=(xyz[-1,:2]-xyz[0,:2]);normal/=np.linalg.norm(normal)
    at=(xyz[:,:2]-edge)@normal
    origin=np.asarray([r if r is not None else np.nan for r in working["original_height"]],dtype=float)
    ax.axhline(WATER_Z,color="#458094",ls="--",lw=1.1,label="原显示水位")
    ax.plot(at,origin,c="#a37656",lw=1.85,marker=".",label="原保存岸面")
    ax.plot(at,xyz[:,2],c="#476753",lw=1.85,marker=".",label="局部新岸湿脚")
    ax.fill_between(at,origin,xyz[:,2],where=np.isfinite(origin)&(xyz[:,2]>=origin),alpha=.16,color="#718b70")
    ax.set_title(title,loc="left",fontsize=11)
    ax.set_xlabel("向岸内距离（m）")
    ax.set_ylabel("显示高程（m）")
    ax.grid(alpha=.22)
    ax.legend(loc="upper right",fontsize=8,framealpha=.91)
    ax.spines[["top","right"]].set_visible(False)


def run():
    assets=read(CLIP.with_suffix(".json"))
    bg=Path("C:/Windows/Fonts/msyh.ttc")
    if bg.exists():
        plt.rcParams["font.family"]=FontProperties(fname=bg).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    with_stable={i["component_id"]:i for i in assets}
    fig,axes=plt.subplots(1,2,figsize=(9.3,4.6),layout="constrained")
    draw_profile(axes[0],with_stable["R17/EAST-LAKE/SOUTH/BANK"],95.5,"东南角湿脚与原干岸")
    draw_profile(axes[1],with_stable["R17/EAST-LAKE/NORTH/BANK"],194.5,"北岸原低石边的自然承托")
    path=HERE/"复核图"
    path.mkdir(exist_ok=True)
    fig.savefig(path/"原位岸脚横剖.png",dpi=113,facecolor="#f9faf6")
    write(HERE/"园东湖局部新增岸缘范围.geojson",{"type":"FeatureCollection","features":[
        {"type":"Feature","properties":{"id":r["component_id"],"kind":r["type"],"actual_plan_m2":r["area_m2"]},"geometry":r["plan"]} for r in assets]})


if __name__=="__main__":
    run()
