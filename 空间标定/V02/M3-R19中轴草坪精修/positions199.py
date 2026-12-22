"""Candidate scatter from the survey, followed by saved-surface acceptance in Blender."""
from field199 import *
import shapely as sh
from shapely.geometry import Polygon,LineString
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
# Contact checks use swept footprint radii of individual species.
range0={'tuft':.148,'edge':.092,'creep':.099,'rush':.069,'dry':.068,'chip':.021,'tiny':.047,'frond':.147,'seed':.028,'stalk':.082}
program={'279':(-15.94,-6.91,-5.32,3.384,55),'277':(-.26,15.59,11.65,23.94,45),'305':(-11.43,11.43,5.85,9.24,59),'501':(-9.1,9.04,5.525,8.814,43),'306':(-14.1,-7.83,-9.41,7.68,28),'mt':(-5.49,-2.66,3.57,13.0,34)}
def local_to(k,xx,yy):
    o,m=frame(k);return np.column_stack([xx,yy])@m+o
def hard():
 shps=[]
 def rect0(n,x1,x2,y1,y2):
    shps.append(Polygon(local_to(n,[x1,x2,x2,x1],[y1,y1,y2,y2])))
 for q in [('305',-11.69,11.69,4.12,5.799),('305',-2.09,2.09,4.11,9.13),('305',-1.434,1.434,8.9,12.1),('501',1.337,3.503,7.957,9.77),('501',-1.448,1.448,5.073,10.896),('501',-21,21,4.01,5.47),('mt',-2.654,0.,1.266,9.967),('mt',-5.68,-2.49,1.812,3.417),('mt',-3.23,1.35,0.,1.1),('279',-17.23,-.02,3.496,5.68),('279',-6.685,7.65,-4.525,3.655),('279',-6.61,0.,2.56,6.342),('277',14.81,29.38,11.36,16.61),('277',16.59,26.56,15.83,19.88),('277',-.04,45,1.6,11.61),('306',-18.1,-4.48,-3.58,-.419)]:
    rect0(*q)
 for a in routes():
    p=np.array(a['pts'])[:,:2];shps.append(LineString(p).buffer(.55,quad_segs=2))
 for item in load197('物件台账'):
    for label,pt in item['contacts']:
        if item['group']=='庭园管护':continue
        shps.append(sh.Point(*pt[:2]).buffer(.068 if item['group']!='停车'else .17,quad_segs=3))
 for (x,y,phi) in check9('地表分布')['benches']:
    for e in (-1,1):
        shps.append(sh.Point(x+e*.545*math.cos(phi),y+e*.545*math.sin(phi)).buffer(.221,quad_segs=3))
 return sh.union_all(shps)
