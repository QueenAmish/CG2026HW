"""Validate publication contents and draw working proof sheets from saved-model outputs."""
from pathlib import Path
import hashlib
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parent
CACHE=ROOT/"private"
V=ROOT/"visual"


def sha(path):
    with path.open("rb") as r:
        return hashlib.file_digest(r,"sha256").hexdigest()


def model_data():
    return json.loads((ROOT/"model.json").read_text(encoding="utf-8"))


def font(size,bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/msyh"+("bd" if bold else "")+".ttc",size)


def plot_section():
    m=model_data()
    site=m["special_readback"]["site_section"]
    fig=Image.new("RGB",(1480,715),"#f5f5ee")
    draw=ImageDraw.Draw(fig)
    draw.text((80,51),"705 栋东南入口场地剖线",font=font(46,True),fill="#263438")
    draw.text((82,117),"局部 u = 77.83 m　·　V01 工程高程与入口完成面",font=font(24),fill="#566369")
    p=lambda x,z: (141+(x+16.5)*28.25,585-(z-13.60)*700.0)
    for j in range(6):
        z=13.6+j*.1
        _,y=p(0,z)
        draw.line((142,y,1354,y),fill="#d5d8d2",width=1)
        draw.text((79,y-12),f"{z:.2f}",font=font(19),fill="#566369")
    for x in (-15,-10,-5,0,5,10,15,20,25):
        u,y=p(x,13.60)
        draw.line((u,y,u,y+8),fill="#727b78")
        draw.text((u-13,y+16),str(x),font=font(18),fill="#566369")
    draw.line([p(r["v_m"],r["candidate_z"]) for r in site if not r["building_or_platform"]],
              fill="#976444",width=4)
    direct=[p(r["v_m"],r["frozen_z"]) for r in site if r["frozen_sample_present"]]
    draw.line(direct,fill="#3c7798",width=3)
    for x,y in direct:
        draw.ellipse((x-5,y-5,x+5,y+5),fill="#3c7798")
    z=next(r["floor_z_m"] for r in m["levels"] if r["id"]=="L01")
    path=next(r["points"] for r in m["paths"] if r["id"]=="L01-CAMPUS-TO-MAIN-LOBBY")
    scheme=json.loads((ROOT/"骨架尺度与坐标.json").read_text(encoding="utf-8"))
    sw=scheme["world_origin_sw"];n=scheme["north_v_dir"]
    approach=[p((a-sw[0])*n[0]+(b-sw[1])*n[1],h) for a,b,h in path[:9]]
    draw.line(approach,fill="#344a42",width=6)
    for x,y in approach:
        draw.ellipse((x-4,y-4,x+4,y+4),fill="#344a42")
    draw.text((513,194),"东南写字楼首层完成面 14.10 m",font=font(25),fill="#344a42")
    draw.text((112,655),"蓝　冻结点有原始覆盖",font=font(23),fill="#3c7798")
    draw.text((420,655),"棕　显示地形估算",font=font(23),fill="#976444")
    draw.text((706,655),"绿　保存版入口连通面采样",font=font(23),fill="#344a42")
    draw.text((1167,616),"局部 v / m",font=font(18),fill="#566369")
    (ROOT/"visual").mkdir(exist_ok=True)
    fig.save(V/"site_profile.png")


def thumbnail_board(photos,output,columns=3,cell=(410,300)):
    boxw,boxh=cell
    canvas=Image.new("RGB",(columns*boxw,math.ceil(len(photos)/columns)*boxh),"#eeeee8")
    d=ImageDraw.Draw(canvas)
    for i,(path,caption) in enumerate(photos):
        img=ImageOps.contain(Image.open(path).convert("RGB"),(boxw-18,boxh-43))
        x=i%columns*boxw+(boxw-img.width)//2
        y=i//columns*boxh+7
        canvas.paste(img,(x,y))
        d.text((i%columns*boxw+13,(i//columns+1)*boxh-30),caption,fill="#263438",font=font(16))
    canvas.save(output,quality=89)


def boards(metadata):
    CACHE.mkdir(exist_ok=True)
    names=list(metadata["views"])
    exterior=[n for n in names if not n.startswith("floor_")]
    floors=[n for n in names if n.startswith("floor_")]
    for index,group in enumerate((exterior[:12],exterior[12:],floors[:11],floors[11:])):
        thumbnail_board([(V/(n+".png"),n) for n in group],CACHE/f"final-review-{index+1}.jpg")
    pair=[
        (CACHE/"photo-main.jpg","园方 2026 南校园西门同框，B 座在左"),
        (V/"south_same_view.png","南面同向透视白模"),
        (CACHE/"pin-04.jpg","西南实拍，柱脚及西面挑檐分段"),
        (V/"corner_sw.png","西南白模，西墙双列窄窗与屋冠"),
        (CACHE/"mosaic-google-20.png","卫片，中央开放区与两侧端段"),
        (V/"roof.png","屋面白模，从上方核对开敞梁架"),
        (CACHE/"transfer-use.jpg","2026 西翼入口实景"),
        (V/"entry_transfer_detail.png","成果中心入口双开间白模"),
        (CACHE/"transfer-wall.jpg","专利墙和双折梯实景"),
        (V/"patent_stair.png","西翼专利墙白模"),
    ]
    if all(s.is_file() for s,_ in pair):
        thumbnail_board(pair,CACHE/"source-model-comparison-private.jpg",2,(690,420))


def verify_views():
    meta=json.loads((V/"views.json").read_text(encoding="utf-8"))
    require= ["south","east","north","west","exterior","wall_site","section","interior",
              "roof","roof_plan","corner_sw","corner_ne","entry_office","entry_transfer","entry_transfer_detail",
              "patent_guard_detail","high_recess_section"]
    require += ["floor_"+lev["id"] for lev in model_data()["levels"]]
    assert set(require).issubset(meta["views"]),sorted(set(require)-set(meta["views"]))
    assert meta["model_blend_sha256"]==sha(ROOT/"model.blend")
    for name,row in meta["views"].items():
        path=V/(name+".png")
        assert sha(path)==row["sha256"],path
        with Image.open(path) as im:
            assert im.size==tuple(row["dimensions"]),path
            im.verify()
    return meta


def whitelist(meta):
    files=[
        "campus_input.json","terrain_input.json.gz","model.blend","model.json","evidence.json","资料与建模依据.md",
        "骨架尺度与坐标.json","骨架复核草图.png","模型交付记录.md","共享保存版回读.json","专项保存版回读.json",
        "build.py","geometry113.py","envelope113.py","interior113.py","fixtures113.py","site113.py",
        "render113.py","qa113.py","diagnose113.py","delivery113.py","visual/views.json","visual/site_profile.png",
    ]
    files += ["visual/"+name+".png" for name in meta["views"]]
    for name in ("705复建回读.json","相邻两栋接边回读.json","局部修订范围回读.json","qa113_refinement.py"):
        if (ROOT/name).is_file():
            files.append(name)
    result="\n".join(sha(ROOT/name)+"  "+name for name in sorted(files))+"\n"
    (ROOT/"发布白名单.sha256").write_text(result,encoding="utf-8")
    return len(files)


if __name__=="__main__":
    if "profile" in sys.argv:
        plot_section()
    else:
        meta=verify_views()
        plot_section()
        boards(meta)
        print("Verified",len(meta["views"]),"saved-view PNGs",whitelist(meta),"whitelisted files.")
