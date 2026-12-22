"""Draw a true-north comparison from the final manifest and frozen input."""

import json
from math import ceil, floor
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def font(size):
    for path in (Path('C:/Windows/Fonts/msyh.ttc'),Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')):
        if path.is_file():
            return ImageFont.truetype(str(path),size)
    return ImageFont.load_default(size=size)


def compared_footprints(root):
    model=read(root/'model.json')
    campus=read(root/'campus_input.json')
    old=np.asarray(campus['frozen_plan']['coordinates'][0],dtype=float)
    new=np.asarray(model['wall_outline_world'],dtype=float)[:,:2]
    pins=[model['primary_entry']]
    if 'secondary_entry' in model:
        pins.append(model['secondary_entry'])
    cloud=np.array([*old,*new,*(row['outer_stair_toe_xyz'][:2] for row in pins)])
    center=cloud.mean(axis=0)
    bounds=cloud.max(axis=0)-cloud.min(axis=0)
    image=Image.new('RGB',(1400,970),'#f5f4ed')
    draw=ImageDraw.Draw(image)
    draw.text((75,54),f'{model["campus_building_number"]} 栋  {model["name"]}',font=font(36),fill='#243230')
    draw.text((77,108),'冻结轮廓、候选外墙和入口在 V01 世界坐标下对位',font=font(20),fill='#465550')
    left,top,w,h=74,170,1252,662
    panel=Image.new('RGB',(w,h),'#eaeae0')
    d=ImageDraw.Draw(panel)
    scale=min((w-315)/max(25,bounds[0]),(h-177)/max(19,bounds[1]))
    def px(point):
        x,y=point[:2]
        return w/2+(x-center[0])*scale,h/2-(y-center[1])*scale
    sample=root/f'site{campus["part_id"][-3:]}.npz'
    with np.load(sample) as mesh:
        for triangle in mesh['tri'][mesh['kind']=='road']:
            d.polygon([px(p) for p in triangle],fill='#d1d5c9')
    for x in range(floor((center[0]-w/(2*scale))/5)*5,ceil((center[0]+w/(2*scale))/5)*5,5):
        a=px((x,center[1]))[0]
        d.line(((a,0),(a,h)),fill='#daddd1',width=1)
        d.text((a+5,h-24),f'{x}',font=font(15),fill='#778077')
    for y in range(floor((center[1]-h/(2*scale))/5)*5,ceil((center[1]+h/(2*scale))/5)*5,5):
        b=px((center[0],y))[1]
        d.line(((0,b),(w,b)),fill='#daddd1',width=1)
        d.text((8,b-21),f'{y}',font=font(15),fill='#778077')
    d.polygon([px(p) for p in new],fill='#afc3b1')
    if model.get('terrain_void_world'):
        d.polygon([px(p) for p in model['terrain_void_world']],fill='#b5aa9e',outline='#8d7264',width=3)
    d.line([px(p) for p in [*new,new[0]]],fill='#305a4a',width=6,joint='curve')
    for a,b in zip(old,old[1:]):
        a=np.array(px(a))
        b=np.array(px(b))
        length=np.linalg.norm(b-a)
        unit=(b-a)/length
        for step in range(0,int(length),24):
            d.line([tuple(a+unit*step),tuple(a+unit*min(step+14,length))],fill='#966648',width=3)
    for i,pin in enumerate(pins):
        foot,door=pin['outer_stair_toe_xyz'],pin['threshold_xyz']
        a,b=px(foot),px(door)
        d.line([a,b],fill='#862d3e',width=5)
        for x,y in (a,b):
            d.ellipse((x-6,y-6,x+6,y+6),fill='#862d3e',outline='#faf6e9',width=2)
        d.text((a[0]-155,a[1]+17),('主门','北门')[i]+f'  阶脚 {foot[2]:.2f} m',font=font(18),fill='#632638')
    d.line((w-73,98,w-73,30),fill='#31584a',width=4)
    d.polygon([(w-73,26),(w-80,43),(w-66,43)],fill='#31584a')
    d.text((w-82,104),'北',font=font(17),fill='#31584a')
    d.line((w-130-scale*5,h-46,w-130,h-46),fill='#305a4a',width=3)
    for xx in (w-130-scale*5,w-130):
        d.line((xx,h-52,xx,h-39),fill='#305a4a',width=3)
    d.text((w-155,h-76),'5 m',font=font(16),fill='#305a4a')
    image.paste(panel,(left,top))
    legend=[('#966648','冻结图斑'),('#305a4a','候选外墙'),('#862d3e','主入口及踏步'),('#d1d5c9','原保存铺面')]
    if 'terrain_void_world' in model:
        legend.append(('#8d7264','地下层挖切范围'))
    for i,(color,label) in enumerate(legend):
        x=75+232*i
        draw.line((x,872,x+37,872),fill=color,width=6)
        draw.text((x+48,854),label,font=font(18),fill='#32433b')
    draw.text((75,911),'EPSG:32649  ·  米  ·  原点与校园冻结输入一致',font=font(17),fill='#5d665a')
    image.save(root/'visual'/'同坐标轮廓叠图.png')


def compare_west_photo(root):
    source=root/'开放许可原图'/'门诊部_02.jpg'
    if not source.is_file():
        return
    images=[source,root/'visual/before_west_photo.png',root/'visual/west_photo.png']
    sheet=Image.new('RGB',(1430,1020),'#f5f4ed')
    draw=ImageDraw.Draw(sheet)
    draw.text((44,35),'279 栋西南窗组与墙脚',font=font(38),fill='#243230')
    draw.text((46,92),'以西南转角配对近似机位，按同一画幅裁取。',font=font(20),fill='#465550')
    titles=['2026 年 5 月西侧实景','批次 31 保存版','R19.6 保存版']
    for j,(name,path) in enumerate(zip(titles,images)):
        with Image.open(path) as original:
            picture=original.crop((0,107,427,860)).convert('RGB')
        x=44+j*462
        draw.text((x,140),name,font=font(23),fill='#243230')
        sheet.paste(picture,(x,184))
    draw.text((44,959),'照片裁切注明作者 瑞丽江的河水 · Wikimedia Commons · CC BY-SA 4.0',font=font(18),fill='#465550')
    sheet.save(root/'visual'/'西墙实景与修订.png')


if __name__=='__main__':
    for folder in sys.argv[1:] or [Path(__file__).resolve().parent]:
        source=Path(folder).resolve()
        compared_footprints(source)
        compare_west_photo(source)
