"""Compose a sample sheet from each building's actual saved model renders."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


HERE=Path(__file__).resolve().parent
PROGRAM=HERE.parent
ROOT=Path("C:/Windows/Fonts")
DESCRIPTIONS={
    "000129":("礼堂、北门及三座八角通风亭","主席台、礼堂照明与 250 把座椅"),
    "000004":("盝顶、三处入口和半地下层","二楼教研空间与投影设备"),
    "000091":("L 形屋身、方塔和多边角楼","砖拱、壁炉和接待家具"),
    "000010":("券窗、东广阶和屋顶天窗","成排阅览桌椅、储物柜和顶棚"),
    "000002":("高低两座平屋面与内院","讲学厅和活动设备"),
    "000009":("歇山、檐椽和东端拱券","二楼物理演示厅"),
    "000136":("角塔、坡屋面和东面拱廊","孙中山纪念馆东门厅"),
    "000139":("北门楼与南向五拱砖廊","两层故居展陈"),
    "000038":("北门广阶、方外壳与圆顶","圆形挑空与中庭钢琴"),
    "000051":("歇山檐与西侧低附体","接待与住宿空间"),
    "000068":("双券门与正脊、分段瓦檐","物理学院科研办公"),
    "000271":("东南展馆弧面和分层窗","生物陈列和实体标本造型"),
    "000012":("歇山、屋脊饰与北券门","科研报告厅、公共仪器和屋内四层"),
    "000052":("西门拱券、矮台石匾和双侧阶","研究会务及可切换的附小礼堂布置"),
    "000106":("半地下采光、两道瓦檐和深券门","社会学与人类学学院办公和教研"),
    "000114":("临湖北阶、八柱与复合屋面","宿舍、公共卫浴和历史基座"),
    "000011":("逸仙路主阶、放射石券和玻璃筒拱","岭南行政大厅、伍沾德像与 214 会议室"),
    "000070":("南面双山花、三组上券廊和 L 形高翼","九层教学与系史馆，首层 105 讲学厅"),
    "000135":("东向宽阶、宽檐和会堂屋身","双层礼堂按分层资料做 1,443 席"),
    "000270":("高低两翼、玻璃转角与博物馆连续场地","250 席 101 讲学厅和科研教学空间"),
    "000037":("弧形四柱门廊、西开中庭和高低两翼","A101 讲学厅 · 288 席白模配置"),
    "000122":("三道石阶、左坡道及穿孔石屏","210 席讲学厅"),
    "000220":("东三拱、钟塔和独立西院","公共服务大厅与行政办公"),
    "000294":("两个内院及高低屋面","225 讲学厅和各层教研空间"),
}
INTERIOR_VIEWS={"000037":"A101_hall"}


def font(size, bold=False):
    path=ROOT/("msyhbd.ttc" if bold else "msyh.ttc")
    return ImageFont.truetype(str(path),size) if path.is_file() else ImageFont.load_default(size=size)


def make(batch, output):
    registry=json.loads((PROGRAM/"全校建筑推进台账.json").read_text(encoding="utf-8"))
    records=[r for r in registry["parts"] if r.get("batch")==batch]
    if not records or any(r["state"]!="accepted_white_model" for r in records):
        raise ValueError("预览仅用于已逐栋通过复核的本批版本")
    width,height=1840,162+522*len(records)+40
    canvas=Image.new("RGB",(width,height),"#f5f4ed")
    draw=ImageDraw.Draw(canvas)
    draw.text((47,33),"中山大学南校园 · 本批建筑白模",font=font(48,True),fill="#253435")
    draw.text((49,101),"逐栋打开可查四向立面、墙脚、各层室内和实物设备。",font=font(23),fill="#596764")
    for j, row in enumerate(records):
        path=PROGRAM/row["directory"]
        model=json.loads((path/"model.json").read_text(encoding="utf-8"))
        y=159+j*522
        draw.text((49,y),model.get("display_name",row["name"]),font=font(32,True),fill="#2b3b39")
        draw.text((1270,y+6),f"{len(model['levels'])} 个层位 · {len(model['rooms'])} 处空间",font=font(23),fill="#526465")
        building_id=row["part_id"].rsplit("-",1)[-1]
        tag=DESCRIPTIONS.get(building_id,("白模外立面","室内几何与活动空间"))
        views=("exterior",INTERIOR_VIEWS.get(building_id,"interior"))
        for i,(name,caption) in enumerate(zip(views,tag,strict=True)):
            x=49+898*i
            with Image.open(path/"visual"/(name+".png")) as source:
                pic=ImageOps.contain(source.convert("RGB"),(841,421),method=Image.Resampling.LANCZOS)
            canvas.paste(pic,(x+(841-pic.width)//2,y+56+(421-pic.height)//2))
            draw.text((x+12,y+485),caption,font=font(21),fill="#4b5e60")
    canvas.save(output,optimize=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch")
    p.add_argument("output",type=Path)
    a=p.parse_args()
    make(a.batch,a.output)
