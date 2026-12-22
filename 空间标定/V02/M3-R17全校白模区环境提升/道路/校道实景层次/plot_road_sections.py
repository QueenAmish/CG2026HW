"""Representative transverse profiles measured on the signed receiving meshes."""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from road_detail_data import HERE,WORK,read


PALETTE={"soft":"#637950","plate":"#a4896e","edge":"#8b7961","asphalt":"#38464e",
         "concrete":"#9e9687","hard":"#9f9a7c","protected":"#884e3d","drain":"#565c60"}
NAMES={
    "YX-S":("逸仙路南段","末排花岗岩板及同高路缘",30),
    "YX-E":("逸仙路东线","保留原齐平石缘",35),
    "YD-L":("园东路湖东段","沥青车行面与现有软侧场地",37),
    "LN-E":("岭南路东段","原未确认车道与两侧外场",38),
    "KL-H":("康乐路东段","混凝土车行面及侧缘",40)
}


def main():
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],
                         "axes.unicode_minus":False,"figure.facecolor":"#fbfaf3"})
    by_road=read(WORK/"四路原面横断实测.json")["by_road"]
    fig,axes=plt.subplots(3,2,figsize=(11.,8.15))
    for ax,case in zip(axes.flat,by_road):
        title,subtitle,s=NAMES[case["case"]]
        point=min((d for d in case["profiles"] if "profile" in d),key=lambda p:abs(p["s"]-s))
        records=point["profile"]
        mid=min(records,key=lambda row:abs(row[0]))[1]
        for first,second in zip(records,records[1:]):
            ax.plot([first[0],second[0]],[first[1]-mid,second[1]-mid],color=PALETTE.get(first[2],"#5b5f58"),
                    solid_capstyle="round",lw=2.5)
        p5,median,p95=case["width_m"]
        ax.text(.98,.95,f"中值 {median:g} m",transform=ax.transAxes,color="#50493e",ha="right",va="top")
        ax.set_xlim(-4.9,4.9)
        ax.set_yticks(np.arange(-.30,.36,.10))
        ax.set_ylim(-.22,.33)
        ax.axhline(0,color="#68665a",alpha=.22,lw=.8)
        ax.set_facecolor("#fbfaf3")
        ax.grid(alpha=.16)
        ax.spines[["right","top"]].set_visible(False)
        ax.set_title(title,fontsize=13,loc="left",pad=12,weight="bold")
        ax.text(.02,.94,subtitle,transform=ax.transAxes,color="#64594c",va="top",fontsize=8.4)
        ax.set_ylabel("相对路中高差（m）",fontsize=9)
        ax.set_xlabel("横向离路中（m）",fontsize=9)
    legend=axes[2,1]
    legend.axis("off")
    for i,(key,name) in enumerate((("plate","实铺花岗岩"),("edge","齐平石边"),("asphalt","车行沥青"),
                                   ("concrete","混凝土"),("hard","外侧硬地"),("soft","地表软侧"))):
        y=.84-i*.13
        legend.plot([.10,.25],[y,y],lw=3,color=PALETTE[key],transform=legend.transAxes)
        legend.text(.32,y,name,ha="left",va="center",transform=legend.transAxes,fontsize=10)
    fig.suptitle("四条校道原网格横断  ·  五处代表位置",x=.095,y=.965,ha="left",weight="bold",fontsize=18)
    fig.subplots_adjust(top=.87,wspace=.33,hspace=.74,left=.10,right=.96,bottom=.080)
    fig.savefig(HERE/"实测横断与道路材料.png",dpi=106)
    plt.close(fig)
    original=HERE/"静态核图"/"原样"/"岭南路旧新交接.png"
    final=HERE/"静态核图"/"材质"/"岭南路旧新交接.png"
    if original.exists() and final.exists():
        compare,axes=plt.subplots(1,2,figsize=(13.6,4.8))
        for axis,file,label in zip(axes,(original,final),("原签名地表","按已核道路面层接回")):
            axis.imshow(plt.imread(file))
            axis.set_title(label,pad=10,fontsize=13)
            axis.axis("off")
        compare.subplots_adjust(left=.012,right=.988,top=.86,bottom=.015,wspace=.025)
        compare.suptitle("岭南路东段  ·  新旧石铺同机位",x=.055,y=.968,fontsize=17,ha="left",weight="bold")
        compare.savefig(HERE/"岭南路东段同机位对照.png",dpi=103)


if __name__=="__main__":
    main()
