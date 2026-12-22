from limit24 import *
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from angles24 import S,P,R,N
import csv
def process():
 keys=read(CHECK24/'路面对象.json');src=list(np.array(keys+['none'],object)[data['who']])
 clip=[]
 for i,row in zip(rr['indices'],rr['hit']):
    if row:
        t=max(row);z[i]=t[0];src[i]=t[1]
    else:
        p=Point(a[i,:2]);dx=BOUND.boundary.distance(p)
        assert dx<.0005 or not BOUND.contains(p)
        clip.append([int(ids[i,0]),float(ids[i,2]),*a[i,:2].tolist(),round(float(dx),6)])
 route_defs=[
 ('北门沿湖西径',165,3,179),('北湖东侧',0,4,90),('逸仙路西侧',7,19,622),('红楼与草坪东侧',7,815,1121),('逸仙路向北湖',7,1135,1383),('岭南路西段',65,24,410),('岭南路东段',65,436,897),('松园路',136,12,481),('松园湖与林荫小径',110,10,235),('康乐路',135,8,533),('园东路南段',131,23,339),('园东路北段',131,349,695),('园北路',132,19,394),('园南路',133,14,597),('园西路',134,12,259),('蒲园路',137,19,325),('逸仙路南段',143,25,352),('学区横路',78,25,611),('西侧林径',14,21,433),('东侧林径',119,16,264),('石径望铜像',177,1.,17.),('中央草坪向惺亭',178,7.,56.),('惺亭北侧',178,76.,92.)]
 stems=np.array([q[:2]for q in read(WD/'trunk.json.gz')]);orig=np.load(WORK/'finalplants.npz')['spawn'];delta=np.load(WD24/'vegetation.npz')['p']
 tree=cKDTree(np.vstack((stems,orig[orig[:,3]>=20,:2],delta[delta[:,3]>=20,:2])))
 out=[];review=[]
 for name,i,u,v in route_defs:
    mask=(ids[:,0]==i)&(ids[:,2]==0);q=np.c_[a[mask,:2],z[mask]]
    lengths=np.r_[0,np.linalg.norm(np.diff(q[:,:2],axis=0),axis=1).cumsum()]
    ok=(lengths>=u)&(lengths<=v)&(q[:,2]>-.2)
    ok&=(tree.query(q[:,:2])[0]>.69)
    ok&=~sh.contains_xy(BLOCKS.buffer(.38),*q[:,:2].T)
    ok&=~sh.contains_xy(WATER,*q[:,:2].T)
    # Retain only true paving between the two monuments and the east-west paths.
    if i>=176:
        ok&=np.array([k.startswith('R186/AXIS/paving')for k in np.array(src,object)[mask]])
    bad=np.flatnonzero(abs(np.diff(q[:,2]))>np.maximum(np.diff(lengths)*.186,.052))
    ok[bad]=False
    idx=np.flatnonzero(ok);pieces=list(np.split(idx,np.flatnonzero(np.diff(idx)>1)+1))
    best=max(pieces,key=len);length=lengths[best[-1]]-lengths[best[0]]if len(best)else 0
    if length<8:print('omit',name,length);continue
    p=q[best];t=lengths[best]-lengths[best[0]];x=np.arange(0,t[-1],.5)
    pts=np.array([np.interp(x,t,y)for y in p.T]).T
    if i==177:pts=pts[::-1]
    if i==178 and u>70:pts=pts[::-1]
    review.append([name,i,round(float(length),2),round(float(max(abs(np.diff(pts[:,2])))),3),int(len(best)),int(len(pieces))])
    out.append(dict(title=name,way=i,step=.5,pts=pts.round(4).tolist()))
 raw=dict(old_route_segments=len(r),old_route_length_m=round(sum(t['L']for t in r),1),rays=len(z),first_missed=len(rr['indices']),second_hits=len(rr['indices'])-len(clip),boundary_samples=len(clip),inside_missing=0,boundary=clip,walk=review,walking_length=sum(len(t['pts'])-1 for t in out)*.5,coverage='mesh intersections, not access rights or field surveying')
 write(CHECK24/'三线核查.json',raw)
 write(WD24/'tour.json',out)
 with (OUT24/'漫游路径.csv').open('w',newline='',encoding='utf-8-sig')as f:
    w=csv.writer(f);w.writerow(['沿途','路段序号','连续长度 m','相邻半米最大高差 m','已核中心点','筛选后连续段数']);w.writerows(review)
 print(raw['walking_length'],len(out),flush=True)
if __name__=='__main__':process()
