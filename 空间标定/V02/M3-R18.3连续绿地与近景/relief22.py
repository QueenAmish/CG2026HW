from plan22 import *
from scipy.ndimage import distance_transform_edt
def go():
 d=np.load(QC/'根脚定版.npz');t=np.load(WD/'lane0.npz');q=poly(t)
 v=d['xyz'];o=sh.contains_xy(q,v[:,0],v[:,1])
 np.save(WD/'suppressed.npy',np.flatnonzero(o))
 # Artist-wear mask in metric sample coordinates on local ground near each field. No replacement terrain.
 pieces=[];arr=[];idx=0
 for c in read(WD/'cage.json')['courts']:
    p=next(shape(d['geometry_local'])for d in GIS['open_areas'] if d['osm_id']==c['key'])
    pieces.append((p,q.union(p),c['base']))
 from interface22 import poly as combine
 y=combine(planar(surface(364,8)));b=max(sh.get_parts(y),key=lambda m:m.area)
 pieces.append((b,b,'284'))
 for p,hard,k in pieces:
    lo=np.array(p.bounds[:2])-10;hi=np.array(p.bounds[2:])+10
    x,z=np.ceil((hi-lo)/.0625).astype(int)
    yy,xx=np.mgrid[:z,:x]
    use=sh.contains_xy(hard,lo[0]+(xx+.5)*.0625,lo[1]+(yy+.5)*.0625)
    wet=np.exp(-distance_transform_edt(~use)*.0625/.298);wet[use]=0.
    array=np.rint(np.clip(wet*255,0,255)).astype('u1')
    np.savez_compressed(WD/('contact'+k+'.npz'),data=array,lo=lo,sz=np.array([x,z])*.0625)
    arr.append(k)
 write(WD/'relief.json',arr)
def poly(t):return sh.union_all(sh.polygons(t['v'][t['f']][:,:,:2]))
if __name__=='__main__':go()
