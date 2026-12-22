"""Read the source triangles and record the early documented arrangement before meshing."""
from ground324 import G,reference,np,mat
from position import *
import gzip,shapely as sh
def land(x,y):
    z,t=G.sample([xy(x,y)])
    return round(float(z[0]-FLOOR),6)
def snapshot():
    assert reference.probe.INDEXED['parent']==SURFACE
    poly=sh.Polygon([xy(x,y)for x,y in [(-31,-23),(25,-23),(25,23),(-31,23)]])
    ids=G.space.query(poly,predicate='intersects')
    values=[mat(i)for i in ids];mats=sorted(set(values))
    paths=[];heights=[]
    for p,q in zip(MAIN,MAIN[1:]+MAIN[:1]):
        phase=[]
        vec=np.subtract(q,p);normal=np.array([vec[1],-vec[0]])/np.linalg.norm(vec)
        for a in np.linspace(p,q,1+math.ceil(math.dist(p,q)/.125)):
            x,y=a;t,u=a+.076*normal
            phase.append([x,y,land(x,y),t,u,land(t,u)])
            heights.append(land(x,y)+FLOOR)
        paths.append(phase)
    steps={}
    for name,rect in [('south.flight',DECK[0]),('north.flight',DECK[1])]:
        x,u,y,v=rect
        mid=-5.253 if name=='south.flight'else 5.247
        grid=[]
        for i,(a,b)in enumerate([(y,mid),(mid,v)]):
            m=np.linspace(x,u,1+math.ceil((u-x)/.09));n=np.linspace(a,b,1+math.ceil((b-a)/.09))
            grid.append([[[j,k,land(j,k)-.009]for k in n]for j in m])
        steps[name]=grid
    packet=dict(ground_tri=G.xyz[ids].tolist(),materials=mats,materials_idx=[mats.index(k)for k in values],rim=paths,step_grids=steps)
    f=HERE/'R171.window.json.gz'
    with gzip.GzipFile(filename=str(f),mode='wb',mtime=0)as stream:stream.write(json.dumps(packet,separators=(',',':')).encode('utf8'))
    write('R17原位测录.json',dict(surface_sha256=SURFACE,window_sha256=sha(f),window_file=f.name,triangles=len(ids),samples=len(heights),base_z_range_m=[min(heights),max(heights)],cut=0.,fill=0.))
    print('window',len(ids),min(heights),max(heights))
def layout():
    import matplotlib as mpl;mpl.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.patches import Rectangle,Polygon
    fg='#253f39';ink='#874730';green='#3d725e'
    plt.rcParams['font.family']='Microsoft YaHei'
    fig=plt.figure(figsize=(12.62,8.89),dpi=129,facecolor='#faf7ef')
    fig.text(.05,.915,'白德理屋   /   旧 53 号教师住宅',size=20,color=fg,weight='bold')
    fig.text(.05,.868,'西端低翼随坡，硬山主屋向南开廊    ·    依据校史第 20 张照片与 2021 施工底图残线    ·    室内用途分配为推定',size=10,color=fg)
    for layer,box in enumerate([(.042,.434,.596,.401),(.049,.061,.579,.331)]):
        a=fig.add_axes(box);a.axis('off');a.set_aspect('equal')
        a.set_xlim(-14,8);a.set_ylim(-6.13,5.05)
        def rec(x,y,u,v,text,color='#d6e4d9',font=9):
            a.add_patch(Rectangle((x,y),u-x,v-y,facecolor=color,edgecolor=fg,lw=.85))
            if text:a.text((x+u)/2,(y+v)/2,text,ha='center',va='center',size=font,color=fg)
        rec(-X,-Y,X,Y,'','#eee8dc')
        rec(-X,V,-1.80,.425,'教师备课室'if layer else'公共客堂')
        rec(1.80,V,X,.425,'东卧室' if layer else'备课室')
        if layer:rec(-X,V,-1.8,.425,'西卧室')
        rec(-X,1.86,-1.83,Y,'北卧室'if layer else'用膳')
        rec(-1.83,1.86,.618,Y,'梳洗',font=8)
        rec(2.75,1.645,X,Y,'双跑楼梯','#dfc3a3')
        rec(-X,-Y,X,V,'二层前廊' if layer else'深檐前廊','#efe0c2')
        if not layer:
            rec(WL,-WA,-X,WA,'厨房   /   四小级')
            rec(WL,WA,WE,WB,'洗衣和储物',font=8)
            rec(-1.51,-5.635,1.51,-Y,'南庭短阶','#ddb688',8)
            rec(SERVICE-.793,WB,SERVICE+.793,5.03,'北门','#ddb688',7)
        a.text(-12.94 if layer else .0,-1.009,'二层 +3.360' if layer else'门厅',ha='left'if layer else 'center',color=ink,size=10)
        a.plot([-6.36,2.38,2.38,5.66],[1.153,1.153,2.23,2.23],ls='--',lw=1.33,c=green)
    fig.text(.665,.782,'原照中可以比对',color=fg,size=13,weight='bold')
    fig.text(.665,.625,'西面高山墙、上下窄窗、两端烟囱和瓦帽。\n暗色前廊以两道檐口为界。西侧低屋端窗、\n长向两组开口，远处还有一小段低瓦屋。',color=fg,size=9.5,linespacing=1.95)
    fig.text(.665,.52,'坡地处理',color=fg,size=13,weight='bold')
    fig.text(.665,.33,'主屋首层 Z 16.630 m。\n西翼厨房 Z 17.261 m。\n向北的后门直接接近坡上小路，南侧主门\n由园路折行到达。地形与邻楼均沿用原位。',color=fg,size=9.5,linespacing=1.95)
    fig.text(.665,.229,'不能从照片确认的部分',color=fg,size=13,weight='bold')
    fig.text(.665,.098,'方位取向与前场深度均为推定。日后用途、\n低翼留存、庭园种植和各层家具均待核。',color=fg,size=9.5,linespacing=1.95)
    fig.savefig(HERE/'建造前骨架.png')
if __name__=='__main__':snapshot();layout()

