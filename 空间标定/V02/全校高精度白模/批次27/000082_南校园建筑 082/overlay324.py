"""Dimensioned V01 plan overlay and two R17.1 approach sections. No reference images."""
import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
from position import *
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator,FormatStrFormatter

def plot():
    model=load('model.json');check=load('保存版独立自检.json')
    assert check['model']['sha256']==sha(HERE/'model.blend') and check['source_key_files']['model.json']==sha(HERE/'model.json')
    plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':10,'text.color':'#233d40'})
    fig=plt.figure(figsize=(14.8,9.1),dpi=146,facecolor='#f7f6f1')
    dark='#264648';low='#756b5d';gold='#a35628';blue='#4a75a1';teal='#287a6e'
    fig.text(.061,.922,'白德理屋   /   324',size=23,weight='bold')
    fig.text(.061,.88,'历史展示方案 R2.1    ·    校园 V01 平移米制坐标    ·    EGM2008 项目显示标高',size=11)
    ax=fig.add_axes([.053,.178,.57,.64])
    ax.set_aspect('equal');ax.set_axisbelow(True);ax.grid(True,color='#dadbd3',lw=.6)
    ax.set(xlim=(374,405),ylim=(195,215),xlabel='东 X   /   m',ylabel='北 Y   /   m')
    for axis in [ax.xaxis,ax.yaxis]:axis.set_major_locator(MultipleLocator(5.0))
    for sp in ax.spines.values():sp.set_color('#dadbd3')
    def poly(v,fill,stroke,lw=1.5,ls='-',layer=3):
        ax.add_patch(Polygon(np.asarray(v)[:,:2],closed=True,facecolor=fill,edgecolor=stroke,lw=lw,ls=ls,zorder=layer))
    pts={q['component_id']:{}for q in model['control_points']}
    for q in model['control_points']:pts[q['component_id']][q['vertex_index']]=q['expected_xyz']
    features=load('建筑台阶与檐线.geojson')['features']
    roofs=[]
    for f in features:
        k=f['properties']['kind'];tag=f['properties']['source_component'];outline=f['geometry']['coordinates'][0]
        if k=='eaves':continue
        col=dark if k=='main'else gold
        if tag not in ('north.flight','south.flight'):
            assert math.dist(pts[tag][0][:2],outline[0])<.001
        poly(outline,'#e4ebe5'if k=='main'else '#f4d7bf',col)
    for key,p in pts.items():
        if not key.startswith('roof.'):continue
        a,c,_=inv(*p[0]);b,d,_=inv(*p[2])
        roofs.append((a,b,c,d))
    for a,b,c,d in roofs:
        poly([xy(i,j)for i,j in ((a,c),(a,d),(b,d),(b,c))],'none',teal,1.1,'--',4)
    poly(model['frozen_plan']['coordinates'][0],'none',blue,1.9,(0,(5,2)),6)
    for x,y,label in [(0,1.93,'两层主屋'),(-10.77,-1.13,'厨房'),(-11.656,3.14,'回翼'),(-3.04,-3.82,'南廊')]:
        ax.text(*xy(x,y),label,ha='center',va='center',rotation=math.degrees(ALPHA),weight='bold',fontsize=10,zorder=9)
    for p in load('contacts_R172.json')['paths']:
        line=np.array(p['polyline_xyz']+[p['threshold_xyz']])
        ax.plot(*line[:,:2].T,color=gold,lw=2.3,zorder=8)
        ax.plot(*line[0,:2],'o',mfc='#fff',mec=gold,mew=1.6,ms=7,zorder=8)
        ax.plot(*line[-1,:2],'o',mfc=gold,mec='#fff',mew=1.1,ms=7,zorder=8)
    ax.text(380.4,210.68,'北门来路',color=gold,fontsize=10)
    ax.text(375.28,207.06,'南庭来路',color=gold,fontsize=10)
    for z in (0,2,4):
        ax.plot([398+z,400+z],[196.26,196.26],color=dark if z!=2 else '#a4b6ae',lw=3)
    ax.text(398,196.68,'0');ax.text(404,196.68,'6 m',ha='right')
    ax.annotate('北',(403.3,212),(403.3,213.62),ha='center',arrowprops=dict(arrowstyle='<|-',color=dark,lw=1.7))
    ax.legend([Line2D([0],[0],lw=2,color=c,ls=ls)for c,ls in [(blue,'--'),(dark,'-'),(teal,'--'),(gold,'-')]],
        ['冻结主体轮廓','基座边线','保存版坡屋面基层','入口与接路'],loc='upper left',ncol=2,frameon=False,fontsize=10)
    fig.text(.061,.119,'蓝色虚线沿用冻结参考。西侧单层翼与后部转折依据校史照片和施工附图残线推定。',fontsize=10,color=low)
    fig.text(.061,.085,'瓦面投影取保存版各坡两端控制点。外挑烟帽、线脚和滴水不并入基座面积。',fontsize=10,color=low)
    fig.text(.672,.882,'两处入口的接地剖面',fontsize=16,weight='bold')
    for i,p in enumerate(load('contacts_R172.json')['paths']):
        a=fig.add_axes([.683,.581-i*.335,.269,.19])
        flight=p['source_component'];lines=np.array(p['centreline_ground_xyz']);L=np.linalg.norm(np.diff(lines[:,:2],axis=0),axis=1)
        chain=np.r_[0.,L.cumsum()];chain-=chain[-1]
        first=p['outer_top_xyz'][2];top=p['threshold_xyz'][2]
        foot=lines[-1][2];step=abs(inv(*pts[flight][next(v for v in pts[flight] if v)])[1]-inv(*p['end_xyz'])[1])
        depth=math.dist(p['threshold_xyz'][:2],p['end_xyz'][:2])
        a.plot(chain,lines[:,2],color=teal,lw=2)
        a.plot([0.,0.,step,step,depth],[foot,first,first,top,top],color=gold,lw=2.25)
        a.text(depth,top+.061,f'门槛  {top:.3f}',color=gold,ha='right',fontsize=9)
        a.text(.0,foot-.074,f'坡脚  {foot:.3f}',color=teal,ha='center',fontsize=9,va='top')
        a.set_ylim(foot-.218,top+.239);a.set_xlim(-1.92,depth+.28)
        a.set_xlabel('距首级外缘的水平距离   /   m',fontsize=9);a.grid(True,color='#dedfd7',lw=.6)
        a.set_ylabel('Z   /   m',fontsize=9);a.set_axisbelow(True)
        a.yaxis.set_major_locator(MultipleLocator(.2));a.yaxis.set_major_formatter(FormatStrFormatter('%.1f'))
        a.set_title(('南庭主入口'if i==0 else'北侧洗衣间')+f'     首级中心高 {first-foot:.3f} m',loc='left',fontsize=11,color=dark,pad=9)
        for sp in a.spines.values():sp.set_visible(False)
    fig.text(.665,.116,'绿色为原公共面，赭色为门阶及门槛。图示纵向放大。',fontsize=9,color=low)
    fig.text(.665,.083,'公共面沿用 R17.1 实际三角网，单栋不另造地坪。',fontsize=9,color=low)
    fig.savefig(HERE/'同坐标叠图与入口剖面.png')

if __name__=='__main__':plot()
