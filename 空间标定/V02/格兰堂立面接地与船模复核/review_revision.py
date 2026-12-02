"""Validate the revision against its frozen predecessor and build review sheets."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image,ImageDraw,ImageFont,ImageOps

from revise_grant import HERE, PREVIOUS, load, mesh_key, read, save, source_locks, checksum

ART=HERE/"修订视图"
FONT=Path("C:/Windows/Fonts/msyh.ttc")
BOLD=Path("C:/Windows/Fonts/msyhbd.ttc")


def requires(ok,detail):
    if not ok:
        raise ValueError(detail)


def check():
    saved=read(HERE/"本轮Blender复核.json")
    data=load(HERE/"白模生成数据.json.gz")
    old=load(PREVIOUS/"白模生成数据.json.gz")
    preserved=read(HERE/"保留构件哈希.json")
    prior=dict(mesh_key(record) for record in old["records"] if record["id"] in preserved)
    final=dict(mesh_key(record) for record in data["records"] if record["id"] in preserved)
    requires(prior==final==preserved,"冻结构件的网格、局部坐标或证据状态被修改")
    restored={row["id"]:row for row in data["rooms"]}
    for row in old["rooms"]:
        revised=restored[row["id"]]
        if row["mode"]=="ship":
            requires(set(revised["assemblies"])-set(row["assemblies"])=={row["id"]+" · 船体两座托架"},"船模登记有缺失")
        else:
            requires(row==revised,"原室内功能房间登记变动")
    grade=data["elevation_revision"]["grade"]
    requires(abs(grade["net_m3"])<.003 and max(grade["max_fill_m"],grade["max_cut_m"])<=.24,"局部挖填超过设定口径")
    requires(saved["passed"] and len(saved["ship_saddles_mesh_contact_overlap_m"])==2
             and saved["wall_to_ground_points"]>150,"未完成实际几何接触核验")
    locked=source_locks()
    requires(locked==read(HERE/"冻结输入哈希.json"),"冻结输入哈希变更")
    licensed=read(HERE/"开放原图/授权与来源.json")
    for item in licensed:
        file=HERE/"开放原图"/item["file"]
        requires(checksum(file)==item["sha256"],"原始照片记录哈希不同")
        with Image.open(file) as image:
            image.verify()
    result={"passed":True,"frozen_inputs_verified":len(locked),"previous_mesh_batches_byte_identical":len(preserved),
            "sculpture_meshes_byte_identical":sum("轴心铜像" in sid for sid in preserved),
            "rooms":len(restored),"functional_rooms":sum(row["mode"] not in {"corridor","stair"} for row in restored.values()),
            "apart_from_ship_room_assemblies_are_byte_identical":True,
            "grade_checks":saved["wall_to_ground_points"],"earthwork_reference":"显示地形数值比较",
            "approved_field_datum":None,"blender":saved}
    save(HERE/"交付验证.json",result)
    print(json.dumps({k:v for k,v in result.items() if k!="blender"},ensure_ascii=False))
    return grade


def font(size,bold=False):
    path=BOLD if bold else FONT
    return ImageFont.truetype(str(path),size) if path.is_file() else ImageFont.load_default(size=size)


def panel(width,height,title,subtitle):
    image=Image.new("RGB",(width,height),"#f4f3ed")
    pen=ImageDraw.Draw(image)
    pen.text((46,31),title,font=font(47,True),fill="#263234")
    pen.text((48,98),subtitle,font=font(23),fill="#506060")
    return image,pen


def image_card(board,key,x,y,w,h):
    with Image.open(ART/(key+".png")) as image:
        p=ImageOps.contain(image,(w,h),method=Image.Resampling.LANCZOS)
    board.paste(p,(x+(w-p.width)//2,y+(h-p.height)//2))


def figures(grade):
    im,p=panel(1850,1305,"格兰堂 · 四向立面复核","南北、东西分别用正射视角呈现。证据年代和遮挡范围见交接报告。")
    cards=[("A1_南立面","南面　2024 改造后校方照片"),("A3_北立面","北面　2016 后门、窗组、石阶"),
           ("A4_西立面","西面　中大档案馆西南角实拍与历史水彩"),("A2_东立面","东面　1917–1919 东南角旧照")]
    for i,(key,text) in enumerate(cards):
        x,y=50+i%2*898,151+i//2*550
        image_card(im,key,x,y,852,479)
        p.text((x+10,y+490),text,font=font(23,True),fill="#263234")
    im.save(HERE/"四向立面复核.png",optimize=True)

    im,p=panel(1850,790,"西南墙脚 · 同机位前后对照","连续石质台基顺着坡面接地，展示地形在墙外渐变。")
    for i,(key,label) in enumerate((("B0_修订前西南墙脚","修订前 · 建筑底板与墙脚的可见接缝"),
                                    ("B1_修订后西南墙脚","修订后 · 连续转角石带和统一地面边线"))):
        x=52+i*897
        image_card(im,key,x,156,852,543)
        p.text((x+13,710),label,font=font(23,True),fill="#263234")
    im.save(HERE/"西南墙脚同机位对比.png",optimize=True)

    im,p=panel(1850,835,"中山大学极地号 · 四楼科考展品","依据公开侧视及甲板图，采用 1:25 展示比例。")
    for i,(key,label) in enumerate((("C1_极地号船桥和船艏","船艏、舰桥窗与桅杆"),
                                    ("C2_极地号艉部和A架","甲板设备、艉部 A 架和两座托架"))):
        x=50+899*i
        image_card(im,key,x,149,850,590)
        p.text((x+12,751),label,font=font(24,True),fill="#263234")
    im.save(HERE/"极地号船模近景.png",optimize=True)

    if FONT.is_file():
        font_manager.fontManager.addfont(str(FONT))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(FONT)).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,axes=plt.subplots(2,1,figsize=(10.4,6.1),sharex=True,gridspec_kw={"height_ratios":[2,1]})
    fig.subplots_adjust(left=.12,right=.965,top=.87,bottom=.192,hspace=.16)
    upper,lower=axes
    palette=("#166967","#d07240","#6b64a0")
    for profile,color in zip((grade["profiles"][0],grade["profiles"][2],grade["profiles"][3]),palette,strict=True):
        distance,_,_,ref,updated=zip(*profile["stations_m"])
        upper.plot(distance,ref,color=color,ls="--",lw=1.5,alpha=.63)
        upper.plot(distance,updated,color=color,lw=2.1,label=profile["label"])
        lower.plot(distance,[(b-a)*100 for a,b in zip(ref,updated,strict=True)],color=color,lw=2.)
    upper.set_ylabel("显示高程（m）")
    lower.set_ylabel("高程变化（cm）")
    lower.set_xlabel("距台基外缘（m）")
    lower.axhline(0,color="#5c6263",lw=.9)
    upper.legend(loc="best",frameon=False)
    for ax in axes:
        ax.axvline(grade["blend_width_m"],color="#8d9392",lw=1,ls=":")
        ax.grid(alpha=.2)
    fig.text(.08,.935,"格兰堂 · 墙脚到既有地形的接合剖面",fontsize=19,weight="bold",color="#253436")
    fig.text(.12,.051,"上图虚线为修订前，实线为修订后。点划界为 3.25 m 修订范围。",fontsize=11,color="#4a5657")
    fig.savefig(HERE/"接地高程剖面.png",dpi=165,facecolor="#faf9f4")
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--figures",action="store_true")
    a=p.parse_args()
    grade=check()
    if a.figures:
        figures(grade)
