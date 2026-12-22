"""Contact sheets for the saved render pairs and individual basin checks."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager


HERE = Path(__file__).resolve().parent
FRAMES = HERE / '同机位与逐池检查'
INK, FADE, PAPER = '#183335', '#526966', '#f7f7ef'
NAMES = {'000289':'二教西入口','000051':'荣光堂砖槽','000287':'善思堂庭院','000292':'三教北入口'}
PAIR = {'000289':'入口浅槽近景', '000051':'拱窗下砖槽', '000287':'回廊内侧种植岛', '000292':'第三教学楼北侧花池'}


def configure():
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=str(font)).get_name()


def title(fig, head, detail):
    fig.text(.06,.957,head,fontsize=26,weight='bold',color=INK)
    fig.text(.061,.925,detail,fontsize=10.5,color=FADE)


def pair():
    fig,axes=plt.subplots(4,2,figsize=(13.15,17.75),facecolor=PAPER)
    fig.subplots_adjust(left=.061,right=.939,top=.867,bottom=.052,hspace=.29,wspace=.045)
    title(fig,'实体花池同机位对照','相同原件、焦距和日光 · 新增种植土层、植株及根际碎叶')
    fig.text(.061,.899,'原有花池',color=INK,fontsize=12,weight='bold')
    fig.text(.505,.899,'种植后',color=INK,fontsize=12,weight='bold')
    for i,(code,label) in enumerate(PAIR.items()):
        for j,state in enumerate(('改前','改后')):
            ax=axes[i,j]
            ax.imshow(plt.imread(FRAMES/code/f'{label}_{state}.png'))
            ax.axis('off')
            if j==0:
                ax.set_title(NAMES[code],loc='left',fontsize=11,color=INK,pad=7)
    fig.savefig(HERE/'花池同机位改前后.png',dpi=118,facecolor=PAPER)
    plt.close(fig)


def inspection():
    manifest=json.loads((HERE/'实体花池种植定位.json').read_text(encoding='utf-8'))
    beds=sorted(manifest['beds'],key=lambda r:(list(PAIR).index(r['part']), r['id']))
    fig, axes=plt.subplots(4,4,figsize=(14.4,12.6),facecolor=PAPER)
    fig.subplots_adjust(left=.061,right=.94,top=.877,bottom=.053,hspace=.30,wspace=.075)
    title(fig,'16 处实体花池的逐池材质回读','近距检查土面、内缘、幼叶与枯尖 · 场地照明随局部取景保持一致')
    for ax,bed in zip(axes.flat,beds):
        code, idx=bed['part'],bed['id'].rsplit('/',1)[1]
        ax.imshow(plt.imread(FRAMES/code/f'逐池_{idx}_材质.png'))
        ax.axis('off')
        ax.set_title(NAMES[code]+' '+idx,fontsize=9.6,color=INK,pad=4,loc='left')
    fig.savefig(HERE/'16池逐池材质检查.png',dpi=118,facecolor=PAPER)
    plt.close(fig)


def neutrals():
    fig,axes=plt.subplots(2,2,figsize=(12.8,9.47),facecolor=PAPER)
    fig.subplots_adjust(left=.061,right=.94,top=.84,bottom=.061,hspace=.35,wspace=.043)
    title(fig,'实体花池白模边界复核','保持压顶、窗口与通行轮廓 · 中性表面便于核对结构')
    for ax,(code,label) in zip(axes.flat,PAIR.items()):
        ax.imshow(plt.imread(FRAMES/code/f'{label}_白模.png'))
        ax.axis('off')
        ax.set_title(NAMES[code],fontsize=10.9,color=INK,pad=6,loc='left')
    fig.savefig(HERE/'花池白模边界检查.png',dpi=115,facecolor=PAPER)
    plt.close(fig)


if __name__=='__main__':
    configure()
    pair()
    inspection()
    neutrals()
