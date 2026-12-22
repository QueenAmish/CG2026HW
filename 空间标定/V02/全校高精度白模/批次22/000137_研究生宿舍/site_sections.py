"""Draw where the frozen terrain and the generated threshold meet in world coordinates."""
import gzip
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR']=str(ROOT/'evidence_local'/'matplotlib_cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.tri as tri
import numpy as np

with gzip.open(ROOT/'terrain_input.json.gz','rt',encoding='utf-8') as f:
    frozen=json.load(f)
layout=json.loads((ROOT/'layout.json').read_text(encoding='utf-8'))
model=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
vertices=np.array(frozen['vertices'])
source=tri.LinearTriInterpolator(tri.Triangulation(vertices[:,0],vertices[:,1],frozen['faces']),vertices[:,2])
plan=np.array(layout['terrain']['verts'])
display=tri.LinearTriInterpolator(tri.Triangulation(plan[:,0],plan[:,1],layout['terrain']['faces']),plan[:,2])
world=np.array(layout['origin']); east=np.array(layout['east']); north=np.array(layout['north'])


def get_section(u,v0,v1):
    v=np.linspace(v0,v1,200)
    p=world+u*east+v[:,None]*north
    z=source(p[:,0],p[:,1]); d=display(np.full_like(v,u),v)
    return v,z,d,p


def main():
    font='C:/Windows/Fonts/msyh.ttc'; fm.fontManager.addfont(font)
    plt.rcParams['font.family']=fm.FontProperties(fname=font).get_name()
    plt.rcParams['axes.unicode_minus']=False
    fig,axes=plt.subplots(2,1,figsize=(10.6,6.6),layout='constrained')
    fig.patch.set_facecolor('#fcfcfa'); fig.suptitle('488 栋  南入口及西侧墙脚的显示接地',fontsize=18,fontweight='bold',color='#263d54')
    report=layout['site_metrics']; report['sections']=[]; Z0=layout['first_floor_z']
    for ax,current in zip(axes,[(layout['entry_u'],-9.,8.,'南侧主进路剖切'),(1.32,-8,20,'西部墙脚与北西低附楼剖切')]):
        u,v0,v1,label=current; v,z,d,p=get_section(u,v0,v1)
        ax.grid(color='#e9ecef',zorder=0); ax.plot(v,z,ls='--',color='#305b81',lw=1.55,label='冻结地形'); ax.plot(v,d,color='#547b64',lw=1.55,label='显示接地斜坡')
        if u>20:
            tread_x=[-4.2,-2.02,-1.99,-1.65,-1.31,-.97,-.63,-.36,6.0]
            tread_z=[Z0-.587,Z0-.587,Z0-.45,Z0-.30,Z0-.15,Z0,Z0,Z0,Z0]
            ax.step(tread_x,tread_z,where='post',color='#a65435',lw=2.,label='铺地、台阶和完成面')
        else:
            ax.plot([0,0,15.23,15.23],[Z0-.60,Z0,Z0,Z0-.60],color='#a65435',lw=1.9,label='首层显示完成面参考线')
        ax.set(xlim=(v0,v1),ylim=(13.75,16.25),xlabel='建筑横轴 V / m',ylabel='V01 显示 Z / m'); ax.set_title(label,loc='left',fontsize=13,color='#263d54')
        ax.legend(loc='lower right',frameon=False,fontsize=8,ncol=3)
        report['sections'].append({'name':label,'local_u_m':u,'rows':[{'local_v_m':float(i),'world_xy_m':w.tolist(),'frozen_z_m':float(k),'display_z_m':float(l)} for i,w,k,l in zip(v,p,z,d)]})
    report['ground_contacts_in_saved_model']=model['site_contacts']
    (ROOT/'场地挖填与剖面.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    fig.savefig(ROOT/'场地挖填与入口剖面.png',dpi=160,facecolor='#fcfcfa')

if __name__=='__main__':
    main()
