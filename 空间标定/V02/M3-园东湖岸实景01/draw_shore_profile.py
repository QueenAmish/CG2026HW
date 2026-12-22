"""Draw the trial bay cross-section at the same vertical and horizontal scale."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent


def main():
    data=json.loads((HERE/"试配尺寸与剖面.json").read_text("utf-8"))
    scale=182.
    water=data["water_display_z_m"]
    samples=data["section_samples"]
    vmax=samples[-1]["v_m"]
    base=max(samples[0]["new_deck_z_m"],water)
    z_mark=base+1.16
    im=Image.new("RGB",(1500,810),"#f6f3eb")
    d=ImageDraw.Draw(im)
    fontdir=Path("C:/Windows/Fonts")
    font=lambda size:ImageFont.truetype(str(fontdir/"msyh.ttc"),size)
    bold=lambda size:ImageFont.truetype(str(fontdir/"msyhbd.ttc"),size)
    d.text((54,33),"园东湖东岸 · 石栏试配段横剖面",font=bold(45),fill="#1e3734")
    d.text((58,103),"剖切于四跨中点 · 横纵等比例 · EGM2008 项目显示高程",font=font(23),fill="#4a6660")

    def point(v,z):
        return 281+v*scale, 548-(z-water)*scale

    for dz in (-.25,0.,.25,.5,.75,1.,1.25,1.5):
        z=water+dz
        d.line([point(-.83,z),point(vmax+.6,z)],fill="#deded5",width=1)
        d.text((63,point(-.85,z)[1]-12),f"{z:.2f} m",font=font(17),fill="#50635d")
    for v in range(0,int(vmax)+1):
        d.line([point(v,water-.25),point(v,water+1.49)],fill="#deded5",width=1)
        d.text((point(v,water)[0]-14,630),f"{v} m",font=font(17),fill="#50635d")

    d.polygon([point(-.82,water),point(-.052,water),point(-.052,water-.245),point(-.82,water-.245)],fill="#a4c5cc")
    d.line([point(-.82,water),point(-.051,water)],fill="#668f99",width=3)
    old=[point(row["v_m"],row["old_ground_z_m"]) for row in samples]
    new=[point(row["v_m"],row["new_deck_z_m"]) for row in samples]
    seam=samples[-1]
    d.polygon(old+[point(vmax,water-.25),point(0.04,water-.25)],fill="#d1c5a9")
    d.polygon(new+old[::-1],fill="#e5ba86")
    d.line(old,fill="#816c56",width=3)
    d.line(new,fill="#4e5c43",width=4)
    d.line([point(vmax,seam["new_deck_z_m"]),point(vmax+.45,seam["new_deck_z_m"]-.009)],fill="#8d866e",width=4)
    wall=[point(-.055,water-.125),point(.125,water-.125),point(.125,base+.022),point(-.055,base+.022)]
    d.polygon(wall,fill="#9c907a")
    pier=[point(.101,base-.02),point(.32,base-.02),point(.32,base+.89),point(.305,base+.955),point(.32,z_mark),
          point(.106,z_mark),point(.114,base+.955),point(.101,base+.89)]
    d.polygon(pier,fill="#bdb299",outline="#726751")
    d.line([point(.046,base+.875),point(.364,base+.875)],fill="#736952",width=5)
    d.line([point(.40,base),point(.40,z_mark)],fill="#6f5845",width=2)
    for z in (base,z_mark):
        d.line([point(.365,z),point(.43,z)],fill="#6f5845",width=2)
    d.text(point(.49,base+.79),"柱高 1.16 m · 照片比例取值",font=font(20),fill="#3a514a")
    d.text((126,555),"试显水面",font=font(17),fill="#365e59")
    d.text((1040,419),"与原步道相接",font=bold(26),fill="#23453e")
    d.text((1040,463),f"全段最大地表抬高 {data['proposed_footing_raise_m']:.3f} m",font=font(20),fill="#46665c")
    d.text((1040,500),f"试配铺面 {data['paved_area_m2']:.1f} m²",font=font(20),fill="#46665c")
    for x,color,text in ((76,"#816c56","原组合地表"),(342,"#e5ba86","显示过渡"),(594,"#4e5c43","铺石完成面")):
        d.line((x,723,x+44,723),fill=color,width=5);d.text((x+54,708),text,font=font(21),fill="#27453e")
    (HERE/"预览").mkdir(exist_ok=True)
    im.save(HERE/"预览/石栏与步道横剖面.png")


if __name__=="__main__":
    main()
