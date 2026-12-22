"""Source-preserving ecological infill in campus XY. No assumed ground plane."""
from base18 import *
import shapely as sh
from shapely.geometry import shape
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,distance_transform_edt
from join_audit172 import Site,au
from grow172 import group
def ground(p):
 res=np.full((len(p),6),np.nan)
 for i,f in enumerate(REC):
    lo=np.array(f['lo'][:2]);hi=np.array(f['hi'][:2])
    index=np.flatnonzero(((p>=lo)&(p<=hi)).all(1))
    if not len(index):continue
    tri,v,_,_=st.tile(i)
    a=au.TriangleField(tri,v)
    z,ix=a.hit(p[index])
    ids=np.flatnonzero(np.isfinite(z)&(~np.isfinite(res[index,0])|(res[index,0]<z)))
    sel=ix[ids]
    res[index[ids]]=np.c_[z[ids],a.values[sel,:4],np.linalg.norm(a.slopes[sel],axis=1)]
    del a,tri
 return res
def plants():
 r=np.random.default_rng(180432);mask=ROOT/'园林/布局草案/layout_fields.npz'
 a=dict(np.load(mask));e=dict(np.load(PLAN/'林下散布可用域.npz'))
 y,x=np.nonzero((a['area']>0)&e['valid'].astype(bool)&(a['lawns']==0)&(a['hard']==0)&(a['water']==0)&(e['distance']>1.29))
 row=y,x
 px=float(a['pixel_m']);p=a['upper_left_xy_m']+(np.c_[x,y]+r.uniform(.14,.86,(len(x),2)))*[px,-px]
 dist=st.tree.query(p)[0];chm=a['chm_height_m'][row];shade=a['shade'][row]/205.
 forest=a['esa_worldcover_class'][row]==10
 # Preserve photo-guided lawns, wet edges and the new stadium beyond its track edge.
 fields=np.c_[(p-[356.7991,-183.9057])@np.array([[.9947,.10282],[-.10282,.9947]])]
 near_ring=np.linalg.norm(np.c_[np.maximum(0,abs(fields[:,0])-46),fields[:,1]],axis=1)
 infield=(near_ring<52.4)|((abs(fields[:,0])<68)&(abs(fields[:,1])<64))
 hard=distance_transform_edt(~(a['hard'].astype(bool)|a['water'].astype(bool)))[row]*px
 roof=sh.union_all([shape(k['geometry']).buffer(.1)for k in read(TAGS/'全校部件XY.json')['features']])
 keep=(~infield)&(hard>1.25)
 dark=gaussian_filter(r.standard_normal(a['area'].shape),4.3)[row]*13.7
 wet=a['moisture'][row]/186
 # Crown holes in remotely tall cells. A second, lower, patchy cohort occupies the forest edge.
 tree=keep&(hard>1.7)&(dist>4.15)&(chm>5.6)&(forest|(chm>10.6))&(e['distance'][row]>2.1)
 j=np.flatnonzero(tree);print('tree cells',len(j),flush=True)
 good=~sh.contains_xy(roof.buffer(4.25),*p[j].T)
 j=j[good];tree=cKDTree(p[j]);rem=np.ones(len(j),bool)
 accept=[];kinds=[]
 for ii in np.argsort(-np.minimum(chm[j],18)-r.normal(0,2,len(j))):
    if not rem[ii]:continue
    i=j[ii]
    if dist[i]>5.7 and chm[i]>9.1 and hard[i]>2.45:
        kind=r.choice([0,1,2],p=[.40,.35,.25]);dc=7.3
    else:
        if dark[i]<.25:continue
        kind=r.choice([3,4,5]);dc=5.5
    accept.append(i);kinds.append(kind);rem[tree.query_ball_point(p[i],dc)]=False
 if accept:dist=np.minimum(dist,cKDTree(p[accept]).query(p)[0])
 # Use patch centres interleaved with gaps, avoid occupied forest floor and main axes.
 edge=(shade>.04)|(dist<6.2)|forest
 shrubs=keep&edge&(dist>1.06)&(dist<7.6)&(dark>.64)&(r.random(len(x))<(.32+.12*wet))
 j=np.flatnonzero(shrubs)
 j=j[~sh.contains_xy(roof.buffer(2.05),*p[j].T)]
 for i in j:
    accept.append(i)
    if dark[i]>1.43 and hard[i]>2.15 and dist[i]>1.62:kinds.append(r.choice([6,7,8]))
    elif wet[i]>.32 or shade[i]>.27:kinds.append(r.choice([9,10,11,12]))
    else:kinds.append(r.choice([12,13,14,15]))
 ix=np.asarray(accept);xy=p[ix];kinds=np.asarray(kinds)
 theta=r.uniform(-math.pi,math.pi,len(ix))
 scale=r.uniform(.76,1.17,(len(ix),3))
 scale[:,1]=scale[:,0]*r.uniform(.84,1.16,len(ix))
 scale[:,2]*=np.where(kinds<3,np.clip(chm[ix]/14.,.84,1.24),1.)
 radius=np.where(kinds<6,.48,np.where(kinds<=8,.79,.54))*scale[:,0]
 ring=xy[:,None,:]+np.stack([np.cos(np.arange(8)*np.pi/4),np.sin(np.arange(8)*np.pi/4)],1)*radius[:,None,None]
 print('pre-cull',len(ix),flush=True)
 g=ground(np.concatenate([xy[:,None],ring],axis=1).reshape(-1,2)).reshape(len(ix),9,6)
 # top face, rooted within 0.5 mm. Eight more rays protect the public walking face.
 valid=np.isfinite(g).all((1,2))&(g[:,:,4]==au.SOFT).all(1)&(g[:,:,5].max(1)<.40)&(np.ptp(g[:,:,0],axis=1)<np.where(kinds<6,.295,.165))
 sites=np.c_[xy,g[:,0,0],kinds,scale,theta,g[:,0,1:4],chm[ix],hard[ix],dist[ix],shade[ix]][valid]
 np.savez_compressed(D/'plot.npz',sites=sites,rays=g[valid])
 gj=collections.defaultdict(lambda:[0,0,0])
 for x1,y1,z,k,*_ in sites:gj[group(x1,y1)][int(k>=6)+int(k>=9)]+=1
 print(gj,flush=True)
 write(CHECK/'林地根域.json',dict(seed=180432,method='ESA 类别与冠高缺口、公共软地、楼体退界、既有树脚与六块开敞草坪。每个根位核九个上表面点。',source=st.blend,excluded=int(sum(~valid)),per_area_trees_shrubs_ground=gj,forms=collections.Counter(map(int,sites[:,3])),positions='inferred',mask=digest(mask)))
if __name__=='__main__':
 st=Site();REC=st.surfaces;plants()
