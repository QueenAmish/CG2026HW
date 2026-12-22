from base18 import *
import plant_sites18 as P
from join_audit172 import Site,au
import shapely as sh
from shapely.geometry import shape
from scipy.spatial import cKDTree
def junctions():
 src=read(ROOT/'道路/R09连续地表全校量化复核.json.gz')
 xy=[];ids=[]
 for r in src['roads']:
    if r['mode'] not in ('road_finish_updated_from_documented_context','existing_grade_display_surface'):continue
    for z in r['paths']:
        q=np.array(z['stations'],float);u=q[:,1:3]
        if len(u)<2:continue
        vec=np.gradient(u,axis=0);n=vec[:,::-1]*[-1,1]/np.maximum(np.linalg.norm(vec,axis=1,keepdims=True),.001)
        cut=u[:,None,:]+n[:,None,:]*q[:,None,9,None]*np.array([-.39,0,.39])[None,:,None]
        pick=q[:,10]>.5
        xy.extend(cut[pick]);ids.extend([r['id']]*int(pick.sum()))
 x=np.asarray(xy);d=P.ground(x.reshape(-1,2)).reshape(-1,3,6)
 allrows=[]
 for wid in sorted(set(ids)):
    loc=np.flatnonzero(np.asarray(ids)==wid);a=d[loc]
    ok=np.isfinite(a[:,:,0]);good=ok&np.isin(a[:,:,4],[au.HARD,9])
    allrows.append(dict(road=wid,stations=len(loc),hits=int(ok.sum()),hard_hits=int(good.sum()),gaps_centre=int(sum(~ok[:,1])),pending_semantic=int(np.sum(~good[:,1]&ok[:,1]))))
 write(CHECK/'道路横断核查.json',dict(size=len(ids),held=collections.Counter(i['mode']for i in src['roads']),rows=allrows,total_no_hit=int((~np.isfinite(d[:,:,0])).sum()),average_method='原范围内地面道路中心及左右各39%宽度。仅检测公共地面，单栋院内及未分类地面另列。'))
 np.savez_compressed(CHECK/'道路采样.npz',xy=x,hit=d,id=ids)
 print('station xyz',len(ids),len(allrows),sum(r['gaps_centre']for r in allrows),flush=True)
 return x[:,1]
def margins(centres):
 # Retain only genuine public-road boundary edges with soft ground outside.
 pts=[];ref=[]
 for i,item in enumerate(P.REC):
    k=item['key']
    if not (k.startswith('CAMPUS/TERRAIN/')and k.endswith('/1')):continue
    with np.load(LAB/item['file'])as a:
        t=a['tri'].astype(float);mi=a['mat']
    area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
    j=np.flatnonzero(np.abs(area)>1.e-6)
    t=t[j];t[area[j]<0]=t[area[j]<0,::-1,:];mi=mi[j]
    edges=t[:,[[0,1],[1,2],[2,0]],:].reshape(-1,2,3)
    q=np.rint(edges[:,:,:2]*1000).astype('int64')
    val=np.sort(q[:,:,0]*10000000+q[:,:,1],axis=1)
    _,ix,n=np.unique(val,axis=0,return_index=True,return_counts=True)
    for h in ix[n==1]:
        tag=item['slots'][mi[h//3]] if item['slots'] else ''
        if not any(k in tag for k in ('硬地','车道','沥青车行面')):continue
        start,end=edges[h]
        d=end-start;l=np.linalg.norm(d[:2])
        if l<.21:continue
        num=round(l/(.79 if '硬地' in tag else .99))or 1
        q=np.linspace(start[:2],end[:2],num+1)
        pts.extend(np.stack([q[:-1],q[1:]],axis=1));ref.extend([[i,h//3,int('硬地' not in tag)]]*num)
 pts=np.asarray(pts);ref=np.asarray(ref)
 mid=pts.mean(1);r=sh.union_all([shape(f['geometry']).buffer(.72) for f in read(TAGS/'全校部件XY.json')['features']])
 reg=(cKDTree(centres).query(mid)[0]<7.4)&(~sh.contains_xy(r,*mid.T))
 # Don't extend the project surface into the stand footprint, or touch registered palms.
 axis=(mid-[356.7991,-183.9057])@np.array([[.9947,.10282],[-.10282,.9947]])
 reg&=~((abs(axis[:,0])<97)&(abs(axis[:,1])<59))
 pts=pts[reg];ref=ref[reg]
 tangent=pts[:,1]-pts[:,0];tangent/=np.linalg.norm(tangent,axis=1)[:,None]
 perp=tangent[:,::-1]*[-1,1];w=np.where(ref[:,2]==1,.174,.123)
 a=pts[:,0]+tangent*.003;b=pts[:,1]-tangent*.003
 # Three cross sections + two flank tests; both sides must be at matching grade.
 along=np.stack([a,(a+b)/2,b],1)
 xy=along[:,:,None,:]+perp[:,None,None,:]*(.008+(w-.008)[:,None,None,None]*np.array([0.,.5,1.])[None,None,:,None])
 tests=np.concatenate((xy.reshape(-1,9,2),along-perp[:,None,:]*.112),1)
 print('probes',tests.shape,flush=True)
 g=P.ground(tests.reshape(-1,2)).reshape(len(tests),-1,6)
 ok=np.isfinite(g[:,:,0]).all(1)&(g[:,:9,1]==ref[:,0,None]).all(1)&(g[:,:9,4]==au.HARD).all(1)&(g[:,9:,4]==au.SOFT).all(1)&(g[:,:,5].max(1)<.235)
 z=g[:,:9,0].reshape(-1,3,3)
 ok&=(abs(z[:,0]+z[:,2]-2*z[:,1]).max(1)<.0035)&(abs(z[:,:,0]+z[:,:,2]-2*z[:,:,1]).max(1)<.0025)&(abs(z[:,:,0]-g[:,9:,0]).max(1)<.024)
 ok&=(abs(z[:,0,0]+z[:,2,2]-z[:,0,2]-z[:,2,0])<.004)
 xy=xy[ok];z=z[ok];ref=ref[ok]
 # No mutual overlaps of the two ends at a sharp turn. Keep the longer piece.
 poly=sh.polygons(xy[:,[0,2,2,0],[0,0,2,2]])
 u,v=sh.STRtree(poly).query(poly,predicate='intersects')
 which=u<v;u,v=u[which],v[which]
 aa=sh.area(poly);take=np.ones(len(xy),bool)
 take[np.where(aa[u]<aa[v],u,v)]=False
 seg=np.concatenate([xy,z[...,None]],axis=-1)[take]
 ref=ref[take]
 print('kerb',len(seg),flush=True)
 np.savez_compressed(D/'kerb.npz',seg=seg,ref=ref)
 write(CHECK/'路缘实装.json',dict(screened=len(g),survived=len(seg),length_m=float(np.linalg.norm(seg[:,0,0,:2]-seg[:,2,0,:2],axis=1).sum()),near_road_m=7.4,units='m',crosschecks=12,overlay_m=.005,shoulder_material='inferred',by_type=collections.Counter(map(int,ref[:,2])),tiles=collections.Counter(map(int,ref[:,0]))))
if __name__=='__main__':
 P.st=Site();P.REC=P.st.surfaces
 margins(junctions())
