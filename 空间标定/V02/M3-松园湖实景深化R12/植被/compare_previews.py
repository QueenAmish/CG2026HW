"""Lay out the locked R11 and reopened R12 cameras on a common image grid."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
R11 = HERE.parents[1] / "M3-松园湖白模复核R11"
PREV = HERE / "预览"
AFTER = PREV / "after"
BEFORE = PREV / "before"


def find_before(after):
    if after.name.startswith("F01"):
        return BEFORE / after.name
    for directory in (R11/"预览",R11/"预览"/"近景",R11/"工作"/"全量预验"):
        accepted=directory/after.name
        if accepted.is_file():
            return accepted
    raise FileNotFoundError(after.name)


def sheet(keys,destination):
    tile_width,tile_height=516,322
    gutter=22
    canvas=Image.new("RGB",(2*tile_width+3*gutter,len(keys)*(tile_height+48)+71),(235,233,221))
    ink=ImageDraw.Draw(canvas)
    title=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",26)
    text=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
    ink.text((gutter,19),"R11 保存版",font=title,fill=(38,52,44))
    ink.text((2*gutter+tile_width,19),"R12 植被深化",font=title,fill=(38,52,44))
    for i,key in enumerate(keys):
        after=next(AFTER.glob(key+"_*.png"))
        before=find_before(after)
        y=63+i*(tile_height+48)
        for j,path in enumerate((before,after)):
            pic=Image.open(path).convert("RGB").resize((tile_width,tile_height),Image.Resampling.LANCZOS)
            canvas.paste(pic,(gutter+j*(gutter+tile_width),y))
        ink.text((gutter,y+tile_height+9),after.stem,font=text,fill=(36,47,41))
    canvas.save(destination,quality=92,optimize=True)


if __name__=="__main__":
    sheet(("45","F01","47","48","06"),PREV/"前后近景.jpg")
    sheet(("43","44","17","51","41"),PREV/"松园路与松涛园前后.jpg")
