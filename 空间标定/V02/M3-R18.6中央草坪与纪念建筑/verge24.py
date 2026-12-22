from routes24 import *
from scipy.spatial import cKDTree
from collections import Counter
import math
def protect():
 mask=sh.from_wkt(read(WD24/'landings.json')['footprints'])
 return sh.union_all([sh.from_wkb((WORK/(q+'.wkb')).read_bytes())for q in ['addedhard','protected','athletics']]+list(mask)+[bufferedkeep(),WATER.buffer(.7),BLOCKS.buffer(1.23),box(10,-137,46,-99),box(40,-28,66,15)])
def guide():
 rows=read(WD24/'routes.json.gz')
 field=canopy_safe();names=['soil','short_grass','chm_height_m','shade','understory','lawns','area','water','hard','moisture','pressure']
 maps={k:field[k] for k in names}
 def look(x,n):
    i,j=np.floor((x-field['upper_left_xy_m'])/[.85,-.85]).astype(int).T
    return maps[n][j.clip(0,1528),i.clip(0,1981)]
 old=np.load(QC/'根脚定版.npz');new=np.load(WORK/'finalplants.npz')['spawn']
 trees=np.vstack([np.asarray([q[:3]for q in read(WD/'trunk.json.gz')]),new[new[:,3]>=20,:3]])
 low=np.vstack([old['xyz'][old['kind']<20],new[new[:,3]<20,:3]])
 known=cKDTree(trees[:,:2]);herbs=cKDTree(low[:,:2])
 seed=np.random.default_rng(241288)
 zones=[];locations=[]
 for i,r in enumerate(rows):
    seg=LineString(r['x']);N=max(1,int(seg.length/1.75));a=np.linspace(.2,seg.length-.2,N)
    p=sh.get_coordinates(sh.line_interpolate_point(seg,a))
    d=sh.get_coordinates(sh.line_interpolate_point(seg,np.minimum(seg.length,a+.52)))-sh.get_coordinates(sh.line_interpolate_point(seg,np.maximum(0,a-.52)))
    d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],.001)
    locations.extend(np.c_[p,np.full(N,i),d,np.full(N,r['w']/2)])
    for sign in (-1,1):
        normal=d[:,::-1]*[-1.,1.]*sign
        for offset in [1.07,2.31,4.42,7.03]:
            u=p+normal*(float(r['w'])/2+offset+seed.normal(0,.49,(N,1)))+seed.normal(0,.39,(N,2))
            zones.extend(np.c_[u,np.full(N,i),np.full(N,offset),d])
 loc=np.array(locations);r0=cKDTree(loc[:,:2])
 q=np.array(zones);u=q[:,:2]
 forbidden=protect();sh.prepare(forbidden)
 print('clear',forbidden.area,forbidden.bounds,flush=True)
 free=(~sh.contains_xy(forbidden,*u.T))&look(u,'area')&(~look(u,'lawns'))&(~look(u,'water'))&(~look(u,'hard'))
 d=known.query(u)[0];dl=herbs.query(u)[0];chm=look(u,'chm_height_m')
 tree=free&(chm>=7)&(d>6.9)&(q[:,3]>3.8)
 print('new tree',int(tree.sum()),'sites',int(free.sum()),flush=True)
 q0=q[tree];seed.shuffle(q0);acc=[];zonecap=Counter()
 for candidate in q0:
    x,y,i,off,dx,dy=candidate;z=Point(x,y)
    if forbidden.distance(z)<1.66 or BLOCKS.distance(z)<5.:continue
    if zonecap[int(i)]>rows[int(i)]['L']/15.:continue
    if acc and np.linalg.norm(np.array(acc)[:,:2]-[x,y],axis=1).min()<7.18:continue
    acc.append(candidate);zonecap[int(i)]+=1
 centers=q[free&(dl>.86)&(d<7.5)&(d>1.12)&(q[:,3]<=4.5)]
 seed.shuffle(centers)
 centers=centers[:7700]
 # Patch clusters lengthen in the direction of the road. Protect every plant individually.
 line=np.repeat(centers,seed.integers(5,12,len(centers)),axis=0)
 x=line[:,:2]+line[:,4:]*seed.normal(0,1.25,(len(line),1))+line[:,4:][:,::-1]*[-1.,1.]*seed.normal(0,.49,(len(line),1))
 buf=forbidden.buffer(.47,quad_segs=3);sh.prepare(buf)
 allow=(~sh.contains_xy(buf,*x.T))&look(x,'area')&(~look(x,'lawns'))&(~look(x,'water'))&(~look(x,'hard'))&(known.query(x)[0]>.81)&(herbs.query(x)[0]>.54)
 a=x[allow];sources=line[allow,2]
 if acc:a=np.vstack([np.array(acc)[:,:2],a]);sources=np.r_[np.array(acc)[:,2],sources]
 n=len(acc)
 np.savez(WD24/'reserve.npz',x=a,ways=sources,n=n,shade=look(a,'shade'),soil=look(a,'soil'),height=look(a,'chm_height_m'),humidity=look(a,'moisture'),doc=look(a,'understory'))
 print('filtered',len(a),n,len(centers),flush=True)
if __name__=='__main__':guide()
