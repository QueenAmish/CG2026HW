"""Figures and derived data for the western path. All scene illustrations are actual saved renders."""
from project_r16 import *
from walk161 import OUT,SOURCE,D,VIS
import numpy as np,csv
from PIL import Image,ImageDraw,ImageFont
from walk_map16 import font,PAPER,INK,SUB,DARK,OCHRE,BLUE,OLD
sys.path.insert(0,str(R152))
from review152 import proof_sheet

def path(group,id):
    folder=PREVIEW/"林缘终检" if group=="old" else VIS/group
    p=next(folder.glob(id+"_*.png"))
    rec=read(folder/"保存件出图记录.json")
    assert digest(p)==rec['views'][p.name]['sha256']
    return p

def section():
    raw=read(SOURCE/"控制断面与裁边.json")
    report=read(OUT/"白模接地重开.json")
    c=Image.new("RGB",(1680,1430),PAPER)
    dr=ImageDraw.Draw(c)
    def label(x,y,str0,px,bold=False,color=INK,align="la"):
        dr.text((x,y),str0,font=font(px,bold),fill=color,anchor=align)
    label(58,32,"从广阶到林径  /  西廊的地面过渡",42,True)
    label(58,107,"从左向右为局部东西向距离。剖面按项目高程单独放大，未改动原始测绘值。",23,False,SUB)
    sections={v[0]:v[1:] for v in raw["sections"]}
    for i,(h,s) in enumerate(((417.,"广阶南段"),(438.,"前场北段"),(462.9,"圆厅外梯"))):
        x,a,b=[np.array(t) for t in sections[h]]
        top=184+365*i
        label(60,top,s,28,True)
        label(1602,top+5,"Y %.1f m    /    本断面最大调整 %.3f m"%(h,np.abs(b-a).max()),21,False,SUB,"ra")
        lo=min(a.min(),b.min())-.07;hi=max(a.max(),b.max())+.065
        if h==462.9:hi=6.605
        def gx(v):return 162+(v-x.min())/(x.max()-x.min())*1414
        def gy(v):return top+284-(v-lo)/(hi-lo)*211
        for z in np.linspace(lo,hi,4):
            y=gy(z);dr.line((162,y,1576,y),fill="#C6CFC2",width=2)
            label(141,y,"%.2f m"%z,19,False,SUB,"rm")
        if h==462.9:
            # The horizontal underside at the chamber axis comes from the saved stair vertex set.
            xa,xb=50.344,53.827
            ox=np.linspace(xa+.021,xb-.02,80)
            dr.polygon([(gx(xa),gy(6.39)),(gx(xb),gy(6.39))]+[(gx(t),gy(np.interp(t,x,b))) for t in ox[::-1]],fill="#B3C1B5")
            dr.line((gx(xa),gy(6.39),gx(xb),gy(6.39)),fill=BLUE,width=5)
            label(192,gy(6.425),"原外梯底面   6.390 m",18,True,BLUE,"lm")
            dr.line((860,gy(6.356),928,gy(6.489),978,gy(6.489)),fill=DARK,width=2)
            label(995,gy(6.49),"内收基座",20,True,DARK,"lm")
        for val,col in ((a,OCHRE),(b,DARK)):
            points=[(gx(v),gy(z)) for v,z in zip(x,val)]
            for j,(q,t) in enumerate(zip(points,points[1:])):
                if col==OCHRE and j%4==1:continue
                dr.line((q,t),fill=col,width=6)
        for v in np.linspace(x.min(),x.max(),6):
            label(gx(v),top+298,"%.1f m"%v,17,False,SUB,"ma")
    label(65,1310,"—  本轮调整",22,True,DARK);label(270,1310,"– –  上轮显示面",22,True,OCHRE)
    label(65,1363,"外梯下方对测 %d 点。绿色为显示基座的地上示意，检查记录另含实际埋入量与接触误差。"%report["toe"]["grid"],21,False,SUB)
    c.save(VIS/"西廊与外梯地面断面.png")

