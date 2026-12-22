"""Produce the full L1 balcony map and corresponding signed cross-sections."""

from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import shapely as sh
from shapely.geometry import shape

from plan_168_balcony171 import HERE, MAP, PATCH, SOURCE, Surface, clips, extract, site, within


FONT='C:/Windows/Fonts/msyh.ttc'
F=FontProperties(fname=FONT)
PAPER='#f7f4eb'
INK='#243a3c'
MOSS='#517969'
RAW='#aa624b'
BEAM='#7f8d93'


def read(f):
    return json.loads(Path(f).read_text(encoding='utf-8'))


def patch_shape(axis,geom,ink,opacity):
    for area in ([geom] if geom.geom_type=='Polygon' else geom.geoms):
        if area.geom_type!='Polygon':
            continue
        q=np.asarray(area.exterior.coords)
        axis.fill(q[:,0],q[:,1],color=ink,alpha=opacity)
        for hole in area.interiors:
            q=np.asarray(hole.coords)
            axis.fill(q[:,0],q[:,1],color=PAPER)


def sections():
    paths={r['id']:r['points'] for r in read(SOURCE/'model.json')['paths']
           if r['id'] in ('L1_EN2_physical_balcony_threshold','L1_ESH4_physical_balcony_threshold')}
    (host,src),hard,else_native,roads=site()
    signed=np.load(PATCH)
    old_tile=src['tri'][clips(src['tri'])]
    keep=~np.isin(src['face'],signed['ids']) & clips(src['tri'])
    before=Surface(np.r_[old_tile,else_native])
    after=Surface(np.r_[src['tri'][keep],signed['new'],else_native])
    meta, decks, archive=extract()
    body=shape(read(SOURCE/'campus_input.json')['frozen_plan'])
    fig=plt.figure(figsize=(12.8,8.1),layout='constrained',facecolor=PAPER)
    grid=fig.add_gridspec(3,2,height_ratios=[1.19,1.,1.])
    top=fig.add_subplot(grid[0,:])
    fig.suptitle('东区 168 首层阳台与公共地面核对',fontproperties=F,fontsize=23,color=INK)
    patch_shape(top,body,BEAM,.35)
    outline=read(MAP)['features']
    true_spot=[x for x in outline if x['properties']['kind']=='allowed_grade_limit']
    for layer in true_spot:
        patch_shape(top,shape(layer['geometry']),MOSS,.23)
    for name,(deck,row) in decks.items():
        changed=name in ('EN2','ESH4')
        patch_shape(top,deck,MOSS if changed else BEAM,.92)
        p=deck.centroid
        top.text(p.x,p.y+.27,name,fontsize=8,ha='center',va='bottom',fontweight='bold',color=INK)
    top.set_title('首层十处保存原板，绿色为两处局部修订',fontproperties=F,fontsize=13,loc='left')
    top.set_xlabel('V01 世界 X（m）',fontproperties=F)
    top.set_ylabel('Y（m）',fontproperties=F)
    top.set_xlim(760,830);top.set_ylim(339,376)
    top.grid(alpha=.18)
    top.set_facecolor(PAPER)
    for j,(name,route) in enumerate(paths.items()):
        code=name.split('_')[1]
        upper=fig.add_subplot(grid[1,j])
        lower=fig.add_subplot(grid[2,j])
        origin=np.asarray(route[1][:2])
        toward=np.asarray(route[-1][:2])-origin
        toward/=np.linalg.norm(toward)
        s=np.linspace(-.35,4.1,1200)
        xy=origin+s[:,None]*toward
        z0,_=before.take(xy);z1,_=after.take(xy)
        plate=within(decks[code][0],xy)
        zero=np.isfinite(z0)&np.isfinite(z1)
        z0[~zero]=np.nan;z1[~zero]=np.nan
        for axis,ymode,caption in [(upper,z0,'修订前'),(lower,z1,'修订后')]:
            axis.plot(s,z0,color=RAW,lw=.75,alpha=.45,ls='--')
            axis.plot(s,ymode,color=RAW if caption=='修订前' else MOSS,lw=1.85)
            axis.fill_between(s,8.004,8.196,where=plate,color=BEAM,alpha=.56)
            if caption=='修订前':
                axis.fill_between(s,8.196,ymode,where=plate&(ymode>8.196),color=RAW,alpha=.28)
            axis.set_ylabel('显示高程（m）',fontproperties=F)
            axis.set_ylim(7.94,8.55);axis.set_xlim(-.35,4.1)
            axis.grid(axis='y',alpha=.22)
            axis.spines[['top','right']].set_visible(False)
            axis.set_title(f'{code} 门槛法向 · {caption}',fontproperties=F,loc='left',fontsize=12)
        lower.set_xlabel('从原门侧向外（m）',fontproperties=F)
    fig.savefig(HERE/'168首层阳台完整复核图.png',dpi=153,facecolor=PAPER)


def shots():
    record=read(HERE/'168同机位留档.json')
    client=Image.new('RGB',(1260,1002),PAPER)
    draw=ImageDraw.Draw(client)
    title=ImageFont.truetype(FONT,38)
    caption=ImageFont.truetype(FONT,26)
    details=ImageFont.truetype(FONT,18)
    draw.text((37,30),'168 首层阳台 · 同机位局部白模',font=title,fill=INK)
    draw.text((39,84),'落地修订仅作用于土面。阳台板、立柱及护栏保留原实网格。',font=details,fill=INK)
    for j,key in enumerate(('EN2','ESH4')):
        y=128+j*428
        draw.text((39,y),key,font=caption,fill=INK)
        for i,flag in enumerate(('改前','改后')):
            f=HERE/'168原位静帧'/f'{key}_{flag}.png'
            assert hashlib.sha256(f.read_bytes()).hexdigest()==record['files'][f.name]
            x=39+i*608
            draw.text((x,y+36),flag,font=details,fill=INK)
            client.paste(Image.open(f).convert('RGB').resize((554,358),Image.Resampling.LANCZOS),(x,y+61))
    client.save(HERE/'168首层阳台同机位对照.png',optimize=True)


if __name__=='__main__':
    sections()
    if (HERE/'168同机位留档.json').exists():
        shots()
