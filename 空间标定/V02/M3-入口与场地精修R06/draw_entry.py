"""Create the before/after sheets, saved approach sections and campus plan."""

from hashlib import file_digest
import json
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties


ROOT = Path(__file__).resolve().parent
VIEWS = ROOT/"预览"
FONT = Path("C:/Windows/Fonts/msyh.ttc")
PAPER = "#efede4"
INK = "#20332d"
SECONDARY = "#516359"


def read(p):
    return json.loads(p.read_text("utf-8"))


def digest(p):
    with p.open("rb") as file:
        return file_digest(file,"sha256").hexdigest()


def draws():
    big, medium, small = [ImageFont.truetype(str(FONT),pt) for pt in (37,24,18)]
    entries = read(ROOT/"入口机位.json")
    width, panel = 1560, 585
    sheet = Image.new("RGB",(width,117+panel*len(entries)),PAPER)
    pen = ImageDraw.Draw(sheet)
    pen.text((39,22),"中山大学南校园 · 校道至门阶",INK,font=big)
    pen.text((41,77),"左为 R05，右为 R06。四组取景沿用同一相机和白模照明。",SECONDARY,font=small)
    explanations = [
        "以原踏步和柱廊为定位基准，铺地覆盖到全宽阶脚。校道连接收在高差较小的一侧。",
        "从斜角核对首阶、坡脚和近处路缘，石板尺寸与场地坡度采用场景显示口径。",
        "参照北入口现状，沿既有踏步和院地修整石铺面与两翼草带。",
        "保留原石阶及墙脚，低石边确认了铺地和草带的轮廓。",
    ]
    for no,(entry,note) in enumerate(zip(entries,explanations,strict=True)):
        y=110+no*panel
        pen.rounded_rectangle((23,y,width-23,y+panel-12),radius=14,fill="#faf8f0")
        pen.text((48,y+17),entry["label"],INK,font=medium)
        for x,prefix in zip((48,790),("R05_","R06_"),strict=True):
            with Image.open(VIEWS/f"{prefix}{entry['key']}.png") as image:
                w=720
                h=round(image.height*w/image.width)
                sheet.paste(image.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(x,y+62))
        pen.text((48,y+542),note,SECONDARY,font=small)
    sheet.save(VIEWS/"入口同机位前后对照.png",optimize=True)
    audit=read(ROOT/"全校园R06保存版复核.json")
    font=FontProperties(fname=str(FONT))
    fig, axes=plt.subplots(2,1,figsize=(11.4,7.1))
    fig.patch.set_facecolor(PAPER)
    for a,(key,tag) in zip(axes,[("first_teaching","一教西门 · 南侧校道接入"),
                                ("huaishi","怀士堂 · 沿正门中轴")],strict=True):
        evidence=audit["entrances"][key]
        trace=evidence["path_traces"][1]["samples"]
        p=np.array([[k["station_m"],k["old_ground_z_m"],k["saved_finished_z_m"]] for k in trace])
        first=float(np.median([v["tread_z_m"] for v in evidence["toe_points"]]))
        plan=read(ROOT/"入口接地与挖填记录.json")["sites"][key]
        run=plan["first_tread_run_m"]
        a.plot(p[:,0],p[:,1],ls="--",color="#a75647",lw=1.8,label="R05 连续地表")
        a.plot(p[:,0],p[:,2],color="#396760",lw=2.5,label="R06 实际铺面回读")
        a.plot([-run,0,0],[first,first,p[0,2]],color="#29413a",lw=2,label="原首阶踏面")
        a.set_title(tag,fontproperties=font,loc="left",pad=10)
        a.set_xlabel("距首阶前缘的向外距离（m）",fontproperties=font)
        a.set_ylabel("显示高程（m）",fontproperties=font)
        a.grid(color="#90968a",alpha=.22,lw=.6)
        a.set_facecolor("#faf8f1")
        a.legend(prop=font,frameon=False,loc="best")
    fig.tight_layout(pad=2.)
    fig.savefig(VIEWS/"门阶与铺面剖面.png",dpi=150,facecolor=fig.get_facecolor())
    plt.close(fig)
    mosaic=Image.new("RGB",(2700,2070),"#e5e7df")
    for i in range(3):
        for j in range(4):
            with Image.open(VIEWS/f"北向分块_{i}_{j}.png") as image:
                mosaic.paste(image,(j*675,i*690))
    mosaic.save(VIEWS/"R06全校正射总览.png",optimize=True)
    generated=["入口同机位前后对照","门阶与铺面剖面","R06全校正射总览"]
    (VIEWS/"R06图组索引.json").write_text(json.dumps({
        "blend_sha256":audit["blend_sha256"],
        "images":{n:{"sha256":digest(VIEWS/(n+".png"))} for n in generated},
    },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    draws()
