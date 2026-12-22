"""Review contact prints, not image synthesis. Keep each saved Blender shot in its own aspect."""
from project17 import *
from PIL import Image,ImageDraw,ImageFont
import math
def board(paths,out,width=480,cols=3):
    f=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",15)
    h=round(width*.635);rows=math.ceil(len(paths)/cols)
    pic=Image.new('RGB',(cols*(width+8)+8,rows*(h+36)+12),'#f6f4ee')
    pen=ImageDraw.Draw(pic)
    for j,p in enumerate(paths):
        with Image.open(p)as a:
            a=a.convert('RGB');a.thumbnail((width,h),Image.Resampling.LANCZOS)
            x=8+(j%cols)*(width+8);y=8+(j//cols)*(h+36)
            pic.paste(a,(x+(width-a.width)//2,y+(h-a.height)//2));pen.text((x+1,y+h+6),p.stem,"#1a4a3b",f)
    pic.save(out,quality=94)
def current(g,name='白模机位'):
    f=PRE/name/g
    print(g,len(list(f.glob('*.png'))))
    board(sorted(f.glob('*.png')),f/'缩览.jpg',414,3)
if __name__=='__main__':current(sys.argv[1])
