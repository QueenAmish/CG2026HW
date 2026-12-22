"""Collect final render checksums and the same-camera model sheets."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageStat


def digest(p):return sha256(p.read_bytes()).hexdigest()


def sheet(files,captions,title,output):
    pictures=[]
    for p in files:
        with Image.open(p) as im:
            tile=im.convert('RGB')
            tile.thumbnail((980,810))
            pictures.append(tile)
    font=Path('C:/Windows/Fonts/msyh.ttc')
    f=ImageFont.truetype(str(font),22) if font.exists() else ImageFont.load_default(size=22)
    weight=ImageFont.truetype(str(font),30) if font.exists() else ImageFont.load_default(size=30)
    w,h=max(p.width for p in pictures),max(p.height for p in pictures)
    board=Image.new('RGB',(30+(w+22)*len(pictures),h+150),(234,237,239))
    d=ImageDraw.Draw(board)
    d.text((25,25),title,font=weight,fill=(36,43,49))
    for i,(p,cap) in enumerate(zip(pictures,captions)):
        x=25+(w+22)*i
        d.text((x,77),cap,font=f,fill=(39,54,63))
        board.paste(p,(x+(w-p.width)//2,111+(h-p.height)//2))
    board.save(output,optimize=True)


def collect(root,prior,old):
    visual=root/'visual'
    comparison=visual/'comparison'
    comparison.mkdir(exist_ok=True)
    seen={}
    for f in sorted(visual.glob('*.png')):
        with Image.open(f) as im:
            assert min(im.size)>=480 and ImageStat.Stat(im.convert('L')).stddev[0]>4.,f
            seen[f.name]={'sha256':digest(f),'size_px':list(im.size)}
    for v,title in [('aerial_match','校对 2024 航片机位'),('north','北立面'),('roof','正投影屋面'),('interior','四人房')]:
        sheet((prior/(v+'.png'),visual/(v+'.png')),('封存旧版','独立重制版'),title,comparison/(v+'_compare.png'))
    result={'blend_sha256':digest(root/'model.blend'),'baseline_sha256':digest(old/'model.blend'),
            'visual_count':len(seen),'rendered_from_saved_blend':True,'render_assets':seen}
    (root/'视图锁版.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('building',type=Path)
    p.add_argument('before_render_dir',type=Path)
    p.add_argument('baseline_model',type=Path)
    a=p.parse_args()
    collect(a.building,a.before_render_dir,a.baseline_model)
