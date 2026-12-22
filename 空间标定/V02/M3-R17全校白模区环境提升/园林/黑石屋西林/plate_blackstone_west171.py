"""Assemble fixed-camera comparisons of the two Blackstone roots and the old fig collar."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
SOURCE = HERE / '原机位近照R2'
STILLS = [('H10', '高干乔木 · 伏根与石阶视线'),
          ('H12', '宽冠乔木 · 凸根接到树干'),
          ('老榕根颈', '西门南侧老树 · 沿干气根和收短伏根')]


def main():
    page = Image.new('RGB', (1450, 1535), '#eff1ec')
    draw = ImageDraw.Draw(page)
    font = lambda n: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', n)
    draw.text((20, 17), '黑石屋西林 · 原位根颈复验', fill='#283a29', font=font(31))
    draw.text((20, 65), '草土物性签版', fill='#3b5140', font=font(18))
    draw.text((728, 65), '可逆根颈与附生修订', fill='#3b5140', font=font(18))
    for number, (name, prose) in enumerate(STILLS):
        y = 98 + 477 * number
        draw.text((20, y), f'{name}    {prose}', fill='#29372c', font=font(21))
        for column, mode in enumerate(('改前', '改后')):
            with Image.open(SOURCE / f'{name}_{mode}.png') as item:
                tile = item.convert('RGB').resize((698, 436), Image.Resampling.LANCZOS)
            page.paste(tile, (20 + 708 * column, y + 32))
    page.save(HERE / '黑石屋西林原位前后.png', optimize=True)


if __name__ == '__main__':
    main()
