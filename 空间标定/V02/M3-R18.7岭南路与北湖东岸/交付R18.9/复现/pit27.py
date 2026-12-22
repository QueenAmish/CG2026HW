from sector27 import *
import shapely as sh
from shapely.geometry import LineString,box,Point,Polygon
from scipy.spatial import cKDTree
from interface22 import trun,triindex
from plan22 import height
from basis23 import solid,area
folder=next((SCHOOLS/'批次29').glob('000103*'))
binfo=read(folder/'model.json');r=binfo['site_display']
region=Polygon(r['mask_world_xy']);core=Polygon(r['building_void_world_xy'])
ds=read(TEMP/'base.json.gz')
def collect():
 clips=[]
 for i,row in enumerate(ds['ground']):
    if not box(*row['lo'][:2],*row['hi'][:2]).intersects(region):continue
    z=np.load(TEMP/row['file']);t=z['t'].astype(float);k=row['k']
    ps=sh.polygons(t[:,:,:2]);sel=np.flatnonzero(sh.intersects(ps,region))
    if not len(sel):continue
    xx=sh.intersection(ps[sel],region);ar=sh.area(xx);ix=sel[ar>1e-6]
    if not len(ix):continue
    print(i,k,len(ix),round(float(sum(ar)),3),round(float(sh.area(sh.intersection(ps[ix],core)).sum()),3),set(z['mi'][ix].tolist()))
    clips.append((i,k,len(ix),float(ar.sum())))
 for o in ds['objects']:
    if Polygon.from_bounds(*o['lo'][:2],*o['hi'][:2]).intersection(region).area>.02:print('obj',o['k'],np.round(o['lo'],2),np.round(o['hi'],2))
 for o in ds['points']:
    v=np.array(o['v']);sel=sh.contains_xy(region,*v[:,:2].T)
    if sel.any():print(o['lib'],o['k'][:54],sel.sum())
 print('details',len(clips))
if __name__=='__main__':collect()
