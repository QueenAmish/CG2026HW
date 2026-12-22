"""Build release contact sheets and measure both independently rendered colour responses."""
from pathlib import Path
import sys, os
from PIL import Image
import numpy as np
from settings import *
import review_sheets as display

OUT=ROOT/"预览"
QA=ROOT/"复核"
display.OUT=OUT
SOURCE_BEFORE=QA/"原版"
COLOUR=QA/"共色测试"
def photo(directory,number):
    return next(directory.glob(f"{number:02d}_*.png"))


def colour():
    receipt=load(COLOUR/"交叉回读.json")
    assert receipt["scene"]==digest(FINAL)
    proof=[]
    images={}
    for row in receipt['trials']:
        metrics={}
        for label,proofrow in row["shots"].items():
            f=COLOUR/proofrow["file"]
            assert digest(f)==proofrow["sha256"]
            images[row["id"],label]=f
            with Image.open(f) as pic:
                a=np.asarray(pic.convert("RGB"),dtype=float)[365:563,100:755]
            rgb=a.mean(axis=(0,1))
            metrics[label]={"mean_rgb8":rgb.tolist(),"G_R_norm":float((rgb[1]-rgb[0])/(rgb[1]+rgb[0]))}
        proof.append({"state":row["id"],"channels":metrics})
    for key in ("叶层","草底"):
        indices=[s["channels"][key]["G_R_norm"] for s in proof]
        assert indices[0]>indices[1]>indices[2] and indices[-1]<0
    save(COLOUR/"同位置色度核验.json",{"source":receipt["scene"],"roi":[100,365,755,563],
                               "metric":"(G-R)/(G+R), test render, 8-bit sRGB, same window","results":proof})
    display.sheet("草叶与草底联动.jpg","短草  /  叶色和草底一起变化","松园湖  R13   ·   80 号机位",
      ["青绿   ·   测试","常态   ·   保存默认值","偏枯黄   ·   测试"],[
       ("完整草层","草叶产生自遮挡，根部和下层整体更暗",[images[row['id'],"叶层"] for row in receipt["trials"]]),
       ("仅看草底","同一材质控制。只关闭短草实例，其他物件、相机与光照不变",[images[row['id'],"草底"] for row in receipt["trials"]])
      ],559)
    print("PALETTE PASSED")


def compare():
    def match(i):return [photo(SOURCE_BEFORE,i),photo(OUT,i)]
    display.sheet("短草近景前后.jpg","湖东林径与松园路  /  短草实体验收","同向机位    R12  →  R13",
        ["R12   ·   旧簇状短草","R13   ·   连续细叶草面"],[
          ("45   湖东林径","沿既有路缘收短，原灌草和乔木继续保留",match(45)),
          ("80   松园路草坡","细叶和斜伏底层彼此遮挡，随坡面改变方向",match(80)),
          ("81   松涛园南弧","连续草面衔接路缘石与高干树带",match(81)),
          ("83   草尖与树脚","近地拍摄，观察叶尖、草毡和少量老叶",match(83))],672)
    print("COMPARE READY")


def media():
    stamp=digest(FINAL)
    checked=[]
    for path in [OUT,OUT/'夜间',SOURCE_BEFORE]:
        if not path.is_dir():raise ValueError(str(path))
        for index in path.glob("保存件机位*.json"):
            data=load(index)
            if path!=SOURCE_BEFORE:assert data["scene"]==stamp
            for key,r in data["renders"].items():
                p=path/key
                if digest(p)!=r["sha256"]: raise ValueError(str(p))
                with Image.open(p) as im:
                    mean=float(np.asarray(im.convert("L")).mean())
                    assert 3<mean<245
                checked.append({"file":p.relative_to(ROOT).as_posix(),"source":data["scene"],"mean":mean,**r})
    assert len([r for r in checked if r["source"]==stamp])==23
    save(QA/"验收图片清单.json",checked)
    print("DELIVERY OUTPUTS",len(checked))


if __name__=='__main__':
    colour()
    if "--palette" not in sys.argv:
        compare()
        if "--compare" not in sys.argv:media()
