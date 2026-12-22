"""Only laid-out proof sheets. Render content is unaltered and individually fingerprinted."""
import sys
from project_r16 import *
sys.path.insert(0,str(R152))
from review152 import proof_sheet
PLATES=PREVIEW/"审看"
REF=ROOT/"材质/工作"
def get(folder,name):
    folder={"外景":"林缘终检","接缝白模":"白模终检","暮色":"暮色终检","室内":"室内终检"}.get(folder,folder)
    directory=PREVIEW/folder
    path=next(directory.glob(name+"_*.png"))
    log=read(directory/"保存件出图记录.json")
    assert log["views"][path.name]["sha256"]==digest(path)
    return path
def plate(path,title,note,pairs,labels):
    path.parent.mkdir(exist_ok=True)
    proof_sheet(path,title,note,pairs,labels,width=1698)
    print(path.name)
def white():
    def pair(cam,title,caption,out="接缝白模"):
        a=get("修前白模",cam);b=get(out,cam)
        before,after=[read(x.parent/"保存件出图记录.json")["views"][x.name] for x in [a,b]]
        assert before["matrix"]==after["matrix"] and before["lens_mm"]==after["lens_mm"]
        return title,caption,a,b
    plate(PLATES/"01_白模修前与修后.jpg","步行视角  /  场地接合","同机位重开。左列为本轮初装，右列为外缘与室内楼板分开处理后的白模。",[
        pair("A08","伍沾德堂向北湖","撤下横穿来路的旧裁边。入口石板和北湖方向的接线沿同一地形过渡。"),
        pair("A05","丰盛堂东庭","沿宽台阶两端复查平台高度，石板逐片落在承托面上。"),
        pair("B04","岭南堂北门","核对双狮基座、下部弧阶和横路间的连续步行空间。")],("初装白模","修订白模"))
def outdoor():
    rows=[("K01","伍舜德图书馆  /  东阶","五道长券窗、门楣、玻璃门及有分格的广阶。","010_基金会东口.jpg"),
          ("B03","伍沾德堂  /  东门","门前双柱、低处砖基和调坡后的地面。取景偏正，玻璃比参考照片偏蓝，成品近景未收进上部圆券。","011_学院东面.png"),
          ("B07","丰盛堂  /  东庭","弧形外廊上的孔窗、柱列和入口的广阶。历史影像用于核对可辨构造。","037_东门2014.jpg"),
          ("B04","岭南堂  /  北门","主阶下增加弧阶。成品机位两侧树冠遮挡与台阶旁灌木量仍低于 2024 年参考照片。","038_北门2024.jpg")]
    plate(WORK/"四栋同方向实景核对.jpg","岭南学院  /  四栋入口与场地","左列为本机取证，出处见材质证据表。照片与模型近似同向，取景高度、树影、年月和焦距不同。",[
        (title,cap,REF/photo,get("外景",v)) for v,title,cap,photo in rows],("同址参考照片","成品保存件"))
    plate(PLATES/"02_四栋白模与实景化.jpg","四栋入口  /  白模与材质","每排使用同一相机。材质色、树位及场地调坡属于场景推定。",[
        (title,cap,get("接缝白模",v),get("外景",v)) for v,title,cap,_ in rows],("修订白模","日间成品"))
    plate(PLATES/"03_场地二次复查.jpg","场地复验  /  同一机位","左列为首次上材质的检查样，右列为修订后的保存件。",[
        ("伍沾德堂东墙","原先悬在砖墙外的窄带与外侧低地之间存在高差。新地面从完整墙脚过渡至前场。",get("整坡前","B03"),get("外景","B03")),
        ("伍舜德图书馆东阶","对照步道与台阶接点、草缘和五道长窗。",get("整坡前","K01"),get("外景","K01")),
        ("丰盛堂东廊","西纵廊平顺过渡到入口广场，室外灯按时段点亮。",get("整坡前","B07"),get("外景","B07"))],
        ("接缝初查","重新整坡与复验"))
    plate(PLATES/"06_林缘与广场补查.jpg","北端林缘  /  西廊与坡脚","影像能支持树冠带和路径关系，单株位置、树种及枝干形态依现场空间推定。",[
        ("丰盛堂东廊看北端","校界内补植，保留现有步道尽头。圆厅一侧的铺装由场地重新承托。",get("室外定稿","B12"),get("外景","B12")),
        ("四栋与北湖西岸","对照北部林缘和岭南堂门前树冠，保留主轴开口。",get("室外定稿","B14"),get("外景","B14"))],
        ("林缘补查前","林缘补查后"))
def indoor():
    rows=[("10","伍舜德图书馆","首层前厅与阅览区"),("11","伍沾德堂","纪念铜像厅与 214 会议室"),("37","丰盛堂","B 座天光中庭与 A101 讲学厅"),("38","岭南堂","首层圆形中庭与 302 讲学厅")]
    plate(PLATES/"04_室内日间.jpg","从前厅到房间  /  四栋室内","沿用单栋验收机位，从同一份片区成品重开。室内陈设与光照参数按资料和用途推定。",[
       (name,cap,get("室内","H"+v),get("室内","I"+v)) for v,name,cap in rows],("门厅或中庭","功能房"))
def garden():
    plate(PLATES/"05_时段与水景.jpg","超泉南庭与丰盛堂  /  时段检查","两列取自同一份成品。水柱为演示开关，未指定实际喷泉运行时间。",[
       ("超泉望岭南堂","白天默认静水，傍晚演示喷柱。池位按冻结中心，水位为显示值。",get("外景","B05"),get("暮色","B05")),
       ("丰盛堂东庭","比较天光、室内灯面和庭前石材对环境光的响应。",get("外景","B07"),get("暮色","B07"))],
       ("日间","傍晚演示"))
if __name__=="__main__":
    for k in sys.argv[1:] or ["white","outdoor","indoor","garden"]:
        {"white":white,"outdoor":outdoor,"indoor":indoor,"garden":garden}[k]()
