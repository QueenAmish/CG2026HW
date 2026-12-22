"""Draw the world-coordinate boundary comparison from independent saved mesh projections."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Patch
from shapely.geometry import shape


root=Path(__file__).resolve().parent
font=Path('C:/Windows/Fonts/msyh.ttc')
if font.exists():
    font_manager.fontManager.addfont(str(font))
    matplotlib.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
a=json.loads((root/'353与359保存网格及357接点.json').read_text(encoding='utf8'))
m=json.loads((root/'model.json').read_text(encoding='utf8'))
fig,ax=plt.subplots(figsize=(12.9,9.1));fig.patch.set_facecolor('#f7f9fa');fig.subplots_adjust(left=.08,right=.86,bottom=.15,top=.84)
fig.text(.069,.933,'春晖园 353 栋 · 相邻体量与步行接口',fontsize=23,weight='bold',color='#233449')
fig.text(.072,.888,'EPSG:32649  V01 平移坐标，米制。353、359 来自保存网格的平面投影。',fontsize=11,color='#53697b')
for key,legend,face,edge,linestyle in [('353_saved','353 保存网格','#d7e8e8','#2c676d','-'),('359_saved','359 保存网格','#e4eaf0','#456578','-'),('357_context','357 围蔽图位置','#f3edf1','#8e6380','--')]:
    geom=shape(a['projected_sets'][key]);parts=list(geom.geoms) if hasattr(geom,'geoms') else [geom]
    for i,k in enumerate(parts):
        if k.geom_type!='Polygon':continue
        ax.add_patch(Patch(list(k.exterior.coords),facecolor=face,edgecolor=edge,lw=1.8,linestyle=linestyle,label=legend if i==0 else None,zorder=7))
        for hole in k.interiors:
            ax.add_patch(Patch(list(hole.coords),facecolor='white',edgecolor=edge,lw=1.0,zorder=8))
for name,style,color in [('campus_south_approach','-','#277f71'),('east_357_interface','--','#ad6c30')]:
    record=next(x for x in m['paths'] if x['id']==name); pts=record['points']; ax.plot([p[0] for p in pts],[p[1] for p in pts],linestyle=style,color=color,lw=2.5,zorder=13)
    for ix in (0,len(pts)//2,len(pts)-1):
        p=pts[ix];ax.scatter(p[0],p[1],s=20,color=color,zorder=14)
for name,lab,delta in [('353_crossing','松园路接点',(7,-19)),('context_357_end','357 实验接点',(9,15))]:
    data=a['surface_levels'][name];xy=data['xy'];z=data['353_saved_surface_z'];name2=f'{lab}  Z {z:.2f} m'
    ax.annotate(name2,xy=xy,xytext=delta,textcoords='offset points',fontsize=10,color='#233449',
                bbox={'fc':'white','ec':'none','alpha':.90},arrowprops={'arrowstyle':'-','color':'#486173'},zorder=30)
ax.annotate('', xy=a['closest_353_359_shell_points'][0],xytext=a['closest_353_359_shell_points'][1],arrowprops={'arrowstyle':'<->','lw':1.25,'color':'#566776'},zorder=11)
ax.text(432,303,f"{a['closest_353_359_xy_m']:.2f} m",ha='right',va='center',fontsize=9,color='#53697b')
ax.text(451,281,'353',fontsize=16,weight='bold',color='#2c676d')
ax.text(424,325,'359 松涛园',fontsize=12,weight='bold',color='#456578',ha='center')
ax.text(498,323,'357 园中园／东厅运营范围',fontsize=10,color='#8e6380',ha='center')
ax.set_xlim(405,522);ax.set_ylim(249,350);ax.set_aspect('equal');ax.grid(alpha=.32,zorder=0)
ax.set_xlabel('X 东（m）',color='#53697b');ax.set_ylabel('Y 北（m）',color='#53697b');ax.tick_params(labelsize=9,colors='#526474')
ax.legend(loc='upper left',bbox_to_anchor=(.99,.99),frameon=False,labelcolor='#233449')
fig.text(.08,.048,'357 按场地接口查验。两栋白模追加和控制点另由共享检查器验证。',fontsize=10,color='#53697b')
fig.savefig(root/'353与359保存网格及357接点.png',dpi=157,bbox_inches='tight',pad_inches=.24)
