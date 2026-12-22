"""Service-wing registration and measured section plots. Run only on the final readback."""
from position import *
import os
for v in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[v]='1'
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon
from shapely.geometry import Polygon as Shape
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.unicode_minus':False})
C0='#254439';C1='#b25d3d';C2='#367d6a';C3='#ba9953';C4='#667b77';BG='#fcfaf4'
visual=HERE/'visual';visual.mkdir(exist_ok=True)
profile=load('实楼与入口测线.json')
report=load('保存版原位专项回读.json')
assert report['white']['sha256']==sha(HERE/'model.blend')
def fit():
    ref={336:[[113,1009],[443,1074],[417,1204],[87,1137]],347:[[265,228],[486,276],[456,425],[387,411],[399,353],[245,321]],340:[[577,691],[691,710],[681,759],[568,739]],341:[[683,487],[715,491],[720,515],[763,522],[781,559],[774,580],[753,594],[711,591],[705,608],[664,601],[667,579],[652,575],[667,510],[679,513]],342:[[741,348],[855,363],[842,424],[735,407]]}
    coords={336:[128.849,116.714],347:[146.366,230.413],340:[186.277,173.035],341:[194.67,196.778],342:[205.646,221.666]}
    A=np.array([Shape(t).centroid.coords[0]for t in ref.values()]);a=A[:,0]-A[:,1]*1j
    B=np.array(list(coords.values()));bb=B[:,0]+B[:,1]*1j
    sol=np.linalg.lstsq(np.c_[a,a*0+1],bb,rcond=None)[0];r=sol[0]*a+sol[1]-bb
    s=sol[0]*6.5/12;t=(5.-68j)*6.5*sol[0]+sol[1]
    plan=np.array([[255,217],[456,261],[465,217],[770,281],[806,129],[1126,195],[1030,653],[704,588],[724,503],[212,397]])
    u=plan*12/26+[170,208]
    z=(u[:,0]-1j*u[:,1])*s+t;cad=np.column_stack((z.real,z.imag));dest=profile['outer_corners']
    p0=Shape(cad);p1=Shape(dest);frozen=Shape(P)
    write('相似配准.json',dict(cad='JUN',grid='左上为 PDF 页 (830,760) pt，每 pt 6.5 px 的控制网',source_px={k:a.tolist()for k,a in zip(ref,A)},
        target_xy=coords,residuals_m={n:float(abs(x))for n,x in zip(coords,r)},RMSE_m=float(np.mean(abs(r)**2)**.5),local_crop='局部 u v 以 PDF 页 (835,828) pt 起算，每 pt 12 px',
        local_to_world=[[s.real,s.imag,t.real],[s.imag,-s.real,t.imag]],scale_m_per_px=abs(s),measured_outline_xy=cad.tolist(),measured_polygon_area_m2=p0.area,
        saved_world_xy=dest,reference_area_m2=frozen.area,model_area_m2=p1.area,shift_of_centroid_m=p0.centroid.distance(p1.centroid),finished_vs_frozen_centroid_m=frozen.centroid.distance(p1.centroid),
        difference_area_m2=p1.symmetric_difference(frozen).area,common_area_m2=p1.intersection(frozen).area,reading='仅信任相对分段与面积量级。两版旧校务施工图不是实测建筑总图。'))
    return cad
def setup(a):
    a.set_facecolor(BG);a.set_axisbelow(True);a.grid(color='#d9e3df',lw=.65)
    for s in a.spines.values():s.set_color('#b1c4bd')
    a.tick_params(labelsize=9,length=2.5,color='#879893',labelcolor=C4)
