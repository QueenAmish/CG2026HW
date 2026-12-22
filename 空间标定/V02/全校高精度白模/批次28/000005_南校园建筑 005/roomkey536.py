"""Engineering key drawn directly from the room bounds and saved route register."""
import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from align536 import *
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
def diagram():
    doc=load('model.json');audit=load('保存版独立自检.json')
    assert audit['white']['sha256']==sha(HERE/'model.blend')
    fg='#23484a';act='#a5522c';cream='#f7f6ee'
    plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9,'text.color':fg})
    fig=plt.figure(figsize=(15.7,21.05),dpi=112,facecolor=cream)
    fig.text(.043,.958,'536   /   从北庭到阁楼',fontsize=23,weight='bold')
    fig.text(.043,.934,'房间边界与登记路线    ·    会议室 208、312 的房号及用途有校方资料，其余门号和分室为展示推定。',size=11)
    labels={'B1':'半地下室','L1':'教学首层','L2':'二层','L3':'三层','ATT':'南坡阁层'}
    for i,(level,z)in enumerate(LEVELS.items()):
        top=.907-i*.175
        ax=fig.add_axes((.028,top-.156,.944,.149));ax.set_xlim(-31.45,31.45);ax.set_ylim(-8.823,9.784);ax.set_aspect('equal');ax.axis('off')
        def box(a,b,c,d,fill):
            c,d=sorted((c,d))
            ax.add_patch(Rectangle((a,c),b-a,d-c,facecolor=fill,ec=fg,lw=.75))
        def text(x,y,t,size=8.5,color=fg):ax.text(x,y,t,ha='center',va='center',fontsize=size,color=color)
        box(-X,X,-Y,Y,'#fff' if level!='ATT'else'#e9e7de')
        if level=='ATT':box(-20.56,20.56,-1.573,3.412,'#fff')
        if level in ('B1','L1'):box(-3.48,3.48,1.761,7.773,'#f5d9ae');text(0,6.88,'门内平台')
        if level!='B1':box(-3.476,3.476,-7.79,-1.683,'#f5d9ae');text(0.,-7.157,'分跑平台')
        if level=='L1':
            box(-3.11,3.11,Y,9.962,'#f5d9ae')
            box(-30.201,-X,-1.123,1.123,'#f5d9ae')
            box(X,29.486,-1.2,1.2,'#f5d9ae')
            text(-28.21,0.,'西阶');text(27.945,0.,'东阶');text(0.,9.04,'北门')
        rows=[r for r in doc['rooms']if r['level']==level]
        fig.text(.055,top,f"{level}     {labels[level]}      Z {z:.3f} m",size=13,weight='bold')
        fig.text(.933,top,f"{len(rows)} 处登记空间    /    {sum(len(r['fixture_ids'])for r in rows)} 组陈设",ha='right',size=10)
        for r in rows:
            if 'clear_bounds_local_m'not in r:continue
            a,b,u,v=r['clear_bounds_local_m']
            co='#dbe9e0'if r['use']not in ('meeting','auditorium','heritage')else'#a7d5c5'
            if r['use']in ('smallstore','wash','equipment','store','archive'):co='#e4e9ee'
            box(a,b,u,v,co)
            x=(a+b)*.5;y=(u+v)*.5
            text(x,y+.528,r['id'].split('-')[1],9.2)
            tag=r['name'].replace('208 ','').replace('312 ','')
            text(x,y-.519,tag if b-a>4.22 else '储物',8.7)
        for p in doc['paths']:
            if p['level']!=level:continue
            uv0=[uv(*v)for v in p['points']]
            if p['id'].startswith('southern.window'):uv0=uv0[13:]
            if p['id']=='north.lower':uv0=uv0[1:]
            ax.plot([x for x,y,h in uv0],[y for x,y,h in uv0],color=act,lw=1.078,zorder=6)
            if p['id'].startswith('access.'):ax.scatter([uv0[-1][0]],[uv0[-1][1]],c=act,s=10,zorder=6)
        if level=='ATT':
            for s in (-1,1):text(s*13.06,5.788,'主坡下低净空区')
        if level in ('L1','L2','L3'):
            ax.annotate('',(0.,-6.315),(0.,-1.841),arrowprops=dict(arrowstyle='->',lw=1.16,color=act))
        if level=='L1':text(-2.5,-2.16,'储');text(2.5,-2.16,'储')
        ax.annotate('',(29.062,7.181),(28.614,4.947),arrowprops=dict(arrowstyle='-|>',color=fg,lw=1.4))
        text(29.198,7.948,'北',9)
    fig.text(.05,.022,'绿灰为教研房及通用设备空间，深绿标记光学教室和两间会议室。橙色路径显示代表性通行站点。门扇、转角及各梯级见保存版视图和射线记录。',size=10)
    fig.savefig(HERE/'五层导览.png')
if __name__=='__main__':diagram()