def trees(r):
    plan={t["id"]:t for t in read(ROOT/"园林/乔木根位与冠幅R16.json")["trees"]}
    inst={t["id"]:t for t in r["canopy16"]["trees"]}
    geo={q["id"]:q for q in r["actual_stems"]}
    with (OUT/"105株乔木保存版数据.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f);w.writerow(["component_id","类型推定","平面X","平面Y","根脚Z","支承差m","首处分干参考m","建模直径m","主分干数","根脉","冠层最低相对高度m","冠层最高相对高度m","范围东西m","范围南北m","来源"])
        for ident,p in plan.items():
            row=inst[ident];v=geo.get(ident,{})
            a=np.asarray(row["actual_crown_bounds_min_m"]);b=np.asarray(row["actual_crown_bounds_max_m"])
            z=row["root_xyz_m"][2]
            w.writerow([ident,p["habit"],*[round(t,4) for t in row["root_xyz_m"]],round(row["display_support_delta_m"],5),
              round(v['branch_level_m'],3) if v else "",round(v["grown_caliper_m"],3) if v else "",v.get("forks",""),v.get("spurs",""),
              *[round(j,3) for j in (a[2]-z,b[2]-z,b[0]-a[0],b[1]-a[1])],",".join(p["evidence"])])

def figures():
    r=read(OUT/"整区成品重开.json")
    trees(r);section()
    b="交付";w="白模终版"
    def pair(k,who):
        x=path(who,k);y=path(b,k)
        for z in (x,y):
            rec=read(z.parent/"保存件出图记录.json")
            if z==x:a=rec["views"][z.name]
            else:
                d=rec["views"][z.name]
                assert np.allclose(a["matrix"],d["matrix"],atol=.00001) and a["lens_mm"]==d["lens_mm"]
        return (x,y)
    proof_sheet(VIS/"01_同机位返修对照.jpg","丰盛堂西廊  /  林缘与地面","同一相机，沿丰盛堂东庭向北。主干形态与林下群落为参考影像约束的场景推定。",
        [("行人视角　B12","查看近树的主干走向、分枝与伏根，左侧铺面过渡和远端的林缘。",*pair("B12","old")),
        ("片区斜视　B14","四栋既有建筑和校园裁切线保持原位。",*pair("B14","old"))],("原版 R16","西廊精修 R16.1"),1790)
    proof_sheet(VIS/"02_台阶及广场.jpg","圆厅外梯与广场  /  接地复验","沿旧底面补闭合收脚。台阶本身保留原高度。三处镜头均从交付保存件读回。",
        [("C03　圆厅侧阶","核对外梯下缘和首级与前场地面的交接。",*pair("C03",w)),
         ("C05　从广阶看向林缘","石铺分片随连续承托面调整，保留台阶和林径两侧标高。",*pair("C05",w)),
         ("B12　广场与西廊交接","道路终点未超出原地理范围。",*pair("B12",w))],("接地白模","完成材质与植被后"),1680)
    proof_sheet(WORK/"西廊参考与模型161.jpg","丰盛堂西廊  /  资料与形态参照","本页仅供本机核对。原照和模型取景位置不同。第二排属于同校园树形参照，不作同株认定。",
        [("丰盛堂东庭  /  2016 年活动照","用相邻楼体、广阶、灯位和背景树冠确定场地关系。",ROOT/"园林/工作/FS-2016-a.jpg",path(b,"C05")),
         ("南校园林荫道  /  2022 年校报","参考侧生主枝、根干起伏和叶幕开口。西廊树种和单株结构均为推定。",ROOT/"园林/工作/AXIS-2022-01.jpg",path(b,"C01")),
         ("北端林缘  /  2025 年正射判读","地面尺寸以场景为准。原片区以外的地物未扩建。",WORK/"西廊北缘航片注册.png",path(b,"C07"))],
        ("本机取证","实际保存场景"),1600)
if __name__=="__main__":
    if "--sections" in sys.argv:section()
    else:figures()
