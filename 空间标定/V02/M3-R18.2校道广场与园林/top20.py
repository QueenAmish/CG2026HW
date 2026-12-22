from land20 import *
import shapely as sh
from shapely.geometry import shape,Polygon,LineString,box,Point,mapping
from scipy.spatial import cKDTree
from functools import lru_cache
from join_audit172 import au
META=read(TMP/'before/list.json');F=META['fields']
SOURCES={r['key']:i for i,r in enumerate(F)}
BASE0=TMP/'before'
LO=np.array([t['lo'][:2]for t in F]);HI=np.array([t['hi'][:2]for t in F])
SQUARE=shape(next(x['geometry_local']for x in GIS['open_areas']if x['osm_id']=='way/262345156'))
QIN=SQUARE.centroid
IX=read(ROOT/'道路/R09连续地表全校量化复核.json.gz')
ROUTES={s['id']:s for s in IX['roads']if s['mode']in ('road_finish_updated_from_documented_context','existing_grade_display_surface')}
WATER=sh.union_all([shape(t['geometry_local'])for t in GIS['water']])
BLOCKS=sh.union_all([shape(t['shape'])for t in GIS['mass_outlines']])
BOUND=shape(GIS['terrain_clip_local_xy'])
def bufferedkeep():
 return sh.union_all([shape(t['geometry_local'])for t in GIS['open_areas'] if t['kind']in ('sports_centre','stadium','track','pitch','grass','swimming_pool')])
def routes():
 for n,r in ROUTES.items():
    for seg in r['paths']:
        z=np.array(seg['stations'],float);valid=z[:,10]>.5
        for ix in np.split(np.flatnonzero(valid),np.where(np.diff(np.flatnonzero(valid))>1)[0]+1):
            if len(ix)<2:continue
            coords=z[ix,1:3];w=float(np.median(z[ix,9]))
            if np.linalg.norm(np.diff(coords,axis=0),axis=1).sum()>.03:yield n,r['name'],r['highway'],coords,w
def code20(k,s):
 if k.startswith('R18/NETWORK/KERB'):return 13
 if k.startswith('R18/NETWORK/LINK'):return 3 if '步道'in s else 4
 if k.startswith('R18/NETWORK/WEST') or '运动场'in s or k.endswith('/3') and 'TERRAIN'in k:return 12
 if k.startswith('R172/ROOT'):return 1
 if k.startswith(('R172/APPROACH','CAMPUS/PAVE','CAMPUS/R05','CAMPUS/R06','R171/ROAD','CAMPUS/OPEN/way/262345156','R15/NORTH','R11/PAVING','R12/ROAD')):return 2
 if 'legacy-square'in k:return 5
 if 'edge_paving'in k or 'city_ground'in k or 'promenade'in k:return 7
 if 'withheld_planting'in k:return 1
 if 'carriageway'in k or '沥青'in s:return 4
 if '路面'in s or '车道'in s or '支路与'in s:return 3 if '支路与'in s else 4
 if '硬地'in s or '齐平'in s or '石边'in s or '铺面'in s or '铺装'in s or '铺地'in s or '托层' in s or '板缝' in s:return 2
 if '草'in s or '背景地表'in s or '林地'in s:return 1
 if '水域'in s or '湖面'in s or '水面'in s or '水体'in s or '池水' in s or 'water'in k.lower()or ('TERRAIN'in k and k.endswith('/2')):return 0
 if 'TERRAIN/'in k and (k.endswith('/0')or '/0/R17-LAKE'in k):return 6
 return 8
@lru_cache(maxsize=8)
def mesh(i):
 r=F[i];p=BASE0/r['file']
 with np.load(p)as d:
    f=d['f'];v=d['v'];mi=d['i']
 tri=v[f].astype('f')
 return tri,mi,tri[:,:,:2].min(1),tri[:,:,:2].max(1)
def near(bounds):
 x,y,u,v=bounds
 return np.flatnonzero(((LO<=[u,v])&(HI>=[x,y])).all(1))
def field(bounds,only=None):
 x,y,u,v=bounds;vs=[];labs=[]
 for i in near(bounds):
    row=F[i]
    if only and not only(i,row):continue
    tri,mi,a,b=mesh(i);ids=np.where(((a<=[u,v])&(b>=[x,y])).all(1))[0]
    if not len(ids):continue
    typ=np.array([code20(row['key'],s) for s in row['slots']]or[8])
    vs.append(tri[ids]);labs.append(np.c_[np.full(len(ids),i),ids,mi[ids],typ[np.minimum(mi[ids],len(typ)-1)]])
 return au.TriangleField(np.concatenate(vs)if vs else np.empty((0,3,3)),np.concatenate(labs)if labs else np.empty((0,4),'i'))
def sample(q,xy):
 h,k=q.hit(xy)
 out=np.full((len(xy),6),np.nan);ok=k>=0
 out[ok]=np.column_stack([h[ok],q.values[k[ok]],np.linalg.norm(q.slopes[k[ok]],axis=1)])
 return out
def allhits(xy):
 res=np.full((len(xy),6),np.nan)
 for i,item in enumerate(F):
    index=np.flatnonzero(((xy>=LO[i])&(xy<=HI[i])).all(1))
    if not len(index):continue
    t,m,_,_=mesh(i);labels=np.array([code20(item['key'],s)for s in item['slots']]or[8])
    field0=au.TriangleField(t,np.c_[np.full(len(t),i),np.arange(len(t)),m,labels[np.minimum(m,len(labels)-1)]])
    r=sample(field0,xy[index]);ok=np.isfinite(r[:,0])&(~np.isfinite(res[index,0])|(res[index,0]<r[:,0]))
    res[index[ok]]=r[ok];del field0
 return res
def trees():
 orig=read(LAB/'植物实位.json.gz')['roots'];moved=read(CHECK/'南区让行.json.gz')
 xyz=[moved[k]['after']if k in moved else q['point']for k,q in orig.items()]
 z=np.load(CHECK/'林地与九点复核.npz')['sites']
 palm=[r['root']for r in read(TRACK.parent/'场地/设施落位.json') if 'palm'in r['kind']]
 return np.vstack((xyz,z[z[:,3]<6,:3],palm))
def groups(x,y):
 from grow172 import group
 return group(x,y)
def canopy_safe():
 return np.load(ROOT/'园林/布局草案/layout_fields.npz')
