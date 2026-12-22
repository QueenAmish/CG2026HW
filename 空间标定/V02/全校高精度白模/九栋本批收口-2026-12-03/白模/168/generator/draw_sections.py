"""Draw the plans and cut sections exported by capture_sections.py."""
import argparse
import gzip
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def render(key,view,output):
    width,height=1620,1110
    factor=1.6
    w,h=round(width*factor),round(height*factor)
    image=Image.new("RGB",(w,h),(250,249,246))
    draw=ImageDraw.Draw(image)
    font_path=Path("C:/Windows/Fonts/segoeui.ttf")
    fontsize=max(12,round(17*factor))
    font=ImageFont.truetype(str(font_path),fontsize) if font_path.is_file() else ImageFont.load_default()
    lo,hi,bot,top=view["limits"]
    margin=58*factor
    scale=min((w-margin*2)/(hi-lo),(h-margin*2)/(top-bot))
    bx=(w-(hi-lo)*scale)/2
    by=(h-(top-bot)*scale)/2
    def transform(x,y):
        return round(bx+(x-lo)*scale),round(by+(top-y)*scale)
    for _,color,vertices,cut in view["layers"]:
        points=[transform(x,y) for x,y in zip(vertices[::2],vertices[1::2])]
        draw.polygon(points,fill=tuple(color))
        if cut:
            draw.line([*points,points[0]],fill=(81,84,80),width=max(1,round(.63*factor)))
    for x,y,m in view["labels"]:
        pos=transform(x,y)
        draw.text(pos,str(m),font=font,anchor="mm",fill=(25,28,26),stroke_fill=(243,242,237),stroke_width=2)
    s=round(view["scale_length_m"]*scale)
    x=round(margin*.69)
    y=round(h-margin*.53)
    draw.line((x,y,x+s,y),fill=(30,31,30),width=3)
    for q in (x,x+s//2,x+s):
        draw.line((q,y-8,q,y+6),fill=(30,31,30),width=2)
    draw.text((x+s+14,y),str(view["scale_length_m"])+" m",font=font,anchor="lm",fill=(30,31,30))
    image.resize((width,height),Image.Resampling.LANCZOS).save(output/(key+".png"),compress_level=6)


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("geometry",type=Path)
    a.add_argument("output",type=Path)
    opts=a.parse_args()
    opts.output.mkdir(parents=True,exist_ok=True)
    with gzip.open(opts.geometry,"rt",encoding="utf8") as f:
        views=json.load(f)
    for key,view in views.items():
        render(key,view,opts.output)

