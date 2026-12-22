"""Render the 609 transverse sections and the directly comparable registered W08 views."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import shapely as sh
from shapely.geometry import Point
from shapely.strtree import STRtree
from dining_shore_data import DATA,GROUND_ID,HERE,PLAN,TABLE,read


def assemble(mode,record,archive,plan):
    key=record["key"]
    old=archive[key]
    face=archive[key+"_face"]
    code=archive[key+"_code"]
    edited={r["face"]:r for r in plan[mode][GROUND_ID]} if mode!="baseline" else {}
    curves={"soil":[],"water":[]}
    for t,i,c in zip(old,face,code):
        type_="water" if c==141 else "soil"
        if i in edited:
            curves[type_].extend(edited[i]["new"])
        else:
            curves[type_].append(t)
    if mode=="low":
        curves["soil"].extend(plan["added_low_pieces"]["whole_lake_retreat"])
        curves["water"].extend(plan["added_low_pieces"]["returned_water"])
    return {k:np.asarray(v) for k,v in curves.items()}


def section(faces,u):
    n=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    mask=np.abs(n[:,2])>1e-9
    faces,n=faces[mask],n[mask]
    n=n[:,:2]/n[:,2,None]
    idx=STRtree(sh.polygons(faces[:,:,:2]))
    out=[]
    for y in np.linspace(9.8,24.0,361):
        p=np.array([u,y])
        ids=idx.query(Point(p),predicate="intersects")
        z=faces[ids,0,2]-np.einsum("ij,ij->i",p-faces[ids,0,:2],n[ids])
        out.append((y,float(np.max(z)) if len(z) else np.nan))
    return np.asarray(out).T


def main():
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],
                         "axes.unicode_minus":False,"figure.facecolor":"#f8f6ef"})
    fig,axs=plt.subplots(1,3,figsize=(13.5,4.9),sharey=True)
    data=np.load(DATA)
    target=next(r for r in read(TABLE)["records"] if r["id"]==GROUND_ID)
    plan=read(PLAN)
    captions=["旧地表与原水","原水位局部退土","统一低水及新湿湾"]
    for ax,mode,caption in zip(axs,("baseline","local","low"),captions):
        terrain=assemble(mode,target,data,plan)
        x,y=section(terrain["soil"],12.08)
        ax.fill_between(x,11.23,y,color="#a19a77",alpha=.71,label="场地剖面")
        x,w=section(terrain["water"],12.08)
        ax.plot(x,w,lw=2.3,color="#2d6f83",label="园西湖显示面")
        ax.fill_between(x,11.23,w,alpha=.19,color="#65a0aa")
        ax.add_patch(Rectangle((12.965,11.33),.47,12.962-11.33,facecolor="#ccc8b5",
                               edgecolor="#554f44",label="原第三柱"))
        ax.add_patch(Rectangle((10.1,12.962),3.7,.175,facecolor="#b8b3a4",edgecolor="#666258"))
        ax.grid(alpha=.16)
        ax.spines[["right","top"]].set_visible(False)
        ax.set_facecolor("#f8f6ef")
        ax.set_xlim(9.9,23.8)
        ax.set_ylim(11.23,13.38)
        ax.set_xlabel("向湖的局部纵坐标 v（m）")
        ax.set_title(caption,loc="left",weight="bold",fontsize=12)
    axs[0].set_ylabel("项目显示标高 Z（m）")
    axs[2].legend(loc="lower right",fontsize=8,frameon=False)
    fig.suptitle("609 湖脚双候选  ·  第三柱同坐标横断",x=.073,y=.972,ha="left",fontsize=17,weight="bold")
    fig.subplots_adjust(left=.076,right=.979,wspace=.13,bottom=.14,top=.83)
    fig.savefig(HERE/"609柱脚与两种水岸断面.png",dpi=106)
    plt.close(fig)
    files=[HERE/"候选静态核图"/m/"W08.png" for m in ("baseline","local","low")]
    if all(p.exists() for p in files):
        fig,axs=plt.subplots(1,3,figsize=(16,4.95))
        for axis,path,title in zip(axs,files,captions):
            within=plt.imread(path)
            axis.imshow(within[85:490,:,:])
            axis.set_title(title,pad=9,fontsize=12)
            axis.axis("off")
        fig.subplots_adjust(left=.025,right=.975,wspace=.065,top=.82,bottom=.10)
        fig.suptitle("康乐园餐厅湖脚 · W08 同机位比较",x=.065,y=.94,ha="left",fontsize=18,weight="bold")
        fig.savefig(HERE/"609湖脚同机位三分支比较.png",dpi=104)


if __name__=="__main__":
    main()
