"""Plot the two saved terrain readings and their difference along the shared edge."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
import numpy as np


ROOT = Path(__file__).resolve().parent


def main():
    report=json.loads((ROOT/"425与427庭院接边回读.json").read_text(encoding="utf8"))
    if not report["passed"]:
        raise ValueError("The saved courtyard seam check must pass before preparing this figure")
    font=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    fontManager.addfont(font.get_file())
    plt.rcParams.update({"font.family":font.get_name(),"axes.unicode_minus":False,"font.size":10.5})
    rows=report["all_samples"]

    def values(key):
        return np.asarray([row[key] for row in rows])

    u=values("u_427_m")
    edge=report["seam"]
    diff=(values("south_edge_z_m")-values("north_edge_z_m"))*1e3
    figure,axes=plt.subplots(2,1,figsize=(11.3,6.4),sharex=True,
                            gridspec_kw={"height_ratios":[2,1]},facecolor="#faf9f4")
    figure.subplots_adjust(top=.82,bottom=.15,left=.115,right=.952,hspace=.22)
    figure.text(.115,.935,"425 与 427 庭院地面接边",ha="left",fontsize=22,weight="bold",color="#162632")
    figure.text(.115,.872,"两栋保存网格沿同一条 V01 交界线回读。427 的局部 v = −17.7 m。",fontsize=11,color="#344750")
    upper,lower=axes
    upper.plot(u,values("south_edge_z_m"),linewidth=2.8,label="425 保存坡面",color="#206079")
    upper.plot(u,values("north_edge_z_m"),linewidth=1.5,ls="--",label="427 保存坡面",color="#a63d2c")
    upper.plot(u,values("frozen_z_m"),linewidth=1.0,ls=":",label="冻结地形",color="#182529")
    upper.set_ylabel("项目显示高程 / m")
    upper.legend(frameon=False,loc="upper center",ncol=3)

    lower.plot(u,diff,color="#165e74",lw=1.15)
    lower.axhline(0,color="#5c747c",lw=.7)
    lower.set_ylim(-.008,.008)
    lower.set_ylabel("425 − 427 高差 / mm")
    lower.set_xlabel("427 局部 u / m")
    for ax in axes:
        ax.axvline(22.9,ls="--",lw=.9,color="#876f4e")
        ax.set_facecolor("white")
        ax.grid(color="#e7ede8",lw=.8)
        ax.spines["right"].set_visible(False)
        ax.spines["top"].set_visible(False)
    overlap=edge["shared_u_range_m"][1]-edge["shared_u_range_m"][0]
    figure.text(.115,.051,f"共边长 {overlap:.2f} m，{edge['sample_count']} 个读点。保存网格的最大高差 {edge['max_vertical_difference_m']*1e3:.4f} mm。",
                fontsize=10,color="#344750")
    figure.savefig(ROOT/"425与427庭院接边剖面.png",dpi=160,facecolor=figure.get_facecolor())
    plt.close(figure)

if __name__=="__main__":
    main()
