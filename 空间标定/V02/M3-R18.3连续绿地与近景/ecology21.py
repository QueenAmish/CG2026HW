from grass21 import *
from top20 import trees,BOUND,WATER,BLOCKS
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter,zoom
from scipy.spatial import cKDTree
from shapely.geometry import shape
import shapely as sh
from inspect21 import green,inside,area
from collections import Counter
ZONE=read(WORK21/'before.json.gz')
def roots():
 h=np.load(QC/'根脚定版.npz')
 t=h['xyz'][h['kind']>=20,:3]
 return np.vstack([trees(),t])
def landcover():
 data=np.load(PLAN/'乔灌反馈植被场.npz');cover=np.load(ROOT/'园林/布局草案/layout_fields.npz')
 r=np.random.default_rng(18336)
 res=float(data['px'])/2;ul=np.array(data['upper'],float)
 H,W=np.array(cover['lawns'].shape)*2
 def upscale(a):return zoom(a.astype('f'),2,order=1,grid_mode=True,mode='nearest')
 def spot(d,points):
    a=np.ones((H,W),bool);i,j=np.floor((points[:,:2]-ul)/[res,-res]).astype(int).T
    ok=(i>=0)&(i<W)&(j>=0)&(j<H);a[j[ok],i[ok]]=0
    return edt(a).astype('f')*res
 def noise(period):
    g=gaussian_filter(r.standard_normal((H,W),dtype='f'),period/res)
    return g/np.std(g)
 def clip(v):return np.clip(v,0.,1.)
 def ramp(v,a,b):
    x=clip((v-a)/(b-a));return x*x*(3.-2.*x)
 treeset=roots()
 D=spot('tree',treeset)
 wc=upscale(cover['esa_worldcover_class']==10)
 lawn=upscale(cover['lawns'])
 canopy=np.minimum(upscale(cover['chm_height_m'])/18.,1.)
 water=edt(upscale(cover['water'])<.55).astype('f')*res
 shore=1-ramp(water,.6,7.0)
 old=np.load(TMP/'groundmask.npz')['mask'][::-1].astype('f')/255
 verge=upscale(np.load(PLAN/'林下散布可用域.npz')['road'])
 shade=clip(np.exp(-D*.22)*.52+canopy*.22+wc*.10+.29*old[:,:,1])
 track=old[:,:,0]
 crown=clip(.92*shade+.03*noise(1.56))
 # Repeated wear produces a ragged, compressed margin. Actual clearance is tested separately in the geometry graph.
 br=clip(.54*track+.37*np.exp(-verge*.97)+.56*np.exp(-D*1.52))
 n0=noise(.52);n1=noise(1.73);n2=noise(6.)
 dry=clip(.15+.13*n1+.094*n2+.04*n0)
 duff=clip(.73*crown+.38*shore+.39*np.exp(-D*.81)+.11*n0+.065*n1-.32*lawn)
 broken=clip(br+.13*dry+.1*n0+.037*n2)
 thin=clip(.68*broken+.18*duff+.112*n1+.05*n0+.28*(1.-ramp(D,.12,.82)))
 wear=clip(.82*ramp(thin,.42,.98)+.19*(1.-ramp(D,.15,.74)))
 vigor=clip(.835+.09*n1+.079*n0-.31*dry-.19*duff-.40*wear+.113*lawn)
 # Tidy lawn centres stay low. Tall cohorts occupy the *shoulders* of woodland gaps and the wetter bank.
 outer=clip(ramp(D,.21,1.04)*(1-ramp(D,3.8,8.3))+.51*shore)
 edge=ramp(verge,.45,1.42)*(1-ramp(verge,3.5,8.))
 humid=clip(.24+.29*crown+.36*shore+.19*n1-.18*dry+.1*n2)
 t=clip(.63*outer+.38*edge+.44*shore+.18*wc+.13*humid-.23*br)
 high=clip((.11+.89*ramp(t+.24*n1+.18*n0+.07*n2,.38,.98))*t*ramp(vigor,.13,.51))*(1-lawn*.968)
 hue=clip(.47+.14*n2+.063*n0+.108*n1+.15*humid-.25*dry-.09*wear)
 # RGBA field 1: cover, higher stratum, woody litter, live colour.
 zone=np.stack((vigor,high,duff,hue),axis=2)
 aux=np.stack((crown,wear,humid,lawn),axis=2)
 # The registered north forecourt lies beyond the old campus lawn texture. Extend the same continuous field to the embankment.
 edge=294
 zone2=np.pad(zone,((edge,0),(0,0),(0,0)),mode='edge');aux2=np.pad(aux,((edge,0),(0,0),(0,0)),mode='edge')
 c0,c1=np.floor((np.array([50.,355.])-ul[0])/res).astype(int)
 y,x=np.meshgrid(ul[1]+res*(edge-.5-np.arange(edge)),ul[0]+res*(np.arange(c0,c1)+.5),indexing='ij')
 d=cKDTree(treeset[:,:2]).query(np.c_[x.ravel(),y.ravel()])[0].reshape(x.shape)
 w=np.clip(1.12*np.exp(-d*.83),0.,1.)
 light=np.exp(-.19*d);f=gaussian_filter(r.standard_normal(x.shape),2.85)*9.
 beds=sh.union_all([shape(q['geometry'])for q in read(QC/'北门树岛.geojson')['features']])
 lush=sh.contains_xy(beds,x,y).astype('f')
 hh=np.stack((.69+.12*f-.45*w,.42*light*lush+.16*f,.37*light+.31*w,.52+.11*f),-1)
 gg=np.stack((light,w,.36+.22*light+.08*f,1.-lush),-1)
 fade=np.clip((y-ul[1])/4.,0.,1.)[:,:,None]
 for arr,band in ((zone2,hh),(aux2,gg)):
    arr[:edge,c0:c1]=clip(arr[:edge,c0:c1]*(1.-fade)+fade*band)
 np.savez_compressed(WORK21/'field.npz',zone=np.rint(zone2[::-1]*255).astype('u1'),aux=np.rint(aux2[::-1]*255).astype('u1'),low=ul-[0,H*res],size=np.array([W,H+edge])*res)
 print('habitat',zone.shape,len(treeset),np.percentile(zone,[10,50,90],axis=(0,1)),flush=True)
