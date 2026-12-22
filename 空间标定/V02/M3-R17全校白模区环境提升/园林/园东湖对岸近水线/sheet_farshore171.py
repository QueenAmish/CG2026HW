"""Draw the actual shore-height sections and verified still comparisons."""

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import shape


HERE=Path(__file__).resolve().parent
FONT='C:/Windows/Fonts/msyh.ttc'
F=FontProperties(fname=FONT)
PAPER='#f6f4ed'
INK='#2a4040'
WATER='#6c9ead'
GROUND='#687254'
STONE='#b38658'
WOOD='#397166'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def paint(axis,geom,col,op=.5):
    things=[geom] if geom.geom_type=='Polygon' else geom.geoms
    for piece in things:
        if piece.geom_type!='Polygon':
            continue
        xyz=np.asarray(piece.exterior.coords)
        axis.fill(xyz[:,0],xyz[:,1],facecolor=col,alpha=op,edgecolor=col,lw=.3)


def sections():
    spatial=read(HERE/'园东湖实测岸线水面与问题树脚.geojson')['features']
    cross=read(HERE/'园东湖西北岸原岸与水位控制.json')
    planting=read(HERE/'园东湖对岸补植与开敞口.geojson')['features']
    sections={q['id']:q for q in cross['side_profiles']}
    fig=plt.figure(figsize=(14,8.6),layout='constrained',facecolor=PAPER)
    top=fig.add_gridspec(2,3,width_ratios=[1.1,1.,1.])
    plan=fig.add_subplot(top[:,0])
    plan.set_facecolor(PAPER)
    ax=[fig.add_subplot(top[i,j]) for i in range(2) for j in (1,2)]
    selected=('WEST_-100.00','WEST_-86.00','NORTH_501.00','NORTH_531.00')
    fig.suptitle('园东湖对岸原高差、树脚与断续林缘',fontproperties=F,fontsize=23,color=INK)
    for row in spatial:
        role=row['properties']['kind']
        geo=shape(row['geometry'])
        if role=='live_water_projection':
            paint(plan,geo,WATER,.50)
        elif role=='prior_native_bank':
            paint(plan,geo,STONE,.91)
        elif role=='root_visually_behind_water_plane':
            plan.scatter([geo.x],[geo.y],s=5,c='#725047',alpha=.65)
        elif role=='sampled_cross_section' and row['properties']['key'] in selected:
            a=np.asarray(geo.coords)
            plan.plot(a[:,0],a[:,1],color=INK,lw=.7,ls='--')
    for row in planting:
        role=row['properties']['kind']
        geo=shape(row['geometry'])
        if role=='photographic_planting_pocket':
            paint(plan,geo,WOOD,.25)
        elif role=='existing_break_preserved':
            paint(plan,geo,'#ded4b8',.79)
        elif role=='young_broadleaf':
            plan.scatter([geo.x],[geo.y],marker='o',s=8.5,c=WOOD,alpha=.5)
    plan.set_xlim(465,555);plan.set_ylim(-110,-47)
    plan.set_xlabel('V01 世界 X（m）',fontproperties=F);plan.set_ylabel('Y（m）',fontproperties=F)
    plan.set_aspect('equal')
    plan.grid(lw=.5,alpha=.18)
    plan.set_title('水面、旧岸、可核树脚与补植分组',fontproperties=F,fontsize=14,loc='left')
    names=[(WATER,'保存水面'),(STONE,'旧岸实体'),('#725047','首击水面遮蔽的根脚'),
           (WOOD,'断续补植范围'),('#ded4b8','开敞视窗')]
    plan.legend(handles=[Patch(facecolor=col,alpha=.72,label=label) for col,label in names],
                prop=F,fontsize=8,loc='lower right',frameon=False)
    for axis,key in zip(ax,selected):
        section=sections[key]
        raw=np.asarray([[float('nan') if x is None else x for x in row] for row in section['samples']])
        axis.plot(raw[:,0],raw[:,3],color=GROUND,lw=2.)
        axis.plot(raw[:,0],raw[:,4],color=STONE,lw=1.8)
        axis.plot(raw[:,0],raw[:,5],color=WATER,lw=1.9)
        axis.plot(raw[:,0],raw[:,6],color='#565d63',lw=1.1,ls='--')
        axis.axvline(0.,color='#5a6063',lw=.6,ls=':')
        axis.axhline(cross['water_display_m'],color=WATER,lw=.8,alpha=.65,ls=':')
        axis.fill_between(raw[:,0],raw[:,3],cross['water_display_m'],where=raw[:,3]<cross['water_display_m'],
                          color=WATER,alpha=.10)
        axis.set_xlabel('自实际水投影边向土岸（m）',fontproperties=F)
        axis.set_ylabel('项目显示高程（m）',fontproperties=F)
        axis.grid(axis='y',alpha=.2)
        axis.spines[['top','right']].set_visible(False)
        axis.set_title(('西岸 Y=' if section['side']=='WEST' else '北岸 X=')+
                       f"{section['fixed_section_axis_m']:.0f} m",fontproperties=F,loc='left',fontsize=13)
        axis.set_ylim(14.9,17.1)
    ax[-1].legend(handles=[Patch(facecolor=GROUND,label='原公共土面'),Patch(facecolor=STONE,label='原岸沿'),
                           Patch(facecolor=WATER,label='签版水位 16.060 m')],prop=F,fontsize=8,loc='upper right',frameon=False)
    fig.savefig(HERE/'园东湖对岸实岸水高和补植剖面.png',dpi=143,facecolor=PAPER)


def photos():
    folder=HERE/'园东湖对岸同机位'
    head=ImageFont.truetype(FONT,38)
    body=ImageFont.truetype(FONT,26)
    label=ImageFont.truetype(FONT,20)
    board=Image.new('RGB',(1430,1102),PAPER)
    g=ImageDraw.Draw(board)
    g.text((39,26),'园东湖对岸 · 林缘与低层同机位',font=head,fill=INK)
    g.text((42,82),'相同保存地形、水面、原树与相机。右列显示断续林下和偏冠小乔木。',font=label,fill=INK)
    for j,(key,description) in enumerate((('E07','西岸球场前林缘'),('T01','北岸至曲廊视窗'))):
        spec=read(folder/f'{key}.json')
        y=128+j*486
        g.text((42,y),key+' '+description,font=body,fill=INK)
        for i,state in enumerate(('改前','改后')):
            f=folder/f'{key}_{state}.png'
            assert hashlib.sha256(f.read_bytes()).hexdigest()==spec['files'][f.name]
            x=41+i*694
            g.text((x,y+39),state,font=label,fill=INK)
            board.paste(Image.open(f).convert('RGB').resize((652,407),Image.Resampling.LANCZOS),(x,y+64))
    board.save(HERE/'园东湖对岸林缘同机位对照.png',optimize=True)


if __name__=='__main__':
    sections()
    if (HERE/'园东湖对岸同机位/T01.json').is_file():
        photos()