def outline(cad):
    f=plt.figure(figsize=(13.85,8.05),dpi=134,facecolor=BG)
    f.text(.053,.914,'346 通讯楼   /   同一 V01 位置的轮廓比较',fontsize=20,color=C0,weight='bold')
    f.text(.055,.864,'独立显示修订 SC346-2021-CAD-B2B3-R1    ·    冻结体块保留    ·    正北向上    ·    EPSG:32649 项目原点',fontsize=10,color=C4)
    a=f.add_axes([.06,.147,.634,.67]);setup(a)
    a.set_aspect('equal')
    for road in C['nearby_roads']:
        pts=np.asarray(road['geometry_local']['coordinates'])
        a.plot(*pts.T,c='#d8e6dd',lw=9)
    for k in ['建筑与北阶外廓.geojson','附墙花境.geojson']:
        for elem in load(k)['features']:
            p=elem['geometry']['coordinates'][0]
            a.add_patch(Polygon(p,closed=True,edgecolor=C2,facecolor='#d4e5d9'if elem['properties']['source_component']=='fabric.perimeter'else'#e9dcb8',linewidth=1.))
    for poly,col,ls,lw in [(P,C1,'--',1.71),(cad,C3,':',2.12),(profile['outer_corners'],C2,'-',1.68)]:
        a.plot(*np.r_[np.array(poly),np.array(poly)[0:1]].T,c=col,ls=ls,lw=lw)
    for poly in [[(18.85,0),(18.85,6.70)],[(18.85,6.70),(30.75,6.7)],[(18.85,0),(30.75,0)]]:
        a.plot(*np.array([xy(*v)for v in poly]).T,c=C2,ls='-',lw=.86)
    for x,y,t in [(8.5,3.1,'B2 西翼'),(24.81,3.1,'B3 东段'),(24.82,10.51,'B 北附房'),(24.85,-1.62,'B 南附房')]:
        a.text(*xy(x,y),t,ha='center',va='center',rotation=math.degrees(ALPHA),color=C0,fontsize=10)
    gate=load('contacts_R172.json')['paths'][0]
    route=np.array(gate['polyline_xyz']+[gate['threshold_xyz']])
    a.plot(*route[:,:2].T,color=C0,lw=1.9,marker='o',ms=2.8)
    a.text(110.3,185.47,'逸仙路',rotation=80,color=C4)
    a.text(126.6,191.79,'门前接回线',rotation=-9,color=C0,size=9)
    a.plot([143.,153.],[167.12,167.12],color=C0,lw=2.5)
    a.text(148.,167.94,'10 m',ha='center',size=9,color=C0)
    a.set_xlim(108,156);a.set_ylim(165,196.5);a.set_xlabel('V01  X   /   m');a.set_ylabel('V01  Y   /   m')
    a.annotate('',(153.,194.85),(153.,191.914),arrowprops=dict(arrowstyle='-|>',color=C0,lw=2))
    a.text(153.,195.22,'N',color=C0,ha='center',fontsize=9)
    f.text(.724,.748,'图形的依据',color=C0,size=14,weight='bold')
    for j,(text,col,ls)in enumerate([('冻结 R001    345.57 m²',C1,'--'),('2021 CAD 五点相似拟合',C3,':'),('实楼底座    344.73 m²',C2,'-')]):
        y=.682-.054*j
        f.add_artist(plt.Line2D([.724,.759],[y+.006,y+.006],lw=2.15,ls=ls,c=col,transform=f.transFigure))
        f.text(.77,y,text,size=10,color=C0)
    f.text(.724,.436,'五栋邻楼配准均方根为 1.84 m。\n保留 R001 形心和长轴，采用校图\n清晰可辨的转折和分层。',color=C0,linespacing=1.7)
    f.text(.724,.35,'顶部范围',color=C0,weight='bold',size=14)
    f.text(.724,.17,'冻结平顶    27.986 m\n西翼主脊    28.467 m\n东段主脊    30.887 m\n标高随层数与屋面形式推定。',color=C0,linespacing=1.8)
    f.text(.055,.042,'底图仅用于工程相对位置。冻结平面与道路 © OpenStreetMap contributors。北阶以外铺装与树木由全图公共面接续。',fontsize=9,color=C4)
    f.savefig(visual/'frozen_overlay.png');plt.close(f)
def section():
    f,axs=plt.subplots(2,1,figsize=(12.,9.22),dpi=130,facecolor=BG)
    f.subplots_adjust(top=.861,bottom=.128,left=.096,right=.947,hspace=.459)
    f.text(.08,.934,'346 通讯楼   /   入口与双跑楼梯实面',size=20,weight='bold',color=C0)
    a=axs[0];setup(a);p=np.array(profile['north_gate'],float)
    a.fill_between(p[:,0],18.36,p[:,1],color='#dce6da')
    mask=(p[:,0]<=8.25)
    a.fill_between(p[:,0],18.30,p[:,3],where=mask,color='#a8bbb1')
    a.fill_between(p[:,0],p[:,3],p[:,2],color='#eedcb6')
    a.plot(p[:,0],p[:,1],c=C2,lw=1.55);a.plot(p[:,0],p[:,2],c=C1,lw=2.0);a.plot(p[:,0],p[:,3],c=C3,ls='--',lw=1.18)
    a.text(.0,1.069,'A    北入口中线     /     从北向南由右往左',transform=a.transAxes,weight='bold',size=12,color=C0)
    a.text(8.153,19.103,'完成面 19.065 m',color=C1)
    a.text(11.11,18.695,'原公共面 18.612 m   /   首级 0.151 m',color=C2)
    a.text(8.53,18.475,'阶底实面随原地表下入约 10 mm',color=C4)
    a.set_xlim(7.77,13.61);a.set_ylim(18.36,19.20);a.set_ylabel('V01   Z  /  m')
    a=axs[1];setup(a)
    a.text(.0,1.063,'B    一层至二层    /    室内折返两跑的踏面和平台',transform=a.transAxes,weight='bold',size=12,color=C0)
    p=np.array(profile['west'],float);q=np.array(profile['east'],float)
    k=p[:,0]<4.9
    a.step(p[k,0],p[k,1]+FLOOR,c=C2,lw=2.1,where='mid');a.step(q[:,0],q[:,1]+FLOOR,c=C1,lw=2.,where='mid')
    a.plot([p[k][-1,0],4.90,4.90,5.26],[p[k][-1,1]+FLOOR,p[k][-1,1]+FLOOR,FLOOR,FLOOR],c=C2,lw=2.)
    a.text(.595,21.094,'半平台 20.875 m',color=C0)
    a.text(3.294,22.43,'二层 22.685 m',color=C1);a.text(3.502,19.06,'一层 19.065 m',color=C2)
    a.set_xlim(.338,5.26);a.set_ylim(18.71,23.11);a.set_ylabel('V01   Z  /  m')
    f.text(.08,.048,'横向进尺使用本栋局部 y，单位米。竖向分别放大。两层间共 20 次高差，以上一跑是西侧起步、东侧折回。',size=9,color=C4)
    f.savefig(visual/'site_sections.png');plt.close(f)
if __name__=='__main__':outline(fit());section()

