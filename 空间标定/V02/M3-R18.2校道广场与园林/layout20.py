from top20 import *
from garden20 import reserve
from scipy.ndimage import gaussian_filter,distance_transform_edt as edt
def pick():
 old=np.load(TMP/'newplants.npz')
 raw=old['v'];r=np.random.default_rng(23358)
 keep=raw[:,3]>=20;xy=raw[keep,:2];n0=len(xy)
 campus=canopy_safe();px=float(campus['pixel_m']);corner=campus['upper_left_xy_m']
 cols,rows=np.floor((xy-corner)/[px,-px]).astype(int).T
 h=campus['chm_height_m'][rows,cols].astype(float);wc=campus['esa_worldcover_class'][rows,cols]
 trees0=trees()
 rand=r.random(n0)
 minD=cKDTree(trees0[:,:2]).query(xy)[0]
 oldpts=cKDTree(xy)
 east=(xy[:,0]>451)&(xy[:,0]<697)&(xy[:,1]>-218)&(xy[:,1]<458)
 sq=SQUARE.buffer(36.)
 boulevard=sh.contains_xy(sq,*xy.T)|((xy[:,0]>470)&(xy[:,0]<609)&(xy[:,1]<-35)&(xy[:,1]>-151))
 grass=east|(wc==10)
 propose=((minD>4.1)&(h>5.3))|((wc==10)&(rand<.53))|(east&(rand<.57))|boulevard
 # Protect sight corridors along the main approaches and the large unoccupied areas.
 p=reserve()
 for t in [LineString([[-92,-126.2],[-113.6,-135.1]]),LineString([[-35.5,-313.6],[-66,-307]]),LineString([[589,-32],[643,-17]]),LineString([[95,73],[161,60.8]])]:
    propose&=~sh.contains_xy(t.buffer(3.7),*xy.T)
 pick1=np.zeros(n0,bool);accept=np.ones(n0,bool)
 for i in np.argsort(-(.45*h+.92*minD+1.30*rand+2*east)):
    if not propose[i]or not accept[i]:continue
    pick1[i]=1
    accept[oldpts.query_ball_point(xy[i],4.7 if east[i]else 5.9)]=0
 take=~keep;take[keep]=pick1
 # Reassign shape, not location. Deep crowns and lighter second storey share gaps.
 ids=np.flatnonzero(keep)
 for i in np.where(pick1)[0]:
    if h[i]>10 and minD[i]>4.8:raw[ids[i],3]=r.choice([20,21,22])
    if h[i]>14:raw[ids[i],4]=min(1.12,raw[ids[i],4]*1.10)
    if h[i]<6. and raw[ids[i],3]!=25:raw[ids[i],3]=r.choice([23,24])
 v=raw[take];support=old['rays'][take]
 grove=np.vstack((trees0[:,:2],v[v[:,3]>=20,:2]))
 # Aerial and ground views of Garden East Lake show high feather-form silhouettes under a broken broadleaf canopy.
 shore=next(shape(k['geometry_local'])for k in GIS['water']if k['osm_id']=='way/262345157')
 around=shore.exterior;u=np.arange(0,around.length,1.8)
 plane=field([460,-147,600,-35])
 water=sh.get_coordinates(sh.line_interpolate_point(around,u))
 nxt=sh.get_coordinates(sh.line_interpolate_point(around,u+.45))
 vec=nxt-water;side=vec[:,::-1]*[-1,1]/np.maximum(.001,np.linalg.norm(vec,axis=1)[:,None])
 goal=water+side*4.8
 if sh.contains_xy(shore,*goal.T).sum()>len(goal)*.5:side*=-1.
 extra=[];sides=[]
 for i in range(len(u)):
    if (water[i,1]>-92 and water[i,0]>536)or i%2==0:continue
    for step in (4.1,5.9,7.6,9.55,12.16):
        pt=water[i]+side[i]*step
        if Point(pt).distance(p)<1.12 or Point(pt).distance(BLOCKS)<3.4 or sh.distance(Point(pt),shore)<1.85:continue
        if extra and min(math.dist(pt,t[:2]) for t in extra)<4.3:continue
        if np.min(np.linalg.norm(grove-pt,axis=1))<1.97:continue
        angle=np.arange(6)*np.pi/3
        anchors=pt+np.vstack(([0,0],np.c_[np.cos(angle),np.sin(angle)]*.50));hits=sample(plane,anchors)
        if np.isfinite(hits).all() and max(hits[:,5])<.29 and (hits[:,4]==1).all():
            extra.append([*pt,hits[0,0],25,r.uniform(.87,1.12),r.random()*6.28,*hits[0,1:3]]);sides.append(hits);break
 if extra:
    v=np.vstack([v,np.array(extra)]);support=np.concatenate([support,np.array(sides)])
 # Avoid dense shrub on top of small stems. Keep the human-scale edge in irregular groups.
 cc=~((v[:,3]<4)&(cKDTree(v[v[:,3]>=20,:2]).query(v[:,:2])[0]<.82))
 v=v[cc];support=support[cc]
 np.savez_compressed(TMP/'plantfinal.npz',v=v,rays=support)
 cc=collections.defaultdict(lambda:[0,0,0])
 for row in v:
    cc[groups(*row[:2])][0 if row[3]>=20 else (1 if row[3]<=3 else 2)]+=1
 write(QC/'园林定版.json',dict(legacy=len(trees0),candidates=n0,actual=cc,feather_forms_near_lake=len(extra),forms=collections.Counter(map(int,v[:,3])),beds=len(np.load(TMP/'northpoints.npy')),total=len(v),sample_count=len(support)*7))
 print('trees',sum(v[:,3]>=20),'palms',len(extra),'remaining',sum(v[:,3]<20),flush=True)
