import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
A=D/'中轴草坪R19.1';A.mkdir(exist_ok=True)
updated=A/'南校园_中央草坪R19.1.blend'
R17=D.parent/'M3-R17全校白模区环境提升'
ref=D.parent/'M3-R18.5东区院落与中轴草坪/工作'
# field index, emitter index, type, height m, crown reach m, fork m, main outward azimuth, lateral bias m
markers=[
 (68,6,'lime',9.9,5.05,1.02, .62,2.16),
 (9,145,'fork',12.6,4.6,2.4, 1.48,1.42),
 (68,3,'silver',14.8,4.33,3.82, 1.72,2.02),
 (7,73,'dark',11.2,4.85,1.74, 1.27,2.26),
 (7,29,'fork',14.6,7.16,2.8,3.0,2.11),
 (8,10,'silver',15.7,4.8,4.7,2.15,1.83),
 (9,47,'dark',13.0,6.6,2.5,-.58,1.89),
 (4,27,'fork',12.,7.14,2.6,.14,1.35),
 (2,11,'fork',16.9,8.5,2.7,2.85,1.53),
 (1,19,'lime',9.4,4.9,1.85,.92,1.33),
 (3,101,'silver',13.2,6.56,3.7,-.78,1.65),
 (2,13,'dark',11.7,7.65,2.9,-.18,2.27),
 (2,3,'dark',18.1,8.73,4.25,2.52,2.32),
 (9,90,'fork',12.86,7.8,2.7,3.26,2.62),
 (13,0,'fork',13.65,8.26,2.2,.24,2.39),
 (11,9,'dark',9.24,5.5,2.85,3.96,1.92),
 (12,6,'dark',12.2,6.89,2.72,.55,2.28),
 (9,152,'silver',15.1,6.9,3.6,2.51,1.69),
 (4,58,'fork',10.6,5.48,2.14,-.17,1.45),
 (11,6,'lime',8.72,5.01,1.86,-.6,1.24),
 (10,97,'dark',10.2,5.72,2.75,2.33,1.94)]
# Additional anchors chosen from canopy interiors in the registered imagery, then constrained by surveyed lawn, road and stair edges.
extra=[(14.85,72.4,'dark',14.8,7.16,3.03,2.47,2.0),(13.5,94.5,'fork',16.9,7.86,2.83,3.45,2.61),
 (12.1,106.,'silver',16.85,6.95,4.9,3.,1.8),(-14.8,50.,'fork',12.4,6.85,2.55,-.19,1.48),
 (11.9,-52.5,'lime',12.0,6.65,2.5,2.9,2.56),(-12.7,-47.4,'dark',11.34,6.11,2.36,.17,2.39),
 (16.0,-35.5,'fork',10.9,5.86,2.1,3.06,1.45),(17.3,6.5,'dark',9.0,5.13,2.84,-3.1,1.43),
 (-16.8,-31.5,'silver',12.7,6.31,3.6,-.45,1.14)]
def evaluate():
 s=openfile(final);h=Surface(s);f=read(TMP/'field.json')
 d=np.load(R17/'园林/布局草案/layout_fields.npz');hm=d['chm_height_m'];origin=d['upper_left_xy_m']
 route=np.concatenate([np.array(v['pts'])[:,:2] for v in read(TMP/'tour.json')])
 roots=[]
 for j,r in enumerate(f):
    if not any(st in r['name']for st in ('fig_forked','rounded_broadleaf','tall_broadleaf','open_canopy','small_dappled','林缘乔木'))and j not in (68,69,70,71):continue
    for i,pt in enumerate(r['v']):
        if not any(('hold'in k or 'guard'in k)and bool(v[i][0])for k,v in r['attrs'].items()):roots.append(pt[:2])
 roots.extend(a[2][:2]for a in read(QA/'树冠与林缘.json')['insert']if a[0]=='trees')
 seats=[];test=[]
 def assess(j,i,t,p):
    x,y=p;z,kind,obj,idx,slot=h.hit(x,y)
    if z<0:return None
    col,row=((np.array(p)-origin)/np.array((.85,-.85))).astype(int)
    high=np.percentile(hm[row-6:row+7,col-6:col+7],[50,90,100])
    gap=np.min(np.linalg.norm(route-p,axis=1))
    newloc=j<0
    if newloc:
        if high[1]<8 or gap<2.34 or np.min(np.linalg.norm(np.asarray(roots)-p,axis=1))<4.22 or kind!='soil':return None
        for r in np.arange(8)*.785398:
            z0,k,*_=h.hit(x+.94*math.cos(r),y+.94*math.sin(r))
            if k!='soil' or abs(z-z0)>.27:return None
        roots.append(p)
    if not newloc and kind!='soil':
        alt=h.hit(x,y,only=['soil'])
        if abs(alt[0]-z)>.16:return None
        z=alt[0]
    return dict(type=t[0],height=t[1],spread=t[2],fork=t[3],az=t[4],bias=t[5],point=[x,y,z],field=j,index=i,ground=obj,face=idx,canopy_patch=high,route_gap=gap,ref='NF03,NF11'if y< -119 else 'MT-W1,XT,A19' if y>20 else 'W26,A19',form_status='photo_estimated',position='R19 stored'if j>=0 else 'inferred')
 for j,i,*t in markers:
    p=np.array(f[j]['v'][i][:2]);o=assess(j,i,t,p)
    if o:seats.append(o)
    else:note('skip',j,i)
 for x,y,*t in extra:
    for n in range(45):
        dx=math.sin(2.4*n)*.52*math.sqrt(n);dy=math.cos(2.4*n)*.52*math.sqrt(n)
        pt=pxy(x+dx,y+dy);o=assess(-1,-1,t,pt)
        if o:seats.append(o);break
 for a in seats:
    x,y,z=a['point'];data=[]
    for ang in np.arange(14)*math.tau/14:
        points=[]
        for rr in [.22,.42,.7,1.,1.32,1.72,2.11,2.54]:
            xx=x+rr*math.cos(ang);yy=y+rr*math.sin(ang)
            zz,k,*_=h.hit(xx,yy)
            if k!='soil'or abs(zz-z)>.4 or np.linalg.norm(route-[xx,yy],axis=1).min()<.94:break
            points.append([xx,yy,zz])
        data.append(points)
    a['roots']=data
 dump(QA/'191实景树位.json',seats)
 note('seats',len(seats),'added',len(roots),'min',min(t['route_gap']for t in seats))
 note('bark',[q.name for q in bpy.data.materials if '扫描树皮'in q.name][:8])
 note('end',len(f))
if __name__=='__main__':evaluate()
