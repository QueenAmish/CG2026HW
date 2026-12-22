"""Collect verified same-camera static pairs from the independent local inspection."""

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE=Path(__file__).resolve().parent
SHOTS=HERE/'162同机位'
CASES=(('west-drive','西侧车槽'),
       ('east-drive','东侧车槽'),
       ('l1-hall','首层多功能室'),
       ('central-stair','中央梯口，局部剖切'),
       ('north-walk','北门步坡承托'))


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)


def main():
    note=json.loads((HERE/'162同机位核验.json').read_text(encoding='utf-8'))
    image=Image.new('RGB',(1400,2456),'#f6f4ee')
    draw=ImageDraw.Draw(image)
    ink='#23353a'; quiet='#556260'
    draw.text((42,25),'162 宿舍地库与庭面 · 同机位回读',font=font(39),fill=ink)
    draw.text((45,88),'左列为签版公共地表，右列为局部修订。两列使用相同结构、道路和机位。',font=font(22),fill=quiet)
    for j,(view,caption) in enumerate(CASES):
        v=137+j*456
        draw.text((43,v),caption,font=font(29),fill=ink)
        for n,phase in enumerate(('改前','改后')):
            name=f'{view}_{phase}.png'
            path=SHOTS/name
            with path.open('rb') as handle:
                assert hashlib.file_digest(handle,'sha256').hexdigest()==note['files'][name]
            x=44+n*666
            draw.text((x,v+39),phase,font=font(20),fill=quiet)
            pair=Image.open(path).convert('RGB')
            image.paste(pair.resize((609,381),Image.Resampling.LANCZOS),(x,v+68))
    image.save(HERE/'162地库与庭面同机位对照.png',optimize=True)


if __name__=='__main__':
    main()
