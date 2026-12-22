"""Contact proofs of saved white-model review frames, for independent inspection only."""
from phase171 import *
from PIL import Image,ImageDraw,ImageFont
import sys,math
def inspect(p):
    v=p/'visual'
    images={f.stem:f for f in v.iterdir()if f.suffix.lower()in ('.png','.jpg')}
    key=['south','east','north','west','roof_top','roof','entry','section','wall_site','interior','stair','staircase','PBR','entrance','kitchen','bath','PBR_garden','PBR_upper','slope','step_detail','last_row','ceiling_services','seat','entry_detail','exterior','landing','office','store','salon','projection','resident']
    sel=[]
    for label in key+sorted(images):
        if label in images and label not in sel and not label.startswith('floor')and not label.startswith('彩色'):sel.append(label)
        if len(sel)==15:break
    sel+=sorted(k for k in images if k.startswith('floor'))
    columns=4;w,h=322,202
    sheet=Image.new('RGB',(columns*w,math.ceil(len(sel)/columns)*h),'#eae9e6');d=ImageDraw.Draw(sheet);f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',13)
    for i,label in enumerate(sel):
        with Image.open(images[label])as pic:
            pic.thumbnail((w-3,h-19),Image.Resampling.LANCZOS)
            x,y=i%columns*w,i//columns*h
            sheet.paste(pic,(x+(w-pic.width)//2,y));d.text((x+6,y+h-21),p.name[:6]+'  '+label,fill='#19382c',font=f)
    sheet.save(TEMP/('主审_'+p.name[:6]+'.jpg'),quality=92)
if __name__=='__main__':
    batch=sys.argv[1]
    lookup={r['part_id'][-6:]:HIGH/r['directory']for r in read(LEDGER)['parts']if r.get('batch')==batch}
    if batch=='SC':lookup={'SCX339':HIGH/'补录01/SCX339_一九一五原附小'}
    for k in sys.argv[2:]:inspect(lookup[k.zfill(6)])
