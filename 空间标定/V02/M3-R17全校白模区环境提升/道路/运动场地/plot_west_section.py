"""Show one stadium cross section from signed mesh rays, with millimetre overlay detail."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sports_common import HERE, WORK, read


def main():
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],
                         "axes.unicode_minus":False,"figure.facecolor":"#f7f7f1"})
    rows=next(s for s in read(WORK/"西球场西横断面来源.json") if s[0][1]==-180.)
    x=np.asarray([r[0] for r in rows])
    data=np.full((3,len(rows)),np.nan)
    for j,row in enumerate(rows):
        for identity,z,_,_ in row[2:]:
            if identity.startswith("CAMPUS/TERRAIN") and np.isnan(data[0,j]):
                data[0,j]=z
            if identity.endswith("/1100873669"):
                data[1,j]=z
            if identity.endswith("/1100873670"):
                data[2,j]=z
    figure,axes=plt.subplots(2,1,figsize=(11.7,5.9),sharex=True,
                             gridspec_kw={"height_ratios":[1.4,1.]})
    axes[0].plot(x,data[0],label="签名地表与接边",color="#304435",linewidth=2)
    axes[0].plot(x,data[1],label="旧足球面",color="#68985b",linewidth=1)
    axes[0].plot(x,data[2],label="旧道面",color="#aa5639",linewidth=1)
    axes[0].set_ylabel("世界 Z（m）")
    axes[0].legend(loc="upper center",ncol=3,frameon=False)
    both=np.isfinite(data[1])&np.isfinite(data[2])
    axes[1].plot(x,(data[1]-data[0])*1000,color="#68985b",label="旧足球面距实底")
    axes[1].plot(x,(data[2]-data[0])*1000,color="#aa5639",label="旧道面距实底",
                 linestyle=(0,(2,2)),linewidth=1.8)
    axes[1].fill_between(x,-.5,7.8,where=both,color="#b78b64",alpha=.2,label="旧面同坐标交叠")
    axes[1].axhline(0,color="#304435",linewidth=1.0)
    axes[1].set_ylim(-.5,8.5)
    axes[1].legend(loc="upper center",ncol=3,frameon=False,fontsize=8)
    axes[1].set_ylabel("叠面距实底（mm）")
    axes[1].set_xlabel("V01 东向 X（m）  ·  西侧向东")
    for ax in axes:
        ax.set_facecolor("#f7f7f1")
        ax.grid(alpha=.18)
        ax.spines[["right","top"]].set_visible(False)
    figure.suptitle("西大球场共面复核  ·  Y = −180 m",x=.112,y=.95,ha="left",weight="bold",fontsize=17)
    figure.subplots_adjust(top=.85,hspace=.18,bottom=.12)
    path=HERE/"复核图"/"西大球场旧叠面剖面.png"
    figure.savefig(path,dpi=100)
    plt.close(figure)
    figure,axes=plt.subplots(1,2,figsize=(10.8,5.9))
    pairs=((WORK/"西大球场顶视_消重前.png","原签名叠层"),
           (HERE/"复核图"/"白模"/"西大球场顶视.png","停用共面旧层后"))
    for axis,(file,label) in zip(axes,pairs):
        data=plt.imread(file)
        axis.imshow(data[10:665,112:635])
        axis.set_title(label,fontsize=13,pad=9)
        axis.axis("off")
    figure.subplots_adjust(top=.86,wspace=.08,bottom=.015,left=.025,right=.975)
    figure.suptitle("西大球场  ·  原顶视同坐标对照",x=.055,y=.967,ha="left",weight="bold",fontsize=16)
    figure.savefig(HERE/"复核图"/"西大球场原顶视消重对照.png",dpi=100)


if __name__=="__main__":
    main()
