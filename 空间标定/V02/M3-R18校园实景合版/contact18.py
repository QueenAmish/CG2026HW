from base18 import *
from join_audit172 import Site,au
import shapely as sh
from shapely.geometry import shape
from scipy.spatial import cKDTree
s=Site()
a=np.load(D/'emitted.npz');e=np.load(D/'running.npz')
def stats(v,key):
 v=v[np.isfinite(v)]
 print(key,len(v),np.quantile(v,[0,.5,.99,1]),flush=True)
 return dict(tests=len(v),absmax_m=float(np.max(abs(v))),p99_m=float(np.quantile(abs(v),.99)),beyond_mm=int((abs(v)>.001).sum()))
def test(p,tile,dz):
 q=p.mean(axis=1)
 near=np.full(len(q),np.nan)
 for i in sorted(set(tile)):
    tri,ds,_,_=s.tile(int(i));f=au.TriangleField(tri)
    j=tile==i;z,_=f.hit(q[j,:2]);near[j]=z
    del f
 err=q[:,2]-near-dz
 return err
out={}
d=test(a['road'],a['tile'],.0035)
out['road']=stats(d,'paving');out['road']['thin']=int(np.isnan(d).sum())
for name,v in [('west',a['west']),('east',e['east'])]:
 q=v.mean(1)
 field=s.fields(q[:,:2])
 h,idx=field.hit(q[:,:2]);target=np.where(a['mat']>=7,.0018,.008) if name=='west' else .0095
 err=q[:,2]-h-target
 out[name]=stats(err,name);out[name]['thin']=int(np.isnan(err).sum())
 if name=='west':
    r=read(CHECK/'西大球场.json')
    center=np.array(r['centre']);side=np.array(r['control']);axis=sh.LineString([center-44.03*side,center+44.03*side])
    poly=sh.polygons(v[a['mat']==0,:,:2])
    tr=sh.STRtree(poly);ext=[]
    for j in range(7):
        path=axis.buffer(29.467+j*1.14,quad_segs=224).exterior
        xy=sh.line_interpolate_point(path,np.arange(0,path.length,.10))
        dist=sh.distance(xy,tr.geometries[tr.nearest(xy)])
        ext.append([j,len(xy),float(dist.max()),int(sum(dist>.0001))])
    out['lane_marking']=ext
 if np.any(abs(err)>.001):print('worst',q[np.nanargmax(abs(err))],flush=True)
 del field
p=np.load(CHECK/'道路采样.npz');idx=p['hit'][:,1,4]==0
xy=sh.points(p['xy'][idx,1]);tr=sh.STRtree(sh.polygons(a['road'][:,:,:2]));dist=sh.distance(xy,tr.geometries[tr.nearest(xy)])
out['pending']=[dict(osm_id=k,xy=list(x.coords[0]),distance_to_new_course_m=d)for k,x,d in zip(p['id'][idx],xy,dist)if d>.0001]
out['overlaid']=int(sum(dist<.0001))
out['minor_gap']=dict(x=177.1554052,y=534.71897696,to_22_m=.0000174042,to_71_m=.0000217666)
write(CHECK/'成品实面交接.json',out)
print('pending',len(out['pending']),flush=True)
