"""Supplement tree gaps on the enclosed western streets using the retained road widths and measured triangles."""
from sector27 import *
from pit27 import ds,triindex,trun
import verge24 as guide
from scipy.spatial import cKDTree
from shapely.geometry import LineString,shape,Point,box
import shapely as sh
from collections import Counter
def land():
 pieces=[]
 for i in [16,19,21,24,26,28,30,33,36,38,40,43,46]:
    m=ds['ground'][i];d=np.load(TEMP/m['file']);t=d['t'].astype(float)
    ok=np.array([any(key in s for key in ('土草过渡','背景地表','草坪和绿地')) for s in m['slots']])[d['mi']]
    pieces.append(t[ok])
 return np.vstack(pieces)
def run():
 terrain=land();road=read(WD24/'routes.json.gz')
 distances=[];regions=[]
 for i,r in enumerate(road):
    if min(b[0]for b in r['x'])>-200:continue
    path=LineString(r['x'])
    if not path.intersects(box(-800,-500,-209,24)):continue
    v=sh.get_coordinates(sh.line_interpolate_point(path,np.linspace(.01,path.length-.01,max(2,round(path.length/.47)))))
    distances.append(np.c_[v,np.full(len(v),r['w']*.5)])
    regions.append((i,path))
 rd=np.vstack(distances);roads=cKDTree(rd[:,:2])
 previous=np.array([v[:2]for s in ds['points']if s['role']=='tree_point_instances'for v in s['v']if v[0]<-206])
 small=np.array([v[:2]for s in ds['points']if s['role']=='ground_point_instances'for v in s['v']if v[0]<-206])
 treekd=cKDTree(previous);lowkd=cKDTree(small)
 field=guide.canopy_safe()
 col={k:field[k] for k in ['hard','area','water','lawns','chm_height_m','soil','shade','understory','moisture']}
 def lookup(x,k):
    i,j=np.floor((x-field['upper_left_xy_m'])/[.85,-.85]).astype(int).T
    return col[k][j.clip(0,1528),i.clip(0,1981)]
 def gaps(x):
    d,j=roads.query(x,k=9)
    return np.min(d-rd[j,2],axis=1)
 # Boundaries include athletic run-outs and spectator seating, pre-existing ramps, entrances, water, lawns.
 forbidden=guide.protect();sh.prepare(forbidden)
 structures=sh.STRtree([shape(s['shape'])for s in bodies.values()])
 def room(p):
    inside=(p[:,0]<-222)&(p[:,1]<27)&(p[:,1]>-483)
    return inside&(~sh.contains_xy(forbidden,*p.T))&lookup(p,'area')&(~lookup(p,'hard'))&(~lookup(p,'lawns'))&(~lookup(p,'water'))
 seed=np.random.default_rng(54478);U=seed.uniform
 reserve=[]
 for i,path in regions:
    r=road[i];boost=r['name']in ('园南路','蒲园路','园西路')
    s=np.arange(.6,path.length,1.39 if boost else 2.34)
    if not len(s):continue
    q=sh.get_coordinates(sh.line_interpolate_point(path,s))
    u=sh.get_coordinates(sh.line_interpolate_point(path,np.minimum(s+.22,path.length)))-sh.get_coordinates(sh.line_interpolate_point(path,s-.25))
    u=u/np.maximum(np.linalg.norm(u,axis=1),.001)[:,None];l=u[:,::-1]*[-1,1]
    for j in [-1,1]:
        for offset in ([.76,1.61,2.53,3.63,5.25,7.3] if boost else [1.,2.78,5.5]):
            xy=q+j*l*(r['w']/2+offset+U(-.5,.5,(len(q),1)))+u*U(-.65,.65,(len(q),1))
            reserve.extend(np.c_[xy,u,np.full(len(q),i),np.full(len(q),int(boost))])
 freq=np.array(reserve);freq=freq[room(freq[:,:2])]
 xy=freq[:,:2];h=lookup(xy,'chm_height_m');t=treekd.query(xy)[0];a=gaps(xy)
 aw=sh.points(xy);bw=sh.distance(aw,structures.geometries[structures.nearest(aw)])
 # Same-site 2021 imagery shows mature, almost touching crowns where CHM is low or missing under tall buildings.
 # This is a conservative, explicitly inferred completion of those gaps, never a measured census.
 fit=(a>1.72)&(t>4.83)&(bw>3.13)&((h>=4)|(freq[:,5]==1))
 score=np.minimum(h,14)*.3+np.minimum(a,3.5)*.58+np.minimum(bw,6)*.54+U(0,2.5,len(h))
 fieldIndex=triindex(terrain)
 def heights(x,r):
    offsets=np.array([[0,0],[1,0],[-1,0],[0,1],[0,-1],[.707,.707],[.707,-.707],[-.707,.707],[-.707,-.707]])
    yz=x[:,None,:]+offsets[None,:,:]*r
    return trun(fieldIndex,yz.reshape(-1,2)).reshape(-1,9)
 z9=heights(xy,.34)
 accepted=[];kept=[];crowns=[];samples=[];counts=Counter()
 for j in np.argsort(-score*fit)[:int(fit.sum())]:
    p=xy[j];x,y=p;idx=int(freq[j,4]);tall=float(h[j]);local=road[idx]
    if z9[j].min()<=0 or np.ptp(z9[j])>.168 or min(a[j],bw[j])<1.72:continue
    if accepted and np.min(np.linalg.norm(np.array(accepted)-p,axis=1))<U(5.,7.2):continue
    if counts[idx]>=local['L']/(4.45 if freq[j,5]else 12.):continue
    if forbidden.distance(Point(p))<.56:continue
    if bw[j]<3.95:k=int(seed.choice([21,23,24]))
    elif tall>9:k=int(seed.choice([20,21,22]))
    else:k=int(seed.choice([20,21,21,22,23,23]))
    sc=U(.78,1.05)*(1.09 if tall>10 else .91)
    width=min(U(.81,1.06),(.84*bw[j]-.57)/(sc*4.52))
    if k==24:width=min(1.,width*1.34)
    sc*=1.07 if k==21 else .92 if k==23 else 1.
    accepted.append(p.tolist());crowns.append(k);counts[idx]+=1
    kept.append([x,y,z9[j,0],k,sc,width,U(0,math.tau),idx])
    samples.append([*z9[j],a[j],bw[j],tall])
 print('stems',len(kept),counts,flush=True)
 # Mixed-size groups and tree skirts, retaining clear gaps and the lumen near doors.
 trees=cKDTree(np.r_[previous,np.array(accepted).reshape(-1,2)])
 centres=freq[(a>.8)&(a<5.7)&(lowkd.query(xy)[0]>.4)]
 seed.shuffle(centres)
 centres=centres[:3150];c=np.repeat(centres,seed.integers(5,14,len(centres)),axis=0)
 x=c[:,:2]+c[:,2:4]*seed.normal(0,.963,(len(c),1))+c[:,3:1:-1]*[-1,1]*seed.normal(0,.476,(len(c),1))
 near=trees.query(x)[0];w=gaps(x)
 ok=room(x)&(w>.6)&(near>.61)&(lowkd.query(x)[0]>.26)&((c[:,5]>0)|(near<5.6))
 c=c[ok];x=x[ok];w=w[ok];near=near[ok]
 sun=lookup(x,'shade');low9=heights(x,.116)
 lowheight=lookup(x,'understory');thin=sh.buffer(forbidden,.20,quad_segs=2);sh.prepare(thin)
 xypts=sh.points(x);edge=sh.distance(xypts,structures.geometries[structures.nearest(xypts)])
 used={};communities={}
 for j in np.where((low9.min(1)>.01)&(np.ptp(low9,axis=1)<.057)&(~sh.contains_xy(thin,*x.T)))[0]:
    px,py=x[j];gx,gy=math.floor(px/.5),math.floor(py/.5)
    if any((px-v)**2+(py-u)**2<.143 for i in (-1,0,1)for l in (-1,0,1)for v,u in used.get((gx+i,gy+l),())):continue
    used.setdefault((gx,gy),[]).append((px,py))
    seedkey=(math.floor(px/3.5),math.floor(py/3.5))
    if seedkey not in communities:
        pool=([0,1,3,4,4,5,6,7]if near[j]<4 else [0,1,1,2,3,6,7,8])
        communities[seedkey]=int(seed.choice(pool))
    k=communities[seedkey]if U()<.69 else int(seed.choice([0,1,4,5,6,7,8,9,10,11]))
    if w[j]<1.03 or near[j]<.925:k=int(seed.choice([4,5,5,6,9,10,11]))
    scale=U(.61,1.11)*(1. if k>3 else .91)
    kept.append([px,py,low9[j,0],k,scale,U(.84,1.14),U(0,math.tau),int(c[j,4])])
    samples.append([*low9[j],w[j],edge[j],float(lookup(x[j:j+1],'chm_height_m')[0])])
 data=np.array(kept);qa=np.array(samples)
 np.savez_compressed(TEMP/'streetplants.npz',p=data,qa=qa)
 assert np.all(qa[:,:9]>0)and qa[:,9].min()>.59
 summary=dict(trees=len(crowns),under=len(kept)-len(crowns),kinds=dict(Counter(map(str,data[:,3].astype(int)))),terrain_samples=len(qa)*9,min_stem_to_wall=float(qa[:len(crowns),10].min()),min_stem_to_road=float(qa[:len(crowns),9].min()),min_under_to_road=float(qa[:,9].min()),source='2021西片同址航片 + 保存地面三角面 + CHM + 校道；点位、群落与高度推定，刻意保留开敞绿地、球面看台及路口。',roads={str(i):dict(name=road[int(i)]['name'],trees=int(((data[:,3]>=20)&(data[:,7]==int(i))).sum()),plants=int((data[:,7]==int(i)).sum()))for i in set(data[:,7])})
 write(TRACE/'西片树群.json',summary);print(str(summary)[:300],flush=True)
if __name__=='__main__':run()
