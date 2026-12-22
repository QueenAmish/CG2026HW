"""Symbolic survey reconstruction from the printed plan and the inspected south view.
The right elevation in the 2026 post is foreshortened. This plots uncertainty, not a survey.
"""
from pathlib import Path
import json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
D=Path(__file__).resolve().parent
def read(file):return json.loads((D/file).read_text('utf8'))
meta=read('R17原位设计.json');b=read('骨架.json');base=read('campus_input.json')
a=np.array(meta['basis']);c=np.array(meta['center'])
ref=np.array(base['frozen_plan']['coordinates'][0])
# Pixel locations in a 37x rendering of page 1, crop [913,859,945,882] PDF pt.
main=np.array([[226,261],[865,387],[811,670],[164,541]],dtype='d')
dim=np.linalg.norm(main-np.roll(main,1,axis=0),axis=1)*.94943666485/37
p0=[185,648];axis=np.array([247,317,390,447,490,524,563,599,630.])
alpha=(axis-p0[0])/(p0[1]-p0[0])
def stretch(q):return 16.82*alpha*q/(1-alpha+alpha*q)-8.41
actual=np.array(b['facades']['south'])
summary=dict(
  sources=['CAD','PHOTO','BASE','SITE'],page=1,scale_m_per_pdf_pt=.94943666485,scale_source='342 至 345 斜列中心配准',
  sample_window=[913,859,945,882],window_sampling_factor=37,frame_pixel_ccw=main.tolist(),
  sample_CAD_length_m=float(dim[[1,3]].mean()),sample_CAD_depth_m=float(dim[[0,2]].mean()),
  west_step_pixels=[[177,276],[154,380]],G_break_pixels=[[448,593],[458,531],[813,593]],
  south_view_member=2,width_px=690,facade_end_pixels=p0,upper_axes_px=axis.tolist(),
  projective_rule='x = L*q*t/(1-t+q*t)-L/2. t normalized left-to-right image position at the south window centreline; q right/left apparent vertical scale.',
  q=.554,estimated_axes_local_m=stretch(.554).tolist(),assigned_axes_local_m=actual.tolist(),
  uncertainty_q=[.51,.61],max_adjustment_m=float(max(abs(actual-stretch(.554)))),
  caveat='站位、窗轴及透视比仅由图估，施工图为示意。西门、小阶、南退廊和一层讲学厅有同物实证。')
(D/'340施工图与透视判读.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
fig,axes=plt.subplots(2,1,figsize=(12.42,9.163),gridspec_kw={'height_ratios':[1.45,1]})
ax=axes[0]
def perimeter(q,tag,color,lw,ls='solid'):ax.plot(*np.array(q).T,label=tag,color=color,lw=lw,ls=ls)
perimeter((ref-c)@a.T,'R001 未核轮廓','#c47d28',1.6,'--')
perimeter((np.array(meta['world_walls']['coordinates'][0])-c)@a.T,'建造墙基','#854037',2.6)
contacts=read('contacts_R172.json')
perimeter((np.array(contacts['projected_roof'])-c)@a.T,'主檐投影','#42806e',1.3,':')
for name in ['west_stair_outline','south_stair_outline']:
 ax.add_patch(Polygon((np.array(contacts[name])-c)@a.T,color='#ba8958',alpha=.7))
for pts in contacts['raised_planters']:ax.add_patch(Polygon((np.array(pts)-c)@a.T,color='#68895b',alpha=.88))
ax.add_patch(Rectangle((-1.119,-3.71),9.529,1.838,fc='#9fa8be',alpha=.4))
for k in b['gallery']['arcades']:
 ax.add_patch(Rectangle((k-.204,-3.79),.408,.424,fc='#7e3f34'))
for k in ['threshold','west_entry']:
 t=contacts['threshold'] if k=='threshold' else contacts['west_entry']['threshold']
 ax.scatter(*((np.array(t[:2])-c)@a.T),s=59,c='#743723',zorder=9)
ax.annotate('南面讲学入口',xy=(3.559,-1.872),xytext=(1.12,-.76),arrowprops=dict(arrowstyle='->',color='#743723'))
ax.annotate('西北铁艺门',xy=(-8.41,2.283),xytext=(-6.612,2.248),arrowprops=dict(arrowstyle='->',color='#743723'))
ax.text(.17,-3.312,'G 段     ·     三个实际开敞券跨')
ax.text(-5.03,.054,'校图主框与冻结中心同位，保留轴向',ha='left')
ax.set(xlabel='沿楼长轴向东 / m',ylabel='向楼后 / m',xlim=(-10.65,10.65),ylim=(-5.72,5.67))
ax.set_aspect('equal');ax.grid(alpha=.13);ax.legend(ncols=3,loc='upper center',fontsize=9)
ax=axes[1]
for j,q in enumerate((.51,.554,.61)):
 ax.plot(stretch(q),np.full(9,3-j),marker='o',lw=.86,color=['#84a19a','#305f58','#84a19a'][j])
for i,v in enumerate(actual):
 ax.plot([stretch(.51)[i],stretch(.554)[i],stretch(.61)[i],v],[3,2,1,0],color='#a3a1a0',lw=.81)
 ax.scatter(v,0,color='#8b4034',s=42,zorder=5)
 ax.text(v,-.398,f'{v:.2f}',ha='center',fontsize=8.5)
ax.set_yticks([3,2,1,0],['透视比 0.510','照片估计 0.554','透视比 0.610','实做窗轴'])
ax.set(xlim=(-9,9),ylim=(-.674,3.491),xlabel='南立面二层九道窗轴 / m')
ax.grid(alpha=.16)
fig.suptitle('340 栋    同位轮廓与南窗列    ·    照片 2 的相对透视约束，非现场测量',fontsize=16)
fig.tight_layout();fig.savefig(D/'南廊与九窗判读.png',dpi=108)
print(summary['sample_CAD_length_m'],summary['sample_CAD_depth_m'],summary['max_adjustment_m'])
