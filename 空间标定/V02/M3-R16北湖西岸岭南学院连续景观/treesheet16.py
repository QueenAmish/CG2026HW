"""Publish auditable, per-tree crown spans. No species, tree age or stem location is certified."""
from project_r16 import *
from walk_map16 import font,PAPER,INK,SUB,DARK,OCHRE,BLUE,OLD
import numpy as np
from PIL import Image,ImageDraw
import csv

def build():
    d=read(REVIEW/"成品综合验收.json")
    trees=d["finish"]["canopy16"]["trees"]
    source=read(ROOT/"园林/乔木根位与冠幅R16.json")
    plan={p["id"]:p for p in source["trees"]}
    history={x[0]:x[1] for x in read(REVIEW/"乔木重落与保留.json")["changed_root_heights"]}
    records=[]
    kinds={"fig":"榕式分干","camphor":"常绿密冠","airy":"透光疏冠","broadleaf":"普通阔叶","palm":"羽状棕榈"}
    for r in trees:
        p=plan[r["id"]]
        root=np.array(r["root_xyz_m"]);low=np.array(r["actual_crown_bounds_min_m"]);high=np.array(r["actual_crown_bounds_max_m"])
        middle=(low+high)*.5
        spread=high-low
        records.append((r["id"],p["zone"],kinds[p["habit"]],*root,history.get(r["id"],root[2]),p["height_m"],p["dbh_m"],
                        low[2]-root[2],high[2]-root[2],spread[0],spread[1],middle[0]-root[0],middle[1]-root[1],
                        r["display_support_delta_m"],r["root_keepout_distance_m"],p["evidence_state"]))
    assert len(records)==105
    dest=PREVIEW/"导览"
    labels=["树 ID","林带编号","显示树形","东 X","北 Y","根脚 Z","调坡前根脚 Z","参考高度","胸径推定",
            "冠层包络下界离根","冠层包络上界离根","冠幅东西跨度","冠幅南北跨度","冠框中心偏东","冠框中心偏北","根脚与显示地表差","至保留域距离","证据"]
    with (dest/"105株乔木与偏冠回读.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f);w.writerow(labels)
        for v in records:w.writerow([round(k,5) if isinstance(k,(float,np.floating)) else k for k in v])
    c=Image.new("RGB",(1890,1260),PAPER);a=ImageDraw.Draw(c)
    def text(x,y,s,n,b=False,col=INK,anc="la"):
        a.text((x,y),s,font=font(n,b),fill=col,anchor=anc)
    text(55,33,"林缘与开口  /  105 株新增乔木",44,True)
    text(55,108,"左图为根位与冠框中心的偏移，右图逐株显示冠层包络高度。均从保存版读取。",23,False,SUB)
    a.line((55,157,1832,157),fill=OLD,width=2)
    def to_xy(x,y):return 65+4.02*(x+48),225+4.02*(515-y)
    a.polygon([to_xy(*p) for p in SCOPE],fill="#E2E8D9",outline=OLD)
    for row in d["road"]["routes"]:
        a.line([to_xy(*t["xy"]) for t in row["profile"]],fill="#ABB7A1",width=4)
    from shapely.geometry import shape
    for f in read(BUILD/"室内地表保护域.geojson")["features"]:
        g=shape(f["geometry"])
        for area in (g.geoms if hasattr(g,"geoms") else [g]):
            a.polygon([to_xy(*p) for p in area.exterior.coords],fill="#B3C4BC",outline="#7E9790")
    colors=["#8C4826","#24615B","#64815A","#48759A","#9B722D"]
    y=190
    for group,colour in zip(kinds.values(),colors):
        ordered=sorted([q for q in records if q[2]==group],key=lambda q:q[4],reverse=True)
        text(992,y,group+"   /   "+str(len(ordered))+" 株",22,True,colour)
        for h in (0,10,20):
            yy=y+156-5.8*h
            a.line((1008,yy,1798,yy),fill="#D6DCD3",width=1)
            text(1820,yy,str(h)+" m",15,False,SUB,"lm")
        for i,q in enumerate(ordered):
            x=1019+i*766/max(1,len(ordered)-1)
            a.line((x,y+156,x,y+156-q[9]*5.8),fill="#A6A194",width=2)
            a.line((x,y+156-q[9]*5.8,x,y+156-q[10]*5.8),fill=colour,width=11)
            px,py=to_xy(q[3],q[4]);gx,gy=to_xy(q[3]+q[13],q[4]+q[14])
            a.ellipse((gx-q[11]*2.01,gy-q[12]*2.01,gx+q[11]*2.01,gy+q[12]*2.01),outline=colour,width=2)
            a.line((px,py,gx,gy),fill=colour,width=2);a.ellipse((px-3,py-3,px+3,py+3),fill=colour)
        y+=187
    text(65,1075,"北向上。小点为根脚，椭圆按东西与南北包络绘制。",20,False,SUB)
    a.line((55,1138,1832,1138),fill=OLD,width=2)
    text(55,1161,"树形分组用于显示。各行从北到南排序，高度相对各自根脚。包络包括末梢实例，不等同于枝下通行净空。",22,False,SUB)
    text(55,1200,"未确认单株物种、树龄和实测坐标。另有 29 株继承树在交接范围复验，未重复计入图中。",20,False,SUB)
    c.save(dest/"树冠高度与偏移.png")
    print("crown report",len(records))
if __name__=='__main__':build()
