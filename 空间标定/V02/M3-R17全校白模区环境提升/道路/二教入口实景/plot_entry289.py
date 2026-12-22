"""From the independently reopened section, show the bearing and the relation to both paths."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from entry289_data import HERE,read


def vectors(lines):
    return np.array([[np.nan if x is None else x for x in row] for row in lines],dtype=float).T


def main():
    after=read(HERE/"二教装配独立复验.json")["bearing_section"]
    source=after["profiles"]
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],"axes.unicode_minus":False,
                         "figure.facecolor":"#f8f6f0"})
    fig,axes=plt.subplots(1,2,figsize=(12.8,4.9),sharey=True)
    u,ground,deck,soffit,insert,bottom=vectors(source["接缝中部"])
    for axis,added in zip(axes,(False,True)):
        axis.fill_between(u,soffit,deck,color="#716d63",alpha=.43,label="原上平台断面")
        axis.plot(u,ground,color="#4c664e",lw=2,label="原签地表")
        q,_,y,_,_,_=vectors(source["原上台阶"])
        axis.plot(q,y,color="#8b8b82",lw=1.25,linestyle=(0,(3,3)),label="邻接原上阶")
        q,_,y,_,_,_=vectors(source["原右坡道"])
        axis.plot(q,y,color="#72758a",lw=1.25,linestyle=(0,(4,3)),label="邻接原右坡道")
        axis.fill_between(u,7.35,ground,color="#9dad83",alpha=.24)
        if added:
            axis.fill_between(u,bottom,insert,color="#b48156",alpha=.86,label="新增有根承托")
            axis.annotate("下口嵌入实底",(15.34,7.40),(14.18,7.64),arrowprops={"arrowstyle":"->","color":"#674939"},fontsize=9)
            axis.annotate("上口搭接原平台",(16.4,7.961),(16.,8.42),
                          arrowprops={"arrowstyle":"->","color":"#674939"},fontsize=9)
        else:
            axis.annotate("原相机穿越的空槽",(16.20,7.69),(14.84,7.56),
                          arrowprops={"arrowstyle":"->","color":"#674939"},fontsize=9)
        axis.set_title("重开后的局部承托" if added else "原签名景观接缝",weight="bold",fontsize=12)
        axis.set_xlim(13.92,17.26)
        axis.set_ylim(7.35,8.50)
        axis.set_facecolor("#f8f6f0")
        axis.grid(alpha=.12)
        axis.spines[["top","right"]].set_visible(False)
        axis.set_xlabel("向门厅的局部纵坐标 u（m）")
    axes[0].set_ylabel("世界高程 Z（m）")
    axes[1].legend(loc="lower right",fontsize=8,frameon=False)
    fig.suptitle("二教西入口  ·  台阶与坡道之间的承托剖面",x=.090,y=.964,ha="left",fontsize=17,weight="bold")
    fig.subplots_adjust(top=.82,hspace=.08,wspace=.18,left=.085,right=.98,bottom=.14)
    fig.savefig(HERE/"西入口局部承托同坐标剖面.png",dpi=109)
    plt.close(fig)
    a=HERE/"同机位核图/原样/N14原站位.png"
    b=HERE/"同机位核图/实景/N14原站位.png"
    if a.exists() and b.exists():
        before,axes=plt.subplots(2,2,figsize=(12.3,6.5),gridspec_kw={"height_ratios":[2.,1.]})
        for col,(file,title) in enumerate(((a,"接合前"),(b,"接合后"))):
            data=plt.imread(file)
            axes[0,col].imshow(data)
            axes[0,col].set_title(title,fontsize=13,pad=9)
            axes[1,col].imshow(data[240:315,302:664])
            for row in range(2):
                axes[row,col].axis("off")
        before.suptitle("二教西入口 N14  ·  同机位与接缝局部",x=.068,y=.965,ha="left",fontsize=17,weight="bold")
        before.subplots_adjust(left=.035,right=.965,wspace=.08,hspace=.03,top=.87,bottom=.045)
        before.savefig(HERE/"二教西入口同机位对照.png",dpi=106)


if __name__=="__main__":
    main()
