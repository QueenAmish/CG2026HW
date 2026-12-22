"""Compose equal-sized R13 and R14 local review frames."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent/"预览"
SUBJECTS=("01_体育馆南阶低篱","02_南阶种植槽近看","03_善思堂阶前树脚")


def main():
    w,h=555,347
    margin=23
    canvas=Image.new("RGB",(w*2+3*margin,66+(h+45)*len(SUBJECTS)),(235,236,227))
    draw=ImageDraw.Draw(canvas)
    title=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",25)
    text=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
    draw.text((margin,19),"R13 基线 · 相同机位",font=title,fill=(35,48,40))
    draw.text((2*margin+w,19),"R14 植被校核",font=title,fill=(35,48,40))
    for i,name in enumerate(SUBJECTS):
        y=64+i*(h+45)
        for j,stage in enumerate(("R13","R14")):
            with Image.open(ROOT/(name+"_"+stage+".png")) as image:
                frame=image.convert("RGB").resize((w,h),Image.Resampling.LANCZOS)
            canvas.paste(frame,(margin+j*(margin+w),y))
        draw.text((margin,y+h+8),name[3:],font=text,fill=(48,63,55))
    canvas.save(ROOT/"植被局部前后.jpg",quality=93,optimize=True)


if __name__=="__main__":
    main()
