"""Draw the review map from the actual registry cuts and the saved ray samples."""
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import shape,Polygon
from project_r16 import *
import shapely as sh,csv
PAPER="#F5F2EA";INK="#143C37";SUB="#46605C";OLD="#A0AC98";FOREST="#58835B";LIGHT="#E0EAD8"
DARK="#214E45";OCHRE="#A45528";BLUE="#176375"
def font(size,bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",size)
def render():
    d=read(REVIEW/"成品综合验收.json");r=d["road"]["routes"]
    out=PREVIEW/"导览";out.mkdir(exist_ok=True)
    with (out/"29段路面检查.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["编号","线长 m","三线样点","界外留白点","界内失托","相邻点最大高差 m","中心局部最大坡度 %","中心坡度95分位 %"])
        for i in r:w.writerow([i["name"],round(i["length_m"],2),3*i["stations"],len(i["outside_crop"]),len(i["support_failures"]),round(i["max_segment_delta_m"],4),round(i["max_center_grade_percent"],2),round(i["p95_center_grade_percent"],2)])
    c=Image.new("RGB",(2100,1640),PAPER);a=ImageDraw.Draw(c)
    def label(x,y,s,size=22,bold=False,col=INK,anchor="la"):
        a.text((x,y),s,font=font(size,bold),fill=col,anchor=anchor)
    label(62,35,"北湖西岸  /  岭南学院四栋与超泉",47,True)
    label(64,111,"R16     保存版步行采样与关键接头     ·     米制局部坐标    /    北向上",24,False,SUB)
    a.line((64,167,2038,167),fill=OLD,width=2)
    def pt(x,y,*args):return (round(88+(x+50)*6.36),round(226+(519-y)*6.36))
    def draw(g,col,edge=None):
        if g.is_empty:return
        if g.geom_type=="Polygon":
            a.polygon([pt(*p) for p in g.exterior.coords],fill=col,outline=edge)
            if col:
                for h in g.interiors:a.polygon([pt(*p) for p in h.coords],fill=PAPER)
        elif hasattr(g,"geoms"):
            for p in g.geoms:draw(p,col,edge)
    model_cut=shape(read(R09/"冻结空间索引.json")["terrain_clip_local_xy"])
    field=Polygon(SCOPE).union(sh.box(158.,390.8,163.,429.07))
    draw(field.intersection(model_cut),"#E4E7D9","#9AB496")
    draw(sh.from_wkb((ROOT/"园林/实际草坪投影.wkb").read_bytes()),LIGHT)
    for p in read(ROADS/"路网与树根避让.geojson")["features"][:1]:draw(shape(p["geometry"]),"#D8C9B5")
    for p in read(BUILD/"室内地表保护域.geojson")["features"]:draw(shape(p["geometry"]),"#99AAA5",SUB)
    for p in read(R09/"冻结空间索引.json")["water"]:
        if p["osm_id"]=="way/301035486":draw(shape(p["geometry_local"]),"#53878C")
    plants=read(ROOT/"园林/乔木根位与冠幅R16.json")
    for t in plants["trees"]+plants["retained_trees"]:
        x,y,z=t['root_xyz_m']
        if 162<x or y>515:continue
        x,y=pt(x,y);rad=max(6,round(np.mean(t["crown_radii_m"])*6.36))
        a.ellipse((x-rad,y-rad,x+rad,y+rad),outline="#91AC83",width=2)
        a.ellipse((x-4,y-4,x+4,y+4),fill=FOREST)
    for row in r:
        xy=[pt(*v["xy"]) for v in row["profile"] if v["top_m"] is not None]
        a.line(xy,fill=BLUE if row["name"].startswith(("AXIS","LAKE","LN")) else DARK,width=5,joint="curve")
    for i in d["seam_round2"]["continuity"]:a.line([pt(*i["from"]),pt(*i["to"])],fill="#BD622B",width=7)
    # Show the actual NW clip, which turns at the boundary of the existing geographic data.
    rim=model_cut.boundary.intersection(sh.box(-46.8,476.,77.8,506.))
    for line in sh.get_parts(rim):
        if line.length>2:a.line([pt(*p) for p in line.coords],width=4,fill=OCHRE)
    label(*pt(-34,490),"西北地表裁边",21,True,OCHRE)
    for x,y,s in [(83,468,"伍沾德堂"),(6,436,"丰盛堂"),(64,374,"伍舜德图书馆"),(129,393,"岭南堂"),(114,334.5,"超泉"),(120,511,"接北湖西岸")]:
        x,y=pt(x,y);w=font(23,True).getlength(s)
        a.rounded_rectangle((x-w*.5-11,y-22,x+w*.5+11,y+19),radius=4,fill=INK)
        label(x,y-2,s,23,True,"white","mm")
    for x,y,n in [(67,493,"1"),(99,478,"2"),(158.5,424,"3"),(135,418,"4"),(112,348,"5"),(38.4,392.6,"6")]:
        x,y=pt(x,y);a.ellipse((x-16,y-16,x+16,y+16),fill=OCHRE);label(x,y-2,n,20,True,"white","mm")
    a.line((94,1567,412,1567),fill=INK,width=4)
    for j in range(3):
        x=94+j*159;a.line((x,1556,x,1576),fill=INK,width=4);label(x,1582,str(j*25)+" m",18,False,SUB,"ma")
    label(450,1552,"图中树位为显示推定。外边界为当前片区裁切。",21,False,SUB)
    label(1532,203,"重点复查位置",32,True)
    rows=[("西纵廊北端","原路线止于裁边内，界外有留白。"),("伍沾德堂东北角","整段墙脚与周围场地重新放坡。"),("逸仙路与东支路","两段三线共 432 个采样。"),("岭南堂北庭","弧阶、双狮与石花池。"),("南庭超泉","沿南北轴保留步道开口。"),("丰盛堂圆厅","按既有阶脚调整坡地。")]
    for j,(title,detail) in enumerate(rows):
        y=288+105*j
        label(1532,y,str(j+1).zfill(2),23,True,OCHRE);label(1590,y,title,25,True);label(1590,y+41,detail,21,False,SUB)
    a.line((1532,953,2040,953),fill=OLD,width=2)
    label(1532,994,"怎么读这张图",30,True)
    for j,(col,name) in enumerate([(BLUE,"中轴与北湖接线"),(DARK,"院间支路与前庭"),("#BD622B","东侧第二次补接"),(FOREST,"主干根位与示意冠幅")]):
        y=1086+j*62;a.line((1534,y,1596,y),fill=col,width=6);label(1620,y-17,name,22,False,SUB)
    label(1532,1376,"29 段  /  约 1,099 米",31,True)
    label(1532,1438,"按中心线与两侧逐站回读。",21,False,SUB)
    label(1532,1475,"累计长度含转接重叠，界外单列。",21,False,SUB)
    label(1532,1512,"图示通路不代表实际开放权限。",21,False,SUB)
    c.save(out/"四栋与北湖接续图.png")
    graph=Image.new("RGB",(1680,1550),PAPER);a=ImageDraw.Draw(graph)
    label(55,29,"行走剖面  /  从北湖林路到超泉",43,True)
    label(55,100,"由成品场景中心线回读。各图纵向独立放大，橙线标记超过 15% 的局部坡段。",23,False,SUB)
    for i,(k,title) in enumerate([("AXIS-W","北湖西侧至南轴"),("YARD-W-SPINE","丰盛堂东廊向北"),("YARD-S-X","四栋之间的横路"),("ST-W","伍舜德馆西侧"),("LN-S-AXIAL","岭南堂南门至超泉")]):
        row=next(v for v in r if v["name"]==k)
        ss=np.array([(t["s"],t["top_m"]) for t in row["profile"] if t['top_m']!=None])
        x,z=ss.T
        y=160+270*i
        label(56,y,title,27,True);label(1610,y+4,f"线长 {row['length_m']:.1f} m    /    中心最大局部坡度 {row['max_center_grade_percent']:.1f}%",21,False,SUB,"ra")
        lo=np.floor(z.min()*2)/2;hi=np.ceil(z.max()*2)/2
        for tick in np.linspace(lo,hi,3):
            yy=round(y+205-143*(tick-lo)/(hi-lo))
            a.line((170,yy,1600,yy),fill="#C8D3C7",width=2);label(145,yy,f"{tick:.2f} m",18,False,SUB,"rm")
        pp=list(zip(170+x*1430/x[-1],y+205-143*(z-lo)/(hi-lo)))
        for j,(u,v) in enumerate(zip(pp,pp[1:])):
            a.line((u,v),fill=OCHRE if abs(z[j+1]-z[j])>.15*(x[j+1]-x[j]) else DARK,width=6)
        for tick in np.linspace(0,x[-1],5):label(170+tick*1430/x[-1],y+216,f"{tick:.1f} m",18,False,SUB,"ma")
    graph.save(out/"五条步行纵剖.png")
if __name__=="__main__":render()
