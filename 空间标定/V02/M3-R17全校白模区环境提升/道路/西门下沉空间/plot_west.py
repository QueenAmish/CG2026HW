"""Plot the independently reopened real entrance support and visible tread elevations."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

from west_common import HERE, read


def vector(rows,key):
    return np.asarray([r[key] if r[key] is not None else np.nan for r in rows])


def section(ax,name,old,new,xaxis):
    s=vector(new,"station_m")
    ground=vector(new,"public_z_m")
    floor=vector(new,"building_floor_m")
    before=vector(old,"public_z_m")
    ax.plot(s,before,color="#af6a4e",lw=1.3,ls="--",label="原 R17 公共地表")
    ax.plot(s,ground,color="#577c64",lw=1.8,label="接合后公共地表")
    ax.plot(s,floor,color="#454852",lw=1.8,label="原保存踏面")
    fill=np.isfinite(before)&np.isfinite(floor)&(before>floor+.008)
    ax.fill_between(s,floor,before,where=fill,color="#d69572",alpha=.23)
    ax.set_title(name,loc="left",fontsize=12)
    ax.set_xlabel(xaxis)
    ax.set_ylabel("显示高程 Z (m)")
    ax.grid(alpha=.18)
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(loc="lower left" if "南" in name else "upper right",ncols=1,fontsize=8,framealpha=.90)


def plot():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        plt.rcParams["font.family"]=FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    r=read(HERE/"西门入户保存重开验收.json")
    fig,ax=plt.subplots(1,2,figsize=(9.2,4.3),layout="constrained")
    section(ax[0],"628 南侧门洞的原踏步",r["original_sections"]["south"],r["saved_section_controls"]["south"],"自街面向门洞 v (m)")
    section(ax[1],"628 东门最低踏面与场地",r["original_sections"]["east"],r["saved_section_controls"]["east"],"出东门方向 u (m)")
    folder=HERE/"复核图"
    folder.mkdir(exist_ok=True,parents=True)
    fig.savefig(folder/"接合前后原真实网格剖面.png",dpi=104,facecolor="#f9faf8")


if __name__=="__main__":
    plot()
