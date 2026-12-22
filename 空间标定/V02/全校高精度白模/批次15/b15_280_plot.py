"""Draw the V01 plan and extract the saved entry route for the old campus union building."""
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from shapely.geometry import LineString, Point, shape


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main():
    folder,out=map(Path,sys.argv[1:3])
    a=read(folder/"campus_input.json")
    m=read(folder/"model.json")
    state=read(folder/"主审回读.json")
    assert state["passed"]
    outline=shape(m["frozen_plan"])
    room_path=next(p["points"] for p in m["paths"] if p["id"]=="康乐路及有台阶的主入口")
    code=m["source_road"]
    road=shape(next(r["geometry_local"] for r in a["nearby_roads"] if r["osm_id"]==code))
    offset=road.distance(Point(room_path[0][:2]))
    assert offset<.025
    with (folder/"model.blend").open("rb") as stream:
        sha=file_digest(stream,"sha256").hexdigest()
    data={"saved_model_sha256":sha,"id":m["part_id"],"road":code,"entry_status":m["north_entrance_state"],
          "route_length_m":sum(math.dist(x,y) for x,y in zip(room_path,room_path[1:])),
          "road_start_distance_to_frozen_axis_m":offset,
          "independent_model_readback":"主审回读.json","route_scope":"校园白模显示方案"}
    (out/"280北向校道与入口.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    font=Path("C:/Windows/Fonts/msyh.ttc")
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,ax=plt.subplots(figsize=(9.6,6.9),facecolor="#f5f6f2")
    fig.subplots_adjust(top=.82,bottom=.175,left=.10,right=.95)
    ax.set_facecolor("#fafbf8")
    for entry in a["nearby_buildings"]:
        g=shape(entry["shape"])
        for p in ((g,) if g.geom_type=="Polygon" else g.geoms):
            ax.fill(*p.exterior.xy,color="#dedfd8",edgecolor="#abb5b3",lw=1.0)
        q=g.representative_point()
        ax.text(q.x,q.y,entry["name"],ha="center",va="center",color="#546c70",fontsize=9.5)
    for entry in a["nearby_roads"]:
        g=shape(entry["geometry_local"])
        ax.plot(*g.xy,color="#aab2aa",lw=1.1)
    ax.fill(*outline.exterior.xy,fc="#d4e5e6",ec="#2b6071",lw=1.5,label="280 冻结轮廓")
    ax.plot(*LineString([p[:2] for p in room_path]).xy,color="#196b5f",lw=2.1,label="北向入户显示路线")
    for u,label,dx in [(room_path[0],"康乐路接点",2.0),(room_path[-1],"首层内廊",6.0)]:
        ax.scatter(u[0],u[1],c="#fffdf5",edgecolors="#146451",s=33,zorder=5)
        ax.annotate(label,u[:2],xytext=(u[0]+dx,u[1]+1.0),fontsize=9,color="#196b5f",
                    arrowprops={"arrowstyle":"-","color":"#2d7b73","lw":.7})
    x0,y0,x1,y1=outline.bounds
    ax.set(xlim=(x0-39,x1+18),ylim=(y0-11,y1+34),aspect="equal",xlabel="V01 东向 X（米）",ylabel="V01 北向 Y（米）")
    ax.grid(color="#dbe3df",lw=.6)
    ax.legend(loc="upper right",fontsize=9,frameon=False)
    fig.text(.102,.935,"怀士堂东侧 · 280 栋麻金墨屋二号",fontsize=21,weight="bold",color="#214952")
    fig.text(.102,.875,"校方记录对应 280 栋。入户方向按最近校道和可走场地组织。",fontsize=10,color="#546e73")
    fig.text(.102,.062,f"校道路由约 {data['route_length_m']:.2f} 米。档案中的入口台阶已建模，朝向及室内布局仍按展示推定。",fontsize=9.7,color="#57676c")
    fig.savefig(out/"280校道与入口图.png",dpi=153)


if __name__=="__main__":
    main()


