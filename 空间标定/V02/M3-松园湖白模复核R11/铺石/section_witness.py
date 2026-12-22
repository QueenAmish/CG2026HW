"""Read one true cross section of the saved assembly and draw its solid stone beds."""

import json
from pathlib import Path

import numpy as np


HERE=Path(__file__).resolve().parent
WIDTH=2.66
ORIGIN=np.array([192.35,329.1402378245-(192.35-139.8996199514)*.151612710108])
THETA=np.radians(-8.6317191954)
TANGENT=np.array([np.cos(THETA),np.sin(THETA)])
NORMAL=TANGENT[::-1]*[-1.,1.]


def calculate(mesh):
    side=(mesh[:,:,:2]-ORIGIN)@TANGENT
    lateral=(mesh[:,:,:2]-ORIGIN)@NORMAL
    choose=(side.min(axis=1)<0.)&(side.max(axis=1)>0.)&(lateral.max(axis=1)>=-WIDTH)&(lateral.min(axis=1)<=WIDTH)
    out=[]
    indices=np.flatnonzero(choose)
    for i in indices:
        s=side[i]
        p=[]
        for a,b in zip((0,1,2),(1,2,0),strict=True):
            if s[a]*s[b]<0.:
                f=s[a]/(s[a]-s[b])
                q=mesh[i,a]+(mesh[i,b]-mesh[i,a])*f
                p.append([round(float((q[:2]-ORIGIN)@NORMAL),6),round(float(q[2]),6)])
        if len(p)==2 and p[0]!=p[1]:
            out.append((int(i),p))
    return out


def bake():
    import sys
    sys.path.insert(0,str(HERE))
    import bpy
    from inspect_paving import digest, ground_parts, native, triangles, xyz

    stored=HERE/"取证暂存"/"铺石跨模块独立复件.blend"
    audit=json.loads((HERE/"铺石跨模块复验.json").read_text(encoding="utf-8"))
    identity=digest(stored)
    if identity!=audit["full_stack_copy_sha256"]:
        raise ValueError("剖面与整合复验版本不同。")
    bpy.ops.wm.open_mainfile(filepath=str(stored),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    ground=[]
    for face in ground_parts(scene):
        fs,_,_=triangles(face)
        ground.extend(p for _,p in calculate(xyz(face)[fs]))
    selected=next(o for o in scene.objects if o.get("component_id")=="R11/PAVING/S01")
    fs,parents,_=triangles(selected)
    codes=native(selected.data.attributes["r11_stone_unit"].data,"value",len(selected.data.polygons),np.int32)
    edging=native(selected.data.attributes["r11_flush_edging"].data,"value",len(selected.data.polygons),np.int32)
    attached={}
    for i,line in calculate(xyz(selected)[fs]):
        p=parents[i]
        row=attached.setdefault(int(codes[p]),{"edging":bool(edging[p]),"branches":[]})
        row["branches"].append(line)
    out={"source_sha256":identity,"origin_xy_m":ORIGIN.tolist(),"transverse_direction":NORMAL.tolist(),
         "ground":ground,"closed_blocks":attached}
    (HERE/"铺石压边实剖.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SOLID CROSS SECTION",len(attached),len(ground),flush=True)


def plot():
    import matplotlib as mpl
    mpl.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.font_manager import FontProperties, fontManager
    from matplotlib.lines import Line2D
    from shapely.geometry import LineString
    from shapely.ops import polygonize

    family="sans-serif"
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        fontManager.addfont(font)
        family=FontProperties(fname=font).get_name()
    mpl.rcParams.update({"font.family":family,"axes.unicode_minus":False,"figure.facecolor":"#f3f4ee",
                         "axes.facecolor":"#f3f4ee","text.color":"#243636","axes.labelcolor":"#435b5a"})
    read=json.loads((HERE/"铺石压边实剖.json").read_text(encoding="utf-8"))
    fig,axs=plt.subplots(1,2,figsize=(13.6,5.75),gridspec_kw={"width_ratios":[1.50,1.]})
    fig.subplots_adjust(left=.072,right=.962,top=.764,bottom=.18,wspace=.34)
    fig.text(.073,.919,"松园路西段铺石构造剖面",fontsize=24,weight="bold")
    x,y=read["origin_xy_m"]
    fig.text(.074,.85,f"保存版实际网格切片  ·  X {x:.2f} m，Y {y:.2f} m  ·  路面与原路基保持接合",
             fontsize=11,color="#4e6464")
    ground=np.array(read["ground"])
    ground_limits=ground[np.any(abs(ground[:,:,0])<WIDTH,axis=1)]
    polished="#527c7c"
    kerb="#b67b4a"
    earth="#5a7060"
    for i,ax in enumerate(axs):
        for row in read["closed_blocks"].values():
            color=kerb if row["edging"] else polished
            for shape in polygonize([LineString(seg) for seg in row["branches"]]):
                ax.fill(*shape.exterior.xy,facecolor=color,alpha=.44,edgecolor="none")
            ax.add_collection(LineCollection(row["branches"],linewidths=.8,colors=color))
        ax.add_collection(LineCollection(read["ground"],linewidths=1.15,colors=earth,linestyle=(0,(3,2))))
        ax.set_title("全宽横断面" if not i else "齐平路缘局部",loc="left",fontsize=11,weight="bold",pad=9)
        ax.set_xlabel("距道路中心线 / m",fontsize=9); ax.set_ylabel("显示高程 / m",fontsize=9)
        ax.tick_params(length=3,labelsize=8)
        ax.grid(alpha=.28,color="#a5ada6",lw=.48); ax.set_axisbelow(True)
        if not i:
            ax.set(xlim=(-WIDTH,WIDTH),ylim=(ground_limits[:,:,1].min()-.13,ground_limits[:,:,1].max()+.07))
        else:
            cutoff=np.array([p for row in read["closed_blocks"].values() if row["edging"] for line in row["branches"] for p in line])
            if len(cutoff):
                side=cutoff[cutoff[:,0]>0.]
                if not len(side):
                    side=cutoff[cutoff[:,0]<0.]
                center=side[:,0].mean()
                ax.set(xlim=(center-.52,center+.42),ylim=(side[:,1].min()-.04,side[:,1].max()+.055))
    handles=[Line2D([0],[0],color=polished,linewidth=2,label="厚花岗岩板"),
             Line2D([0],[0],color=kerb,linewidth=2,label="齐平压边石"),
             Line2D([0],[0],color=earth,linestyle="--",linewidth=1.4,label="保存地表及路基顶面")]
    fig.legend(handles=handles,loc="lower left",bbox_to_anchor=(.061,.048),ncol=3,fontsize=9,frameon=False)
    fig.savefig(HERE/"铺石压边实剖.png",dpi=150)


if __name__=="__main__":
    try:
        import bpy
    except ImportError:
        plot()
    else:
        bake()
