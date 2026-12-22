from basis23 import *
from shapely import STRtree
from shapely.ops import nearest_points
H=read(QA/'基线.json')
def match():
 def xyrow(reg,u,v,z):
    data=read(next((OLD/'记录').glob(reg+' *.json')));M=np.array(data['matrix'])
    return np.linalg.solve(M[:2,:2],np.array([u,v])*2-M[3,:2]-M[:2,2]*z)
 def ray(reg,uv,init=12):
    d=read(next((OLD/'记录').glob(reg+' *.json')));M=np.array(d['camera'])
    D=M[:3,:3]@np.array([(uv[0]-648)*36./1296.,(405-uv[1])*36./1296.,-d['lens']])
    r=M[:3,3]
    return r[:2]+D[:2]*((init-r[2])/D[2])
 cuts=[]
 for j in (128,129,131,132,159,163,164,169):
    if 'file' not in old[j]:continue
    t,m=raw(j);sel=np.isin(m,[3])if j in (128,131)else m>=0
    u=outline(t[sel]);cuts.append(u)
    print(j,u.area)
 points=np.array([ray('02',pt)for pt in [(112,763),(92,763),(155,741),(220,721)]])
 for j in (128,129,131,132):
    t,m=raw(j);print(j,[(z,str(name)[:24])for z,name in enumerate(old[j]['slots'])][:7])
 print('points',points)
 for i,r in enumerate(old):
    if 'file'not in r:continue
    a,b=r['bounds']
    if any(points[0]<np.array(a[:2])-15)or any(points[0]>np.array(b[:2])+15):continue
    q,m=raw(i)
    poly=outline(q[(q.mean(1)[:,2]<14)])
    if poly.is_empty:continue
    print(i,r['key'][:32],round(poly.distance(Point(points[0])),1),str(poly.intersection(Point(points[0]).buffer(13.)).simplify(.1))[:135])
 print('eastern tracks')
 for n,name,typ,p,w in routes():
    if LineString(p).intersects(box(552,209,685,333)):print(n,typ,np.round(p[0],2),np.round(p[-1],2))
def gray():
 from shapely.geometry import shape
 def mapxy(u,v,z):
    d=read(next((OLD/'记录').glob('03 *.json')));a=np.array(d['matrix']);return np.linalg.solve(a[:2,:2],np.array([u,v])*2-a[3,:2]-a[:2,2]*z)
 base=[];all_faces=[]
 for j,q in enumerate(F):
    k=q['key']
    if not k.startswith('CAMPUS/TERRAIN/') or not (k.endswith('/0')or'/0/R17-LAKE'in k):continue
    t,m=mesh(j)
    for ii,label in enumerate(q['slots']):
        if not grayname(label):continue
        tri=solid(t[m==ii])
        if not len(tri):continue
        u=outline(tri)
        visible=u.difference(BLOCKS)
        if visible.area<.2:continue
        base.append(dict(num=j,key=k,index=ii,slot=label,soft_candidate=float(visible.area),footprint=float(u.area-visible.area),centre=list(visible.centroid.coords[0])))
        all_faces.append(visible)
 print('generic ground slots',len(base),'excl footprint',sum(x['soft_candidate']for x in base))
 tree=STRtree(all_faces)
 points=[[192,349],[215,790],[502,774],[721,711],[577,780],[223,420],[1101,141],[331,1015],[133,1191],[1080,438],[1075,499],[1510,633],[1518,784],[1620,1196],[392,1279],[615,1124],[711,1217],[740,366],[1523,1112],[1425,1151]]
 rows=[]
 for x,y in points:
    test=mapxy(x,y,20.)
    for ell in tree.query(Point(test).buffer(6.)):
        q=base[ell];t,m=mesh(q['num']);t=solid(t[m==q['index']]);idx=triindex(t)
        for _ in range(5):
            z=trun(idx,test[None])[0]
            if z<0:break
            test=mapxy(x,y,z)
        if z<0:continue
        if all_faces[ell].covers(Point(test)):
            nearest=min(GIS['mass_outlines'],key=lambda x:Point(test).distance(shape(x['shape'])))
            rows.append(dict(uv=[x,y],xyz=[*test,z],label=q['slot'],tile=q['key'],face_slot=q['index'],near=nearest['name'],part=nearest['part_id'][-6:]))
            break
 write(QA/'通用地表排查.json',dict(slots=base,pixels=rows,method='基于 R18.4 投影矩阵反算与地面三角形的交点。槽位投影扣除登记建筑轮廓，未扣除植被或其他遮挡，不是应植草面积。'))
 print([(r['uv'],r['label'],r['near'])for r in rows])
if __name__=='__main__':match();gray()