def new():
 rng=np.random.default_rng(181529);U=rng.uniform
 land=np.load(T9/'surface.npz');mask=np.load(T9/'field.npy',mmap_mode='r');z=land['z'];road=land['road'];grass=land['bed']
 allow=(z>9)&(road<z-.005)
 distance=distance_transform_edt(allow).astype('f')*dx
 roots=temp('roots');xy0=np.array([a[:2]for a in roots]);R=np.array([a[2]for a in roots]);kd=cKDTree(xy0)
 boundary=hard();sh.prepare(boundary)
 selected={};before={}
 def keep(site,pts,pl,style,dominant=None):
    n=len(pts);x,y=pts.T;a,b=np.rint(uv(x,y)).astype(int)
    wear,life,decay=mask[b,a].astype('f').T/255.
    zz=z[b,a];away=distance[b,a];d,j=kd.query(pts);dr=d/R[j]
    extra=sh.contains_xy(boundary,x,y)
    ok=allow[b,a]&(dr>1.02)&~extra
    typ=np.full(len(pts),'tuft',dtype='<U7')
    w=rng.random(n)
    if style=='mass':
        density=pl*sat(1.25*life+.11)*sat(1.1-wear*1.23)
        typ[w>.80]='edge';typ[w>.89]='creep';typ[w>.95]='dry'
        if site=='305':
            typ[w<.31]='creep';typ[(w>=.31)&(w<.55)]='tiny';typ[(w>=.55)&(w<.68)]='edge'
        if site in ('306','501','mt'):
            typ[w<.31]='frond' if site!='mt' else 'edge';typ[(w>=.31)&(w<.53)]='creep'
        if site=='277':typ[(w<.54)&(decay<.37)]='edge'
        if site=='279':typ[(w<.82)&(wear>.27)]='edge'
        typ[wear>.64]='dry'
        size=U(.61,1.06,n)*(.84+.275*decay)
    elif style=='base':
        density=(.22+.68*decay+.34*life)*pl
        typ[:]='dry';typ[w<.116]='stalk';typ[(w>=.116)&(w<.253)]='seed'
        typ[(w>=.253)&(w<.545)]='chip'
        typ[(w>=.66)&(w<.84)&(wear<.61)]='rush'
        typ[(w>=.84)&(w<.96)&(wear<.465)]='tiny'
        size=U(.625,1.08,n)
    else:
        density=pl*sat(.52+.55*life+.3*decay)
        typ[:]='rush';typ[w<.16]='seed';typ[(w>=.16)&(w<.394)]='chip';typ[(w>=.394)&(w<.585)]='dry';typ[(w>=.585)&(w<.70)]='tiny'
        typ[(wear>.777)&(w>.65)]='chip'
        size=U(.48,1.02,n)*(.83+.22*decay)
    # Avoid the hard borders with a conservative margin, and do not scatter the broad pass into unverified courtyards.
    if style!='mass'and site not in ('逸仙路榕根','根下24','根下26','根下23'):ok&=(grass[b,a]>0)
    ok &= (U(0,1,n)<density)
    idx=np.flatnonzero(ok)
    if not len(idx):return
    rad=np.array([range0[t]for t in typ[idx]])*size[idx]
    hit=(away[idx]>rad+.085)&(d[idx]>R[j[idx]]+.74*rad)
    for rr in (.055,.102,.18):
        take=np.flatnonzero((rad<=rr)&hit)
        if not len(take):continue
        test=idx[take];over=sh.contains_xy(boundary.buffer(rr+.009,quad_segs=2),x[test],y[test])
        hit[take[over]]=False
    idx=idx[hit]
    if style=='mass':
        # Keep irregular interlocking crowns, while preventing identical physical root positions.
        valid=np.ones(len(idx),bool);ids=cKDTree(pts[idx]).query_pairs(.068,output_type='ndarray')
        for i,j in ids:
            if valid[i]:valid[j]=False
        idx=idx[valid]
    for k in idx:
        phase=(x[k]*.987+y[k]*.562+1.38*decay[k])*.94
        ang=U(-math.pi,math.pi)if typ[k]in ('chip','dry','stalk','seed')else phase+rng.normal(0,1.49)
        code=typ[k];n0=int(rng.integers(0,6))
        if code in ('tuft','edge','rush')and decay[k]>.792:n0=4
        selected.setdefault(site,[]).append([x[k],y[k],float(zz[k]),code,n0,float(size[k]),float(ang),float(wear[k])])
 for k,(x1,x2,y1,y2,rate)in program.items():
    count=int((x2-x1)*(y2-y1)*rate)
    u,v=U(x1,x2,count),U(y1,y2,count);pts=local_to(k,u,v)
    pl=bed(k,u,v)
    if k=='277':pl*=soft((v-11.76)/.87)
    if k=='279':pl*=soft((v+5.1)/.68)
    if k=='305':pl*=soft((v-5.74)/.41)
    keep(k,pts,pl,'mass')
 # Local skirts of tiny shoots, fallen leaves, seeds and loose mineral fragments.
 for k,(x,y,r,n,ix)in enumerate(roots):
    if ix<0 and k>20 and rng.random()>.20:continue
    total=526 if ix in (23,24,25,26) else 276 if ix>=0 else 14
    th=U(0,math.tau,total);radius=r*(U(1.15,4.39,total))+U(.025,.33,total)
    p=np.column_stack([x+radius*np.cos(th),y+radius*np.sin(th)])
    name=f'根下{ix:02}'if ix>=0 else '一般林缘'
    if ix==25:name='逸仙路榕根'
    keep(name,p,.95 if ix>=0 else .71,'base')
    if ix in (25,24,26):
        # Secondary seeds on the ground beside the real root lobes, avoiding high bark surfaces.
        root=np.load(T9/f'trunk{ix}.npy');sel=root[root[:,2]<root[:,2].min()+.351,:2]
        u=sel[rng.integers(0,len(sel),size=510)]
        p=u+rng.normal(0,.153,u.shape)
        keep(name,p,.957,'base')
 for k,(x,y,phi) in enumerate(check9('地表分布')['benches']):
    a=rng.normal(0,.93,320);b=rng.normal(.57,.564,320)*(-1 if k==0 else 1)
    p=np.column_stack([x+math.cos(phi)*a-math.sin(phi)*b,y+math.sin(phi)*a+math.cos(phi)*b])
    keep('凳前'+str(k),p,.75,'bench')
 # Low and open under the avenue, with occasional sparse runners, avoiding the maintained central lawn.
 for k,x,y in [('行道东侧',68.69,-65.1),('西墙林地',86.33,26.14)]:
    p=np.c_[rng.normal(x,1.133,480),rng.normal(y,1.86,480)]
    keep(k,p,.663,'bench')
 # Low interlocking offsets in gaps of the west hospital bed. Retain the worn centres.
 rng=np.random.default_rng(272799);U=rng.uniform
 old=len(selected['279']);stored=selected['279'][:]
 xx=U(-15.94,-6.91,3450);yy=U(-5.21,3.361,len(xx));q=local_to('279',xx,yy)
 dist,_=cKDTree(np.asarray([s[:2] for s in stored])).query(q)
 keep('279',q,bed('279',xx,yy)*soft((yy+5.1)/.68)*soft((dist-.064)/.071),'mass')
 for p in selected['279'][old:]:
    p[5]*=.94
 print('seeds',sum(map(len,selected.values())),{k:len(v)for k,v in selected.items()},flush=True)
 stash('scatter',selected);(T9/'exclude.wkt').write_text(boundary.wkt,'ascii')
 save9('候选点',dict(counts={k:len(a)for k,a in selected.items()},seed=181529,sites=program,minimum_spacing=.068))
if __name__=='__main__':new()