def transition():
 # Spatial mask in linear data space. R = near stem/road wear, G = shade, B = estimated lawn on old aprons.
 v=np.load(TMP/'plantfinal.npz')['v']
 plants=np.vstack((trees(),v[v[:,3]>=20,:3]))
 z=canopy_safe();ul=z['upper_left_xy_m'];px=float(z['pixel_m']);height,width=z['area'].shape
 factor=2;step=px/factor
 dirs=height*factor,width*factor
 soil=np.ones(dirs,bool)
 c,r=((plants[:,:2]-ul)/[step,-step]).astype(int).T
 keep=(c>=0)&(c<dirs[1])&(r>=0)&(r<dirs[0])
 soil[r[keep],c[keep]]=False
 d=edt(soil).astype('f')*step
 shade=gaussian_filter(np.exp(-d*.44),3.7)
 roads=reserve().buffer(.2);sh.prepare(roads)
 near=np.ones(dirs,'?');block=near.copy();sh.prepare(BLOCKS)
 for j in range(0,dirs[0],120):
    values=np.arange(j,min(dirs[0],j+120))
    x=ul[0]+step*(.5+np.arange(dirs[1]));y=ul[1]-step*(.5+values)
    near[values]=~sh.contains_xy(roads,x[None,:],y[:,None])
    block[values]=~sh.contains_xy(BLOCKS,x[None,:],y[:,None])
 road=edt(near).astype('f')*step;wall=edt(block).astype('f')*step
 noise=gaussian_filter(np.random.default_rng(137).standard_normal(dirs,dtype='f'),3.4)*7.
 wear=np.clip(np.maximum(.82*np.exp(-road*1.32),np.exp(-np.maximum(d-.22,0.)*1.32))+noise*.088,0.,1.)
 shadow=np.clip(1.64*shade+noise*.063,0.,1.)
 repl=np.clip((road-1.12)*.68,0.,1.)*np.clip((wall-1.6)*.51+noise*.08,0.,1.)
 grid=np.stack([wear,shadow,repl],axis=-1)
 np.savez_compressed(TMP/'groundmask.npz',mask=np.round(255*grid[::-1]).astype('u1'),low=[ul[0],ul[1]-step*dirs[0]],size=[dirs[1]*step,dirs[0]*step])
 print('mask',grid.shape,flush=True)
if __name__=='__main__':pick();transition()
