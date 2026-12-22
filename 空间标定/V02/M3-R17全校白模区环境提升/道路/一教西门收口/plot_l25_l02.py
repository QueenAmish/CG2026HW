"""Orthographic profiles and registered line comparison for the adopted stair proposal."""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from l02_data import BANK,HERE,R17,RESULT,read


def project(s,u,z):
    pose=read(R17/"工作/精修/站位初样/L25_原位退回.json")
    m=np.asarray(pose["projection"])
    axes=read(BANK)["axis"]
    x,y=np.asarray(axes["toe"])+np.asarray((s,u))@np.asarray((axes["s"],axes["u"]))
    local=(np.array((x,y,z))-m[:3,3])@m[:3,:3]
    k=pose["lens"]*900/36
    return 450-k*local[0]/local[2],299+k*local[1]/local[2]


def profile(ax,name,nose,levels,ground,color):
    us,p=[],[]
    for s,z in zip(nose,levels):
        if us:
            us.append(s)
            p.append(p[-1])
        us.append(s)
        p.append(z)
    ax.plot(us,p,color=color,label=name,lw=2.1)
    ax.plot([-4.5061,nose[0]],[levels[0],levels[0]],color=color,lw=2.1)
    ax.plot([nose[-1],nose[-1]],[levels[-1],ground],color=color,lw=2.1)


def main():
    original=read(HERE/"L25原照踏步反投影与调整边界.json")
    stairs=original["steps"]
    new=read(RESULT) if RESULT.exists() else None
    nose_new=new["building"]["profile_s"][::-1] if new else np.linspace(-4.2061,-2.8061,6)
    nose_old=[v["modeled_nose_s"] for v in stairs]
    levels=[v["z_with_original_rise"] for v in stairs]
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],"axes.unicode_minus":False,
                         "figure.facecolor":"#f7f6ef"})
    fig,axes=plt.subplots(1,2,figsize=(12.8,5.45))
    a,b=axes
    a.set_facecolor("#f7f6ef")
    for k,item in enumerate(stairs):
        m,n=item["line_y_slope_intercept"]
        xp=np.array([247.,557.])
        a.plot(xp,m*xp+n,color="#825942",lw=1.3,label="沿原照提取的六条鼻口" if k==0 else None)
        for mode,s,color in (("原签名台阶",nose_old[k],"#898b83"),("修订踏面",nose_new[k],"#275e60")):
            samples=[project(s,u,levels[k]) for u in np.linspace(-7.44,7.44,18)]
            xs,ys=np.asarray(samples).T
            a.plot(xs,ys,color=color,linewidth=1.14,alpha=.8,label=mode if k==0 else None)
    a.set_xlim(50,620)
    a.set_ylim(590,443)
    a.set_xlabel("L25 像素横坐标")
    a.set_ylabel("像素纵坐标")
    a.set_title("相机已配准的鼻口投影",loc="left",fontsize=13,weight="bold")
    a.legend(loc="lower right",fontsize=8.2,frameon=False)
    b.set_facecolor("#f7f6ef")
    ground=17.2265
    profile(b,"原台阶",nose_old,levels,ground,"#81908a")
    profile(b,"修订台阶",nose_new,levels,ground,"#275e60")
    b.plot([nose_new[-1],-.032],[ground,17.222],color="#a17953",lw=3,label="新增平坪与原R06接合")
    b.axvline(-.032,color="#b39e86",lw=.85,ls="--")
    for p,q in zip(nose_new,nose_old):
        b.plot((p,q),(17.285,17.285),alpha=.12,color="#526666",linewidth=.8)
    b.set_xlabel("沿入口向西的局部 s（m）")
    b.set_ylabel("绝对 Z（m）")
    b.set_xlim(-4.65,.20)
    b.set_ylim(17.12,17.88)
    b.set_title("保留六级高程后的进深与外侧承托",loc="left",fontsize=13,weight="bold")
    b.legend(loc="upper right",fontsize=8.2,frameon=False)
    for ax in axes:
        ax.grid(alpha=.20)
        ax.spines[["right","top"]].set_visible(False)
    fig.suptitle("一教西门外阶  ·  L25 照片鼻口与实网复核",x=.083,y=.96,ha="left",weight="bold",fontsize=17)
    fig.subplots_adjust(left=.085,right=.963,wspace=.33,top=.80,bottom=.15)
    fig.savefig(HERE/"L25照片鼻口与西阶实际剖面对照.png",dpi=105)


if __name__=="__main__":
    main()
