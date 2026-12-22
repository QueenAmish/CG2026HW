"""Compose the two exact-angle R2 comparison pairs for the new root collar layer."""

import json
import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE=Path(__file__).resolve().parent
SHOTS=HERE/'原机位根颈复核V2'
ARTIFACT=HERE/'黑石屋两株根颈同机位对照.png'
FONT='C:/Windows/Fonts/msyh.ttc'
PAPER='#f3f3ec'
INK='#213331'
DETAIL='#53645d'


def main():
    result=Image.new('RGB',(1452,1136),PAPER)
    draw=ImageDraw.Draw(result)
    title=ImageFont.truetype(FONT,37)
    caption=ImageFont.truetype(FONT,25)
    mini=ImageFont.truetype(FONT,20)
    draw.text((41,26),'黑石屋西林 · 两株近景根颈同机位',font=title,fill=INK)
    draw.text((43,88),'同一树位、原枝冠、实测土面和日间相机。右列显示连续根颈、伏根与零星林下腐屑。',font=mini,fill=DETAIL)
    for index,(tag,heading) in enumerate((('H10','H10 高干乔木'),('H12','H12 宽冠乔木'))):
        y=138+index*488
        draw.text((42,y),heading,font=caption,fill=INK)
        receipt=json.loads((SHOTS/f'{tag}.json').read_text(encoding='utf-8'))
        for col,phase in enumerate(('改前','改后')):
            x=42+col*697
            draw.text((x,y+37),phase,font=mini,fill=DETAIL)
            src=SHOTS/f'{tag}_{phase}.png'
            assert hashlib.sha256(src.read_bytes()).hexdigest()==receipt['files'][src.name]
            frame=Image.open(src).convert('RGB')
            result.paste(frame.resize((667,417),Image.Resampling.LANCZOS),(x,y+63))
    result.save(ARTIFACT,optimize=True)


if __name__=='__main__':
    main()
