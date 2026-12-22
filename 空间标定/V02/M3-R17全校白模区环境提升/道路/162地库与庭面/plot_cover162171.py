"""Present the original reopened hit locations and the measured effect of the two new soffits."""

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw, ImageFont
import numpy as np

from plan_162_cover171 import HERE, ISSUE, RANGE, DECK_HALF, LANE_HALF


FONT='C:/Windows/Fonts/msyh.ttc'
F=FontProperties(fname=FONT)
PAPER='#f6f4ee'
INK='#263c40'
SOIL='#477965'
EDGE='#b06142'
BODY='#626d7a'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    assigned=read(ISSUE)
    fig=plt.figure(figsize=(12.5,6.5),layout='constrained',facecolor=PAPER)
    grid=fig.add_gridspec(2,3,width_ratios=[1.,1.,1.32],height_ratios=[1.,1.])
    plan=[fig.add_subplot(grid[:,0]),fig.add_subplot(grid[:,1])]
    cut=fig.add_subplot(grid[0,2])
    count=fig.add_subplot(grid[1,2])
    fig.suptitle('162 地库余点 · 共享庭面下双槽',fontproperties=F,fontsize=23,color=INK)
    for index,(axis,side,centre) in enumerate(zip(plan,('WEST','EAST'),(-50.6,49.9))):
        rows=[r for r in assigned['samples'] if r['side']==side]
        uv=np.array([r['uv162'] for r in rows])
        is_lane=np.array([r['ramp_top_m'] is not None for r in rows])
        axis.set_facecolor(PAPER)
        axis.axhspan(-12.15,12.15,color=BODY,alpha=.11)
        axis.add_patch(Rectangle((centre-DECK_HALF,-18.55),2*DECK_HALF,36.85,fill=False,edgecolor=BODY,linewidth=.9))
        axis.add_patch(Rectangle((centre-LANE_HALF,RANGE[0]),2*LANE_HALF,RANGE[1]-RANGE[0],
                                 color=SOIL,alpha=.20))
        axis.scatter(uv[is_lane,0],uv[is_lane,1],s=8.2,c=SOIL,marker='o',linewidths=0,
                     label=f'车道上空 {int(is_lane.sum())} 点')
        axis.scatter(uv[~is_lane,0],uv[~is_lane,1],s=9.4,c=EDGE,marker='x',linewidths=.67,
                     label=f'车道外侧 {int((~is_lane).sum())} 点')
        axis.set_xlim(centre-3.5,centre+3.5);axis.set_ylim(-20.,20.)
        axis.set_title(('西车槽','东车槽')[index],fontproperties=F,fontsize=15,color=INK,loc='left')
        axis.set_xlabel('局部 u（m）',fontproperties=F)
        axis.set_ylabel('局部 v（m）',fontproperties=F)
        axis.grid(alpha=.20)
        axis.axhline(-12.15,color=BODY,linewidth=.7,linestyle='--')
        axis.axhline(12.15,color=BODY,linewidth=.7,linestyle='--')
        axis.legend(prop=F,loc='upper right',frameon=False)
    for side,style in (('WEST',SOIL),('EAST',BODY)):
        rows=[r for r in assigned['samples'] if r['side']==side and r['ramp_top_m'] is not None]
        w=np.array([[r['uv162'][1],r['read_public_top_m'],r['ramp_top_m']] for r in rows])
        cut.scatter(w[:,0],w[:,1],s=11,c=style,marker='o',alpha=.65)
        cut.scatter(w[:,0],w[:,2],s=9,c=style,marker='x',alpha=.66)
    cut.axhspan(7.24,7.97,color=SOIL,alpha=.12)
    cut.text(-17.1,7.35,'盖板高度带',fontproperties=F,color=SOIL,fontsize=10)
    cut.set_title('原庭面与原坡道上下关系',fontproperties=F,fontsize=13,color=INK,loc='left')
    cut.set_ylabel('显示高程（m）',fontproperties=F)
    cut.tick_params(axis='x',labelbottom=False)
    cut.grid(alpha=.20)
    count.axis('off')
    legend=[('199 点','双槽车道上空，原屋盖预留空段'),('96 点','槽肩或侧墙附近，车道之外'),
            ('6 点','设施点上方均有完整地库顶板')]
    for i,(num,txt) in enumerate(legend):
        count.text(.02,.90-i*.235,num,fontproperties=F,fontsize=19,color=INK,transform=count.transAxes)
        count.text(.02,.79-i*.235,txt,fontproperties=F,fontsize=10.1,color=BODY,transform=count.transAxes)
    count.text(.02,.06,'新增盖板范围受实体车槽与既有庭面限定。',fontproperties=F,fontsize=9.5,
               color=BODY,transform=count.transAxes)
    fig.savefig(HERE/'162余点分类与盖板控制.png',dpi=150,facecolor=PAPER)


def sheet():
    report=read(HERE/'162庭下三站位记录.json')
    prompts=(('west','西槽庭面下回望'),('east','东槽庭面下回望'),('court','上方原庭面'))
    board=Image.new('RGB',(1290,1425),PAPER)
    d=ImageDraw.Draw(board);big=ImageFont.truetype(FONT,39);medium=ImageFont.truetype(FONT,26)
    small=ImageFont.truetype(FONT,18)
    d.text((40,27),'162 庭下盖板 · 独立同机位核对',font=big,fill=INK)
    d.text((41,86),'上方庭面与车行坡道保持原位，只封合两条车槽的庭下顶板空段。',font=small,fill=BODY)
    for j,(view,caption) in enumerate(prompts):
        y=134+j*420
        d.text((41,y),caption,font=medium,fill=INK)
        for i,phase in enumerate(('改前','改后')):
            p=HERE/'162庭下盖板同机位'/f'{view}_{phase}.png'
            assert hashlib.sha256(p.read_bytes()).hexdigest()==report['frame_hashes'][p.name]
            x=42+i*630
            d.text((x,y+34),phase,font=small,fill=BODY)
            board.paste(Image.open(p).convert('RGB').resize((560,350),Image.Resampling.LANCZOS),(x,y+57))
    board.save(HERE/'162庭下盖板同机位对照.png',optimize=True)


def side_sheet():
    report=read(HERE/'162车槽侧缘同机位留档.json')
    board=Image.new('RGB',(1290,1006),PAPER)
    d=ImageDraw.Draw(board)
    title=ImageFont.truetype(FONT,35)
    label=ImageFont.truetype(FONT,22)
    text=ImageFont.truetype(FONT,17)
    d.text((42,25),'162 地库楼板下侧收口 · 同机位回读',font=title,fill=INK)
    d.text((43,82),'画面里的车道和庭下盖板沿用同一份保存网格。',font=text,fill=BODY)
    for row,(side,name) in enumerate((('west','西槽'),('east','东槽'))):
        y=119+row*417
        d.text((42,y),name,font=label,fill=INK)
        for col,phase in enumerate(('改前','改后')):
            name=f'{side}_{phase}.png'
            file=HERE/'162车槽侧缘同机位'/name
            assert hashlib.sha256(file.read_bytes()).hexdigest()==report['frames'][name]
            x=42+col*630
            d.text((x,y+31),phase,font=text,fill=BODY)
            board.paste(Image.open(file).convert('RGB').resize((560,350),Image.Resampling.LANCZOS),(x,y+53))
    board.save(HERE/'162车槽侧缘同机位对照.png',optimize=True)


if __name__=='__main__':
    main()
    if (HERE/'162庭下三站位记录.json').exists():
        sheet()
    if (HERE/'162车槽侧缘同机位留档.json').exists():
        side_sheet()