def package():
 # Sample the signed, evaluated face sets. The new emitter never sees hard surface, lake or sports slots.
 p=np.load(WORK21/'field.npz')
 data=p['zone'];lo=p['low'];step=p['size'][0]/data.shape[1]
 tagged=[];indices=[];flora=[];truth=[]
 for row in ZONE['land']:
    k=row['key'];caps=k in ('R182/BEDS/NORTH','R182/FLAGS/caps/0003')
    if not (caps or inside(k)or k.startswith(('CAMPUS/R17/EXTRA','R171/162/SITE/SOIL','R15/CITY/GROUND/'))):continue
    select=[i for i,lk,m in row['ids'] if green(m) or caps]
    if not select:continue
    f=np.load(WORK21/('base%03d.npz'%row['number']))
    tri=f['v'][f['f']].astype('f');material=f['m']
    norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    use=(np.abs(norm[:,2])>.000026)&np.isin(material,select)&(np.linalg.norm(norm[:,:2],axis=1)<.62*abs(norm[:,2]))
    if caps:use&=norm[:,2]>0
    tr=tri[use];rev=norm[use,2]<0
    tr[rev]=tr[rev,::-1]
    if not len(tr):continue
    # avoid a second copy beneath the raised transition and close the near-grass void on top of it
    pts=tr.mean(1);ok=(pts[:,0]>=lo[0])&(pts[:,0]<lo[0]+p['size'][0])&(pts[:,1]>=lo[1])&(pts[:,1]<lo[1]+p['size'][1])
    tr=tr[ok];refs=np.nonzero(use)[0][ok]
    if not len(tr):continue
    tagged.append(tr);indices.append(np.c_[np.full(len(refs),row['number']),refs])
    isbed=int(caps)
    flora.append(np.full(len(tr),isbed,'i'))
    truth.append(dict(key=k,number=row['number'],n=len(tr),m2=float(area(tr).sum()),additional=bool(caps)))
 tris=np.concatenate(tagged);ids=np.concatenate(indices);bed=np.concatenate(flora)
 vertices,lookup=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
 mid=tris.mean(1)
 rad=np.max(np.linalg.norm(tris-mid[:,None],axis=2),axis=1).astype('f')
 np.savez_compressed(WORK21/'grow.npz',v=vertices,f=lookup.reshape(-1,3).astype('i'),radius=rad,bed=bed,ref=ids)
 write(QC21/'新增生长面.json',dict(raw_sources=truth,instances_seed=18336,n=len(tris),trees=len(roots()),extent='calibrated textures and soft-ground slots only',field=digest(WORK21/'field.npz')))
 print('carriers',len(vertices),len(tris),len(truth),flush=True)
if __name__=='__main__':landcover();package()
