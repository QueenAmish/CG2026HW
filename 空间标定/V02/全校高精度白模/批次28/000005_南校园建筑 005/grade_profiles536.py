"""Section the signed original triangles in two directions and plot the actual stored step data."""
from align536 import *
import gzip,os
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[name]='1'
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MultipleLocator

def plot():
    layer=load('R17场地基准.json')
    assert sha(HERE/'R17实地截片.npz')==layer['snapshot']
    with np.load(HERE/'R17实地截片.npz')as data:points=np.vstack([data['public'],data['original_under']])
    world=points.copy()
    points[:,:,:2]=(points[:,:,:2]-np.array([OX,OY]))@np.array(control['axes']).T
    with gzip.open(HERE/'贴脚与阶底.json.gz','rt',encoding='utf8')as f:stairs=json.load(f)['steps']
    def plane(axis):
        x=1-axis;segs=[]
        for tri in points[(points[:,:,x].min(1)<=0)&(points[:,:,x].max(1)>=0)]:
            val=[]
            for p,q in zip(tri,np.roll(tri,-1,axis=0)):
                if p[x]<0<=q[x] or q[x]<0<=p[x]:
                    point=p-p[x]*(q-p)/(q[x]-p[x])
                    val.append([point[axis],point[2]])
            if len(val)==2:segs.append(val)
        return np.array(segs)
    east=plane(0);north=plane(1)
    ink='#244648';gold='#99501d';ground='#25776b';back='#faf8f2';grey='#485e6d'
    plt.rcParams.update({'font.family':'Microsoft YaHei','text.color':ink,'font.size':10,'axes.unicode_minus':False})
    fig=plt.figure(figsize=(14.,8.3),dpi=145,facecolor=back)
    fig.text(.063,.91,'536   /   半地下室与三处门阶',fontsize=21,weight='bold')
    fig.text(.063,.867,'沿主楼东西轴和北门中心剖切原公共三角网。竖向放大，轴距和高程均以米为单位。',fontsize=11,color=grey)
    def setup(ax):
        ax.set_axisbelow(True);ax.grid(True,color='#e2e2da',lw=.7)
        for s in ax.spines.values():s.set_color('#dbdcd2')
        ax.set_ylabel('Z  /  m')
    def field(ax,data):
        segments=np.array(data)
        ax.plot(segments[:,:,0].T,segments[:,:,1].T,c=ground,lw=2,solid_capstyle='round')
    ax=fig.add_axes((.062,.555,.875,.246));setup(ax)
    ax.set(xlim=(-40.5,36.),ylim=(14.75,19.77))
    ax.axvspan(-X+T*.5,X-T*.5,color='#eee3d2',alpha=.75)
    field(ax,east)
    ax.plot([-X,X],[B1,B1],lw=2.53,color=grey)
    ax.plot([-X,X],[FLOOR,FLOOR],lw=2.7,color=ink)
    for x in [-X,X]:
        ax.plot([x,x],[B1,FLOOR],color=grey,lw=4)
    ax.text(-25.5,B1+.287,'半地下完成面   15.465',color=grey)
    ax.text(-25.5,FLOOR+.211,'首层完成面   18.935',color=ink)
    ax.text(-14.,17.715,'绿色为原地表，浅色区为墙芯内裁地',color=ground)
    ax.text(14.,15.907,'裁口 836.46 m²',color=ink,ha='center')
    ax.text(-38.,19.22,'西',color=gold);ax.text(34.,19.22,'东',color=gold)
    for j,(label,key)in enumerate([('西侧支路','west'),('北庭正门','north'),('东侧逸仙路','east')]):
        a=fig.add_axes((.063+j*.308,.17,.258,.255));setup(a)
        steps=stairs[key];inside=ENTRIES[key]['wall'];end=ENTRIES[key]['road'][0];stations=[]
        for row in steps:
            pos=np.array(row['bottom'])
            idx=1 if key=='north'else 0
            lo,hi=sorted([abs(t)for t in [pos[0,0,idx],pos[-1,-1,idx]]])
            stations.extend([(lo,row['top']),(hi,row['top'])])
        u,q=stations[-1];stations.append((u,float(np.array(steps[-1]['bottom'])[len(steps[-1]['bottom'])//2,-1,2])+.01))
        if key!='north':
            xp,zp=np.asarray(stations).T;ax.plot(xp*(-1 if key=='west'else 1),zp,color=gold,lw=2.7)
        f=north if key=='north'else east.copy()
        if key=='west':f[:,:,0]*=-1.
        field(a,f);a.plot(*np.asarray(stations).T,color=gold,lw=2.485)
        a.set_xlim(inside-.266,end+.29)
        z0=ENTRIES[key]['z'];a.set_ylim(stations[-1][1]-.139,z0+.381)
        a.set_title(label+'   /   '+str(ENTRIES[key]['n'])+' 级',size=11,loc='left',color=ink)
        a.text(inside,z0+(z0-stations[-1][1])*.049,'门槛 '+str(z0),color=gold)
        a.set_xlabel('距中心的轴向距离')
    fig.text(.063,.052,'单栋模型不含第二张地坪。三个门阶的底板按各自宽度逐点贴地，门阶外缘首级的中央高度分别约为 0.169、0.141 和 0.162 m。',fontsize=10,color=grey)
    fig.savefig(HERE/'地表与门阶剖面.png')
if __name__=='__main__':plot()
